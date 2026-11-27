"""``eng-mech``: lumped-parameter mechanical systems (translational m-k-c, rotational J-k-b).

::

    layout: vertical
    ---
    ground road
    mass   ms "sprung"    m=300kg
    mass   mu "unsprung"  m=40kg
    spring ks ms--mu  k=16kN/m
    damper cs ms--mu  c=1kN*s/m
    spring kt mu--road k=190kN/m
    force  F -> ms up
    coord  x1 ms up;  coord x2 mu up

Bodies are placed by topology: the first ``ground`` is the base (bottom for ``layout: vertical``,
left for ``horizontal``) and every body sits one step further from it than the body it hangs on.
Rotational systems use ``inertia``, ``shaft`` (torsional spring), ``rdamper`` and ``torque``.
``solve: true`` writes the equations of motion and the undamped natural frequencies.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from fractions import Fraction

from .envelope import EngDiagError, Header
from .model import Diagram, cap, keyword_args, statements, words
from .ratfun import Poly, frac, roots
from .scene import Point, Scene, lerp, polar, vadd, vlen, vmul, vperp, vsub, vunit
from .units import Quantity, UnitError, parse_quantity, quantity

KEYS = ("layout",)
SHOWS = ("diagram", "equations")

MAX_BODIES = 40
GAP = 110.0
SLOT = 170.0
DIRECTIONS = {"up": (0.0, -1.0), "down": (0.0, 1.0), "left": (-1.0, 0.0), "right": (1.0, 0.0)}
POSITIVE = {"up", "right", "ccw"}
BODY_KINDS = ("mass", "inertia")
#: link kind -> (option key, quantity dimension, default unit)
LINK_KINDS = {
    "spring": ("k", "stiffness", "N/m"),
    "damper": ("c", "damping", "N*s/m"),
    "shaft": ("k", None, "N*m/rad"),
    "rdamper": ("c", None, "N*m*s/rad"),
}


@dataclass
class Body:
    name: str
    kind: str  # ground | mass | inertia
    label: str
    value: float | None = None  # kg or kg*m^2
    value_text: str = ""
    line: int = 0
    level: int = 0
    centre: Point = (0.0, 0.0)
    size: tuple[float, float] = (0.0, 0.0)  # (along the axis, across the axis)


@dataclass
class Link:
    name: str
    kind: str
    a: str
    b: str
    value: float | None
    value_text: str
    line: int


@dataclass
class Load:
    kind: str  # force | torque | coord
    name: str
    body: str
    direction: str
    line: int


@dataclass
class System:
    bodies: dict[str, Body] = field(default_factory=dict)
    links: list[Link] = field(default_factory=list)
    loads: list[Load] = field(default_factory=list)


def _q(text: str, expect: str | None, default: str, what: str, line: int) -> Quantity:
    try:
        return quantity(text, expect, default) if expect else parse_quantity(text, default)
    except UnitError as exc:
        raise EngDiagError(f"{what}: {exc}", line) from None


def _add(sys_: System, body: Body) -> None:
    if body.name in sys_.bodies:
        raise EngDiagError(f"`{body.name}` is defined twice", body.line)
    sys_.bodies[body.name] = body
    cap(len(sys_.bodies), MAX_BODIES, "bodies", body.line)


def parse(body: str) -> System:
    sys_ = System()
    for line, text in statements(body, split_semicolons=True):
        tokens = words(text)
        head = tokens[0]
        rest, named = keyword_args(tokens[1:])
        if head == "ground":
            if not rest:
                raise EngDiagError("`ground` needs a name, such as `ground wall`", line)
            _add(sys_, Body(rest[0], "ground", rest[1] if len(rest) > 1 else "", line=line))
        elif head in BODY_KINDS:
            if not rest:
                raise EngDiagError(f"`{head}` needs a name, such as `{head} m1 m=2kg`", line)
            b = Body(rest[0], head, rest[1] if len(rest) > 1 else "", line=line)
            key, expect, unit = (
                ("m", "mass", "kg") if head == "mass" else ("J", "inertia", "kg*m^2")
            )
            raw = named.pop(key, named.pop(key.lower(), None))
            if raw is not None:
                q = _q(raw, expect, unit, rest[0], line)
                b.value, b.value_text = q.value, q.text
            if named:
                raise EngDiagError(
                    f"unknown option `{next(iter(named))}` for {head} (use {key}=)", line
                )
            _add(sys_, b)
        elif head in LINK_KINDS:
            key, expect, unit = LINK_KINDS[head]
            ends = [t for t in rest if "--" in t]
            if len(rest) < 2 or not ends:
                raise EngDiagError(f"write `{head} name A--B {key}=value`", line)
            a, _, b = ends[0].partition("--")
            raw = named.pop(key, None)
            value, value_text = None, ""
            if raw is not None:
                q = _q(raw, expect, unit, rest[0], line)
                value, value_text = q.value, q.text
            if named:
                raise EngDiagError(
                    f"unknown option `{next(iter(named))}` for {head} (use {key}=)", line
                )
            sys_.links.append(Link(rest[0], head, a, b, value, value_text, line))
        elif head in ("force", "torque"):
            if len(rest) < 4 or rest[1] != "->":
                raise EngDiagError(
                    f"write `{head} {rest[0] if rest else 'F'} -> body direction`", line
                )
            sys_.loads.append(Load(head, rest[0], rest[2], rest[3], line))
        elif head == "coord":
            if len(rest) < 3:
                raise EngDiagError("write `coord x1 body up`", line)
            sys_.loads.append(Load("coord", rest[0], rest[1], rest[2], line))
        else:
            raise EngDiagError(
                f"unknown statement `{head}` (use ground, mass, inertia, spring, damper, shaft, "
                "rdamper, force, torque or coord)",
                line,
            )
    if not any(b.kind != "ground" for b in sys_.bodies.values()):
        raise EngDiagError("add at least one `mass` or `inertia`")
    for link in sys_.links:
        for end in (link.a, link.b):
            if end not in sys_.bodies:
                raise EngDiagError(
                    f"`{link.name}` joins `{end}`, which is not defined "
                    f"(defined: {', '.join(sys_.bodies)})",
                    link.line,
                )
    for load in sys_.loads:
        target = sys_.bodies.get(load.body)
        if target is None or target.kind == "ground":
            raise EngDiagError(
                f"`{load.name}` acts on `{load.body}`, which is not a mass or inertia", load.line
            )
        if (load.kind == "torque") != (target.kind == "inertia") and load.kind != "coord":
            raise EngDiagError(
                f"use `torque` on an inertia and `force` on a mass "
                f"(`{load.name}` acts on `{load.body}`)",
                load.line,
            )
        valid = ("cw", "ccw") if target.kind == "inertia" else tuple(DIRECTIONS)
        if load.direction not in valid:
            raise EngDiagError(
                f"`{load.name}`: the direction must be one of {', '.join(valid)}", load.line
            )
    return sys_


# --- layout -----------------------------------------------------------------------------------


def place(sys_: System, vertical: bool) -> None:
    bodies = sys_.bodies
    adjacent: dict[str, list[str]] = {n: [] for n in bodies}
    for link in sys_.links:
        adjacent[link.a].append(link.b)
        adjacent[link.b].append(link.a)
    grounds = [n for n, b in bodies.items() if b.kind == "ground"]
    start = grounds[0] if grounds else next(iter(bodies))
    level = {start: 0}
    queue = [start]
    while queue:
        cur = queue.pop(0)
        for nxt in adjacent[cur]:
            if nxt not in level and not (bodies[nxt].kind == "ground" and nxt != start):
                level[nxt] = level[cur] + 1
                queue.append(nxt)
    for g in grounds[1:]:  # further grounds (a wall at the far end) sit beyond the last body
        level[g] = max(level.values()) + 1
    lost = next((n for n in bodies if n not in level), None)
    if lost:
        raise EngDiagError(f"`{lost}` is not connected to the rest of the system")
    for n, b in bodies.items():
        b.level = level[n]
        if b.kind == "ground":
            b.size = (6.0, 40.0)
        elif b.kind == "inertia":
            b.size = (68.0, 68.0)
        else:
            b.size = (52.0, 84.0) if vertical else (84.0, 52.0)
    by_level: dict[int, list[Body]] = {}
    for b in bodies.values():
        by_level.setdefault(b.level, []).append(b)
    along = 0.0
    for lvl in sorted(by_level):
        row = by_level[lvl]
        extent = max(b.size[0] for b in row)
        for k, b in enumerate(row):
            across = (k - (len(row) - 1) / 2) * SLOT
            b.centre = (across, -(along + extent / 2)) if vertical else (along + extent / 2, across)
        along += extent + GAP
    for g in (b for b in bodies.values() if b.kind == "ground"):  # a ground spans its neighbours
        mates = [bodies[o] for link in sys_.links for o in _other(link, g.name)]
        spots = [(m.centre[0] if vertical else m.centre[1]) for m in mates] or [0.0]
        mid = (min(spots) + max(spots)) / 2
        g.size = (6.0, max(120.0, max(spots) - min(spots) + 120.0))
        g.centre = (mid, g.centre[1]) if vertical else (g.centre[0], mid)


def _other(link: Link, name: str) -> tuple[str, ...]:
    return (link.b,) if link.a == name else (link.a,) if link.b == name else ()


# --- symbols ----------------------------------------------------------------------------------


def draw_spring(sc: Scene, a: Point, b: Point, amp: float = 9.0, role: str = "fg") -> None:
    d = vsub(b, a)
    n = vlen(d)
    if n < 12:
        sc.line(a, b, stroke=role)
        return
    u, v = vunit(d), vperp(vunit(d))
    lead = min(n * 0.18, 20.0)
    s0, s1 = vadd(a, vmul(u, lead)), vsub(b, vmul(u, lead))
    pts = [a, s0]
    span = vlen(vsub(s1, s0))
    coils = 6
    for k in range(coils * 2):
        t = (k + 0.5) / (coils * 2)
        pts.append(vadd(vadd(s0, vmul(u, span * t)), vmul(v, amp if k % 2 == 0 else -amp)))
    pts += [s1, b]
    sc.line(*pts, stroke=role, width=1.7)


def draw_damper(sc: Scene, a: Point, b: Point, role: str = "fg") -> None:
    d = vsub(b, a)
    n = vlen(d)
    u, v = vunit(d), vperp(vunit(d))

    def at(t: float, off: float = 0.0) -> Point:
        return vadd(vadd(a, vmul(u, n * t)), vmul(v, off))

    sc.line(a, at(0.3), stroke=role)
    sc.line(at(0.62, 9), at(0.3, 9), at(0.3, -9), at(0.62, -9), stroke=role, width=1.7)
    sc.line(at(0.48, 6), at(0.48, -6), stroke=role, width=2.4)
    sc.line(at(0.48), b, stroke=role)


def draw_ground(sc: Scene, g: Body, outward: Point) -> None:
    along = vperp(outward)
    length = g.size[1]
    p0, p1 = vsub(g.centre, vmul(along, length / 2)), vadd(g.centre, vmul(along, length / 2))
    sc.line(p0, p1, width=2.2)
    n = int(length // 12)
    for k in range(n + 1):
        base = lerp(p0, p1, k / max(n, 1))
        sc.line(
            base, vadd(vadd(base, vmul(outward, 9)), vmul(along, -7)), stroke="muted", width=1.2
        )
    label = g.label or g.name
    sc.text(vadd(g.centre, vmul(outward, 26)), label, size=11, fill="muted")


# --- drawing ----------------------------------------------------------------------------------


def _attach(b: Body, other: Body, vertical: bool, offset: float) -> Point:
    """Where a link to *other* touches *b*; *offset* shifts it across the axis (parallel links)."""
    cx, cy = b.centre
    ox, oy = other.centre
    if b.kind == "ground":  # the ground line follows its neighbours
        return (ox + offset, cy) if vertical else (cx, oy + offset)
    along = (oy - cy) if vertical else (ox - cx)
    across = (ox - cx) if vertical else (oy - cy)
    if b.level != other.level:
        s = 1.0 if along > 0 else -1.0
        half = b.size[0] / 2
        return (cx + offset, cy + s * half) if vertical else (cx + s * half, cy + offset)
    s = 1.0 if across > 0 else -1.0  # same level: leave across the axis
    reach = b.size[1] / 2
    return (cx + s * reach, cy + offset) if vertical else (cx + offset, cy + s * reach)


def _sub(name: str) -> str:
    m = re.fullmatch(r"([A-Za-z]+)(\d+)", name)
    return f"${m.group(1)}_{{{m.group(2)}}}$" if m else name


def draw_system(sc: Scene, sys_: System, vertical: bool) -> None:
    bodies = sys_.bodies
    for g in (b for b in bodies.values() if b.kind == "ground"):
        mates = [bodies[o] for link in sys_.links for o in _other(link, g.name)]
        mean = (
            sum(m.centre[0] for m in mates) / len(mates),
            sum(m.centre[1] for m in mates) / len(mates),
        )
        if vertical:
            outward = (0.0, 1.0) if mean[1] < g.centre[1] else (0.0, -1.0)
        else:
            outward = (-1.0, 0.0) if mean[0] > g.centre[0] else (1.0, 0.0)
        draw_ground(sc, g, outward)
    for b in (x for x in bodies.values() if x.kind != "ground"):
        cx, cy = b.centre
        title = b.label if b.label else _sub(b.name)
        if b.kind == "mass":
            w, h = (b.size[1], b.size[0]) if vertical else b.size
            sc.rect(cx - w / 2, cy - h / 2, w, h, fill="faint", width=2.0, rx=3)
            sc.text((cx, cy - (8 if b.value_text else 0)), title, size=13)
            if b.value_text:
                sc.text((cx, cy + 10), b.value_text, size=11, fill="muted")
        else:
            r = b.size[1] / 2
            sc.circle((cx, cy), r, fill="faint", width=2.0)
            sc.text((cx, cy - (7 if b.value_text else 0)), title, size=13)
            if b.value_text:
                sc.text((cx, cy + 9), b.value_text, size=9.5, fill="muted")
    groups: dict[tuple[str, str], list[Link]] = {}
    for link in sys_.links:
        groups.setdefault(tuple(sorted((link.a, link.b))), []).append(link)  # type: ignore[arg-type]
    for (na, nb), group in groups.items():
        a, b = bodies[na], bodies[nb]
        for k, link in enumerate(group):
            offset = (k - (len(group) - 1) / 2) * 44.0
            p0 = _attach(a, b, vertical, offset)
            p1 = _attach(b, a, vertical, offset)
            if link.kind in ("spring", "shaft"):
                draw_spring(
                    sc,
                    p0,
                    p1,
                    9.0 if link.kind == "spring" else 7.0,
                    "accent" if link.kind == "shaft" else "fg",
                )
            else:
                draw_damper(sc, p0, p1, "accent" if link.kind == "rdamper" else "fg")
            text = _sub(link.name) + (f" = {link.value_text}" if link.value_text else "")
            mid = lerp(p0, p1, 0.5)
            if vertical:
                right = offset >= 0
                sc.text(
                    vadd(mid, (24 if right else -24, 0)),
                    text,
                    size=11.5,
                    anchor="start" if right else "end",
                )
            else:
                above = offset <= 0
                sc.text(vadd(mid, (0, -26 if above else 26)), text, size=11.5)
    for load in sys_.loads:
        _draw_load(sc, load, bodies[load.body], vertical)


def _arc_arrow(
    sc: Scene, centre: Point, r: float, clockwise: bool, above: bool, role: str, label: str
) -> None:
    """A curved arrow over (or under) a disk; *clockwise* is as seen on the page."""
    lo, hi = (-170.0, -10.0) if above else (10.0, 170.0)
    start, end = (lo, hi) if clockwise else (hi, lo)
    sc.arc(centre, r, start, end, stroke=role, width=2.0)
    tip = polar(centre, r, end)
    s = 1.0 if end > start else -1.0
    th = math.radians(end)
    tangent = vunit((-math.sin(th) * s, math.cos(th) * s))
    sc.arrow(vsub(tip, vmul(tangent, 8)), vadd(tip, vmul(tangent, 3)), role=role, width=2.0, head=9)
    y = centre[1] - r - 10 if above else centre[1] + r + 12
    sc.text((centre[0], y), _sub(label), size=12.5, fill=role)


def _draw_load(sc: Scene, load: Load, b: Body, vertical: bool) -> None:
    cx, cy = b.centre
    if b.kind == "inertia":
        r = b.size[1] / 2
        if load.kind == "torque":
            _arc_arrow(sc, b.centre, r + 12, load.direction == "cw", True, "load", load.name)
        else:
            _arc_arrow(sc, b.centre, r + 12, load.direction == "cw", False, "signal", load.name)
        return
    u = DIRECTIONS[load.direction]
    axial = abs(u[1]) > abs(u[0]) if vertical else abs(u[0]) > abs(u[1])
    half = b.size[0] / 2 if axial else b.size[1] / 2
    if load.kind == "force":
        start = vadd((cx, cy), vmul(u, half))
        end = vadd(start, vmul(u, 54))
        sc.arrow(start, end, role="load", width=2.2, head=10)
        anchor = "middle" if abs(u[1]) > abs(u[0]) else ("start" if u[0] > 0 else "end")
        sc.text(vadd(end, vmul(u, 14)), _sub(load.name), size=13, fill="load", anchor=anchor)
        return
    # a displacement coordinate: an arrow beside the body with a reference tick
    side = (b.size[1] / 2 + 26) if axial else (b.size[0] / 2 + 0)
    lateral = (1.0, 0.0) if vertical else (0.0, -1.0)
    origin = vadd((cx, cy), vmul(lateral, side))
    start = vsub(origin, vmul(u, 18))
    end = vadd(start, vmul(u, 36))
    sc.arrow(start, end, role="signal", width=1.5, head=7)
    tick = vperp(u)
    sc.line(vadd(start, vmul(tick, 7)), vsub(start, vmul(tick, 7)), stroke="signal", width=1.0)
    sc.text(
        vadd(end, (8, 0) if vertical else (0, -9)),
        _sub(load.name),
        size=12,
        fill="signal",
        anchor="start" if vertical else "middle",
    )


# --- equations --------------------------------------------------------------------------------


def _coord(sys_: System, b: Body) -> str:
    named = next((c.name for c in sys_.loads if c.kind == "coord" and c.body == b.name), None)
    if named:
        return named
    base = "θ" if b.kind == "inertia" else "x"
    m = re.search(r"(\d+)$", b.name)
    return f"${base}_{{{m.group(1) if m else b.name}}}$"


def _prime(label: str, n: int) -> str:
    mark = "′" * n if n == 1 else "″"
    if not n:
        return label
    return label[:-1] + mark + "$" if label.startswith("$") else label + mark


def equations(sys_: System, diagram: Diagram) -> list[str]:
    moving = [b for b in sys_.bodies.values() if b.kind != "ground"]
    if len({b.kind for b in moving}) > 1:
        diagram.notes.append(
            "solve: a system with both masses and inertias has no single equation set"
        )
        return []
    coord = {b.name: _coord(sys_, b) for b in moving}
    lines: list[str] = []
    for b in moving:
        digits = re.search(r"\d+$", b.name)
        symbol = (
            f"${'J' if b.kind == 'inertia' else 'm'}_{{{digits.group(0) if digits else b.name}}}$"
        )
        terms = [f"{b.value_text or symbol} {_prime(coord[b.name], 2)}"]
        for link in sys_.links:
            if b.name not in (link.a, link.b):
                continue
            other = link.b if link.a == b.name else link.a
            order = 1 if link.kind in ("damper", "rdamper") else 0
            mine = _prime(coord[b.name], order)
            diff = f"({mine} − {_prime(coord[other], order)})" if other in coord else mine
            terms.append(f"{link.value_text or _sub(link.name)} {diff}")
        applied = [
            ("" if ld.direction in POSITIVE else "−") + _sub(ld.name)
            for ld in sys_.loads
            if ld.kind in ("force", "torque") and ld.body == b.name
        ]
        rhs = " + ".join(applied).replace("+ −", "− ") if applied else "0"
        lines.append(" + ".join(terms) + " = " + rhs)
    return lines


def natural_frequencies(sys_: System, diagram: Diagram) -> list[float]:
    """Undamped natural frequencies in rad/s from det(K - w^2 M) = 0 (needs numeric values)."""
    moving = [b for b in sys_.bodies.values() if b.kind != "ground"]
    springs = [link for link in sys_.links if link.kind in ("spring", "shaft")]
    if any(b.value is None for b in moving) or any(s.value is None for s in springs):
        diagram.notes.append("solve: natural frequencies need numeric m (or J) and k values")
        return []
    n = len(moving)
    index = {b.name: i for i, b in enumerate(moving)}
    K = [[Fraction(0)] * n for _ in range(n)]
    for link in springs:
        k = frac(link.value)  # type: ignore[arg-type]
        for end, other in ((link.a, link.b), (link.b, link.a)):
            if end in index:
                K[index[end]][index[end]] += k
                if other in index:
                    K[index[end]][index[other]] -= k
    mat = [
        [Poly([K[i][j], -frac(moving[i].value) if i == j else Fraction(0)]) for j in range(n)]  # type: ignore[arg-type]
        for i in range(n)
    ]
    poly = _det(mat)
    if poly.degree < 1:
        return []
    return sorted(math.sqrt(z.real) for z in roots(poly) if z.real > 1e-9)


def _det(m: list[list[Poly]]) -> Poly:
    if len(m) == 1:
        return m[0][0]
    total = Poly()
    for j in range(len(m)):
        minor = [row[:j] + row[j + 1 :] for row in m[1:]]
        term = m[0][j] * _det(minor)
        total = total + term if j % 2 == 0 else total - term
    return total


# --- entry point ------------------------------------------------------------------------------


def build(header: Header, body: str) -> Diagram:
    layout = str(header.extra.get("layout", "vertical")).lower()
    if layout not in ("vertical", "horizontal"):
        raise EngDiagError("`layout` must be vertical or horizontal")
    vertical = layout == "vertical"
    sys_ = parse(body)
    place(sys_, vertical)
    sc = Scene()
    diagram = Diagram(sc)
    draw_system(sc, sys_, vertical)
    for b in sys_.bodies.values():
        diagram.summary.append(
            f"{b.name}: {b.kind}" + (f", {b.value_text}" if b.value_text else "")
        )
    for link in sys_.links:
        value = f", {link.value_text}" if link.value_text else ""
        diagram.summary.append(f"{link.name}: {link.kind} {link.a}-{link.b}{value}")
    for load in sys_.loads:
        diagram.summary.append(f"{load.name}: {load.kind} on {load.body} {load.direction}")
    if header.solve or "equations" in header.show:
        x0, y0, x1, y1 = sc.bbox()
        lines = equations(sys_, diagram)
        freqs = natural_frequencies(sys_, diagram)
        out = list(lines)
        if freqs:
            shown = ", ".join(f"{w:.4g} rad/s ({w / (2 * math.pi):.4g} Hz)" for w in freqs)
            out.append("undamped natural frequencies: " + shown)
        diagram.results["equations"] = lines
        diagram.results["natural_frequencies_rad_s"] = freqs
        diagram.summary += out
        y = y1 + 34
        for text in out:
            sc.text(((x0 + x1) / 2, y), text, size=12)
            y += 18
    sc.title = header.label or "Mechanical system"
    sc.desc = "; ".join(diagram.summary[:12])
    return diagram
