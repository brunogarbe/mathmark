"""``eng-block``: control, signal-processing and communication block diagrams.

Two kinds of line. A node: ``name: kind "label" params`` (a transfer function may follow ``=``). A
chain: ``a -> b -> c``, with brackets after a hop for the sign, port or label of that connection::

    r:  input  "$r(t)$"
    e:  sum
    C:  tf "$K_p + K_i/s$"  = (2 s + 1)/s
    G:  tf "Plant"  = 1/(s^2 + 2 s + 1)
    y:  output "$y(t)$"

    r -> e -> C -> G -> y
    y -> e [-]

The layout runs left to right; connections that go back (feedback) are routed underneath, and an
input that joins a sum is drawn above or below it. With ``solve: true`` the blocks that have a
transfer function are combined into the closed-loop transfer function, and ``show: [diagram,
step, bode]`` adds the response plots.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field

from . import miniplot, textfmt
from .envelope import EngDiagError, Header
from .model import Diagram, cap, statements, words
from .ratfun import Poly, Rat, format_root, parse_rat, poly_text, rat_text, solve_linear
from .scene import Point, Scene
from .units import UnitError, parse_quantity, quantity

KEYS = ("library",)
SHOWS = ("diagram", "transfer", "step", "bode")

MAX_NODES = 150
ROW_H = 92.0
GAP = 66.0
LIBRARIES = ("control", "dsp", "rf", "comms")
KINDS = {
    "input",
    "output",
    "sum",
    "sumsigma",
    "tf",
    "gain",
    "integrator",
    "derivative",
    "delay",
    "junction",
    "scope",
    "block",
    "antenna",
    "mixer",
    "oscillator",
    "filter",
    "amp",
    "lna",
    "vga",
    "adc",
    "dac",
    "demod",
    "mod",
    "modem",
    "channel",
    "circulator",
    "isolator",
    "coupler",
    "speaker",
    "switch",
}
FILTER_TYPES = ("low", "high", "band", "notch", "lowpass", "highpass", "bandpass", "bandstop")
DEFAULT_LABEL = {
    "adc": "ADC",
    "dac": "DAC",
    "demod": "Demod",
    "mod": "Mod",
    "modem": "Modem",
    "channel": "Channel",
    "coupler": "Coupler",
    "speaker": "Speaker",
    "switch": "Switch",
    "delay": "$z^{-1}$",
    "block": "",
    "isolator": "",
    "circulator": "",
}
FREQUENCY_KEYS = ("f", "f0", "fc", "bw", "fs", "fm")
_NODE_LINE = re.compile(r"^([A-Za-z_]\w*)\s*:\s*([A-Za-z]+)\s*(.*)$")


@dataclass
class N:
    name: str
    kind: str
    label: str | None
    params: dict[str, str]
    expr: str | None
    expr_rat: Rat | None
    line: int
    sub: str = ""
    index: int = 0
    ins: list[E] = field(default_factory=list)
    outs: list[E] = field(default_factory=list)
    w: float = 60.0
    h: float = 44.0
    layer: int = 0
    row: int = 0
    x: float = 0.0
    y: float = 0.0
    side: tuple[str, str] | None = None  # (target name, "top" | "bottom")


@dataclass
class E:
    src: str
    dst: str
    sign: str = "+"
    port: str | None = None
    label: str = ""
    dashed: bool = False
    line: int = 0
    back: bool = False
    path: list[Point] = field(default_factory=list)


# --- parsing ----------------------------------------------------------------------------------


def _split_expr(rest: str) -> tuple[str, str | None]:
    """Split ``... = expression`` at a standalone ``=`` (outside quotes and brackets)."""
    depth, quote = 0, ""
    for i, ch in enumerate(rest):
        if quote:
            if ch == quote:
                quote = ""
        elif ch in "\"'":
            quote = ch
        elif ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth -= 1
        elif (
            ch == "="
            and depth == 0
            and (i == 0 or rest[i - 1] == " ")
            and rest[i + 1 : i + 2] == " "
        ):
            return rest[:i].strip(), rest[i + 1 :].strip()
    return rest.strip(), None


def _parse_node(name: str, kind: str, rest: str, line: int, index: int, seen: dict[str, N]) -> N:
    if kind not in KINDS:
        near = ", ".join(sorted(KINDS))
        raise EngDiagError(f"unknown block kind `{kind}` for `{name}` (kinds: {near})", line)
    if name in seen:
        raise EngDiagError(f"node `{name}` is defined twice", line)
    left, expr = _split_expr(rest)
    label: str | None = None
    sub = ""
    params: dict[str, str] = {}
    try:
        tokens = words(left)
    except EngDiagError as exc:
        raise EngDiagError(exc.message, line) from None
    for tok in tokens:
        key, eq, value = tok.partition("=")
        if eq and re.fullmatch(r"[A-Za-z_]\w*", key):
            params[key] = value
        elif kind == "filter" and tok.lower() in FILTER_TYPES and not sub:
            sub = tok.lower().removesuffix("pass").removesuffix("stop")
            sub = {"band": "band", "low": "low", "high": "high", "notch": "notch"}.get(sub, sub)
        elif label is None:
            label = tok
        else:
            raise EngDiagError(f"unexpected `{tok}` in the definition of `{name}`", line)
    for key, value in params.items():
        if key in FREQUENCY_KEYS:
            try:
                params[key] = quantity(value, "frequency").text
            except UnitError as exc:
                raise EngDiagError(f"{name}: {exc}", line) from None
        elif key == "gain" and value.lower().endswith("db"):
            try:
                params[key] = f"{float(value[:-2])} dB"
            except ValueError:
                raise EngDiagError(f"{name}: gain must be like 20dB or a number", line) from None
    rat = None
    if expr is not None:
        try:
            rat = parse_rat(expr)
        except EngDiagError as exc:
            raise EngDiagError(f"{name}: {exc.message}", line) from None
    if kind == "integrator":
        rat = Rat.const(1) / Rat.s()
    elif kind == "derivative":
        rat = Rat.s()
    return N(name, kind, label, params, expr, rat, line, sub, index)


def parse(body: str) -> tuple[dict[str, N], list[E], list[str]]:
    nodes: dict[str, N] = {}
    edges: list[E] = []
    chains: list[str] = []
    for line, text in statements(body):
        m = _NODE_LINE.match(text)
        if m:
            nodes[m.group(1)] = _parse_node(
                m.group(1), m.group(2), m.group(3), line, len(nodes), nodes
            )
            cap(len(nodes), MAX_NODES, "blocks", line)
            continue
        if "->" not in text:
            raise EngDiagError(
                f'cannot read `{text}`: a block is `name: kind "label"`, a connection is `a -> b`',
                line,
            )
        hops = _split_arrow(text)
        chains.append(" → ".join(h[0] for h in hops))
        for (a, _, _), (b, attrs, _) in zip(hops, hops[1:], strict=False):
            for n in (a, b):
                if n not in nodes:
                    near = ", ".join(nodes) or "none yet"
                    raise EngDiagError(f"`{n}` is not a defined block (defined: {near})", line)
            edges.append(_edge(a, b, attrs, line))
    if not nodes:
        raise EngDiagError('define blocks first, for example `G: tf "Plant" = 1/(s+1)`')
    for e in edges:
        nodes[e.src].outs.append(e)
        nodes[e.dst].ins.append(e)
        if e.src == e.dst:
            raise EngDiagError(f"`{e.src}` is connected to itself; add a block in the loop", e.line)
    return nodes, edges, chains


def _split_arrow(text: str) -> list[tuple[str, str, int]]:
    parts = []
    depth, start, i = 0, 0, 0
    while i < len(text):
        ch = text[i]
        if ch in "[(":
            depth += 1
        elif ch in "])":
            depth -= 1
        elif ch == "-" and text[i : i + 2] == "->" and depth == 0:
            parts.append(text[start:i])
            start = i + 2
            i += 1
        i += 1
    parts.append(text[start:])
    hops = []
    for part in parts:
        part = part.strip()
        m = re.fullmatch(r"([A-Za-z_]\w*)\s*(?:\[(.*)\])?", part)
        if not m:
            raise EngDiagError(f"cannot read the connection `{part}`; use `name` or `name [-]`")
        hops.append((m.group(1), m.group(2) or "", 0))
    return hops


def _edge(a: str, b: str, attrs: str, line: int) -> E:
    e = E(a, b, line=line)
    for tok in re.findall(r'"[^"]*"|[^\s,]+', attrs):
        low = tok.lower()
        if tok in ("+", "-", "−"):
            e.sign = "-" if tok in ("-", "−") else "+"
        elif low in ("top", "bottom", "left", "right"):
            e.port = low
        elif low == "dashed":
            e.dashed = True
        elif low.startswith("label="):
            e.label = tok[6:].strip('"')
        elif tok.startswith('"'):
            e.label = tok.strip('"')
        else:
            raise EngDiagError(
                f"unknown connection option `{tok}` (use +, -, top, bottom, left, right, dashed, "
                "or a quoted label)",
                line,
            )
    return e


# --- sizes ------------------------------------------------------------------------------------


def _math_poly(p: Poly) -> str:
    """A polynomial as a math label: ``s^2 + 2 s`` becomes ``$s^{2} + 2 s$``."""
    return "$" + re.sub(r"\^(\d+)", r"^{\1}", poly_text(p)) + "$"


def _fraction_parts(rat: Rat) -> tuple[str, str] | None:
    """Numerator and denominator labels of a transfer function, or ``None`` for a constant."""
    if rat.den.degree == 0:
        return None
    return _math_poly(rat.num), _math_poly(rat.den)


def _node_label(n: N) -> str:
    """The text of a block: its label, else a default for the kind (the name only for terminals)."""
    if n.label is not None:
        return n.label
    if n.kind in ("input", "output", "block"):
        return n.name
    return DEFAULT_LABEL.get(n.kind, "")


def size_of(n: N) -> None:
    label = _node_label(n)
    tw = textfmt.text_width(label, 13) if label else 0
    k = n.kind
    if k in ("input", "output"):
        n.w, n.h = tw + 8, 22
    elif k in ("sum", "sumsigma"):
        n.w = n.h = 28
    elif k == "junction":
        n.w = n.h = 7
    elif k in ("tf", "integrator", "derivative"):
        frac = _fraction_parts(n.expr_rat) if (n.label is None and n.expr_rat is not None) else None
        if frac:
            n.w = max(
                58, max(textfmt.text_width(frac[0], 13), textfmt.text_width(frac[1], 13)) + 24
            )
            n.h = 56
        else:
            text = label or (rat_text(n.expr_rat) if n.expr_rat is not None else n.name)
            n.w, n.h = max(58, textfmt.text_width(text, 13) + 26), 44
    elif k in ("gain", "amp", "lna", "vga"):
        n.w, n.h = 58, 50
    elif k in ("mixer", "oscillator"):
        n.w = n.h = 34
    elif k == "circulator":
        n.w = n.h = 36
    elif k == "antenna":
        n.w, n.h = 30, 48
    elif k == "filter":
        n.w, n.h = 62, 44
    elif k == "scope":
        n.w, n.h = 56, 42
    else:
        n.w, n.h = max(58, tw + 26), 44


# --- layout -----------------------------------------------------------------------------------


def layout(nodes: dict[str, N], edges: list[E]) -> None:
    order = list(nodes)
    for n in nodes.values():
        size_of(n)
    colour: dict[str, int] = {}

    def dfs(name: str) -> None:
        colour[name] = 1
        for e in nodes[name].outs:
            if colour.get(e.dst) == 1:
                e.back = True
            elif e.dst not in colour:
                dfs(e.dst)
        colour[name] = 2

    for root in [n for n in order if not nodes[n].ins] + order:
        if root not in colour:
            dfs(root)
    # side inputs: a terminal that joins a node which already has a main input
    taken: dict[str, int] = {}
    for n in nodes.values():
        if not n.ins and len(n.outs) == 1 and not n.outs[0].back:
            e = n.outs[0]
            fwd = [x for x in nodes[e.dst].ins if not x.back]
            if len(fwd) >= 2 and fwd[0] is not e:
                port = (
                    e.port
                    if e.port in ("top", "bottom")
                    else ("top" if taken.get(e.dst, 0) % 2 == 0 else "bottom")
                )
                taken[e.dst] = taken.get(e.dst, 0) + 1
                n.side = (e.dst, port)
                e.port = port
    # layers by longest path over forward edges
    layer = {name: 0 for name in order}
    changed = True
    for _ in range(len(order) + 1):
        if not changed:
            break
        changed = False
        for e in edges:
            if e.back or nodes[e.src].side:
                continue
            if layer[e.dst] < layer[e.src] + 1:
                layer[e.dst] = layer[e.src] + 1
                changed = True
    for n in nodes.values():
        n.layer = layer[n.name]
    for n in nodes.values():
        if n.side:
            n.layer = nodes[n.side[0]].layer
    # rows
    occupied: dict[tuple[int, int], str] = {}

    def free_row(lay: int, desired: int) -> int:
        for delta in range(0, 60):
            for cand in (desired + delta, desired - delta):
                if (lay, cand) not in occupied:
                    return cand
        return desired

    sources = 0
    for n in sorted((x for x in nodes.values() if not x.side), key=lambda x: (x.layer, x.index)):
        preds = [e.src for e in n.ins if not e.back and not nodes[e.src].side]
        if preds:
            desired = nodes[preds[0]].row
        else:
            desired = sources * 2
            sources += 1
        n.row = free_row(n.layer, desired)
        occupied[(n.layer, n.row)] = n.name
    for n in nodes.values():
        if n.side:
            target = nodes[n.side[0]]
            step = -1 if n.side[1] == "top" else 1
            row = target.row + step
            while (n.layer, row) in occupied:
                row += step
            n.row = row
            occupied[(n.layer, row)] = n.name
    # coordinates
    layers = sorted({n.layer for n in nodes.values()})
    width = {lay: max(n.w for n in nodes.values() if n.layer == lay) for lay in layers}
    x = 0.0
    centre: dict[int, float] = {}
    for lay in layers:
        centre[lay] = x + width[lay] / 2
        x += width[lay] + GAP + (18 if any(e.label for e in edges) else 0)
    for n in nodes.values():
        n.x, n.y = centre[n.layer], n.row * ROW_H


# --- drawing nodes ----------------------------------------------------------------------------


def _fraction(sc: Scene, n: N, num: str, den: str) -> None:
    sc.text((n.x, n.y - 11), num, size=13)
    sc.line((n.x - n.w / 2 + 8, n.y), (n.x + n.w / 2 - 8, n.y), width=1.3)
    sc.text((n.x, n.y + 12), den, size=13)


def draw_node(sc: Scene, n: N) -> None:
    k, x, y, w, h = n.kind, n.x, n.y, n.w, n.h
    label = _node_label(n)
    if k == "input":
        sc.text((x - w / 2, y), label or n.name, size=13, anchor="start")
        return
    if k == "output":
        sc.text((x + w / 2, y), label or n.name, size=13, anchor="end")
        return
    if k == "junction":
        sc.dot((x, y), 3.4)
        return
    if k in ("sum", "sumsigma"):
        sc.circle((x, y), 14, fill="bg", width=1.8)
        if k == "sumsigma":
            sc.text((x, y), "Σ", size=15)
        else:
            sc.line((x - 9.9, y - 9.9), (x + 9.9, y + 9.9), width=1.0, stroke="muted")
            sc.line((x - 9.9, y + 9.9), (x + 9.9, y - 9.9), width=1.0, stroke="muted")
        return
    if k in (
        "tf",
        "integrator",
        "derivative",
        "block",
        "delay",
        "adc",
        "dac",
        "demod",
        "mod",
        "modem",
        "channel",
        "coupler",
        "speaker",
        "switch",
        "isolator",
    ):
        dash = "dash" if k == "channel" else ""
        sc.rect(
            x - w / 2, y - h / 2, w, h, fill="bg", width=1.8, dash=dash, rx=3 if k != "tf" else 2
        )
        frac = _fraction_parts(n.expr_rat) if (n.label is None and n.expr_rat is not None) else None
        if frac:
            _fraction(sc, n, *frac)
        else:
            text = label or (rat_text(n.expr_rat) if n.expr_rat is not None else n.name)
            sc.text((x, y), text, size=13)
        if k == "isolator":
            sc.arrow((x - 14, y), (x + 14, y), width=1.4, head=7)
        _caption(sc, n)
        return
    if k in ("gain", "amp", "lna", "vga"):
        sc.poly(
            [(x - w / 2, y - h / 2), (x + w / 2, y), (x - w / 2, y + h / 2)], fill="bg", width=1.8
        )
        text = label or (
            rat_text(n.expr_rat) if n.expr_rat is not None else n.params.get("gain", "")
        )
        if k == "gain":
            sc.text((x - 8, y), text, size=13)
        elif label:
            sc.text((x, y + h / 2 + 12), label, size=12)
        if k == "vga":
            sc.arrow((x - 12, y + 14), (x + 10, y - 14), role="muted", width=1.2, head=6)
        _caption(sc, n, below=h / 2 + (28 if label and k != "gain" else 12))
        return
    if k == "mixer":
        sc.circle((x, y), 17, fill="bg", width=1.8)
        sc.line((x - 8, y - 8), (x + 8, y + 8), width=1.6)
        sc.line((x - 8, y + 8), (x + 8, y - 8), width=1.6)
        if label:
            sc.text((x, y + 29), label, size=12)
        return
    if k == "oscillator":
        sc.circle((x, y), 17, fill="bg", width=1.8)
        sc.line(
            *[(x - 10 + 20 * i / 20, y - 6 * math.sin(2 * math.pi * i / 20)) for i in range(21)],
            width=1.5,
        )
        if n.side:
            # a source above or below its block: the wire leaves through the circle's top or bottom,
            # so the name and the parameters sit beside the circle, clear of the wire
            if label:
                sc.text((x + w / 2 + 8, y - 6), label, size=12, anchor="start")
            _caption(sc, n, beside=True)
            return
        if label:
            sc.text((x, y + 29), label, size=12)
        _caption(sc, n, below=40)
        return
    if k == "circulator":
        sc.circle((x, y), 18, fill="bg", width=1.8)
        sc.arc((x, y), 10, -40, 250, width=1.4)
        sc.arrow((x + 7.7, y - 6.4), (x + 9.5, y - 3.4), width=1.2, head=5)
        return
    if k == "antenna":
        sc.line((x, y + h / 2), (x, y - 4), width=1.8)
        sc.line((x - 12, y - h / 2), (x, y - 6), (x + 12, y - h / 2), width=1.8)
        if label:
            sc.text((x, y + h / 2 + 12), label, size=12)
        return
    if k == "filter":
        sc.rect(x - w / 2, y - h / 2, w, h, fill="bg", width=1.8)
        shape = {
            "low": [(-20, -8), (-4, -8), (6, 8), (20, 8)],
            "high": [(-20, 8), (-6, 8), (4, -8), (20, -8)],
            "band": [(-20, 8), (-10, 8), (-4, -8), (4, -8), (10, 8), (20, 8)],
            "notch": [(-20, -8), (-8, -8), (-2, 8), (2, 8), (8, -8), (20, -8)],
        }.get(n.sub or "band", [(-20, 8), (20, 8)])
        sc.line(*[(x + a, y + b - 4) for a, b in shape], width=1.5)
        sc.text((x, y + 14), label or "", size=10.5)
        _caption(sc, n)
        return
    if k == "scope":
        sc.rect(x - w / 2, y - h / 2, w, h, fill="bg", width=1.8, rx=3)
        sc.line(
            *[(x - 20 + 40 * i / 24, y - 8 * math.sin(2 * math.pi * i / 24)) for i in range(25)],
            stroke="accent",
            width=1.4,
        )
        if label:
            sc.text((x, y + h / 2 + 12), label, size=12)


def _caption(sc: Scene, n: N, below: float | None = None, beside: bool = False) -> None:
    items = [f"{k} = {v}" for k, v in n.params.items()]
    if items and beside:
        sc.text(
            (n.x + n.w / 2 + 8, n.y + 9), ", ".join(items), size=10.5, fill="muted", anchor="start"
        )
    elif items:
        sc.text(
            (n.x, n.y + (below if below is not None else n.h / 2 + 11)),
            ", ".join(items),
            size=10.5,
            fill="muted",
        )


# --- routing ----------------------------------------------------------------------------------


def _port(n: N, side: str) -> Point:
    if n.kind in ("sum", "sumsigma"):
        r = 14.0
        return {
            "left": (n.x - r, n.y),
            "right": (n.x + r, n.y),
            "top": (n.x, n.y - r),
            "bottom": (n.x, n.y + r),
        }[side]
    return {
        "left": (n.x - n.w / 2, n.y),
        "right": (n.x + n.w / 2, n.y),
        "top": (n.x, n.y - n.h / 2),
        "bottom": (n.x, n.y + n.h / 2),
    }[side]


def route(nodes: dict[str, N], edges: list[E], sc: Scene) -> None:
    low = max(n.y + n.h / 2 for n in nodes.values())
    lane = 0
    by_src: dict[str, list[E]] = {}
    for e in edges:
        by_src.setdefault(e.src, []).append(e)
    # how many incoming edges already use each left/top/bottom port
    used: dict[tuple[str, str], int] = {}
    for e in edges:
        src, dst = nodes[e.src], nodes[e.dst]
        if e.back:
            port = e.port or "bottom"
        else:
            port = e.port or "left"
        if (e.dst, port) in used and e.port is None:
            port = "top" if (e.dst, "top") not in used else "bottom"
        used[(e.dst, port)] = 1
        e.port = port
        p1 = _port(dst, port)
        out_edges = [x for x in by_src[e.src] if not x.back]
        junction = len(out_edges) >= 2 and not e.back
        start = _port(src, "right")
        if src.side:
            start = _port(src, "bottom" if src.side[1] == "top" else "top")
        if junction:
            start = (start[0] + 18, start[1])
        if e.back or _blocked(nodes, src, dst):
            tap = start
            incoming = [x for x in src.ins if not x.back]
            if src.kind == "output" and len(incoming) == 1 and incoming[0].path:
                a, b = incoming[0].path[-2], incoming[0].path[-1]
                tap = (a[0] + (b[0] - a[0]) * 0.55, a[1] + (b[1] - a[1]) * 0.55)
                sc.dot(tap, 3.2)
            elif src.kind != "output":
                sc.dot(tap, 3.2)
            lane_y = low + 34 + 20 * lane
            lane += 1
            if port == "top":
                lane_y = min(n.y - n.h / 2 for n in nodes.values()) - 34 - 20 * (lane - 1)
            e.path = [tap, (tap[0], lane_y), (p1[0], lane_y), p1]
            continue
        if port in ("top", "bottom"):
            e.path = [start, p1] if abs(start[0] - p1[0]) < 1 else [start, (p1[0], start[1]), p1]
        elif abs(start[1] - p1[1]) < 1:
            e.path = [start, p1]
        else:
            mid_x = p1[0] - 22
            e.path = [start, (mid_x, start[1]), (mid_x, p1[1]), p1]
        if junction and e is out_edges[0]:  # the shared stub and dot are drawn once
            sc.line(_port(src, "right"), start)
            sc.dot(start, 3.2)


def _blocked(nodes: dict[str, N], src: N, dst: N) -> bool:
    if src.side or dst.layer - src.layer < 2 or src.y != dst.y:
        return False
    return any(
        n.layer > src.layer and n.layer < dst.layer and abs(n.y - src.y) < 1 for n in nodes.values()
    )


def draw_edges(sc: Scene, nodes: dict[str, N], edges: list[E]) -> None:
    for e in edges:
        pts = e.path
        if len(pts) < 2:
            continue
        dash = "dash" if e.dashed else ""
        sc.line(*pts[:-1], width=1.7, dash=dash)
        sc.arrow(pts[-2], pts[-1], width=1.7, head=9, dash=dash)
        dst = nodes[e.dst]
        if dst.kind in ("sum", "sumsigma"):
            x, y = pts[-1]
            port = e.port or "left"
            at = {
                "left": (x - 11, y - 9),
                "top": (x - 11, y - 9),
                "bottom": (x + 11, y + 9),
                "right": (x + 11, y - 9),
            }[port]
            sc.text(at, "−" if e.sign == "-" else "+", size=13)
        if e.label:
            seg = max(
                range(len(pts) - 1),
                key=lambda i: abs(pts[i + 1][0] - pts[i][0]) + abs(pts[i + 1][1] - pts[i][1]),
            )
            a, b = pts[seg], pts[seg + 1]
            vertical = abs(b[0] - a[0]) < abs(b[1] - a[1])
            mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            if vertical:
                sc.text((mid[0] + 6, mid[1]), e.label, size=12, anchor="start")
            else:
                sc.text((mid[0], mid[1] - 10), e.label, size=12)


# --- analysis ---------------------------------------------------------------------------------


def _node_gain(n: N) -> Rat | None:
    if n.expr_rat is not None:
        return n.expr_rat
    if n.kind in ("input", "output", "junction", "scope"):
        return Rat.const(1)
    if n.kind in ("amp", "lna", "vga") and "gain" in n.params:
        value = n.params["gain"]
        try:
            q = parse_quantity(value)
        except UnitError:
            return None
        if "dB" in value:
            return Rat.const(10 ** (q.value / 20))
        return Rat.const(q.value)
    if n.kind == "gain" and n.label:
        try:
            return Rat.const(parse_quantity(n.label).value)
        except UnitError:
            return None
    return None


def analyse(nodes: dict[str, N], edges: list[E], diagram: Diagram) -> Rat | None:
    notes = diagram.notes
    inputs = [n for n in nodes.values() if n.kind == "input"]
    outputs = [n for n in nodes.values() if n.kind in ("output", "scope")]
    if not inputs or not outputs:
        notes.append("solve: add an `input` and an `output` block to get a transfer function")
        return None
    names = list(nodes)
    idx = {n: i for i, n in enumerate(names)}
    size = len(names)
    M = [[Rat.const(0) for _ in range(size)] for _ in range(size)]
    rhs = [Rat.const(0) for _ in range(size)]
    one = Rat.const(1)
    src_in, dst_out = inputs[0], outputs[0]
    for n in nodes.values():
        i = idx[n.name]
        M[i][i] = one
        if n.kind == "input":
            if n is src_in:
                rhs[i] = one
            continue
        if n.kind in ("sum", "sumsigma"):
            for e in n.ins:
                M[i][idx[e.src]] = M[i][idx[e.src]] + (-one if e.sign == "+" else one)
            continue
        g = _node_gain(n)
        if g is None:
            notes.append(
                f"solve: `{n.name}` has no transfer function; give it `= expression` "
                f'(for example `{n.name}: tf "G" = 1/(s+1)`)'
            )
            return None
        if len(n.ins) != 1:
            notes.append(
                f"solve: `{n.name}` must have exactly one input (use a sum to combine signals)"
            )
            return None
        j = idx[n.ins[0].src]
        M[i][j] = M[i][j] - g
    try:
        x = solve_linear(M, rhs)
    except EngDiagError as exc:
        notes.append(f"solve: {exc.message}")
        return None
    tf = x[idx[dst_out.name]]
    diagram.results["transfer"] = {
        "from": src_in.name,
        "to": dst_out.name,
        "T": str(tf),
        "poles": [format_root(z) for z in tf.poles()],
        "zeros": [format_root(z) for z in tf.zeros()],
        "dc_gain": tf.dc_gain(),
        "stable": all(z.real < -1e-9 for z in tf.poles()) if tf.den.degree > 0 else True,
    }
    diagram.summary.append(f"{dst_out.name}/{src_in.name} = {tf}")
    if tf.poles():
        diagram.summary.append("poles: " + ", ".join(format_root(z) for z in tf.poles()))
    return tf


# --- entry point ------------------------------------------------------------------------------


def build(header: Header, body: str) -> Diagram:
    lib = header.extra.get("library")
    if lib is not None and str(lib).lower() not in LIBRARIES:
        raise EngDiagError(f"`library` must be one of {', '.join(LIBRARIES)}, got {lib!r}")
    nodes, edges, chains = parse(body)
    layout(nodes, edges)
    sc = Scene()
    diagram = Diagram(sc)
    route(nodes, edges, sc)
    for n in nodes.values():
        draw_node(sc, n)
    draw_edges(sc, nodes, edges)
    for chain in chains:
        diagram.summary.append(chain)
    sc.title = header.label or "Block diagram"
    tf = None
    want = set(header.show)
    if header.solve or want & {"transfer", "step", "bode"}:
        tf = analyse(nodes, edges, diagram)
    x0, y0, x1, y1 = sc.bbox()
    if tf is not None:
        if "transfer" in want or not want:
            t = diagram.results["transfer"]
            math_t = re.sub(r"\^(\d+)", r"^{\1}", t["T"])
            sc.text(((x0 + x1) / 2, y1 + 34), f"{t['to']}/{t['from']} = ${math_t}$", size=13)
            y1 += 30
        y_plot = y1 + 56
        try:
            if "step" in want:
                diagram.results["step"] = miniplot.draw_step(sc, x0 + 40, y_plot, 320, 150, tf)
                y_plot += 150 + 64
            if "bode" in want:
                diagram.results["bode"] = miniplot.draw_bode(sc, x0 + 40, y_plot, 320, 110, tf)
        except EngDiagError as exc:
            diagram.notes.append(f"solve: {exc.message}")
    elif want & {"step", "bode"} and not diagram.notes:
        diagram.notes.append("solve: no transfer function to plot")
    sc.desc = "; ".join(diagram.summary[:10])
    return diagram
