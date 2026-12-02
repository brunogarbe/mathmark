"""``eng-circuit``: schematics from an lcapy-style netlist.

One component per line: ``name node node [value or type] [; hints]``::

    V1 1 0 ac 1; down, l=v_{in}
    R1 1 2 10k; right
    C1 2 0_2 100n; down, v=v_{out}
    W 0 0_2; right

The first node of a component is where drawing starts and the hint (``right``, ``left``, ``up``,
``down``, ``right=2`` for twice the length) says where the second node goes. Nodes that were placed
earlier stay where they are, so the netlist describes the picture, not only the connections. ``0_2``
is another drawn spot of node ``0``. With ``solve: true`` the circuit is analysed by modified nodal
analysis in exact arithmetic and ``show: [diagram, transfer]`` prints H(s). ``show: netlist`` adds a
SPICE listing (see ``netlist_out``). A node named like a supply (``vcc``, ``+5v``) or ground
(``earth``, ``chassis``) gets its rail or ground symbol, and ``net <node> <name>`` flags a node:
flags with one name are one node.
"""

from __future__ import annotations

import math
import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path

from . import textfmt
from .envelope import EngDiagError, Header
from .model import Diagram, cap, split_top, statements, words
from .ratfun import Rat, format_root, frac, solve_linear
from .scene import (
    Point,
    Scene,
    lerp,
    math_dir,
    text_block,
    vadd,
    valid_color,
    vlen,
    vmul,
    vperp,
    vsub,
    vunit,
)
from .units import UnitError, quantity

#: Header keys of the dialect: a SPICE netlist to draw instead of the body (``spice``, ``netlist``,
#: ``subckt``), and which source and node ``solve`` should use (``input``, ``output``).
KEYS: tuple[str, ...] = ("spice", "netlist", "subckt", "input", "output")
SHOWS = ("diagram", "transfer", "netlist")

UNIT = 80.0  # drawn length of a component of size 1
MAX_COMPONENTS = 400
PREFIXES = ("SW", "TF")
#: Whole-word prefixes (``FUSE1``, ``LAMP2``): not followed by a letter, so ``Fuse`` stays a source.
WORD_PREFIXES = ("FUSE", "LAMP", "XTAL", "VMETER", "AMETER")
TWO_PIN = {"R", "C", "L", "V", "I", "W", "O", "P", "D", "SW", "Z", "Y", "E", "F", "G", "H"} | set(
    WORD_PREFIXES
)
#: Components with more than two pins, and how many nodes each one names.
MULTI_PIN = {"Q": 3, "M": 3, "J": 3, "TF": 4}
#: A net label (``net 2 out``) is not a component: it names the node it touches.
NET = "NET"
KIND_NAMES = {
    "FUSE": "fuse",
    "LAMP": "lamp",
    "XTAL": "crystal",
    "VMETER": "voltmeter",
    "AMETER": "ammeter",
    "J": "JFET",
    "TF": "transformer",
    "NET": "net label",
    "R": "resistor",
    "C": "capacitor",
    "L": "inductor",
    "V": "voltage source",
    "I": "current source",
    "W": "wire",
    "O": "open circuit",
    "P": "port",
    "D": "diode",
    "SW": "switch",
    "Z": "impedance",
    "Y": "admittance",
    "E": "voltage-controlled voltage source",
    "F": "current-controlled current source",
    "G": "voltage-controlled current source",
    "H": "current-controlled voltage source",
    "Q": "bipolar transistor",
    "M": "MOSFET",
}
SOURCE_TYPES = ("dc", "ac", "step", "impulse", "noise", "battery")
DIRECTIONS = {"right": (1.0, 0.0), "left": (-1.0, 0.0), "up": (0.0, -1.0), "down": (0.0, 1.0)}
_NODE = re.compile(r"^[A-Za-z0-9_+\-]+$")


def kind_of(name: str) -> str | None:
    for prefix in WORD_PREFIXES:
        if name.startswith(prefix) and not name[len(prefix) : len(prefix) + 1].isalpha():
            return prefix
    for prefix in PREFIXES:
        if name.startswith(prefix):
            return prefix
    if name[:1] in TWO_PIN | set(MULTI_PIN) and name[:1].isupper():
        return name[0]
    return None


@dataclass
class El:
    name: str
    kind: str
    nodes: list[str]
    args: list[str]
    hints: dict[str, str]
    flags: set[str]
    line: int
    value: str = ""  # text shown under the name
    sub: str = ""  # type word: ac, led, npn, opamp, ...
    card: str = ""  # the SPICE line this part was read from (so an export can repeat it)
    ctrl: list[str] = field(default_factory=list)
    # filled in by placement
    pins: list[Point | None] = field(default_factory=list)
    origin: Point = (0.0, 0.0)
    u: Point = (1.0, 0.0)
    flip: int = 1
    length: float = UNIT
    wires: list[list[Point]] = field(default_factory=list)
    body: tuple[float, float] | None = None  # extent of the symbol along the axis (2-pin)

    @property
    def v(self) -> Point:
        s = vperp(self.u)
        return (s[0] * self.flip, s[1] * self.flip)

    def P(self, x: float, y: float = 0.0) -> Point:
        v = self.v
        return (
            self.origin[0] + self.u[0] * x + v[0] * y,
            self.origin[1] + self.u[1] * x + v[1] * y,
        )

    @property
    def role(self) -> str:
        c = self.hints.get("color", "")
        return c if c and valid_color(c) else "fg"

    @property
    def dash(self) -> str:
        return "dash" if "dashed" in self.flags else ""


# --- parsing ----------------------------------------------------------------------------------


def _label_text(text: str) -> str:
    if "$" in text:
        return text
    return f"${text}$" if re.search(r"[_^\\]", text) else text


def _name_label(name: str) -> str:
    m = re.fullmatch(r"([A-Za-z]+)(\d+)", name)
    if m:
        return f"${m.group(1)}_{{{m.group(2)}}}$"
    return f"${name}$" if "_" in name else name


def _value_text(kind: str, arg: str, line: int) -> str:
    default = {"R": "Ω", "Z": "Ω", "C": "F", "L": "H", "V": "V", "I": "A", "Y": "S"}.get(kind)
    if re.fullmatch(r"[A-Za-z_][\w{}]*", arg) and arg not in ("ohm",):
        return f"${arg}$"  # a symbol, not a number
    if kind == "Y":
        return arg
    expect = {
        "R": "resistance",
        "Z": "resistance",
        "C": "capacitance",
        "L": "inductance",
        "V": "voltage",
        "I": "current",
    }.get(kind)
    try:
        return quantity(arg, expect, default).text if expect else arg
    except UnitError as exc:
        raise EngDiagError(str(exc), line) from None


def parse_netlist(body: str) -> list[El]:
    elements: list[El] = []
    seen: set[str] = set()
    for line, text in statements(body):
        main, _, hint_text = text.partition(";")
        tokens = words(main)
        if tokens and tokens[0] == "net":
            elements.append(_net_label(tokens, hint_text, line))
            cap(len(elements), MAX_COMPONENTS, "components", line)
            continue
        if len(tokens) < 3 and not (tokens and kind_of(tokens[0]) in MULTI_PIN):
            raise EngDiagError(
                f"`{text}`: a component needs a name and two nodes, such as `R1 1 2 10k`", line
            )
        name = tokens[0]
        kind = kind_of(name)
        if kind is None:
            raise EngDiagError(
                f"unknown component `{name}`: names start with R C L V I W O P D SW Z Y E F G H Q "
                "M J TF FUSE LAMP XTAL VMETER or AMETER (upper case), for example R1, Vin, SW1",
                line,
            )
        if name in seen and name != "W":
            raise EngDiagError(f"component `{name}` is defined twice", line)
        seen.add(name)
        need = MULTI_PIN.get(kind, 2)
        if len(tokens) < 1 + need:
            raise EngDiagError(f"`{name}` needs {need} nodes", line)
        nodes = tokens[1 : 1 + need]
        rest = tokens[1 + need :]
        for n in nodes:
            if not _NODE.match(n):
                raise EngDiagError(f"`{n}` is not a valid node name", line)
        el = El(name, kind, nodes, rest, {}, set(), line)
        _hints(el, hint_text)
        _arguments(el, rest)
        elements.append(el)
        cap(len(elements), MAX_COMPONENTS, "components", line)
    if not elements:
        raise EngDiagError("the circuit has no components")
    return elements


def _net_label(tokens: list[str], hint_text: str, line: int) -> El:
    """``net <node> <name>``: a flag with a name at a node; flags with one name are one node."""
    if len(tokens) < 3:
        raise EngDiagError("a net label is `net <node> <name>`, such as `net 2 out`", line)
    node, text = tokens[1], " ".join(tokens[2:])
    if not _NODE.match(node):
        raise EngDiagError(f"`{node}` is not a valid node name", line)
    el = El("net", NET, [node], tokens[2:], {}, set(), line, value=text)
    _hints(el, hint_text)
    return el


def _hints(el: El, text: str) -> None:
    for item in split_top(text, ","):
        item = item.strip()
        if not item:
            continue
        key, eq, value = item.partition("=")
        key = key.strip()
        value = value.strip().strip('"')
        if key in DIRECTIONS:
            el.hints["dir"] = key
            if eq:
                try:
                    size = float(value)
                except ValueError:
                    raise EngDiagError(f"`{item}`: the length must be a number", el.line) from None
                if not 0.2 <= size <= 12:
                    raise EngDiagError(f"`{item}`: the length must be between 0.2 and 12", el.line)
                el.hints["size"] = str(size)
        elif eq:
            if key in ("l", "l_", "v", "v_", "i", "i_", "color", "size", "angle", "a", "a_"):
                el.hints[key] = value
            else:
                raise EngDiagError(
                    f"unknown hint `{key}` on {el.name} (hints: right left up down l v i size "
                    "color angle mirror dashed variable)",
                    el.line,
                )
        elif key in ("mirror", "invert", "dashed", "variable", "no", "nc", "open", "closed"):
            el.flags.add(key)
        else:
            raise EngDiagError(
                f"unknown hint `{key}` on {el.name} (hints: right left up down l v i size color "
                "angle mirror dashed variable)",
                el.line,
            )
    if "color" in el.hints and not valid_color(el.hints["color"]):
        raise EngDiagError(f"color must be a role or #rrggbb, got {el.hints['color']!r}", el.line)
    if "size" in el.hints:
        try:
            if not 0.2 <= float(el.hints["size"]) <= 12:
                raise ValueError
        except ValueError:
            raise EngDiagError("size must be a number between 0.2 and 12", el.line) from None
    if "angle" in el.hints:
        try:
            float(el.hints["angle"])
        except ValueError:
            raise EngDiagError("angle must be a number of degrees", el.line) from None


#: How many words may follow the nodes of each component (sources take a type and a value).
MAX_ARGS = {
    "R": 1, "C": 1, "L": 1, "Z": 1, "Y": 1, "W": 0, "O": 0, "P": 0, "D": 1, "SW": 1, "V": 2, "I": 2,
    "FUSE": 1, "LAMP": 0, "XTAL": 1, "VMETER": 0, "AMETER": 0, "J": 1, "TF": 1,
}  # fmt: skip


def _arguments(el: El, args: list[str]) -> None:
    kind = el.kind
    limit = MAX_ARGS.get(kind)
    if limit is not None and len(args) > limit:
        raise EngDiagError(
            f"{el.name}: unexpected `{args[limit]}` (a {KIND_NAMES[kind]} takes "
            f"{'no extra words' if not limit else 'a value'} after its nodes; hints go after `;`)",
            el.line,
        )
    if kind in ("R", "C", "L", "Z", "Y"):
        if args:
            el.value = _value_text(kind, args[0], el.line)
    elif kind in ("V", "I"):
        if args and args[0].lower() in SOURCE_TYPES:
            el.sub = args[0].lower()
            args = args[1:]
        else:
            el.sub = "dc"
        if args:
            el.value = _value_text(kind, args[0], el.line)
            if el.sub == "ac" and el.value:
                el.value += " ac"
    elif kind == "D":
        el.sub = args[0].lower() if args else ""
    elif kind == "SW":
        el.sub = (
            "closed"
            if ({"nc", "closed"} & el.flags or (args and args[0] in ("nc", "closed")))
            else "open"
        )
    elif kind in ("E", "F", "G", "H"):
        if args and args[0] == "opamp":
            el.sub = "opamp"
            if len(args) < 3:
                raise EngDiagError(
                    f"`{el.name} ... opamp` needs the two input nodes: {el.name} out ref opamp "
                    "in+ in-",
                    el.line,
                )
            el.ctrl = args[1:3]
            for n in el.ctrl:
                if not _NODE.match(n):
                    raise EngDiagError(f"`{n}` is not a valid node name", el.line)
        elif len(args) >= 3:
            el.ctrl, el.value = args[:2], args[2]
        elif args:
            el.value = args[-1]
    elif kind == "Q":
        el.sub = args[0].lower() if args else "npn"
        if el.sub not in ("npn", "pnp"):
            raise EngDiagError(f"{el.name}: the transistor type must be npn or pnp", el.line)
    elif kind == "M":
        el.sub = args[0].lower() if args else "nmos"
        if el.sub not in ("nmos", "pmos"):
            raise EngDiagError(f"{el.name}: the MOSFET type must be nmos or pmos", el.line)
    elif kind == "J":
        el.sub = args[0].lower() if args else "njf"
        if el.sub not in ("njf", "pjf"):
            raise EngDiagError(f"{el.name}: the JFET type must be njf or pjf", el.line)
    elif kind == "TF":
        el.value = args[0] if args else ""
        if el.value and not re.fullmatch(r"[\w.]+(:[\w.]+)?", el.value):
            raise EngDiagError(
                f"{el.name}: the turns ratio is `1:10` (primary:secondary), got `{el.value}`",
                el.line,
            )
    elif kind in ("FUSE", "XTAL"):
        el.value = args[0] if args else ""


def _is_opamp(el: El) -> bool:
    return el.kind == "E" and el.sub == "opamp"


# --- placement --------------------------------------------------------------------------------


def _local_pins(el: El, length: float) -> list[Point | None]:
    if _is_opamp(el):
        return [(0.0, 0.0), None, (-64.0, -18.0), (-64.0, 18.0)]  # out, ref, in+, in-
    if el.kind in ("Q", "M", "J"):
        return [
            (46.0, 40.0),
            (0.0, 0.0),
            (46.0, -40.0),
        ]  # collector/drain, base/gate, emitter/source
    if el.kind == "TF":  # primary +, primary -, secondary +, secondary -
        return [(0.0, -30.0), (0.0, 30.0), (60.0, -30.0), (60.0, 30.0)]
    return [(0.0, 0.0), (length, 0.0)]


def _frame(el: El, default: Point = (1.0, 0.0)) -> None:
    d = el.hints.get("dir")
    if "angle" in el.hints:
        el.u = math_dir(float(el.hints["angle"]))
    elif d:
        el.u = DIRECTIONS[d]
    else:
        el.u = default
    el.flip = -1 if ({"mirror", "invert"} & el.flags) else 1
    el.length = UNIT * float(el.hints.get("size", 1.0))


def _node_nodes(el: El) -> list[str]:
    return el.nodes + (el.ctrl if _is_opamp(el) else [])


def _route(a: Point, b: Point, horizontal_first: bool) -> list[Point]:
    if abs(a[0] - b[0]) < 0.5 or abs(a[1] - b[1]) < 0.5:
        return [a, b]
    via = (b[0], a[1]) if horizontal_first else (a[0], b[1])
    return [a, via, b]


def place(elements: list[El]) -> dict[str, Point]:
    """Place every component in order; the result maps each node (spot) to its position."""
    pos: dict[str, Point] = {}
    for el in elements:
        place_one(el, pos)
    return pos


def place_one(el: El, pos: dict[str, Point]) -> None:
    """Place one component against the nodes already in *pos*, adding the nodes it creates."""
    el.wires = []
    if el.kind == NET:
        _frame(el, default=(0.0, -1.0))  # a flag points up unless told otherwise
        node = el.nodes[0]
        if node not in pos:
            raise EngDiagError(
                f"net label: node `{node}` is not placed yet; write the label after a component "
                "that uses it",
                el.line,
            )
        el.origin, el.pins = pos[node], [pos[node]]
        return
    _frame(el)
    names = _node_nodes(el)
    if el.kind in TWO_PIN and not _is_opamp(el):
        _place_two_pin(el, pos)
        return
    loc = _local_pins(el, el.length)
    anchor = next((i for i, n in enumerate(names) if n in pos and loc[i] is not None), None)
    if anchor is None:
        first = next(i for i, p in enumerate(loc) if p is not None)
        if pos:
            x_max = max(p[0] for p in pos.values())
            target: Point = (x_max + 2 * UNIT, 0.0)
        else:
            target = (0.0, 0.0)
        anchor = first
        el.origin = (0.0, 0.0)
        el.origin = vsub(target, el.P(*loc[anchor]))  # type: ignore[misc]
    else:
        el.origin = (0.0, 0.0)
        el.origin = vsub(pos[names[anchor]], el.P(*loc[anchor]))  # type: ignore[misc]
    el.pins = [el.P(*p) if p is not None else None for p in loc]
    for n, p in zip(names, el.pins, strict=False):
        if p is None:
            continue
        if n not in pos:
            pos[n] = p
        elif vlen(vsub(pos[n], p)) > 0.5:
            el.wires.append(_route(p, pos[n], True))


def _place_two_pin(el: El, pos: dict[str, Point]) -> None:
    a, b = el.nodes
    if a in pos and b in pos:
        pa, pb = pos[a], pos[b]
        d = vsub(pb, pa)
        if vlen(d) < 0.5:
            el.origin, el.length, el.pins = pa, 0.0, [pa, pb]
            return
        if abs(d[0]) < 0.5 or abs(d[1]) < 0.5:
            el.origin, el.u, el.length = pa, vunit(d), vlen(d)
        else:  # not on one axis: the symbol takes the first leg, a wire the rest
            horizontal = el.hints.get("dir", "right") in ("right", "left")
            via = _route(pa, pb, horizontal)[1]
            leg1, leg2 = vlen(vsub(via, pa)), vlen(vsub(pb, via))
            if leg1 >= min(leg2, 52) or leg1 >= 52:
                el.origin, el.u, el.length = pa, vunit(vsub(via, pa)), leg1
                el.wires.append([via, pb])
            else:
                el.origin, el.u, el.length = via, vunit(vsub(pb, via)), leg2
                el.wires.append([pa, via])
        el.pins = [pa, pb]
        return
    if a in pos:
        el.origin = pos[a]
        pb = el.P(el.length, 0)
        pos[b] = pb
    elif b in pos:
        el.origin = vsub(pos[b], vmul(el.u, el.length))
        pos[a] = el.origin
    else:
        if pos:
            x_max = max(p[0] for p in pos.values())
            el.origin = (x_max + 2 * UNIT, 0.0)
        pos[a] = el.origin
        pos[b] = el.P(el.length, 0)
    el.pins = [pos[a], pos[b]]


# --- symbols ----------------------------------------------------------------------------------

_HALF_HEIGHT = {
    "R": 9,
    "C": 15,
    "L": 9,
    "V": 16,
    "I": 16,
    "D": 11,
    "SW": 14,
    "Z": 9,
    "Y": 9,
    "E": 18,
    "F": 18,
    "G": 18,
    "H": 18,
    "W": 0,
    "O": 4,
    "P": 4,
    "FUSE": 7,
    "LAMP": 15,
    "XTAL": 12,
    "VMETER": 16,
    "AMETER": 16,
}


def _leads(sc: Scene, el: El, x0: float, x1: float) -> None:
    """Wires from each end of the component up to its symbol (which spans x0..x1)."""
    for a, b in ((0.0, x0), (x1, el.length)):
        if b - a > 0.5:
            sc.line(el.P(a), el.P(b), stroke=el.role, width=1.6)


def _bump(el: El, x0: float, d: float, n: int = 12) -> list[Point]:
    return [
        el.P(x0 + d / 2 - d / 2 * math.cos(math.pi * k / n), d / 2 * math.sin(math.pi * k / n))
        for k in range(n + 1)
    ]


def draw_two_pin(sc: Scene, el: El, iec: bool) -> None:
    kind, L, mid = el.kind, el.length, el.length / 2
    role, dash = el.role, el.dash
    if kind == "W":
        sc.line(el.P(0), el.P(L), stroke=role, dash=dash)
        return
    if kind in ("O", "P"):
        for x in (0.0, L):
            sc.circle(el.P(x), 3.2, stroke=role, fill="bg", width=1.6)
        if kind == "P" and L > 20:
            sc.line(el.P(5), el.P(L - 5), stroke="muted", dash="dot", width=1.0)
        el.body = (L / 2, L / 2)
        return
    half = {
        "R": 18,
        "C": 4,
        "L": 18,
        "V": 16,
        "I": 16,
        "D": 11,
        "SW": 18,
        "Z": 18,
        "Y": 18,
        "E": 18,
        "F": 18,
        "G": 18,
        "H": 18,
        "FUSE": 18,
        "LAMP": 15,
        "XTAL": 12,
        "VMETER": 16,
        "AMETER": 16,
    }.get(kind, 16)
    half = min(half, max(L / 2 - 3, 2))
    x0, x1 = mid - half, mid + half
    el.body = (x0, x1)
    if kind == "C":
        _leads(sc, el, mid - 4, mid + 4)
        for x in (mid - 4, mid + 4):
            sc.line(el.P(x, -14), el.P(x, 14), stroke=role, width=2.2, dash=dash)
        _variable(sc, el, mid)
        return
    _leads(sc, el, x0, x1)
    if kind in ("FUSE", "LAMP", "XTAL", "VMETER", "AMETER"):
        _extra_two_pin(sc, el, mid, half)
        return
    if kind == "R" or kind in ("Z", "Y"):
        if iec or kind in ("Z", "Y"):
            sc.poly([el.P(x0, -7), el.P(x1, -7), el.P(x1, 7), el.P(x0, 7)], stroke=role, dash=dash)
        else:
            n = 6
            pts = [el.P(x0)]
            pts += [el.P(x0 + (k + 0.5) * (x1 - x0) / n, 8 if k % 2 == 0 else -8) for k in range(n)]
            pts.append(el.P(x1))
            sc.line(*pts, stroke=role, dash=dash)
    elif kind == "L":
        if iec:
            sc.poly([el.P(x0, -6), el.P(x1, -6), el.P(x1, 6), el.P(x0, 6)], stroke=role, fill=role)
        else:
            d = (x1 - x0) / 4
            pts: list[Point] = []
            for k in range(4):
                pts += _bump(el, x0 + k * d, d)
            sc.line(*pts, stroke=role, dash=dash)
    elif kind in ("V", "I"):
        _source(sc, el, mid)
    elif kind == "D":
        sc.poly(
            [el.P(mid - 10, 10), el.P(mid + 10, 0), el.P(mid - 10, -10)], stroke=role, dash=dash
        )
        if el.sub == "zener":
            sc.line(
                el.P(mid + 14, 14),
                el.P(mid + 10, 10),
                el.P(mid + 10, -10),
                el.P(mid + 6, -14),
                stroke=role,
            )
        else:
            sc.line(el.P(mid + 10, 11), el.P(mid + 10, -11), stroke=role)
        if el.sub == "led":
            for dx in (-6, 2):
                sc.arrow(el.P(mid + dx, 12), el.P(mid + dx + 9, 22), role=role, width=1.2, head=6)
    elif kind == "SW":
        c1, c2 = mid - 14, mid + 14
        _leads(sc, el, c1, c2)
        sc.circle(el.P(c1), 2.4, stroke=role, fill=role, width=1.0)
        sc.circle(el.P(c2), 2.4, stroke=role, fill=role, width=1.0)
        end = el.P(c2, 0) if el.sub == "closed" else el.P(c2 - 2, 15)
        sc.line(el.P(c1), end, stroke=role, width=1.8)
    elif kind in ("E", "F", "G", "H"):
        sc.poly([el.P(mid - 18, 0), el.P(mid, 18), el.P(mid + 18, 0), el.P(mid, -18)], stroke=role)
        if kind in ("E", "H"):
            sc.text(el.P(mid - 7, 0), "+", size=11, fill=role)
            sc.text(el.P(mid + 7, 0), "−", size=11, fill=role)
        else:
            sc.arrow(el.P(mid - 9, 0), el.P(mid + 10, 0), role=role, width=1.4, head=7)
    _variable(sc, el, mid)


def _variable(sc: Scene, el: El, mid: float) -> None:
    """The slanted arrow of a variable part (``; variable`` on a resistor, inductor, ...)."""
    if "variable" in el.flags and el.kind in ("R", "C", "L", "Z", "D"):
        sc.arrow(el.P(mid - 16, 17), el.P(mid + 16, -17), role=el.role, width=1.4, head=7)


def _extra_two_pin(sc: Scene, el: El, mid: float, half: float) -> None:
    """Fuse, lamp, crystal and the two meters."""
    role, dash = el.role, el.dash
    if el.kind == "FUSE":
        x0, x1 = mid - half, mid + half
        sc.poly([el.P(x0, -6), el.P(x1, -6), el.P(x1, 6), el.P(x0, 6)], stroke=role, dash=dash)
        sc.line(el.P(x0), el.P(x1), stroke=role)
    elif el.kind == "XTAL":  # two plates with the quartz between them
        for x in (mid - 9, mid + 9):
            sc.line(el.P(x, -12), el.P(x, 12), stroke=role, width=2.2)
        sc.poly(
            [el.P(mid - 4, -9), el.P(mid + 4, -9), el.P(mid + 4, 9), el.P(mid - 4, 9)],
            stroke=role,
        )
        sc.line(el.P(mid - 12, 0), el.P(mid - 9, 0), stroke=role)
        sc.line(el.P(mid + 9, 0), el.P(mid + 12, 0), stroke=role)
    else:
        r = 15 if el.kind == "LAMP" else 16
        sc.circle(el.P(mid), r, stroke=role, fill="bg", dash=dash)
        if el.kind == "LAMP":
            d = r * 0.7071
            sc.line(el.P(mid - d, -d), el.P(mid + d, d), stroke=role)
            sc.line(el.P(mid - d, d), el.P(mid + d, -d), stroke=role)
        else:
            sc.text(el.P(mid), "V" if el.kind == "VMETER" else "A", size=14, fill=role)


def _source(sc: Scene, el: El, mid: float) -> None:
    role = el.role
    if el.kind == "V" and el.sub == "battery":
        sc.line(el.P(mid - 4, -14), el.P(mid - 4, 14), stroke=role, width=2.2)
        sc.line(el.P(mid + 4, -8), el.P(mid + 4, 8), stroke=role, width=3.4)
        return
    sc.circle(el.P(mid), 16, stroke=role, fill="bg", dash=el.dash)
    if el.kind == "I":
        sc.arrow(el.P(mid - 9), el.P(mid + 9), role=role, width=1.5, head=7)
    elif el.sub == "ac":
        pts = [
            el.P(mid - 9 + 18 * k / 20, -5.5 * math.sin(2 * math.pi * k / 20)) for k in range(21)
        ]
        sc.line(*pts, stroke=role, width=1.4)
    else:
        sc.text(el.P(mid - 7.5, 0), "+", size=12, fill=role)
        sc.text(el.P(mid + 7.5, 0), "−", size=12, fill=role)


#: Distance from the op-amp output to the base of its triangle (the input pins are 64 away).
OPAMP_BASE = 46.0


def draw_multi_pin(sc: Scene, el: El) -> None:
    role = el.role
    if _is_opamp(el):
        # The input pins sit on the wiring grid, a lead away from the triangle's base.
        for y in (-18, 18):
            sc.line(el.P(-64, y), el.P(-OPAMP_BASE, y), stroke=role)
        sc.poly(
            [el.P(0, 0), el.P(-OPAMP_BASE, 30), el.P(-OPAMP_BASE, -30)], stroke=role, fill="bg"
        )
        sc.text(el.P(-OPAMP_BASE + 9, 18), "−", size=13, fill=role)
        sc.text(el.P(-OPAMP_BASE + 9, -18), "+", size=13, fill=role)
        return
    if el.kind == "Q":
        sc.line(el.P(0, 0), el.P(22, 0), stroke=role)
        sc.line(el.P(22, -18), el.P(22, 18), stroke=role, width=2.6)
        sc.line(el.P(22, 9), el.P(46, 33), el.P(46, 40), stroke=role)
        sc.line(el.P(22, -9), el.P(46, -33), el.P(46, -40), stroke=role)
        tail, tip = (
            (el.P(22, -9), el.P(46, -33)) if el.sub == "npn" else (el.P(46, -33), el.P(22, -9))
        )
        d = vunit(vsub(tip, tail))
        mid = lerp(tail, tip, 0.62 if el.sub == "npn" else 0.38)
        sc.arrow(vsub(mid, vmul(d, 4)), vadd(mid, vmul(d, 6)), role=role, width=1.4, head=8)
        return
    if el.kind == "J":  # the gate arrow points into the channel of an n-channel JFET
        sc.line(el.P(0, 0), el.P(21, 0), stroke=role)
        sc.line(el.P(21, -20), el.P(21, 20), stroke=role, width=2.6)
        sc.line(el.P(21, 14), el.P(46, 14), el.P(46, 40), stroke=role)
        sc.line(el.P(21, -14), el.P(46, -14), el.P(46, -40), stroke=role)
        a, b = (el.P(5, 0), el.P(17, 0)) if el.sub == "njf" else (el.P(17, 0), el.P(5, 0))
        sc.arrow(a, b, role=role, width=1.3, head=7)
        return
    if el.kind == "TF":
        _transformer(sc, el)
        return
    sc.line(el.P(0, 0), el.P(12, 0), stroke=role)
    sc.line(el.P(12, -16), el.P(12, 16), stroke=role, width=2.2)
    for lo, hi in ((10, 18), (-4, 4), (-18, -10)):
        sc.line(el.P(21, lo), el.P(21, hi), stroke=role, width=2.4)
    sc.line(el.P(21, 14), el.P(46, 14), el.P(46, 40), stroke=role)
    sc.line(el.P(21, -14), el.P(46, -14), el.P(46, -40), stroke=role)
    sc.line(el.P(21, 0), el.P(46, 0), el.P(46, -14), stroke=role)
    tail, tip = (el.P(46, 0), el.P(25, 0)) if el.sub == "nmos" else (el.P(25, 0), el.P(46, 0))
    sc.arrow(tail, tip, role=role, width=1.2, head=6)


def _transformer(sc: Scene, el: El) -> None:
    """Two coils that bulge away from the core, with a dot on each ``+`` end."""
    role = el.role
    for x_coil, sign, top, bottom in ((14.0, -1.0, 0, 1), (46.0, 1.0, 2, 3)):
        sc.line(el.P(*_PINS_TF[top]), el.P(x_coil, -30), el.P(x_coil, -24), stroke=role)
        sc.line(el.P(*_PINS_TF[bottom]), el.P(x_coil, 30), el.P(x_coil, 24), stroke=role)
        pts: list[Point] = []
        for k in range(4):
            for t in range(13):
                y = -24.0 + 12.0 * (k + t / 12)
                pts.append(el.P(x_coil + sign * 7 * math.sin(math.pi * t / 12), y))
        sc.line(*pts, stroke=role)
    for x in (27.0, 33.0):
        sc.line(el.P(x, -24), el.P(x, 24), stroke=role, width=1.6)
    for x in (4.0, 56.0):
        sc.dot(el.P(x, -37), 2.0, role=role)


_PINS_TF = [(0.0, -30.0), (0.0, 30.0), (60.0, -30.0), (60.0, 30.0)]

_SUPPLY = {
    "vcc": (True, "$V_{CC}$"),
    "vdd": (True, "$V_{DD}$"),
    "vbb": (True, "$V_{BB}$"),
    "vbat": (True, "$V_{BAT}$"),
    "vref": (True, "$V_{ref}$"),
    "vee": (False, "$V_{EE}$"),
    "vss": (False, "$V_{SS}$"),
}
_FIXED_SUPPLY = re.compile(r"^([+-])(\d+)v(\d*)$")
_GROUNDS = {"earth", "chassis", "sgnd", "agnd"}


def rail_of(ident: str) -> tuple[bool, str] | None:
    """``(points up, label)`` when a node name is a supply rail (``vcc``, ``vss``, ``+5v``)."""
    low = ident.lower()
    if low in _SUPPLY:
        return _SUPPLY[low]
    m = _FIXED_SUPPLY.match(low)
    if m:
        sign, whole, tenths = m.groups()
        return sign == "+", f"{sign}{whole}{'.' + tenths if tenths else ''} V"
    return None


def draw_rail(sc: Scene, p: Point, up: bool, label: str) -> None:
    """A supply flag: a short stub with a bar across its end and the name beyond it."""
    d = -1.0 if up else 1.0
    end = (p[0], p[1] + d * 16)
    sc.line(p, end, stroke="fg")
    sc.line((end[0] - 10, end[1]), (end[0] + 10, end[1]), stroke="fg", width=2.2)
    sc.text((p[0], end[1] + d * 11), label, size=12)


def draw_ground(sc: Scene, p: Point, style: str = "ground") -> None:
    """The ground symbol: ``ground`` (and ``earth``), ``chassis`` or the signal ground ``sgnd``."""
    sc.line(p, (p[0], p[1] + 10), stroke="fg")
    if style == "chassis":
        sc.line((p[0] - 11, p[1] + 10), (p[0] + 11, p[1] + 10), stroke="fg", width=1.8)
        for k in range(4):
            x = p[0] - 9 + k * 6
            sc.line((x, p[1] + 10), (x - 4, p[1] + 17), stroke="fg", width=1.4)
        return
    if style in ("sgnd", "agnd"):
        sc.poly(
            [(p[0] - 10, p[1] + 10), (p[0] + 10, p[1] + 10), (p[0], p[1] + 21)],
            stroke="fg",
            width=1.8,
        )
        return
    for k, w in enumerate((11, 7, 3)):
        y = p[1] + 10 + k * 4
        sc.line((p[0] - w, y), (p[0] + w, y), stroke="fg", width=1.8)


def draw_net(sc: Scene, el: El) -> None:
    """A net label: a short flag from the node with its name at the end."""
    stub = 24.0 * float(el.hints.get("size", 1.0))
    a, b = el.origin, el.P(stub)
    sc.line(a, b, stroke=el.role)
    text = _label_text(el.value)
    if abs(el.u[1]) > abs(el.u[0]):
        sc.text(vadd(b, vmul(el.u, 10)), text, size=12, fill=el.role)
    else:
        anchor = "start" if el.u[0] > 0 else "end"
        sc.text(vadd(b, vmul(el.u, 5)), text, size=12, fill=el.role, anchor=anchor)


# --- labels -----------------------------------------------------------------------------------


def _side_vectors(el: El, centre: Point, anchors: list[tuple[El, Point]]) -> tuple[Point, Point]:
    """Unit vectors for the label side and the voltage side.

    The side with fewer neighbouring pins wins; on a tie the label goes away from the centre.
    """
    mid = el.P(el.length / 2)
    n = el.v
    away = (mid[0] - centre[0]) * n[0] + (mid[1] - centre[1]) * n[1]
    if abs(away) < 1e-6:  # on the centre line: prefer above or to the right
        away = 1.0 if (n[1] < 0 or n[0] > 0) else -1.0

    def crowding(sign: float) -> float:
        total = 0.0
        for dist in (24.0, 44.0, 64.0):
            probe = vadd(mid, vmul(n, sign * dist))
            for owner, p in anchors:
                if owner is not el and vlen(vsub(probe, p)) < 34:
                    total += 1.0
        return total + (0.0 if (away > 0) == (sign > 0) else 0.5)

    sign = 1.0 if crowding(1.0) <= crowding(-1.0) else -1.0
    label = vmul(n, sign)
    return label, vmul(label, -1.0)


def draw_labels(sc: Scene, el: El, centre: Point, anchors: list[tuple[El, Point]]) -> None:
    if el.kind == NET:
        return
    if el.kind == "W" and not any(k in el.hints for k in ("l", "l_", "v", "v_", "i", "i_")):
        return
    label_side, other = _side_vectors(el, centre, anchors)
    if "l_" in el.hints:
        label_side, other = other, label_side
    lines: list[str] = []
    custom = el.hints.get("l", el.hints.get("l_"))
    if custom is not None:
        lines = [_label_text(custom)]
    elif el.kind != "W":
        lines = [_name_label(el.name)]
        if el.value:
            lines.append(el.value)
    if el.kind in MULTI_PIN or _is_opamp(el):
        _multi_labels(sc, el, lines)
        return
    mid = el.P(el.length / 2)
    off = _HALF_HEIGHT.get(el.kind, 10) + 9
    if el.kind == "O" or el.kind == "P":
        off = 12
    if lines:
        _put_lines(sc, mid, label_side, off, lines, 12.0)
    volt = el.hints.get("v", el.hints.get("v_"))
    if volt is not None:
        side = other if "v_" not in el.hints else label_side
        _voltage(sc, el, side, _label_text(volt))
    cur = el.hints.get("i", el.hints.get("i_"))
    if cur is not None:
        side = other if "i_" not in el.hints else label_side
        _current(sc, el, side, _label_text(cur))


def _put_lines(
    sc: Scene, mid: Point, side: Point, off: float, lines: list[str], size: float
) -> None:
    step = size * 1.2
    n = len(lines)
    if abs(side[1]) > abs(side[0]):  # above or below: lines in reading order
        top = mid[1] - off - (n - 1) * step if side[1] < 0 else mid[1] + off
        for k, ln in enumerate(lines):
            sc.text((mid[0], top + k * step), ln, size=size)
    else:  # to the left or right: the block is centred on the symbol
        anchor = "start" if side[0] > 0 else "end"
        x = mid[0] + side[0] * off
        for k, ln in enumerate(lines):
            sc.text((x, mid[1] + (k - (n - 1) / 2) * step), ln, size=size, anchor=anchor)


def _voltage(sc: Scene, el: El, side: Point, label: str) -> None:
    off = 30.0 if el.kind in ("C", "V", "I", "E", "F", "G", "H") else 26.0
    a = el.P(14)
    b = el.P(el.length - 14)
    shift = vmul(side, off)
    pa, pb = vadd(a, shift), vadd(b, shift)
    sc.text(pa, "+", size=12)
    sc.text(pb, "−", size=12)
    mid = lerp(pa, pb, 0.5)
    if abs(side[1]) > abs(side[0]):
        sc.text(mid, label, size=12)
    else:
        sc.text(vadd(mid, vmul(side, 4)), label, size=12, anchor="start" if side[0] > 0 else "end")


def _current(sc: Scene, el: El, side: Point, label: str) -> None:
    shift = vmul(side, 14.0)
    a = vadd(el.P(el.length * 0.1), shift)
    b = vadd(el.P(el.length * 0.1 + 18), shift)
    sc.arrow(a, b, role="accent", width=1.4, head=7)
    tx = vadd(lerp(a, b, 0.5), vmul(side, 9))
    sc.text(
        tx,
        label,
        size=11,
        fill="accent",
        anchor="middle" if abs(side[1]) > abs(side[0]) else "start",
    )


def _multi_labels(sc: Scene, el: El, lines: list[str]) -> None:
    pts = [p for p in el.pins if p is not None]
    cx = sum(p[0] for p in pts) / len(pts)
    top = min(p[1] for p in pts)
    right = max(p[0] for p in pts)
    if _is_opamp(el):
        text_block(sc, (cx, top - 28), lines[:1], size=12)
        return
    if el.kind == "TF":  # the name and the ratio above the coils
        text_block(sc, (cx, top - 24), lines, size=12, valign="bottom")
        return
    text_block(sc, (right + 10, sum(p[1] for p in pts) / len(pts)), lines, size=12, anchor="start")
    del top


# --- analysis ---------------------------------------------------------------------------------


def _ident(node: str) -> str:
    return node.split("_")[0]


def _numeric(el: El) -> Rat | None:
    arg = el.args[0] if el.args else ""
    if el.kind in ("V", "I"):
        return None
    if not arg:
        return None
    default = {"R": "Ω", "C": "F", "L": "H", "Z": "Ω"}.get(el.kind)
    expect = {"R": "resistance", "C": "capacitance", "L": "inductance", "Z": "resistance"}.get(
        el.kind
    )
    if default is None or expect is None:
        return None
    try:
        return Rat.const(frac(quantity(arg, expect, default).value))
    except UnitError:
        return None


def analyse(
    elements: list[El],
    diagram: Diagram,
    header: Header | None = None,
    *,
    node_labels: Mapping[str, str] | None = None,
) -> None:
    """Put H(s) from the first source to the labelled output in ``results['transfer']``.

    The header keys ``input`` (a source name) and ``output`` (a node) choose them instead.
    """
    notes = diagram.notes
    labels = node_labels or {}
    flags = [e for e in elements if e.kind == NET]
    elements = [e for e in elements if e.kind != NET]
    extra = header.extra if header is not None else {}
    want_in, want_out = str(extra.get("input", "")).strip(), str(extra.get("output", "")).strip()
    sources = [e for e in elements if e.kind in ("V", "I")]
    source = next((e for e in sources if not want_in or e.name.lower() == want_in.lower()), None)
    out = next((e for e in elements if "v" in e.hints and e.kind not in ("V", "I", "W")), None)
    if want_out:  # the voltage of a node against ground
        known = {_ident(n) for e in elements for n in e.nodes + e.ctrl}
        node = next((n for n in known if labels.get(n, n).lower() == want_out.lower()), None)
        if node is None:
            names = ", ".join(sorted(labels.get(n, n) for n in known))
            notes.append(f"solve: there is no node `{want_out}` (nodes: {names})")
            return
        out = El(labels.get(node, node), "Z", [node, "0"], [], {}, set(), 0)
    if source is None:
        notes.append(
            f"solve: there is no source named `{want_in}`"
            if want_in and sources
            else "solve: the circuit has no source (V or I), so there is no transfer function"
        )
        return
    if out is None:
        notes.append(
            "solve: label the output with `v=` on the component whose voltage is the output "
            "(for example `C1 2 0 100n; down, v=v_{out}`), or name a node with the header key "
            "`output`"
        )
        return
    unsupported = [
        e.name
        for e in elements
        if e.kind in ("F", "H", "G", "Q", "M", "J", "D", "TF", "LAMP", "XTAL")
    ]
    if unsupported:
        notes.append(f"solve: {', '.join(unsupported)} cannot be analysed (linear parts only)")
        return
    nodes: dict[str, int] = {}
    merged: dict[str, str] = {}

    def node(n: str) -> str:
        n = _ident(n)
        while n in merged:
            n = merged[n]
        return n

    def join(first: str, second: str) -> None:
        a, b = node(first), node(second)
        if a != b:
            keep, drop = (a, b) if a == "0" or a < b else (b, a)
            merged[drop] = keep

    for e in elements:  # a wire, an ammeter or a closed switch makes both nodes one
        if e.kind in ("W", "AMETER", "FUSE") or (e.kind == "SW" and e.sub == "closed"):
            join(e.nodes[0], e.nodes[1])
    named: dict[str, str] = {}
    for flag in flags:  # net labels with one name are one node
        if flag.value in named:
            join(named[flag.value], flag.nodes[0])
        else:
            named[flag.value] = flag.nodes[0]
    for e in elements:
        for n in e.nodes + e.ctrl:
            n = node(n)
            if n != "0" and n not in nodes:
                nodes[n] = len(nodes)
    branches: list[El] = [
        e for e in elements if e.kind == "V" or (e.kind == "E" and (e.sub == "opamp" or e.ctrl))
    ]
    size = len(nodes) + len(branches)
    M = [[Rat.const(0) for _ in range(size)] for _ in range(size)]
    rhs = [Rat.const(0) for _ in range(size)]

    def idx(n: str) -> int | None:
        n = node(n)
        return None if n == "0" else nodes[n]

    def stamp(i: int | None, j: int | None, v: Rat) -> None:
        if i is not None and j is not None:
            M[i][j] = M[i][j] + v

    s = Rat.s()
    one = Rat.const(1)
    for e in elements:
        a, b = idx(e.nodes[0]), idx(e.nodes[1])
        if e.kind in ("R", "C", "L", "Z"):
            val = _numeric(e)
            if val is None or val.is_zero():
                notes.append(f"solve: {e.name} needs a numeric value")
                return
            y = {"R": one / val, "Z": one / val, "C": s * val, "L": one / (s * val)}[e.kind]
            for i, j, sg in ((a, a, 1), (b, b, 1), (a, b, -1), (b, a, -1)):
                stamp(i, j, y if sg > 0 else -y)
        elif e.kind == "I" and e is source:
            if a is not None:
                rhs[a] = rhs[a] - one
            if b is not None:
                rhs[b] = rhs[b] + one
    for k, e in enumerate(branches):
        row = len(nodes) + k
        a, b = idx(e.nodes[0]), idx(e.nodes[1])
        if e.kind == "V":
            stamp(a, row, one)
            stamp(b, row, -one)
            stamp(row, a, one)
            stamp(row, b, -one)
            if e is source:
                rhs[row] = one
        elif e.sub == "opamp":
            p, m = idx(e.ctrl[0]), idx(e.ctrl[1])
            stamp(a, row, one)  # the output current is free
            stamp(row, p, one)
            stamp(row, m, -one)
        else:
            try:
                gain = Rat.const(frac(quantity(e.value, "number").value)) if e.value else one
            except UnitError:
                notes.append(f"solve: {e.name} needs a numeric gain")
                return
            cp, cm = idx(e.ctrl[0]), idx(e.ctrl[1])
            stamp(a, row, one)
            stamp(b, row, -one)
            stamp(row, a, one)
            stamp(row, b, -one)
            stamp(row, cp, -gain)
            stamp(row, cm, gain)
    try:
        x = solve_linear(M, rhs)
    except EngDiagError as exc:
        notes.append(f"solve: {exc.message}")
        return
    ia, ib = idx(out.nodes[0]), idx(out.nodes[1])
    vout = (x[ia] if ia is not None else Rat.const(0)) - (x[ib] if ib is not None else Rat.const(0))
    if source.kind == "I":
        label, unit_in = "Z(s)", f"v({out.name})/i({source.name})"
    else:
        label, unit_in = "H(s)", f"v({out.name})/v({source.name})"
    text = f"{label} = {vout}"
    diagram.results["transfer"] = {
        "input": source.name,
        "output": out.name,
        "definition": unit_in,
        "H": str(vout),
        "poles": [format_root(z) for z in vout.poles()],
        "zeros": [format_root(z) for z in vout.zeros()],
        "dc_gain": vout.dc_gain(),
    }
    diagram.summary.append(f"{unit_in}: {text}")
    if vout.poles():
        diagram.summary.append("poles: " + ", ".join(format_root(z) for z in vout.poles()))
    diagram.results["lines"] = [text]


# --- entry point ------------------------------------------------------------------------------


def build(header: Header, body: str, base_dir: str | Path | None = None) -> Diagram:
    """Draw a netlist: lcapy style in the body, or SPICE (``spice:`` file, ``netlist: spice``)."""
    title = ""
    notes: list[str] = []
    node_labels: dict[str, str] = {}
    directives: list[str] = []
    imported = bool(header.extra.get("spice")) or (
        str(header.extra.get("netlist", "")).strip().lower() == "spice"
    )
    if imported:
        from . import spice  # imported here: spice builds on this module

        elements, title, notes, directives = spice.load_full(header, body, base_dir)
        node_labels = {
            _ident(n): spice.node_name(_ident(n)) for e in elements for n in e.nodes + e.ctrl
        }
    else:
        if header.extra.get("subckt"):
            raise EngDiagError("`subckt` is only used with a SPICE netlist (`spice:`)")
        if str(header.extra.get("netlist", "lcapy")).strip().lower() != "lcapy":
            raise EngDiagError("`netlist` must be lcapy or spice")
        elements = parse_netlist(body)
    pos = place(elements)
    sc = Scene()
    diagram = Diagram(sc)
    diagram.notes.extend(notes)
    if imported:
        from .autolayout import overlap_notes

        diagram.notes.extend(overlap_notes(elements))
    iec = header.symbols == "iec"
    xs = [p[0] for p in pos.values()]
    ys = [p[1] for p in pos.values()]
    centre = ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2)
    degree: dict[tuple[int, int], int] = {}

    def terminal(p: Point) -> None:
        key = (round(p[0]), round(p[1]))
        degree[key] = degree.get(key, 0) + 1

    for el in elements:
        for wire in el.wires:
            if len(wire) >= 2:
                sc.line(*wire, stroke=el.role)
        if el.kind == NET:
            draw_net(sc, el)
            continue
        if el.kind in TWO_PIN and not _is_opamp(el):
            if el.length > 0.5:
                draw_two_pin(sc, el, iec)
            for p in el.pins:
                if p is not None and el.kind not in ("O", "P"):
                    terminal(p)
        else:
            draw_multi_pin(sc, el)
            for p in el.pins:
                if p is not None:
                    terminal(p)
        if el.kind in MULTI_PIN or _is_opamp(el):
            for wire in el.wires:
                terminal(wire[-1])  # where a stub meets a node placed by another component
    for (x, y), count in degree.items():
        if count >= 3:
            sc.dot((x, y), 3.4)
    ground = [n for n in pos if _ident(n) == "0"]
    if ground:
        gp = _ground_spot(elements, ground, pos)
        draw_ground(sc, gp)
    for spot, p in pos.items():  # supply rails and the other ground symbols, at every spot
        name = _ident(spot).lower()
        rail = rail_of(name)
        if rail is not None:
            draw_rail(sc, p, *rail)
        elif name in _GROUNDS:
            draw_ground(sc, p, name)
    anchors: list[tuple[El, Point]] = []
    for el in elements:
        anchors += [(el, p) for p in el.pins if p is not None]
        if el.kind not in ("W",) and el.length > 0:
            anchors.append((el, el.P(el.length / 2)))
    for el in elements:
        draw_labels(sc, el, centre, anchors)
    for el in elements:
        if "auto" in el.flags or el.kind == NET:  # not a part of the circuit
            continue
        label = KIND_NAMES.get(el.kind, el.kind)
        value = el.value.replace("$", "") if el.value else ""
        nodes = " - ".join(node_labels.get(_ident(n), _ident(n)) for n in el.nodes)
        diagram.summary.append(f"{el.name} ({label}): {nodes}" + (f", {value}" if value else ""))
    y_text = max(ys) + 70
    if header.solve or "transfer" in header.show:
        analyse(elements, diagram, header, node_labels=node_labels)
        shown = "transfer" in header.show or not header.show
        lines = diagram.results.pop("lines", [])
        if lines and shown:
            text_block(sc, (centre[0], y_text), [textfmt.plain(t) for t in lines], size=13)
            y_text += 13 * 1.25 * len(lines) + 14
    if "netlist" in header.show:
        from .netlist_out import to_spice

        listing = to_spice(
            elements, title, node_labels=node_labels, directives=directives, source_notes=notes
        )
        diagram.results["netlist"] = listing
        text_block(
            sc, (centre[0], y_text), listing.splitlines(), size=11, valign="top", lead=1.3
        )
    sc.title = header.label or title or "Circuit schematic"
    sc.desc = "; ".join(diagram.summary[:12])
    return diagram


def _ground_spot(elements: list[El], ground: list[str], pos: dict[str, Point]) -> Point:
    if len(ground) >= 2:
        spots: list[Point] = []
        for e in elements:
            if e.kind == "W" and {e.nodes[0], e.nodes[1]} <= set(ground):
                if e.length > 0.5:  # on the drawn wire, not on the diagonal between its nodes
                    spots.append(lerp(e.P(0), e.P(e.length), 0.5))
                else:
                    spots.append(lerp(pos[e.nodes[0]], pos[e.nodes[1]], 0.5))
        if spots:  # the lowest wire (the first one when several are level)
            return max(spots, key=lambda p: p[1] + 0.0) if len(spots) > 1 else spots[0]
    lowest = max(ground, key=lambda n: (pos[n][1], -pos[n][0]))
    return pos[lowest]
