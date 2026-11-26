"""A small, safe expression language for plots: parse once, evaluate or print for any backend.

Formulas are never passed to ``eval``: they are parsed into a tree of tuples and evaluated by a
tree walker, or printed back as text for function-plot (``js``), PGFPlots (``pgf``) or a label.

Grammar (``implicit multiplication`` has the precedence of ``*``)::

    sum     := product (('+' | '-') product)*
    product := unary (('*' | '/' | implicit) unary)*
    unary   := ('-' | '+') unary | power
    power   := atom ('^' unary)?
    atom    := number | name | name '(' args ')' | '(' sum ')' | '|' sum '|'
"""

from __future__ import annotations

import math
import re
from collections.abc import Callable, Mapping, Sequence

Node = tuple  # ("num", v) | ("var", n) | ("neg", a) | ("bin", op, a, b) | ("call", f, [args])


class ExprError(ValueError):
    """Raised for formulas the plot language cannot read."""


CONSTANTS: dict[str, float] = {"pi": math.pi, "e": math.e, "tau": math.tau}

FUNCTIONS: dict[str, Callable[..., float]] = {
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "asin": math.asin,
    "acos": math.acos,
    "atan": math.atan,
    "sinh": math.sinh,
    "cosh": math.cosh,
    "tanh": math.tanh,
    "exp": math.exp,
    "ln": math.log,
    "log": math.log10,
    "log2": math.log2,
    "sqrt": math.sqrt,
    "cbrt": lambda v: math.copysign(abs(v) ** (1 / 3), v),
    "abs": abs,
    "floor": math.floor,
    "ceil": math.ceil,
    "sign": lambda v: (v > 0) - (v < 0),
    "sec": lambda v: 1 / math.cos(v),
    "csc": lambda v: 1 / math.sin(v),
    "cot": lambda v: 1 / math.tan(v),
    "min": min,
    "max": max,
    "atan2": math.atan2,
    "mod": math.fmod,
}
_ARITY = {"min": (2, 2), "max": (2, 2), "atan2": (2, 2), "mod": (2, 2)}

_ALIASES = {"π": "pi", "τ": "tau", "θ": "theta", "−": "-", "×": "*", "·": "*", "÷": "/"}
_SUPERSCRIPTS = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹", "0123456789")
_TOKEN_RE = re.compile(
    r"\s*(?:(?P<num>\d+\.?\d*(?:[eE][+-]?\d+)?|\.\d+(?:[eE][+-]?\d+)?)"
    r"|(?P<name>[A-Za-z_][A-Za-z_0-9]*)"
    r"|(?P<op>\*\*|[-+*/^(),|]))"
)


def _normalise(text: str) -> str:
    out = []
    for ch in text:
        out.append(_ALIASES.get(ch, ch))
    text = "".join(out)
    # x² -> x^2, including runs such as x²³ -> x^23 (rare, but unambiguous)
    return re.sub(r"[⁰¹²³⁴⁵⁶⁷⁸⁹]+", lambda m: "^" + m.group(0).translate(_SUPERSCRIPTS), text)


def _tokenize(text: str) -> list[tuple[str, str]]:
    tokens: list[tuple[str, str]] = []
    pos = 0
    text = _normalise(text.strip())
    while pos < len(text):
        m = _TOKEN_RE.match(text, pos)
        if not m or m.end() == pos:
            raise ExprError(f"unexpected character {text[pos:].strip()[:1]!r} in {text!r}")
        pos = m.end()
        if m.group("num") is not None:
            tokens.append(("num", m.group("num")))
        elif m.group("name") is not None:
            tokens.append(("name", m.group("name")))
        else:
            op = m.group("op")
            tokens.append(("op", "^" if op == "**" else op))
    return tokens


class _Parser:
    def __init__(self, text: str, variables: Sequence[str]):
        self.text = text
        self.tokens = _tokenize(text)
        self.pos = 0
        self.variables = tuple(variables)
        self.in_abs = 0

    def peek(self) -> tuple[str, str] | None:
        return self.tokens[self.pos] if self.pos < len(self.tokens) else None

    def take(self) -> tuple[str, str]:
        tok = self.tokens[self.pos]
        self.pos += 1
        return tok

    def fail(self, message: str) -> ExprError:
        return ExprError(f"{message} in {self.text!r}")

    def parse(self) -> Node:
        if not self.tokens:
            raise ExprError("empty expression")
        node = self.sum()
        if self.peek() is not None:
            raise self.fail(f"unexpected {self.peek()[1]!r}")
        return node

    def sum(self) -> Node:
        node = self.product()
        while (tok := self.peek()) and tok[0] == "op" and tok[1] in "+-":
            self.take()
            node = ("bin", tok[1], node, self.product())
        return node

    def _starts_primary(self, tok: tuple[str, str] | None) -> bool:
        if tok is None:
            return False
        if tok[0] == "name":
            return True
        if tok[0] == "num":
            return False  # "2 3" is an error, "x 2" is not a product
        return tok[1] == "(" or (tok[1] == "|" and not self.in_abs)

    def product(self) -> Node:
        node = self.unary()
        while True:
            tok = self.peek()
            if tok and tok[0] == "op" and tok[1] in "*/":
                self.take()
                node = ("bin", tok[1], node, self.unary())
            elif self._starts_primary(tok):
                node = ("bin", "*", node, self.unary())
            else:
                return node

    def unary(self) -> Node:
        tok = self.peek()
        if tok and tok[0] == "op" and tok[1] in "+-":
            self.take()
            operand = self.unary()
            return ("neg", operand) if tok[1] == "-" else operand
        return self.power()

    def power(self) -> Node:
        base = self.atom()
        tok = self.peek()
        if tok and tok[0] == "op" and tok[1] == "^":
            self.take()
            return ("bin", "^", base, self.unary())
        return base

    def atom(self) -> Node:
        tok = self.peek()
        if tok is None:
            raise self.fail("expression ends early")
        kind, value = self.take()
        if kind == "num":
            return ("num", float(value))
        if kind == "name":
            return self.name(value)
        if value == "(":
            node = self.sum()
            self.expect(")")
            return node
        if value == "|":
            self.in_abs += 1
            node = self.sum()
            self.in_abs -= 1
            self.expect("|")
            return ("call", "abs", [node])
        raise self.fail(f"unexpected {value!r}")

    def expect(self, symbol: str) -> None:
        tok = self.peek()
        if tok != ("op", symbol):
            raise self.fail(f"expected {symbol!r}")
        self.take()

    def name(self, name: str) -> Node:
        lowered = name.lower() if name.lower() in FUNCTIONS else name
        nxt = self.peek()
        if lowered in FUNCTIONS and nxt == ("op", "("):
            self.take()
            args = [self.sum()]
            while self.peek() == ("op", ","):
                self.take()
                args.append(self.sum())
            self.expect(")")
            low, high = _ARITY.get(lowered, (1, 1))
            if not low <= len(args) <= high:
                raise self.fail(f"{lowered}() takes {low} argument(s), got {len(args)}")
            return ("call", lowered, args)
        if lowered in FUNCTIONS:
            raise self.fail(f"{lowered} needs parentheses, e.g. {lowered}(x)")
        if name in self.variables:
            return ("var", name)
        if name.lower() in CONSTANTS and name not in self.variables:
            return ("num", CONSTANTS[name.lower()])
        # xy -> x*y, 2xy, pix ... : split a run of known one-letter names / constants
        pieces = self._split(name)
        if pieces is None:
            known = ", ".join(sorted({*self.variables, *CONSTANTS, *FUNCTIONS}))
            raise self.fail(f"unknown name {name!r} (known: {known})")
        node: Node | None = None
        for piece in pieces:
            term: Node = ("var", piece) if piece in self.variables else ("num", CONSTANTS[piece])
            node = term if node is None else ("bin", "*", node, term)
        assert node is not None
        return node

    def _split(self, name: str) -> list[str] | None:
        if not name:
            return []
        for size in range(len(name), 0, -1):
            head = name[:size]
            if head in self.variables or head.lower() in CONSTANTS:
                piece = head if head in self.variables else head.lower()
                rest = self._split(name[size:])
                if rest is not None:
                    return [piece, *rest]
        return None


def parse_expr(text: str, variables: Sequence[str] = ("x",)) -> Node:
    """Parse *text*; only the names in *variables* (and the constants) may appear free."""
    if not isinstance(text, str):
        raise ExprError(f"expected a formula, got {text!r}")
    return _Parser(text, variables).parse()


def strip_lhs(text: str, names: Sequence[str] = ("y", "f(x)", "r", "z")) -> str:
    """Drop a leading ``y =`` / ``f(x) =`` so ``y = x^2`` and ``x^2`` mean the same."""
    m = re.match(r"^\s*([A-Za-z]\w*(?:\([^)]*\))?)\s*=(?!=)\s*(.+)$", text)
    if m and (m.group(1) in names or re.fullmatch(r"[A-Za-z]\w*\([^)]*\)", m.group(1))):
        return m.group(2)
    return text


def evaluate(node: Node, env: Mapping[str, float]) -> float:
    """Evaluate *node*; domain errors and overflow return ``nan`` / ``inf`` instead of raising."""
    kind = node[0]
    if kind == "num":
        return node[1]
    if kind == "var":
        return env[node[1]]
    if kind == "neg":
        return -evaluate(node[1], env)
    if kind == "bin":
        a, b = evaluate(node[2], env), evaluate(node[3], env)
        op = node[1]
        try:
            if op == "+":
                return a + b
            if op == "-":
                return a - b
            if op == "*":
                return a * b
            if op == "/":
                return a / b if b != 0 else (math.nan if a == 0 else math.copysign(math.inf, a))
            if op == "^":
                r = a**b
                return math.nan if isinstance(r, complex) else r
        except (OverflowError, ValueError, ZeroDivisionError):
            return math.nan
    if kind == "call":
        args = [evaluate(a, env) for a in node[2]]
        try:
            return float(FUNCTIONS[node[1]](*args))
        except (OverflowError, ValueError, ZeroDivisionError):
            return math.nan
    raise ExprError(f"bad node {node!r}")


def compile_expr(text: str, variables: Sequence[str] = ("x",)) -> Callable[..., float]:
    """Return ``f(*values)`` for the formula *text* with free variables *variables*."""
    node = parse_expr(text, variables)
    names = tuple(variables)

    def func(*values: float) -> float:
        return evaluate(node, dict(zip(names, values, strict=False)))

    func.node = node  # type: ignore[attr-defined]
    return func


def free_names(node: Node) -> set[str]:
    kind = node[0]
    if kind == "var":
        return {node[1]}
    if kind == "neg":
        return free_names(node[1])
    if kind == "bin":
        return free_names(node[2]) | free_names(node[3])
    if kind == "call":
        return set().union(*(free_names(a) for a in node[2]))
    return set()


# --- printing -----------------------------------------------------------------------------------

_PREC = {"+": 1, "-": 1, "*": 2, "/": 2, "^": 4}


def _num(value: float) -> str:
    if value == int(value) and abs(value) < 1e15:
        return str(int(value))
    return repr(value)


def to_text(node: Node, style: str = "plain", rename: Mapping[str, str] | None = None) -> str:
    """Print *node* for a backend.

    ``plain`` is readable, ``js`` is for function-plot (explicit ``*``, ``ln`` -> ``log``),
    ``pgf`` is for PGFPlots (trigonometry takes degrees there, so radians are wrapped in ``deg``).
    """
    rename = rename or {}

    def emit(n: Node, parent: int = 0, right: bool = False) -> str:
        kind = n[0]
        if kind == "num":
            text = _num(n[1])
            return f"({text})" if n[1] < 0 and parent > 0 else text
        if kind == "var":
            return rename.get(n[1], n[1])
        if kind == "neg":
            inner = emit(n[1], 3)
            text = f"-{inner}"
            return f"({text})" if parent > 3 or (parent >= 2 and right) else text
        if kind == "bin":
            op = n[1]
            prec = _PREC[op]
            left = emit(n[2], prec if op != "^" else prec + 1)
            rgt = emit(n[3], prec if op == "^" else prec + 1, True)
            text = f"{left}{op}{rgt}" if style != "plain" or op == "^" else f"{left} {op} {rgt}"
            return f"({text})" if prec < parent else text
        if kind == "call":
            return call(n)
        raise ExprError(f"bad node {n!r}")

    def call(n: Node) -> str:
        name, args = n[1], n[2]
        inner = [emit(a) for a in args]
        if style == "js":
            if name == "ln":
                name = "log"
            elif name == "log":
                return f"(log({inner[0]})/{_num(math.log(10))})"
            elif name == "log2":
                return f"(log({inner[0]})/{_num(math.log(2))})"
            elif name in ("cbrt", "sign", "mod"):
                pass
        if style == "pgf":
            if name in ("sin", "cos", "tan", "sec", "csc", "cot"):
                return f"{name}(deg({inner[0]}))"
            if name in ("asin", "acos", "atan"):
                return f"rad({name}({inner[0]}))"
            if name == "log":
                return f"log10({inner[0]})"
            if name == "ln":
                return f"ln({inner[0]})"
        return f"{name}({', '.join(inner)})"

    return emit(node)
