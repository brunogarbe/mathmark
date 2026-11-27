"""``eng-logic``: gate-level diagrams from Boolean expressions.

::

    symbols: iec
    ---
    y = (a and b) or not c
    s = a xor b;  carry = a and b

Operators: ``not``, ``and``, ``nand``, ``xor``, ``xnor``, ``or``, ``nor`` (also ``! ~ & * ^ |``
and ``+`` for or), calls such as ``nand(a, b, c)``, parentheses, ``0`` and ``1``. Precedence is
the usual one (not, and, xor, or). A name used in several places is drawn once, on a vertical
rail. With ``solve: true`` (or ``show: [diagram, truth]``) a truth table is added for up to 5
inputs.
"""

from __future__ import annotations

import itertools
import math
import re
from dataclasses import dataclass, field

from .envelope import EngDiagError, Header
from .model import Diagram, cap, statements
from .scene import Point, Scene

KEYS: tuple[str, ...] = ()
SHOWS = ("diagram", "truth")

MAX_GATES = 120
SLOT = 44.0  # vertical distance between inputs
GATE_W = 58.0
COLUMN = GATE_W + 54.0
GATES = ("and", "or", "xor", "nand", "nor", "xnor", "not")
INVERTED = {"nand", "nor", "xnor", "not"}
IEC_LABEL = {
    "and": "&",
    "nand": "&",
    "or": "≥1",
    "nor": "≥1",
    "xor": "=1",
    "xnor": "=1",
    "not": "1",
}
WORDS = {
    "and": "and",
    "nand": "nand",
    "or": "or",
    "nor": "nor",
    "xor": "xor",
    "xnor": "xnor",
    "not": "not",
    "&": "and",
    "*": "and",
    "|": "or",
    "+": "or",
    "^": "xor",
    "!": "not",
    "~": "not",
}
_TOKEN = re.compile(r"\s*(nand|nor|xnor|and|or|xor|not|[A-Za-z_][A-Za-z0-9_]*|[01]|[&*|+^!~(),])")


@dataclass
class Node:
    kind: str  # var | const | one of GATES
    name: str = ""
    kids: list[Node] = field(default_factory=list)
    level: int = 0
    pos: Point = (0.0, 0.0)  # output position (variables: the tap on their rail)
    slot: float = 0.0


def _tokens(text: str, line: int) -> list[str]:
    out: list[str] = []
    pos = 0
    text = text.strip()
    while pos < len(text):
        m = _TOKEN.match(text, pos)
        if not m:
            raise EngDiagError(f"cannot read `{text[pos:]}` in a Boolean expression", line)
        word = m.group(1)
        out.append(word.lower() if word.lower() in WORDS else word)
        pos = m.end()
    return out


class _Parser:
    def __init__(self, tokens: list[str], line: int) -> None:
        self.t, self.i, self.line = tokens, 0, line

    def peek(self) -> str | None:
        return self.t[self.i] if self.i < len(self.t) else None

    def take(self) -> str:
        tok = self.t[self.i]
        self.i += 1
        return tok

    def expect(self, tok: str) -> None:
        if self.peek() != tok:
            raise EngDiagError(
                f"expected `{tok}` in the expression, found `{self.peek() or 'the end'}`", self.line
            )
        self.i += 1

    def chain(self, ops: set[str], inner) -> Node:
        first = inner()
        parts = [first]
        kind = None
        while self.peek() is not None and WORDS.get(self.peek() or "") in ops:
            op = WORDS[self.take()]
            if kind is not None and op != kind:
                node = Node(kind, kids=parts)
                parts, kind = [node], None
            kind = op
            parts.append(inner())
        if len(parts) == 1:
            return first
        return Node(kind or "and", kids=parts)

    def expr(self) -> Node:  # or / nor
        return self.chain({"or", "nor"}, self.xor_term)

    def xor_term(self) -> Node:
        return self.chain({"xor", "xnor"}, self.and_term)

    def and_term(self) -> Node:
        return self.chain({"and", "nand"}, self.unary)

    def unary(self) -> Node:
        if self.peek() is not None and WORDS.get(self.peek() or "") == "not":
            self.take()
            return Node("not", kids=[self.unary()])
        return self.atom()

    def atom(self) -> Node:
        tok = self.peek()
        if tok is None:
            raise EngDiagError("the expression ends too early", self.line)
        if tok == "(":
            self.take()
            node = self.expr()
            self.expect(")")
            return node
        if tok in WORDS and tok in GATES and self.i + 1 < len(self.t) and self.t[self.i + 1] == "(":
            gate = self.take()
            self.take()
            kids = [self.expr()]
            while self.peek() == ",":
                self.take()
                kids.append(self.expr())
            self.expect(")")
            if gate == "not":
                if len(kids) != 1:
                    raise EngDiagError("`not(...)` takes one input", self.line)
            elif len(kids) < 2:
                raise EngDiagError(f"`{gate}(...)` needs at least two inputs", self.line)
            return Node(gate, kids=kids)
        if tok in "01" and len(tok) == 1:
            self.take()
            return Node("const", name=tok)
        if re.fullmatch(r"[A-Za-z_]\w*", tok) and tok not in WORDS:
            self.take()
            return Node("var", name=tok)
        raise EngDiagError(f"unexpected `{tok}` in the expression", self.line)


def parse(body: str) -> list[tuple[str, Node]]:
    outputs: list[tuple[str, Node]] = []
    for line, text in statements(body, split_semicolons=True):
        name, eq, expr = text.partition("=")
        if not eq:  # a bare expression gets the output name y, y2, ...
            name, expr = ("y" if not outputs else f"y{len(outputs) + 1}"), text
        name = name.strip()
        if not re.fullmatch(r"[A-Za-z_][\w]*", name):
            raise EngDiagError(f"`{name}` is not a valid output name; write `y = a and b`", line)
        parser = _Parser(_tokens(expr, line), line)
        root = parser.expr()
        if parser.i != len(parser.t):
            raise EngDiagError(f"unexpected `{parser.t[parser.i]}` in the expression", line)
        outputs.append((name, root))
    if not outputs:
        raise EngDiagError("write at least one expression such as `y = (a and b) or not c`")
    return outputs


# --- evaluation and text ----------------------------------------------------------------------


def evaluate(node: Node, env: dict[str, bool]) -> bool:
    if node.kind == "var":
        return env[node.name]
    if node.kind == "const":
        return node.name == "1"
    vals = [evaluate(k, env) for k in node.kids]
    if node.kind == "not":
        return not vals[0]
    if node.kind in ("and", "nand"):
        out = all(vals)
    elif node.kind in ("or", "nor"):
        out = any(vals)
    else:
        out = sum(vals) % 2 == 1
    return (not out) if node.kind in INVERTED else out


def expression_text(node: Node, top: bool = True) -> str:
    if node.kind in ("var", "const"):
        return node.name
    if node.kind == "not":
        return "not " + expression_text(node.kids[0], False)
    joined = f" {node.kind} ".join(expression_text(k, False) for k in node.kids)
    return joined if top else f"({joined})"


def _variables(node: Node, out: list[str]) -> None:
    if node.kind == "var" and node.name not in out:
        out.append(node.name)
    for k in node.kids:
        _variables(k, out)


def _count_uses(node: Node, counts: dict[str, int]) -> None:
    if node.kind == "var":
        counts[node.name] = counts.get(node.name, 0) + 1
    for k in node.kids:
        _count_uses(k, counts)


# --- layout -----------------------------------------------------------------------------------


def _levels(node: Node) -> int:
    node.level = 0 if node.kind in ("var", "const") else 1 + max(_levels(k) for k in node.kids)
    return node.level


def _slots(node: Node, counter: list[float]) -> None:
    if node.kind in ("var", "const"):
        node.slot = counter[0]
        counter[0] += 1
        return
    for k in node.kids:
        _slots(k, counter)
    node.slot = (node.kids[0].slot + node.kids[-1].slot) / 2


def _gate_height(n: int) -> float:
    return max(2, n) * 16.0 + 8.0 if n > 1 else 30.0


def _pins(node: Node, x: float, y: float) -> list[Point]:
    n = len(node.kids)
    h = _gate_height(n)
    if n == 1:
        return [(x, y)]
    step = (h - 12) / (n - 1)
    return [(x, y - (h - 12) / 2 + i * step) for i in range(n)]


def _bezier(p0: Point, c: Point, p1: Point, n: int = 14) -> list[Point]:
    pts = []
    for k in range(n + 1):
        t = k / n
        pts.append(
            (
                (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * c[0] + t**2 * p1[0],
                (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * c[1] + t**2 * p1[1],
            )
        )
    return pts


def _cubic(p0: Point, c0: Point, c1: Point, p1: Point, n: int = 18) -> list[Point]:
    pts = []
    for k in range(n + 1):
        t = k / n
        a, b, c, d = (1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t**2, t**3
        pts.append(
            (
                a * p0[0] + b * c0[0] + c * c1[0] + d * p1[0],
                a * p0[1] + b * c0[1] + c * c1[1] + d * p1[1],
            )
        )
    return pts


def draw_gate(sc: Scene, node: Node, x: float, y: float, iec: bool) -> tuple[list[Point], Point]:
    """Draw a gate with its left edge at *x*; returns the input pins and the output point."""
    kind, n = node.kind, len(node.kids)
    h = _gate_height(n)
    w = GATE_W if kind != "not" else 40.0
    pins = _pins(node, x, y)
    bubble = kind in INVERTED
    body_w = w - (8 if bubble else 0)
    top, bot = y - h / 2, y + h / 2
    if iec:
        sc.rect(x, top, body_w, h, fill="bg", width=1.8)
        sc.text((x + body_w / 2, y), IEC_LABEL[kind], size=13)
    elif kind in ("and", "nand"):
        r = h / 2
        flat = x + body_w - r
        pts = [(x, top), (flat, top)]
        for k in range(1, 16):
            a = math.radians(-90 + 180 * k / 16)
            pts.append((flat + r * math.cos(a), y + r * math.sin(a)))
        pts += [(flat, bot), (x, bot)]
        sc.poly(pts, fill="bg", width=1.8)
    elif kind == "not":
        sc.poly([(x, top), (x + body_w, y), (x, bot)], fill="bg", width=1.8)
    else:  # or / nor / xor / xnor
        dent = 9.0
        tip = (x + body_w, y)
        back = _bezier((x, top), (x + 2 * dent, y), (x, bot))
        upper = _cubic((x, top), (x + body_w * 0.45, top), (x + body_w * 0.8, y - h * 0.18), tip)
        lower = _cubic(tip, (x + body_w * 0.8, y + h * 0.18), (x + body_w * 0.45, bot), (x, bot))
        sc.poly(upper + lower[1:] + list(reversed(back))[1:-1], fill="bg", width=1.8)
        if kind in ("xor", "xnor"):
            sc.line(*[(px - 7, py) for px, py in back], width=1.8)
    # input leads reach the curved back of an OR-type gate
    for p in pins:
        reach = 0.0
        if not iec and kind in ("or", "nor", "xor", "xnor") and h > 0:
            t = (p[1] - top) / h
            reach = 4 * 9.0 * t * (1 - t)
        lead_start = p[0] - (7 if kind in ("xor", "xnor") and not iec else 0)
        sc.line((lead_start - 0, p[1]), (p[0] + reach, p[1]))
    out = (x + w, y)
    if bubble:
        sc.circle((x + body_w + 4, y), 4, fill="bg", width=1.6)
    sc.line((x + (body_w + 8 if bubble else body_w), y), out)
    return pins, out


def _wire(sc: Scene, a: Point, b: Point, mid_x: float) -> None:
    if abs(a[1] - b[1]) < 0.5:
        sc.line(a, b)
    else:
        sc.line(a, (mid_x, a[1]), (mid_x, b[1]), b)


def build(header: Header, body: str) -> Diagram:
    outputs = parse(body)
    iec = header.symbols == "iec"
    sc = Scene()
    diagram = Diagram(sc)
    counts: dict[str, int] = {}
    for _, root in outputs:
        _count_uses(root, counts)
    variables: list[str] = []
    for _, root in outputs:
        _variables(root, variables)
    shared = any(c > 1 for c in counts.values())
    gates = 0
    counter = [0.0]
    max_level = 0
    for _, root in outputs:
        gates += _count_gates(root)
        cap(gates, MAX_GATES, "gates")
        _levels(root)
        max_level = max(max_level, root.level)
        _slots(root, counter)
        counter[0] += 0.5
    rail_x = {v: 14.0 + i * 16.0 for i, v in enumerate(variables)}
    left = (len(variables) * 16.0 + 26.0) if shared else 56.0
    uses: dict[str, list[float]] = {v: [] for v in variables}

    def position(node: Node) -> None:
        for k in node.kids:
            position(k)
        y = node.slot * SLOT + 30.0
        if node.kind in ("var", "const"):
            node.pos = (left - 4 if node.kind == "var" else left - 4, y)
            if node.kind == "var":
                uses[node.name].append(y)
        else:
            node.pos = (left + (node.level - 1) * COLUMN + 30.0, y)

    for _, root in outputs:
        position(root)

    def draw(node: Node, out_name: str | None = None) -> Point:
        """Draw below *node*; returns where its output signal leaves."""
        if node.kind == "var":
            return (rail_x[node.name], node.pos[1]) if shared else (left - 40, node.pos[1])
        if node.kind == "const":
            sc.text((left - 30, node.pos[1]), node.name, size=13, anchor="end")
            return (left - 24, node.pos[1])
        child_outs = [draw(k) for k in node.kids]
        x, y = node.pos[0], node.pos[1]
        pins, out = draw_gate(sc, node, x, y, iec)
        for k, src, pin in zip(node.kids, child_outs, pins, strict=False):
            if k.kind == "var" and shared:
                sc.line((src[0], pin[1]), pin)
                sc.dot((src[0], pin[1]), 2.6)
            elif k.kind == "var":
                sc.line((left - 40, pin[1]), pin)
                sc.text((left - 44, pin[1]), k.name, size=13, anchor="end")
            else:
                _wire(sc, src, pin, pin[0] - 22)
        return out

    right_end = 0.0
    for name, root in outputs:
        end = draw(root, name)
        if root.kind in ("var", "const"):
            end = (left + 20, root.pos[1])
            sc.line((end[0] - 30 if shared else left - 40, end[1]), end)
        sc.line(end, (end[0] + 26, end[1]))
        sc.dot((end[0] + 26, end[1]), 3, "accent")
        sc.text((end[0] + 36, end[1]), name, size=13, anchor="start", bold=True, fill="accent")
        right_end = max(right_end, end[0])
    if shared:
        for v in variables:
            ys = uses[v]
            top = min(ys) - 18
            sc.line((rail_x[v], top + 6), (rail_x[v], max(ys)), stroke="fg", width=1.6)
            sc.text((rail_x[v], top - 2), v, size=13, bold=True)
    for name, root in outputs:
        diagram.summary.append(f"{name} = {expression_text(root)}")
    if header.solve or "truth" in header.show:
        _truth_table(sc, outputs, variables, diagram, max(root.pos[1] for _, root in outputs))
    sc.title = header.label or "Logic diagram"
    sc.desc = "; ".join(diagram.summary)
    return diagram


def _count_gates(node: Node) -> int:
    return (0 if node.kind in ("var", "const") else 1) + sum(_count_gates(k) for k in node.kids)


def _truth_table(
    sc: Scene,
    outputs: list[tuple[str, Node]],
    variables: list[str],
    diagram: Diagram,
    below: float,
) -> None:
    if len(variables) > 5:
        diagram.notes.append("solve: the truth table is limited to 5 inputs")
        return
    names = [*variables, *(n for n, _ in outputs)]
    rows = []
    for combo in itertools.product((False, True), repeat=len(variables)):
        env = dict(zip(variables, combo, strict=False))
        rows.append([*(int(c) for c in combo), *(int(evaluate(r, env)) for _, r in outputs)])
    colw = 28.0
    x0, y0 = 8.0, below + 74.0
    for j, name in enumerate(names):
        sc.text(
            (x0 + j * colw, y0),
            name,
            size=12,
            bold=True,
            fill="accent" if j >= len(variables) else "fg",
        )
    sc.line(
        (x0 - 12, y0 + 10), (x0 + (len(names) - 1) * colw + 12, y0 + 10), width=1.0, stroke="muted"
    )
    for i, row in enumerate(rows):
        for j, v in enumerate(row):
            sc.text((x0 + j * colw, y0 + 24 + i * 16), str(v), size=12, fill="fg" if v else "muted")
    diagram.results["truth_table"] = {
        "inputs": variables,
        "outputs": [n for n, _ in outputs],
        "rows": rows,
    }
    diagram.summary.append("truth table: " + " ".join(names))
    for row in rows:
        diagram.summary.append("  " + " ".join(str(v) for v in row))
