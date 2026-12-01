"""Math AST parser and normalizer supporting AsciiMath, Typst math, and LaTeX."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from .limits import MAX_NESTING, MAX_SOURCE_LENGTH, MAX_TOKENS
from .unicode_map import has_unicode_math

if TYPE_CHECKING:
    from .styles import SymbolStyles


class MathNode:
    """Base class for all Math AST nodes."""

    def to_latex(self) -> str:
        """Serialize AST node to LaTeX."""
        raise NotImplementedError

    def to_typst(self) -> str:
        """Serialize AST node to Typst math."""
        raise NotImplementedError

    def to_dict(self) -> dict[str, Any]:
        """Serialize AST node to a plain dictionary."""
        raise NotImplementedError


@dataclass
class SeqNode(MathNode):
    """Horizontal sequence of math nodes."""

    items: list[MathNode] = field(default_factory=list)

    def to_latex(self) -> str:
        return " ".join(s for item in self.items if (s := item.to_latex())).strip()

    def to_typst(self) -> str:
        return " ".join(s for item in self.items if (s := item.to_typst())).strip()

    def to_dict(self) -> dict[str, Any]:
        return {"type": "seq", "items": [x.to_dict() for x in self.items]}


@dataclass
class SymbolNode(MathNode):
    """Identifier, Greek letter, set symbol, big operator, or standard function."""

    name: str

    GREEK_MAP = {
        "alpha": r"\alpha",
        "beta": r"\beta",
        "gamma": r"\gamma",
        "delta": r"\delta",
        "epsilon": r"\epsilon",
        "varepsilon": r"\varepsilon",
        "zeta": r"\zeta",
        "eta": r"\eta",
        "theta": r"\theta",
        "vartheta": r"\vartheta",
        "iota": r"\iota",
        "kappa": r"\kappa",
        "lambda": r"\lambda",
        "mu": r"\mu",
        "nu": r"\nu",
        "xi": r"\xi",
        "pi": r"\pi",
        "varpi": r"\varpi",
        "rho": r"\rho",
        "varrho": r"\varrho",
        "sigma": r"\sigma",
        "varsigma": r"\varsigma",
        "tau": r"\tau",
        "upsilon": r"\upsilon",
        "phi": r"\phi",
        "varphi": r"\varphi",
        "chi": r"\chi",
        "psi": r"\psi",
        "omega": r"\omega",
        "Gamma": r"\Gamma",
        "Delta": r"\Delta",
        "Theta": r"\Theta",
        "Lambda": r"\Lambda",
        "Xi": r"\Xi",
        "Pi": r"\Pi",
        "Sigma": r"\Sigma",
        "Upsilon": r"\Upsilon",
        "Phi": r"\Phi",
        "Psi": r"\Psi",
        "Omega": r"\Omega",
    }

    SET_LATEX = {
        "RR": r"\mathbb{R}",
        "ZZ": r"\mathbb{Z}",
        "NN": r"\mathbb{N}",
        "QQ": r"\mathbb{Q}",
        "CC": r"\mathbb{C}",
    }

    FUNC_LATEX = {
        "sin": r"\sin",
        "cos": r"\cos",
        "tan": r"\tan",
        "cot": r"\cot",
        "sec": r"\sec",
        "csc": r"\csc",
        "arcsin": r"\arcsin",
        "arccos": r"\arccos",
        "arctan": r"\arctan",
        "sinh": r"\sinh",
        "cosh": r"\cosh",
        "tanh": r"\tanh",
        "log": r"\log",
        "ln": r"\ln",
        "exp": r"\exp",
        "lim": r"\lim",
        "min": r"\min",
        "max": r"\max",
        "inf": r"\inf",
        "sup": r"\sup",
        "det": r"\det",
        "gcd": r"\gcd",
        "in": r"\in",
        "forall": r"\forall",
        "AA": r"\forall",
        "exists": r"\exists",
        "EE": r"\exists",
        "oo": r"\infty",
        "infinity": r"\infty",
        "grad": r"\nabla",
        "nabla": r"\nabla",
        "del": r"\partial",
        "partial": r"\partial",
    }

    BIGOP_LATEX = {
        "sum": r"\sum",
        "prod": r"\prod",
        "int": r"\int",
        "integral": r"\int",
        "iint": r"\iint",
        "iiint": r"\iiint",
        "oint": r"\oint",
        "bigcap": r"\bigcap",
        "bigcup": r"\bigcup",
    }

    def to_latex(self) -> str:
        if self.name in self.SET_LATEX:
            return self.SET_LATEX[self.name]
        if self.name in self.GREEK_MAP:
            return self.GREEK_MAP[self.name]
        if self.name in self.BIGOP_LATEX:
            return self.BIGOP_LATEX[self.name]
        if self.name in self.FUNC_LATEX:
            return self.FUNC_LATEX[self.name]
        return self.name

    def to_typst(self) -> str:
        return self.name

    def to_dict(self) -> dict[str, Any]:
        return {"type": "symbol", "name": self.name}


@dataclass
class NumberNode(MathNode):
    """Numeric literal node."""

    value: str

    def to_latex(self) -> str:
        return self.value

    def to_typst(self) -> str:
        return self.value

    def to_dict(self) -> dict[str, Any]:
        return {"type": "number", "value": self.value}


@dataclass
class TextNode(MathNode):
    """Quoted text such as ``"if"``: a LaTeX text group, or the string itself in Typst."""

    value: str

    def to_latex(self) -> str:
        return "\\text{ " + self.value.strip() + " }"

    def to_typst(self) -> str:
        return '"' + self.value.replace("\\", "\\\\") + '"'

    def to_dict(self) -> dict[str, Any]:
        return {"type": "text", "value": self.value}


#: Characters that start Typst code, references, raw text or math delimiters.
_TYPST_SPECIAL = frozenset("#$@`\\")


@dataclass
class EscapedNode(MathNode):
    """A literal character that is special in Typst (``#`` starts code), escaped on output."""

    value: str

    def to_latex(self) -> str:
        return "\\" + self.value if self.value in "#$" else self.value

    def to_typst(self) -> str:
        return "\\" + self.value

    def to_dict(self) -> dict[str, Any]:
        return {"type": "escaped", "value": self.value}


@dataclass
class RawNode(MathNode):
    """Raw token/command node."""

    value: str

    def to_latex(self) -> str:
        return self.value

    def to_typst(self) -> str:
        return self.value

    def to_dict(self) -> dict[str, Any]:
        return {"type": "raw", "value": self.value}


@dataclass
class GroupNode(MathNode):
    """Parenthesized or braced group."""

    expr: MathNode

    def to_latex(self) -> str:
        return f"({self.expr.to_latex()})"

    def to_typst(self) -> str:
        return f"({self.expr.to_typst()})"

    def to_dict(self) -> dict[str, Any]:
        return {"type": "group", "expr": self.expr.to_dict()}


@dataclass
class BinaryNode(MathNode):
    """Binary operation or relation."""

    op: str
    left: MathNode
    right: MathNode

    LATEX_OPS = {
        "->": r"\to",
        "<-": r"\leftarrow",
        "<->": r"\leftrightarrow",
        "=>": r"\Rightarrow",
        "<=>": r"\Leftrightarrow",
        ">=": r"\ge",
        "<=": r"\le",
        "!=": r"\ne",
        "+-": r"\pm",
        "-+": r"\mp",
    }

    def to_latex(self) -> str:
        if self.op == "/":
            left_tex = (
                self.left.expr.to_latex()
                if isinstance(self.left, GroupNode)
                else self.left.to_latex()
            )
            right_tex = (
                self.right.expr.to_latex()
                if isinstance(self.right, GroupNode)
                else self.right.to_latex()
            )
            return rf"\frac{{{left_tex}}}{{{right_tex}}}"
        op = self.LATEX_OPS.get(self.op, self.op)
        return f"{self.left.to_latex()} {op} {self.right.to_latex()}"

    def to_typst(self) -> str:
        return f"{self.left.to_typst()} {self.op} {self.right.to_typst()}"

    def to_dict(self) -> dict[str, Any]:
        return {
            "type": "binary",
            "op": self.op,
            "left": self.left.to_dict(),
            "right": self.right.to_dict(),
        }


@dataclass
class SuperSubNode(MathNode):
    """Subscript and/or superscript attachment."""

    base: MathNode
    sub: MathNode | None = None
    sup: MathNode | None = None

    def to_latex(self) -> str:
        out = self.base.to_latex()
        if self.sub is not None:
            out += f"_{{{self.sub.to_latex()}}}"
        if self.sup is not None:
            out += f"^{{{self.sup.to_latex()}}}"
        return out

    def to_typst(self) -> str:
        out = self.base.to_typst()
        if self.sub is not None:
            out += f"_({self.sub.to_typst()})"
        if self.sup is not None:
            out += f"^({self.sup.to_typst()})"
        return out

    def to_dict(self) -> dict[str, Any]:
        return {
            "type": "supsub",
            "base": self.base.to_dict(),
            "sub": self.sub.to_dict() if self.sub else None,
            "sup": self.sup.to_dict() if self.sup else None,
        }


@dataclass
class AccentNode(MathNode):
    """Accent wrapper such as hat(x), vec(x), bar(x)."""

    kind: str
    expr: MathNode

    LATEX_ACCENTS = {
        "hat": r"\hat",
        "bar": r"\bar",
        "vec": r"\vec",
        "dot": r"\dot",
        "ddot": r"\ddot",
        "tilde": r"\tilde",
    }

    def to_latex(self) -> str:
        cmd = self.LATEX_ACCENTS.get(self.kind, self.kind)
        return rf"{cmd}{{{self.expr.to_latex()}}}"

    def to_typst(self) -> str:
        return f"{self.kind}({self.expr.to_typst()})"

    def to_dict(self) -> dict[str, Any]:
        return {"type": "accent", "kind": self.kind, "expr": self.expr.to_dict()}


@dataclass
class FuncNode(MathNode):
    """Function call node such as sqrt(x), root(3, x), abs(x), floor(x)."""

    name: str
    args: list[MathNode]

    ACCENTS = {"hat", "bar", "vec", "dot", "ddot", "tilde"}

    def to_latex(self) -> str:
        rendered = [a.to_latex() for a in self.args]

        if self.name in self.ACCENTS and len(self.args) == 1:
            return AccentNode(self.name, self.args[0]).to_latex()

        if self.name == "sqrt" and len(rendered) == 1:
            return rf"\sqrt{{{rendered[0]}}}"

        if self.name == "root" and len(rendered) == 2:
            return rf"\sqrt[{rendered[0]}]{{{rendered[1]}}}"

        if self.name == "frac" and len(rendered) == 2:
            return rf"\frac{{{rendered[0]}}}{{{rendered[1]}}}"

        if self.name == "binom" and len(rendered) == 2:
            return rf"\binom{{{rendered[0]}}}{{{rendered[1]}}}"

        if self.name == "floor" and len(rendered) == 1:
            return rf"\lfloor {rendered[0]} \rfloor"

        if self.name == "ceil" and len(rendered) == 1:
            return rf"\lceil {rendered[0]} \rceil"

        if self.name == "abs" and len(rendered) == 1:
            return rf"\left|{rendered[0]}\right|"

        if self.name == "norm" and len(rendered) == 1:
            return rf"\left\lVert {rendered[0]} \right\rVert"

        if self.name in SymbolNode.BIGOP_LATEX and not self.args:
            return SymbolNode.BIGOP_LATEX[self.name]

        if self.name in SymbolNode.FUNC_LATEX and len(rendered) == 1:
            return rf"{SymbolNode.FUNC_LATEX[self.name]}\left({rendered[0]}\right)"

        if self.name in SymbolNode.BIGOP_LATEX:
            return SymbolNode.BIGOP_LATEX[self.name]

        return f"{self.name}(" + ", ".join(rendered) + ")"

    def to_typst(self) -> str:
        return f"{self.name}(" + ", ".join(a.to_typst() for a in self.args) + ")"

    def to_dict(self) -> dict[str, Any]:
        return {"type": "func", "name": self.name, "args": [a.to_dict() for a in self.args]}


@dataclass
class MatrixNode(MathNode):
    """Matrix construct `mat((a, b), (c, d))` or `mat(a, b; c, d)`."""

    rows: list[list[MathNode]]

    def to_latex(self) -> str:
        row_text = [" & ".join(cell.to_latex() for cell in row) for row in self.rows]
        return r"\begin{bmatrix} " + r" \\ ".join(row_text) + r" \end{bmatrix}"

    def to_typst(self) -> str:
        row_text = ["(" + ", ".join(cell.to_typst() for cell in row) + ")" for row in self.rows]
        return "mat(" + ", ".join(row_text) + ")"

    def to_dict(self) -> dict[str, Any]:
        return {
            "type": "matrix",
            "rows": [[cell.to_dict() for cell in row] for row in self.rows],
        }


@dataclass
class CasesNode(MathNode):
    """Piecewise cases construct `cases((x^2, x >= 0), (-x, x < 0))`."""

    rows: list[list[MathNode]]

    def to_latex(self) -> str:
        parts: list[str] = []
        for row in self.rows:
            if len(row) == 1:
                parts.append(row[0].to_latex())
            elif len(row) >= 2:
                parts.append(f"{row[0].to_latex()} & {row[1].to_latex()}")
        return r"\begin{cases} " + r" \\ ".join(parts) + r" \end{cases}"

    def to_typst(self) -> str:
        row_text = ["(" + ", ".join(cell.to_typst() for cell in row) + ")" for row in self.rows]
        return "cases(" + ", ".join(row_text) + ")"

    def to_dict(self) -> dict[str, Any]:
        return {
            "type": "cases",
            "rows": [[cell.to_dict() for cell in row] for row in self.rows],
        }


@dataclass
class MathToken:
    """Single lexical token in a math expression."""

    kind: str
    value: str


_TOKEN_RE = re.compile(
    r"""
    (?P<SPACE>\s+)
    |(?P<ARROW><=>|<->|=>|->|<-)
    |(?P<REL>>=|<=|!=|\+-|-\+|=|<|>|:)
    |(?P<OP>[\+\-\*/\^_,;])
    |(?P<LPAREN>\()
    |(?P<RPAREN>\))
    |(?P<LBRACE>\{)
    |(?P<RBRACE>\})
    |(?P<LBRACK>\[)
    |(?P<RBRACK>\])
    |(?P<NUMBER>\d+(?:\.\d+)?)
    |(?P<STRING>"[^"]*")
    |(?P<LATEXCMD>\\[A-Za-z]+)
    |(?P<IDENT>[A-Za-z][A-Za-z0-9]*)
    |(?P<DOTS>\.\.\.)
    |(?P<OTHER>.)
    """,
    re.VERBOSE,
)


def tokenize_math(src: str) -> list[MathToken]:
    """Tokenize a math string into a list of `MathToken` items."""
    tokens: list[MathToken] = []
    for m in _TOKEN_RE.finditer(src):
        kind = m.lastgroup or "OTHER"
        value = m.group(0)
        if kind == "SPACE":
            continue
        if kind == "DOTS":
            tokens.append(MathToken("IDENT", "dots"))
        else:
            tokens.append(MathToken(kind, value))
    return tokens


class MathParser:
    """Recursive-descent parser for AsciiMath / Typst / simple LaTeX expressions."""

    def __init__(self, src: str) -> None:
        self.src = src
        self.tokens = tokenize_math(src)
        self.pos = 0

    def peek(self) -> MathToken | None:
        if self.pos < len(self.tokens):
            return self.tokens[self.pos]
        return None

    def pop(self) -> MathToken | None:
        tok = self.peek()
        if tok is not None:
            self.pos += 1
        return tok

    def match(self, *kinds: str, values: tuple[str, ...] | None = None) -> MathToken | None:
        tok = self.peek()
        if tok is None or tok.kind not in kinds:
            return None
        if values is not None and tok.value not in values:
            return None
        self.pos += 1
        return tok

    def parse(self) -> MathNode:
        node = self.parse_sequence(stop_kinds=set())
        return node

    def parse_sequence(
        self,
        stop_kinds: set[str],
        stop_values: set[str] | None = None,
    ) -> MathNode:
        items: list[MathNode] = []
        while (tok := self.peek()) is not None:
            if tok.kind in stop_kinds:
                break
            if stop_values and tok.value in stop_values:
                break
            items.append(self.parse_relation())
        if not items:
            return RawNode("")
        if len(items) == 1:
            return items[0]
        return SeqNode(items)

    def parse_relation(self) -> MathNode:
        left = self.parse_additive()
        while True:
            tok = self.match("ARROW", "REL")
            if tok is None:
                break
            right = self.parse_additive()
            left = BinaryNode(tok.value, left, right)
        return left

    def parse_additive(self) -> MathNode:
        items: list[MathNode] = []
        # Handle optional leading unary + or -
        unary = self.match("OP", values=("+", "-"))
        first = self.parse_multiplicative()
        if unary is not None:
            items.append(RawNode(unary.value))
        items.append(first)

        while True:
            tok = self.match("OP", values=("+", "-"))
            if tok is None:
                break
            right = self.parse_multiplicative()
            items.append(RawNode(tok.value))
            items.append(right)

        if len(items) == 1:
            return items[0]
        return SeqNode(items)

    def parse_multiplicative(self) -> MathNode:
        left = self.parse_postfix()
        while True:
            tok = self.match("OP", values=("/",))
            if tok is None:
                break
            right = self.parse_postfix()
            left = BinaryNode("/", left, right)
        return left

    def parse_postfix(self) -> MathNode:
        node = self.parse_primary()
        sub: MathNode | None = None
        sup: MathNode | None = None

        while True:
            tok = self.match("OP", values=("_", "^"))
            if tok is None:
                break
            rhs = self.parse_attachment()
            if tok.value == "_":
                sub = rhs
            else:
                sup = rhs

        if sub is not None or sup is not None:
            node = SuperSubNode(node, sub=sub, sup=sup)

        return node

    def parse_attachment(self) -> MathNode:
        if self.match("LPAREN"):
            expr = self.parse_sequence(stop_kinds={"RPAREN"})
            self.match("RPAREN")
            return expr
        if self.match("LBRACE"):
            expr = self.parse_sequence(stop_kinds={"RBRACE"})
            self.match("RBRACE")
            return expr
        return self.parse_primary()

    def parse_row_exprs(self, end_token: str) -> list[MathNode]:
        cells: list[MathNode] = []
        if self.peek() and self.peek().kind == end_token:
            return cells

        while True:
            cells.append(self.parse_sequence(stop_kinds={end_token}, stop_values={",", ";"}))
            sep = self.match("OP", values=(",",))
            if not sep:
                break
        return cells

    def parse_tuple_or_semicolon_rows(self) -> list[list[MathNode]]:
        rows: list[list[MathNode]] = []
        if self.peek() and self.peek().kind == "LPAREN":
            while True:
                if not self.match("LPAREN"):
                    break
                row = self.parse_row_exprs("RPAREN")
                self.match("RPAREN")
                rows.append(row)
                if not self.match("OP", values=(",", ";")):
                    break
            return rows

        # Semicolon-separated rows: mat(a, b; c, d)
        while self.peek() and self.peek().kind != "RPAREN":
            row = self.parse_row_exprs("RPAREN")
            rows.append(row)
            if not self.match("OP", values=(";",)):
                break
        return rows

    def parse_primary(self) -> MathNode:
        tok = self.peek()
        if tok is None:
            return RawNode("")

        if self.match("LPAREN"):
            expr = self.parse_sequence(stop_kinds={"RPAREN"})
            self.match("RPAREN")
            return GroupNode(expr)

        if self.match("LBRACE"):
            expr = self.parse_sequence(stop_kinds={"RBRACE"})
            self.match("RBRACE")
            return GroupNode(expr)

        if tok.kind == "NUMBER":
            self.pop()
            return NumberNode(tok.value)

        if tok.kind == "STRING":
            self.pop()
            return TextNode(tok.value[1:-1])

        if tok.kind == "LATEXCMD":
            self.pop()
            return RawNode(tok.value)

        if tok.kind == "IDENT":
            self.pop()
            name = tok.value

            if name == "dots":
                return RawNode(r"\dots")

            # Support `sqrt x` without parentheses (AsciiMath style)
            if name == "sqrt" and (self.peek() is None or self.peek().kind != "LPAREN"):
                arg = self.parse_attachment()
                return FuncNode("sqrt", [arg])

            if self.match("LPAREN"):
                if name == "mat":
                    rows = self.parse_tuple_or_semicolon_rows()
                    self.match("RPAREN")
                    return MatrixNode(rows)

                if name == "cases":
                    tuples = bool(self.peek() and self.peek().kind == "LPAREN")
                    rows = self.parse_tuple_or_semicolon_rows()
                    if not tuples and len(rows) == 1:  # cases(a, b): every argument is a row
                        rows = [[cell] for cell in rows[0]]
                    self.match("RPAREN")
                    return CasesNode(rows)

                args: list[MathNode] = []
                if not self.match("RPAREN"):
                    while True:
                        args.append(self.parse_sequence(stop_kinds={"RPAREN"}, stop_values={","}))
                        if self.match("OP", values=(",",)):
                            continue
                        self.match("RPAREN")
                        break
                return FuncNode(name, args)

            return SymbolNode(name)

        self.pop()
        if tok.value in _TYPST_SPECIAL:
            return EscapedNode(tok.value)
        return RawNode(tok.value)


def looks_like_latex(expr: str) -> bool:
    """Return True if *expr* already contains LaTeX control sequences."""
    return bool(re.search(r"\\[A-Za-z]+", expr))


def _has_curried_root(expr: str) -> bool:
    """Distinguish AsciiMath's root(n)(x) from Typst's root(n, x)."""
    if not re.search(r"\broot\s*\(", expr):
        return False
    tokens = tokenize_math(expr)
    roots: list[bool] = []
    for index, token in enumerate(tokens):
        if token.kind == "LPAREN":
            roots.append(index > 0 and tokens[index - 1].value == "root")
        elif token.kind == "RPAREN" and roots:
            is_root = roots.pop()
            if is_root and index + 1 < len(tokens) and tokens[index + 1].kind == "LPAREN":
                return True
    return False


def guess_math_dialect(expr: str) -> str:
    """Classify *expr* as `'latex'`, `'hybrid'`, `'typst'`, or `'plain'`.

    ``hybrid`` is chosen for input with Unicode math characters and no LaTeX commands.
    """
    if looks_like_latex(expr):
        return "latex"
    if has_unicode_math(expr):
        return "hybrid"
    if _has_curried_root(expr):
        return "hybrid"
    if re.search(
        r"\b(sum|prod|sqrt|root|floor|ceil|abs|norm|mat|cases|hat|bar|vec|dot|ddot|tilde)\b",
        expr,
    ):
        return "typst"
    if re.search(r"\b(RR|ZZ|NN|QQ|CC|forall|AA|EE|oo)\b", expr):
        return "typst"
    if "/" in expr or "^" in expr or "_" in expr:
        return "hybrid"
    return "plain"


def normalize_spacing(text: str) -> str:
    """Collapse redundant whitespace in serialized math output."""
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\s+\n", "\n", text)
    text = re.sub(r"\n\s+", "\n", text)
    return text.strip()


def _failed_math(source: str, dialect: str, message: str) -> dict[str, Any]:
    """Preserve input as inert text when parsing or serialization exceeds a limit."""
    from .hybrid import Raw

    return {
        "source": source,
        "normalized": source,
        "latex": source,
        "typst": Raw(source).typst(),
        "dialect": dialect,
        "ast": {"type": "raw", "value": source},
        "diagnostics": [message],
        "conversion_status": "unsupported",
        "diagnostic_details": [
            {
                "code": "math.parse",
                "severity": "warning",
                "message": message,
                "start": 0,
                "end": len(source),
            }
        ],
    }


def normalize_math(
    expr: str,
    dialect: str = "auto",
    *,
    bare: bool = True,
    styles: SymbolStyles | None = None,
) -> dict[str, Any]:
    """Parse and normalize a math expression into LaTeX, Typst, and AST dictionary.

    *dialect* is ``"auto"`` (guess with `guess_math_dialect`) or one of ``"latex"`` (pass
    through), ``"hybrid"`` (AsciiMath grammar plus
    Unicode and LaTeX constructs, see `mathmark.plugins.math.hybrid`; *bare* enables the
    backslash-free command names) or ``"typst"`` (the loose Typst-style parser). Guessed
    AsciiMath is interpreted by the hybrid parser, a superset of AsciiMath.

    *styles* (`mathmark.plugins.math.styles.SymbolStyles`) restyles chosen symbols of the hybrid
    dialect; LaTeX and Typst expressions are returned as written.
    """
    source = expr.strip()
    if dialect == "asciimath":  # removed dialect: AsciiMath is read by the hybrid parser
        dialect = "hybrid"
    if dialect not in ("auto", "latex", "typst", "hybrid"):
        raise ValueError(f"Unknown math dialect {dialect!r}")
    if len(source) > MAX_SOURCE_LENGTH:
        return _failed_math(
            source,
            "plain" if dialect == "auto" else dialect,
            f"math input exceeds {MAX_SOURCE_LENGTH} characters",
        )
    guessed = guess_math_dialect(source) if dialect == "auto" else dialect

    if guessed == "hybrid":
        from .hybrid import interpret_hybrid

        return interpret_hybrid(source, bare=bare, styles=styles)
    dialect = guessed

    if dialect == "latex":
        normalized_latex = normalize_spacing(source)
        # Best-effort Typst conversion for LaTeX expressions
        from .hybrid import interpret_hybrid

        converted = interpret_hybrid(source, bare=False)
        return {
            "source": source,
            "normalized": normalized_latex,
            "latex": normalized_latex,
            "typst": converted["typst"],
            "diagnostics": converted["diagnostics"],
            "diagnostic_details": converted["diagnostic_details"],
            "conversion_status": converted["conversion_status"],
            "dialect": dialect,
            "ast": {"type": "raw", "value": normalized_latex},
        }

    parser = MathParser(source)
    if len(parser.tokens) > MAX_TOKENS:
        return _failed_math(source, dialect, f"math input exceeds {MAX_TOKENS} tokens")
    depth = 0
    for token in parser.tokens:
        if token.kind in {"LPAREN", "LBRACE", "LBRACK"}:
            depth += 1
            if depth > MAX_NESTING:
                return _failed_math(source, dialect, f"math nesting exceeds {MAX_NESTING} levels")
        elif token.kind in {"RPAREN", "RBRACE", "RBRACK"}:
            depth = max(0, depth - 1)
    try:
        ast = parser.parse()
        latex_str = normalize_spacing(ast.to_latex())
        typst_str = normalize_spacing(ast.to_typst())
        ast_data = ast.to_dict()
    except RecursionError:
        return _failed_math(source, dialect, "math expression exceeds recursion limit")
    return {
        "source": source,
        "normalized": latex_str,
        "latex": latex_str,
        "typst": typst_str,
        "dialect": dialect,
        "ast": ast_data,
        "diagnostics": [],
        "diagnostic_details": [],
        "conversion_status": "supported",
    }
