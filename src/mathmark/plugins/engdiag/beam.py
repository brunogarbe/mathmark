"""``eng-beam``: beams, frames and trusses with their shear, moment and deflection diagrams.

A **beam** is one ``beam`` line, then supports, loads and moments placed with ``@``::

    beam AB  L=6m  E=200GPa  I=8e-6m^4
    support pin     @0
    support roller  @6m
    load point  -10kN    @2m          # + is up, - is down
    load udl    -5kN/m   @2m..6m
    moment       3kN*m   @4m  ccw

A **frame** or **truss** uses ``node`` and ``member`` lines instead (``member AB truss`` makes
pin-jointed bars)::

    node A (0,0);  node B (0,4m);  node C (6m,4m);  node D (6m,0)
    member AB;  member BC;  member CD
    support fixed A;  support fixed D
    load point  -20kN @BC.mid
    load point   5kN  @B  right

Everything is solved by the direct stiffness method for planar Euler-Bernoulli frames (pure Python,
dense matrices), so determinate and indeterminate structures, continuous beams, portal frames and
trusses all work. With ``solve: true`` the reactions, the shear force V, the bending moment M
(sagging positive), the axial force N and the deflection are computed from the member end forces,
and the views ``shear``, ``moment``, ``axial``, ``deflection`` and ``displaced`` draw them.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field

from .envelope import EngDiagError, Header
from .model import Diagram, cap, keyword_args, point_arg, statements, words
from .scene import Point
from .units import UnitError, quantity

KEYS: tuple[str, ...] = ()
SHOWS = ("diagram", "shear", "moment", "axial", "deflection", "displaced")

MAX_NODES = 80
SAMPLES = 24  # points along each element for the diagrams
DEFAULT_E, DEFAULT_I, DEFAULT_A = 200e9, 8e-6, 1e-2
DIRECTION_WORDS = {"up": (0.0, 1.0), "down": (0.0, -1.0), "left": (-1.0, 0.0), "right": (1.0, 0.0)}
SUPPORT_KINDS = ("pin", "roller", "fixed", "free")
PANEL_W = 560.0


# --- parsing ----------------------------------------------------------------------------------


@dataclass
class MemberSpec:
    name: str
    a: str
    b: str
    truss: bool
    props: dict[str, float]
    line: int


@dataclass
class Spec:
    mode: str  # beam | frame | truss
    beam_name: str = "beam"
    length: float = 0.0
    props: dict[str, float] = field(default_factory=dict)
    nodes: dict[str, Point] = field(default_factory=dict)
    members: list[MemberSpec] = field(default_factory=list)
    supports: list[tuple[str, str | float, dict[str, str], int]] = field(default_factory=list)
    forces: list[tuple[str | float, float, float, int]] = field(default_factory=list)  # ref, fx, fy
    udls: list[tuple[float, float, str | tuple[float, float], int]] = field(default_factory=list)
    moments: list[tuple[str | float, float, int]] = field(default_factory=list)


def _q(text: str, expect: str, what: str, line: int, default: str | None = None) -> float:
    try:
        return quantity(text, expect, default).value
    except UnitError as exc:
        raise EngDiagError(f"{what}: {exc}", line) from None


def _split_at(tokens: list[str]) -> tuple[str | None, list[str]]:
    for i, t in enumerate(tokens):
        if t.startswith("@"):
            return t[1:], tokens[:i] + tokens[i + 1 :]
    return None, tokens


def _section_props(named: dict[str, str], line: int, what: str) -> dict[str, float]:
    out: dict[str, float] = {}
    for key, expect in (("E", "pressure"), ("I", "second moment"), ("A", "area")):
        if key in named:
            out[key] = _q(named.pop(key), expect, f"{what} {key}", line)
            if out[key] <= 0:
                raise EngDiagError(f"{what}: {key} must be positive", line)
    return out


def parse(body: str) -> Spec:
    items = statements(body, split_semicolons=True)
    heads = {words(t)[0].lower() for _, t in items}
    if "beam" in heads and heads & {"node", "member"}:
        raise EngDiagError("use either `beam` or `node`/`member` in one block, not both")
    if "beam" in heads:
        mode = "beam"
    elif heads & {"node", "member"}:
        mode = "frame"
    else:
        raise EngDiagError(
            "describe a `beam AB L=6m` (with supports and loads) or a frame with `node` and "
            "`member` lines"
        )
    spec = Spec(mode)
    for line, text in items:
        tokens = words(text)
        head = tokens[0].lower()
        pos, rest = _split_at(tokens[1:])
        rest, named = keyword_args(rest)
        if head == "beam":
            if spec.length:
                raise EngDiagError("only one `beam` per block; mark spans with supports", line)
            if not rest or "L" not in named:
                raise EngDiagError("write `beam AB L=6m E=200GPa I=8e-6m^4`", line)
            spec.beam_name = rest[0]
            spec.length = _q(named.pop("L"), "length", "beam L", line)
            if spec.length <= 0:
                raise EngDiagError("the beam length must be positive", line)
            spec.props = _section_props(named, line, "beam")
            if named:
                raise EngDiagError(f"unknown option `{next(iter(named))}` for beam", line)
        elif head == "node":
            if len(rest) < 2:
                raise EngDiagError("write `node A (0, 0)`", line)
            try:
                px, py = point_arg(" ".join(rest[1:]))
            except EngDiagError as exc:
                raise EngDiagError(exc.message, line) from None
            if rest[0] in spec.nodes:
                raise EngDiagError(f"node `{rest[0]}` is defined twice", line)
            spec.nodes[rest[0]] = (_q(px, "length", rest[0], line), _q(py, "length", rest[0], line))
            cap(len(spec.nodes), MAX_NODES // 2, "nodes", line)
        elif head == "member":
            _parse_member(spec, rest, named, line)
        elif head == "support":
            _parse_support(spec, rest, named, pos, line)
        elif head == "load":
            _parse_load(spec, rest, named, pos, line)
        elif head == "moment":
            if not rest or pos is None:
                raise EngDiagError("write `moment 3kN*m @4m ccw`", line)
            value = _q(rest[0], "torque", "moment", line, "N*m")
            sense = rest[1].lower() if len(rest) > 1 else "ccw"
            if sense not in ("ccw", "cw"):
                raise EngDiagError("a moment is `ccw` or `cw`", line)
            spec.moments.append((_ref(spec, pos, line), value if sense == "ccw" else -value, line))
        else:
            raise EngDiagError(
                f"unknown statement `{head}` (use beam, node, member, support, load, moment)", line
            )
    return spec


def _ref(spec: Spec, text: str, line: int) -> str | float:
    """A position: a length along a beam, or a node / member point of a frame."""
    if spec.mode == "beam":
        x = _q(text, "length", "position", line)
        if not -1e-9 <= x <= spec.length * (1 + 1e-9):
            raise EngDiagError(
                f"position {text} is outside the beam (0 to {spec.length:g} m)", line
            )
        return min(max(x, 0.0), spec.length)
    return text


def _parse_member(spec: Spec, rest: list[str], named: dict[str, str], line: int) -> None:
    if not rest:
        raise EngDiagError("write `member AB` (the two node names) or `member AB truss`", line)
    name = rest[0]
    flags = {r.lower() for r in rest[1:]}
    a = b = None
    if "--" in name:
        a, _, b = name.partition("--")
    else:
        for k in range(1, len(name)):
            if name[:k] in spec.nodes and name[k:] in spec.nodes:
                a, b = name[:k], name[k:]
                break
    if a is None or b is None or a not in spec.nodes or b not in spec.nodes:
        raise EngDiagError(
            f"member `{name}`: write the names of two defined nodes "
            f"(defined: {', '.join(spec.nodes)})",
            line,
        )
    if a == b:
        raise EngDiagError(f"member `{name}` joins a node to itself", line)
    props = _section_props(named, line, f"member {name}")
    if named:
        raise EngDiagError(f"unknown option `{next(iter(named))}` for member {name}", line)
    spec.members.append(MemberSpec(name, a, b, "truss" in flags, props, line))
    if any(m.name == name for m in spec.members[:-1]):
        raise EngDiagError(f"member `{name}` is defined twice", line)


def _parse_support(
    spec: Spec, rest: list[str], named: dict[str, str], pos: str | None, line: int
) -> None:
    if not rest or rest[0].lower() not in SUPPORT_KINDS:
        raise EngDiagError(f"write `support {'pin'} @0` (pin, roller, fixed)", line)
    kind = rest[0].lower()
    if spec.mode == "beam":
        if pos is None:
            raise EngDiagError(f"write `support {kind} @0` (a position along the beam)", line)
        spec.supports.append((kind, _ref(spec, pos, line), named, line))
    else:
        target = rest[1] if len(rest) > 1 else pos
        if target is None:
            raise EngDiagError(f"write `support {kind} A` (a node name)", line)
        spec.supports.append((kind, target, named, line))


def _parse_load(
    spec: Spec, rest: list[str], named: dict[str, str], pos: str | None, line: int
) -> None:
    kind = rest[0].lower() if rest else ""
    if kind == "point":
        if len(rest) < 2 or pos is None:
            raise EngDiagError("write `load point -10kN @2m` (+ is up, - is down)", line)
        value = _q(rest[1], "force", "load", line)
        d = (0.0, 1.0)
        if len(rest) > 2:
            if rest[2].lower() not in DIRECTION_WORDS:
                raise EngDiagError("a load direction is up, down, left or right", line)
            d = DIRECTION_WORDS[rest[2].lower()]
        spec.forces.append((_ref(spec, pos, line), value * d[0], value * d[1], line))
    elif kind in ("udl", "ramp"):
        need = 2 if kind == "udl" else 3
        if len(rest) < need or pos is None:
            usage = (
                "load udl -5kN/m @2m..6m" if kind == "udl" else "load ramp -2kN/m -8kN/m @1m..5m"
            )
            raise EngDiagError(f"write `{usage}`", line)
        w1 = _q(rest[1], "line load", "load", line)
        w2 = w1 if kind == "udl" else _q(rest[2], "line load", "load", line)
        if spec.mode == "beam":
            if ".." not in pos:
                raise EngDiagError("a distributed load needs a span: `@2m..6m`", line)
            a_text, b_text = pos.split("..", 1)
            a, b = _ref(spec, a_text, line), _ref(spec, b_text, line)
            assert isinstance(a, float) and isinstance(b, float)
            if b <= a:
                raise EngDiagError(
                    "the span of a distributed load must run from left to right", line
                )
            spec.udls.append((w1, w2, (a, b), line))
        else:
            spec.udls.append((w1, w2, pos, line))
    else:
        raise EngDiagError("loads are `point`, `udl` or `ramp`: `load point -10kN @2m`", line)
    if named:
        raise EngDiagError(f"unknown option `{next(iter(named))}` for a load", line)


# --- the structural model ---------------------------------------------------------------------


@dataclass
class Element:
    parent: str
    i: int
    j: int
    E: float
    Iz: float
    A: float
    truss: bool
    length: float = 0.0
    c: float = 1.0
    s: float = 0.0
    wx: tuple[float, float] = (0.0, 0.0)  # local axial load per length at the two ends
    wy: tuple[float, float] = (0.0, 0.0)  # local transverse load per length (+ along local y)
    s0: float = 0.0  # distance of the start along the parent member


@dataclass
class Model:
    spec: Spec
    names: list[str]
    xy: list[Point]
    elements: list[Element]
    restraints: dict[int, tuple[bool, bool, bool]]
    kinds: dict[int, str]
    forces: list[tuple[float, float, float]]  # nodal load per node: fx, fy, mz
    has_section: bool
    parents: dict[str, list[int]]


def _node_index(names: list[str], name: str, line: int) -> int:
    try:
        return names.index(name)
    except ValueError:
        raise EngDiagError(f"unknown node `{name}` (nodes: {', '.join(names)})", line) from None


def build_model(spec: Spec) -> Model:
    if spec.mode == "beam":
        return _beam_model(spec)
    return _frame_model(spec)


def _props(
    spec_props: dict[str, float], own: dict[str, float] | None = None
) -> tuple[float, float, float]:
    merged = {**spec_props, **(own or {})}
    return merged.get("E", DEFAULT_E), merged.get("I", DEFAULT_I), merged.get("A", DEFAULT_A)


def _beam_model(spec: Spec) -> Model:
    if not spec.length:
        raise EngDiagError("add the beam: `beam AB L=6m E=200GPa I=8e-6m^4`")
    cuts = {0.0, spec.length}
    for _, ref, _, _ in spec.supports:
        cuts.add(float(ref))
    cuts.update(float(r) for r, *_ in spec.forces)
    cuts.update(float(r) for r, _, _ in spec.moments)
    for _, _, span, _ in spec.udls:
        cuts.update(span)  # type: ignore[arg-type]
    xs: list[float] = []
    for x in sorted(cuts):
        if not xs or x - xs[-1] > 1e-9 * spec.length:
            xs.append(x)
    cap(len(xs), MAX_NODES, "points on the beam")
    support_x = sorted({float(r) for k, r, _, _ in spec.supports if k != "free"})
    names = [f"x{x:g}" for x in xs]
    letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    for k, x in enumerate(support_x):  # supports are named A, B, C ... from the left
        names[_nearest(xs, x)] = letters[k % 26] + (str(k // 26) if k >= 26 else "")
    E, Iz, A = _props(spec.props)
    elements = []
    for k in range(len(xs) - 1):
        el = Element(spec.beam_name, k, k + 1, E, Iz, A, False, xs[k + 1] - xs[k], s0=xs[k])
        for w1, w2, (a, b), _ in spec.udls:  # type: ignore[misc]
            if xs[k] >= a - 1e-9 * spec.length and xs[k + 1] <= b + 1e-9 * spec.length:
                wa = w1 + (w2 - w1) * (xs[k] - a) / (b - a)
                wb = w1 + (w2 - w1) * (xs[k + 1] - a) / (b - a)
                el.wy = (el.wy[0] + wa, el.wy[1] + wb)
        elements.append(el)
    restraints: dict[int, tuple[bool, bool, bool]] = {}
    kinds: dict[int, str] = {}
    for kind, ref, _, line in spec.supports:
        if kind == "free":
            continue
        idx = _nearest(xs, float(ref))
        if kind == "fixed" and idx not in (0, len(xs) - 1):
            raise EngDiagError("a fixed support is at one end of the beam", line)
        if idx in restraints:
            raise EngDiagError(f"two supports at x = {float(ref):g} m", line)
        restraints[idx] = _RESTRAINT[kind]
        kinds[idx] = kind
    forces = [(0.0, 0.0, 0.0)] * len(xs)
    for ref, fx, fy, _ in spec.forces:
        i = _nearest(xs, float(ref))
        forces[i] = (forces[i][0] + fx, forces[i][1] + fy, forces[i][2])
    for ref, m, _ in spec.moments:
        i = _nearest(xs, float(ref))
        forces[i] = (forces[i][0], forces[i][1], forces[i][2] + m)
    return Model(
        spec, names, [(x, 0.0) for x in xs], elements, restraints, kinds, forces,
        bool(spec.props.get("E") and spec.props.get("I")),
        {spec.beam_name: list(range(len(elements)))},
    )  # fmt: skip


_RESTRAINT = {
    "pin": (True, True, False),
    "roller": (False, True, False),
    "fixed": (True, True, True),
}


def _nearest(xs: list[float], x: float) -> int:
    return min(range(len(xs)), key=lambda i: abs(xs[i] - x))


def _member_point(spec: Spec, ref: str, line: int) -> tuple[str, float] | None:
    """``BC.mid`` or ``BC.2m``: a member and the distance along it (None for a node name)."""
    m = re.fullmatch(r"(\w+)\.(mid|[\d.]+\s*[A-Za-z]*)", ref)
    if not m or m.group(1) not in {x.name for x in spec.members}:
        return None
    member = next(x for x in spec.members if x.name == m.group(1))
    (x0, y0), (x1, y1) = spec.nodes[member.a], spec.nodes[member.b]
    length = math.hypot(x1 - x0, y1 - y0)
    d = length / 2 if m.group(2) == "mid" else _q(m.group(2), "length", ref, line)
    if not 0 < d < length:
        raise EngDiagError(f"`{ref}` is not inside member {member.name} ({length:g} m long)", line)
    return member.name, d


def _frame_model(spec: Spec) -> Model:
    if not spec.members:
        raise EngDiagError("add members: `member AB` joins nodes A and B")
    truss = all(m.truss for m in spec.members)
    if any(m.truss for m in spec.members) and not truss:
        raise EngDiagError("a structure is either all `truss` members (pin-jointed) or all rigid")
    # split members at the points where loads act
    splits: dict[str, list[float]] = {m.name: [] for m in spec.members}
    for ref, _, _, line in spec.forces:
        found = _member_point(spec, str(ref), line)
        if found:
            splits[found[0]].append(found[1])
    for ref, _, line in spec.moments:
        found = _member_point(spec, str(ref), line)
        if found:
            splits[found[0]].append(found[1])
    names = list(spec.nodes)
    xy = list(spec.nodes.values())
    elements: list[Element] = []
    parents: dict[str, list[int]] = {}
    extra: dict[tuple[str, float], int] = {}
    for m in spec.members:
        (x0, y0), (x1, y1) = spec.nodes[m.a], spec.nodes[m.b]
        total = math.hypot(x1 - x0, y1 - y0)
        if total < 1e-9:
            raise EngDiagError(f"member {m.name} has zero length", m.line)
        cuts = sorted({round(d, 9) for d in splits[m.name]})
        ends = [names.index(m.a), *[0] * len(cuts), names.index(m.b)]
        for k, d in enumerate(cuts, 1):
            names.append(f"{m.name}.{d:g}")
            xy.append((x0 + (x1 - x0) * d / total, y0 + (y1 - y0) * d / total))
            ends[k] = len(names) - 1
            extra[(m.name, d)] = ends[k]
        E, Iz, A = _props(spec.props, m.props)
        dist = [0.0, *cuts, total]
        for k in range(len(ends) - 1):
            elements.append(
                Element(
                    m.name, ends[k], ends[k + 1], E, Iz, A, truss, dist[k + 1] - dist[k], s0=dist[k]
                )
            )
            parents.setdefault(m.name, []).append(len(elements) - 1)
    cap(len(names), MAX_NODES, "nodes")
    for el in elements:
        (x0, y0), (x1, y1) = xy[el.i], xy[el.j]
        el.length = math.hypot(x1 - x0, y1 - y0)
        el.c, el.s = (x1 - x0) / el.length, (y1 - y0) / el.length
    # distributed loads: vertical, per metre of member
    for w1, w2, ref, line in spec.udls:
        if truss:
            raise EngDiagError("a truss carries loads at its nodes, not along its members", line)
        if str(ref) not in parents:
            raise EngDiagError(
                f"`load udl @{ref}`: write the name of a member (members: {', '.join(parents)})",
                line,
            )
        for idx in parents[str(ref)]:
            el = elements[idx]
            total = sum(elements[k].length for k in parents[str(ref)])
            wa = w1 + (w2 - w1) * el.s0 / total
            wb = w1 + (w2 - w1) * (el.s0 + el.length) / total
            el.wy = (el.wy[0] + wa * el.c, el.wy[1] + wb * el.c)  # global up -> local y
            el.wx = (el.wx[0] + wa * el.s, el.wx[1] + wb * el.s)
    restraints: dict[int, tuple[bool, bool, bool]] = {}
    kinds: dict[int, str] = {}
    for kind, ref, opts, line in spec.supports:
        if kind == "free":
            continue
        idx = _node_index(names, str(ref), line)
        if truss and kind == "fixed":
            raise EngDiagError("a truss has pin and roller supports", line)
        restraint = _RESTRAINT[kind]
        if kind == "roller" and opts.get("normal", "up").lower() in ("left", "right"):
            restraint = (True, False, False)
        restraints[idx] = restraint
        kinds[idx] = kind
    forces = [(0.0, 0.0, 0.0)] * len(names)
    for ref, fx, fy, line in spec.forces:
        found = _member_point(spec, str(ref), line)
        i = extra[(found[0], round(found[1], 9))] if found else _node_index(names, str(ref), line)
        forces[i] = (forces[i][0] + fx, forces[i][1] + fy, forces[i][2])
    for ref, m_, line in spec.moments:
        if truss:
            raise EngDiagError("a truss has no moments at its pin joints", line)
        found = _member_point(spec, str(ref), line)
        i = extra[(found[0], round(found[1], 9))] if found else _node_index(names, str(ref), line)
        forces[i] = (forces[i][0], forces[i][1], forces[i][2] + m_)
    need = ("E", "A") if truss else ("E", "I")
    has_section = all(all(k in {**spec.props, **m.props} for k in need) for m in spec.members)
    return Model(spec, names, xy, elements, restraints, kinds, forces, has_section, parents)


# --- solving ----------------------------------------------------------------------------------


@dataclass
class Result:
    u: list[tuple[float, float, float]]  # displacement of each node
    reactions: dict[int, tuple[float, float, float]]
    end_forces: list[list[float]]  # local [N1, V1, M1, N2, V2, M2] acting on each element
    status: str
    samples: dict[str, list[dict]] = field(default_factory=dict)  # per member: {index, pts}


def _local_stiffness(el: Element) -> list[list[float]]:
    L, EA, EI = el.length, el.E * el.A, el.E * el.Iz
    k = [[0.0] * 6 for _ in range(6)]
    k[0][0] = k[3][3] = EA / L
    k[0][3] = k[3][0] = -EA / L
    if el.truss:
        return k
    a, b, c, d = 12 * EI / L**3, 6 * EI / L**2, 4 * EI / L, 2 * EI / L
    k[1][1] = k[4][4] = a
    k[1][4] = k[4][1] = -a
    k[1][2] = k[2][1] = k[1][5] = k[5][1] = b
    k[2][4] = k[4][2] = k[4][5] = k[5][4] = -b
    k[2][2] = k[5][5] = c
    k[2][5] = k[5][2] = d
    return k


def _rotation(el: Element) -> list[list[float]]:
    c, s = el.c, el.s
    t = [[0.0] * 6 for _ in range(6)]
    for off in (0, 3):
        t[off][off], t[off][off + 1] = c, s
        t[off + 1][off], t[off + 1][off + 1] = -s, c
        t[off + 2][off + 2] = 1.0
    return t


def _equivalent_loads(el: Element) -> list[float]:
    """Nodal loads (local axes) equal to the distributed loads of an element."""
    L = el.length
    xa, xb = el.wx
    ya, yb = el.wy
    return [
        L * (2 * xa + xb) / 6,
        L * (7 * ya + 3 * yb) / 20,
        L * L * (3 * ya + 2 * yb) / 60,
        L * (xa + 2 * xb) / 6,
        L * (3 * ya + 7 * yb) / 20,
        -L * L * (2 * ya + 3 * yb) / 60,
    ]


def _matvec(m: list[list[float]], v: list[float]) -> list[float]:
    return [sum(a * b for a, b in zip(row, v, strict=False)) for row in m]


def _transpose(m: list[list[float]]) -> list[list[float]]:
    return [list(r) for r in zip(*m, strict=False)]


def _matmul(a: list[list[float]], b: list[list[float]]) -> list[list[float]]:
    bt = _transpose(b)
    return [[sum(x * y for x, y in zip(row, col, strict=False)) for col in bt] for row in a]


def _solve_dense(a: list[list[float]], b: list[float]) -> list[float]:
    n = len(b)
    m = [row[:] + [b[i]] for i, row in enumerate(a)]
    scale = max((abs(m[i][i]) for i in range(n)), default=1.0) or 1.0
    for col in range(n):
        pivot = max(range(col, n), key=lambda r: abs(m[r][col]))
        if abs(m[pivot][col]) < 1e-11 * scale:
            raise EngDiagError(
                "the structure is unstable (a mechanism): add supports or members, or check that "
                "every support restrains what it should"
            )
        m[col], m[pivot] = m[pivot], m[col]
        inv = 1.0 / m[col][col]
        row = m[col]
        for r in range(col + 1, n):
            f = m[r][col] * inv
            if f:
                m[r] = [x - f * y for x, y in zip(m[r], row, strict=False)]
    x = [0.0] * n
    for i in range(n - 1, -1, -1):
        x[i] = (m[i][n] - sum(m[i][j] * x[j] for j in range(i + 1, n))) / m[i][i]
    return x


def analyse(model: Model) -> Result:
    n = len(model.names)
    ndof = 3 * n
    truss = model.elements[0].truss
    restraints = dict(model.restraints)
    if truss:  # no rotation stiffness in a pin-jointed bar
        for i in range(n):
            r = restraints.get(i, (False, False, False))
            restraints[i] = (r[0], r[1], True)
    elif model.spec.mode == "beam" and not any(r[0] for r in restraints.values()):
        if any(f[0] for f in model.forces):
            raise EngDiagError(
                "axial loads need a support that holds the beam horizontally (a `pin`)"
            )
        restraints[0] = (
            True,
            *restraints.get(0, (False, False, False))[1:],
        )  # held in x at the first node
    K = [[0.0] * ndof for _ in range(ndof)]
    P = [0.0] * ndof
    for i, (fx, fy, mz) in enumerate(model.forces):
        P[3 * i], P[3 * i + 1], P[3 * i + 2] = fx, fy, mz
    cache: list[tuple[list[list[float]], list[list[float]], list[float]]] = []
    for el in model.elements:
        k_local, t = _local_stiffness(el), _rotation(el)
        eq = _equivalent_loads(el)
        cache.append((k_local, t, eq))
        k_global = _matmul(_transpose(t), _matmul(k_local, t))
        dofs = [3 * el.i, 3 * el.i + 1, 3 * el.i + 2, 3 * el.j, 3 * el.j + 1, 3 * el.j + 2]
        eq_global = _matvec(_transpose(t), eq)
        for a, da in enumerate(dofs):
            P[da] += eq_global[a]
            for b, db in enumerate(dofs):
                K[da][db] += k_global[a][b]
    fixed = {3 * i + k for i, r in restraints.items() for k in range(3) if r[k]}
    free = [d for d in range(ndof) if d not in fixed]
    # With nothing left free (a beam fixed at both ends and no interior node) the reactions are the
    # fixed-end forces and every displacement is zero.
    sol = (
        _solve_dense([[K[a][b] for b in free] for a in free], [P[a] for a in free]) if free else []
    )
    u = [0.0] * ndof
    for d, value in zip(free, sol, strict=False):
        u[d] = value
    end_forces = []
    for el, (k_local, t, eq) in zip(model.elements, cache, strict=False):
        dofs = [3 * el.i, 3 * el.i + 1, 3 * el.i + 2, 3 * el.j, 3 * el.j + 1, 3 * el.j + 2]
        u_local = _matvec(t, [u[d] for d in dofs])
        f = [a - b for a, b in zip(_matvec(k_local, u_local), eq, strict=False)]
        end_forces.append(f)
    # reactions: member end forces on each node minus the load applied there
    total = [0.0] * ndof
    for el, f in zip(model.elements, end_forces, strict=False):
        dofs = [3 * el.i, 3 * el.i + 1, 3 * el.i + 2, 3 * el.j, 3 * el.j + 1, 3 * el.j + 2]
        fg = _matvec(_transpose(_rotation(el)), f)
        for d, value in zip(dofs, fg, strict=False):
            total[d] += value
    own_p = [0.0] * ndof
    for i, (fx, fy, mz) in enumerate(model.forces):
        own_p[3 * i], own_p[3 * i + 1], own_p[3 * i + 2] = fx, fy, mz
    reactions: dict[int, tuple[float, float, float]] = {}
    for i in model.restraints:
        r = model.restraints[i]
        reactions[i] = tuple(  # type: ignore[assignment]
            (total[3 * i + k] - own_p[3 * i + k]) if r[k] else 0.0 for k in range(3)
        )
    result = Result(
        [(u[3 * i], u[3 * i + 1], u[3 * i + 2]) for i in range(n)],
        reactions,
        end_forces,
        _status(model),
    )
    _sample(model, result)
    return result


def _status(model: Model) -> str:
    spec = model.spec
    r = {i: sum(1 for v in rs if v) for i, rs in model.restraints.items()}
    if spec.mode == "beam":
        vertical = sum(1 for rs in model.restraints.values() if rs[1])
        moments = sum(1 for rs in model.restraints.values() if rs[2])
        degree = vertical + moments - 2
        horizontal = any(rs[0] for rs in model.restraints.values())
        note = "" if horizontal else " (for vertical loads; no support holds it horizontally)"
        return _degree_text(degree) + note
    members = len({e.parent for e in model.elements})
    joints = len({*(model.spec.nodes)})
    reactions = sum(r.values())
    if model.elements[0].truss:
        return _degree_text(members + reactions - 2 * joints)
    return _degree_text(3 * members + reactions - 3 * joints)


def _degree_text(degree: int) -> str:
    if degree <= 0:
        return "statically determinate"
    ordinal = {1: "1st", 2: "2nd", 3: "3rd"}.get(degree, f"{degree}th")
    return f"statically indeterminate to the {ordinal} degree"


def _sample(model: Model, result: Result) -> None:
    """Shear, moment, axial force and deflection along every element."""
    for el, f, idx in zip(
        model.elements, result.end_forces, range(len(model.elements)), strict=False
    ):
        n1, v1, m1 = f[0], f[1], f[2]
        L = el.length
        wa, wb = el.wy
        q = wb - wa
        xa, xb = el.wx
        ux = result.u[el.i]
        theta1 = ux[2]
        v_local = -el.s * ux[0] + el.c * ux[1]
        u_local = el.c * ux[0] + el.s * ux[1]
        uj = result.u[el.j]
        v_end = -el.s * uj[0] + el.c * uj[1]
        out = []
        for k in range(SAMPLES + 1):
            x = L * k / SAMPLES
            shear = v1 + wa * x + q * x * x / (2 * L)
            moment = -m1 + v1 * x + wa * x * x / 2 + q * x**3 / (6 * L)
            axial = -n1 - (xa * x + (xb - xa) * x * x / (2 * L))
            ei = el.E * el.Iz
            if el.truss:  # a bar: the transverse displacement is the straight line between its ends
                theta = 0.0
                v = v_local + (v_end - v_local) * x / L
            else:
                theta = (
                    theta1 + (-m1 * x + v1 * x * x / 2 + wa * x**3 / 6 + q * x**4 / (24 * L)) / ei
                )
                v = (
                    v_local
                    + theta1 * x
                    + (-m1 * x * x / 2 + v1 * x**3 / 6 + wa * x**4 / 24 + q * x**5 / (120 * L)) / ei
                )
            u_axial = u_local + (-n1 * x - (xa * x * x / 2 + (xb - xa) * x**3 / (6 * L))) / (
                el.E * el.A
            )
            out.append(
                {
                    "s": el.s0 + x,
                    "x": x,
                    "V": shear,
                    "M": moment,
                    "N": axial,
                    "v": v,
                    "u": u_axial,
                    "theta": theta,
                }  # fmt: skip
            )
        result.samples.setdefault(el.parent, []).append({"index": idx, "pts": out})  # type: ignore[arg-type]


def build(header: Header, body: str) -> Diagram:
    """Entry point: parse, solve and draw (see ``beam_draw``)."""
    from .beam_draw import build as _build

    return _build(header, body)
