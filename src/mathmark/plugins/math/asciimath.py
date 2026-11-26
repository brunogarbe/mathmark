"""AsciiMath grammar layer of the hybrid dialect: tokenizer, parser and LaTeX / Typst nodes.

This module is internal. It is not a dialect of its own: `mathmark.plugins.math.hybrid`
subclasses its `Parser`, adds Unicode and LaTeX constructs and is the only public entry point.

The grammar follows the AsciiMath specification (https://asciimath.org):

    v ::= [A-Za-z] | number | greek letter | symbol
    u ::= sqrt | text | bb | hat | ...         (unary, one operand)
    b ::= frac | root | stackrel | ...         (binary, two operands)
    l ::= ( | [ | { | (: | {:                  (left brackets)
    r ::= ) | ] | } | :) | :}                  (right brackets)
    S ::= v | l E r | u S | b S S | "text"     (simple expression)
    I ::= S | S_S | S^S | S_S^S                (intermediate expression)
    E ::= I E | I / I                          (expression)

Matrices (`[[a,b],[c,d]]`) and piecewise definitions (`{(a, "if" x), (b, "else"):}`) are
recognised from the bracket structure. The parser never raises on malformed input: unmatched
brackets are closed implicitly and stray right brackets are kept as plain symbols.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field, fields, is_dataclass
from typing import Any

# ---------------------------------------------------------------------------------------------
# Symbol table
# ---------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Symbol:
    """An AsciiMath keyword or operator with its LaTeX and Typst spellings."""

    name: str
    kind: str  # sym | op | fn | l | r | lr | u | b
    latex: str
    typst: str


_TABLE: dict[str, Symbol] = {}


def _add(kind: str, name: str, latex: str, typst: str | None = None) -> None:
    _TABLE[name] = Symbol(name, kind, latex, name if typst is None else typst)


_GREEK = (
    "alpha beta gamma delta zeta eta theta iota kappa lambda mu nu xi pi rho sigma tau upsilon "
    "phi chi psi omega Gamma Delta Theta Lambda Xi Pi Sigma Upsilon Phi Psi Omega"
).split()
for _g in _GREEK:
    _add("sym", _g, "\\" + _g)
_add("sym", "epsilon", "\\varepsilon", "epsilon.alt")
_add("sym", "epsi", "\\epsilon", "epsilon")
_add("sym", "varphi", "\\varphi", "phi.alt")
_add("sym", "vartheta", "\\vartheta", "theta.alt")
_add("sym", "varpi", "\\varpi", "pi.alt")
_add("sym", "varrho", "\\varrho", "rho.alt")
_add("sym", "varsigma", "\\varsigma", "sigma.alt")

for _name, _lx, _ty in [
    ("*", "\\cdot", "dot"),
    ("**", "\\ast", "ast.op"),
    ("***", "\\star", "star"),
    ("//", "/", "slash"),
    ("\\\\", "\\backslash", "backslash"),
    ("xx", "\\times", "times"),
    ("-:", "\\div", "div"),
    ("@", "\\circ", "compose"),
    ("o+", "\\oplus", "plus.circle"),
    ("ox", "\\otimes", "times.circle"),
    ("o.", "\\odot", "dot.circle"),
    ("^^", "\\wedge", "and"),
    ("vv", "\\vee", "or"),
    ("nn", "\\cap", "sect"),
    ("uu", "\\cup", "union"),
    ("!=", "\\ne", "!="),
    ("-=", "\\equiv", "equiv"),
    ("~=", "\\cong", "tilde.equiv"),
    ("~~", "\\approx", "approx"),
    ("~", "\\sim", "tilde.op"),
    ("lt", "<", "<"),
    ("gt", ">", ">"),
    ("<=", "\\le", "<="),
    (">=", "\\ge", ">="),
    ("le", "\\le", "<="),
    ("ge", "\\ge", ">="),
    ("mlt", "\\ll", "lt.double"),
    ("mgt", "\\gg", "gt.double"),
    ("-<", "\\prec", "prec"),
    (">-", "\\succ", "succ"),
    ("in", "\\in", "in"),
    ("!in", "\\notin", "in.not"),
    ("sub", "\\subset", "subset"),
    ("sup", "\\supset", "supset"),
    ("sube", "\\subseteq", "subset.eq"),
    ("supe", "\\supseteq", "supset.eq"),
    ("prop", "\\propto", "prop"),
    ("and", "\\text{ and }", '"and"'),
    ("or", "\\text{ or }", '"or"'),
    ("not", "\\neg", "not"),
    ("neg", "\\neg", "not"),
    ("=>", "\\Rightarrow", "arrow.r.double"),
    ("if", "\\text{ if }", '"if"'),
    ("iff", "\\Leftrightarrow", "arrow.l.r.double"),
    ("<=>", "\\Leftrightarrow", "arrow.l.r.double"),
    ("AA", "\\forall", "forall"),
    ("EE", "\\exists", "exists"),
    ("_|_", "\\bot", "bot"),
    ("TT", "\\top", "top"),
    ("|--", "\\vdash", "tack.r"),
    ("|==", "\\models", "models"),
    ("del", "\\partial", "partial"),
    ("grad", "\\nabla", "nabla"),
    ("+-", "\\pm", "plus.minus"),
    ("O/", "\\emptyset", "emptyset"),
    ("oo", "\\infty", "infinity"),
    ("aleph", "\\aleph", "aleph"),
    ("...", "\\ldots", "dots.h"),
    ("ldots", "\\ldots", "dots.h"),
    ("cdots", "\\cdots", "dots.h.c"),
    ("vdots", "\\vdots", "dots.v"),
    ("ddots", "\\ddots", "dots.down"),
    ("quad", "\\quad", "quad"),
    ("diamond", "\\diamond", "diamond"),
    ("square", "\\square", "square"),
    (":.", "\\therefore", "therefore"),
    (":'", "\\because", "because"),
    ("/_", "\\angle", "angle"),
    ("/_\\", "\\triangle", "triangle.stroked.t"),
    ("uarr", "\\uparrow", "arrow.t"),
    ("darr", "\\downarrow", "arrow.b"),
    ("rarr", "\\rightarrow", "arrow.r"),
    ("->", "\\to", "arrow.r"),
    (">->", "\\rightarrowtail", "arrow.r.tail"),
    ("->>", "\\twoheadrightarrow", "arrow.r.twohead"),
    ("|->", "\\mapsto", "arrow.r.bar"),
    ("larr", "\\leftarrow", "arrow.l"),
    ("harr", "\\leftrightarrow", "arrow.l.r"),
    ("rArr", "\\Rightarrow", "arrow.r.double"),
    ("lArr", "\\Leftarrow", "arrow.l.double"),
    ("hArr", "\\Leftrightarrow", "arrow.l.r.double"),
    ("CC", "\\mathbb{C}", "CC"),
    ("NN", "\\mathbb{N}", "NN"),
    ("QQ", "\\mathbb{Q}", "QQ"),
    ("RR", "\\mathbb{R}", "RR"),
    ("ZZ", "\\mathbb{Z}", "ZZ"),
    ("|", "|", "|"),
    ("||", "\\|", "||"),
    ("|__", "\\lfloor", "floor.l"),
    ("__|", "\\rfloor", "floor.r"),
    ("|~", "\\lceil", "ceil.l"),
    ("~|", "\\rceil", "ceil.r"),
]:
    _add("sym", _name, _lx, _ty)

# `|` and `||` open and close a group with the same token.
_add("lr", "|", "|", "|")
_add("lr", "||", "\\|", "||")

for _name, _lx, _ty in [
    ("sum", "\\sum", "sum"),
    ("prod", "\\prod", "product"),
    ("int", "\\int", "integral"),
    ("oint", "\\oint", "integral.cont"),
    ("^^^", "\\bigwedge", "and.big"),
    ("vvv", "\\bigvee", "or.big"),
    ("nnn", "\\bigcap", "sect.big"),
    ("uuu", "\\bigcup", "union.big"),
]:
    _add("op", _name, _lx, _ty)

for _fn in (
    "sin cos tan sec csc cot sinh cosh tanh sech csch coth arcsin arccos arctan log ln exp det "
    "dim gcd lcm min max lim"
).split():
    _add("fn", _fn, "\\" + _fn)
_add("fn", "mod", "\\bmod")
_add("fn", "lub", "\\operatorname{lub}", 'op("lub")')
_add("fn", "glb", "\\operatorname{glb}", 'op("glb")')

for _name, _lx, _ty in [
    ("(", "(", "("),
    ("[", "[", "["),
    ("{", "\\{", "{"),
    ("(:", "\\langle", "chevron.l"),
    ("{:", ".", ""),
]:
    _add("l", _name, _lx, _ty)
for _name, _lx, _ty in [
    (")", ")", ")"),
    ("]", "]", "]"),
    ("}", "\\}", "}"),
    (":)", "\\rangle", "chevron.r"),
    (":}", ".", ""),
]:
    _add("r", _name, _lx, _ty)

# Unary operators: latex is a template with `#` for the operand.
for _name, _lx, _ty in [
    ("sqrt", "\\sqrt{#}", "sqrt(#)"),
    ("abs", "\\left|#\\right|", "abs(#)"),
    ("floor", "\\left\\lfloor #\\right\\rfloor", "floor(#)"),
    ("ceil", "\\left\\lceil #\\right\\rceil", "ceil(#)"),
    ("norm", "\\left\\|#\\right\\|", "norm(#)"),
    ("hat", "\\hat{#}", "hat(#)"),
    ("bar", "\\overline{#}", "overline(#)"),
    ("ul", "\\underline{#}", "underline(#)"),
    ("vec", "\\vec{#}", "arrow(#)"),
    ("dot", "\\dot{#}", "dot(#)"),
    ("ddot", "\\ddot{#}", "dot.double(#)"),
    ("tilde", "\\tilde{#}", "tilde(#)"),
    ("arc", "\\widehat{#}", "hat(#)"),
    ("bb", "\\mathbf{#}", "bold(#)"),
    ("bbb", "\\mathbb{#}", "bb(#)"),
    ("cc", "\\mathcal{#}", "cal(#)"),
    ("tt", "\\mathtt{#}", "mono(#)"),
    ("fr", "\\mathfrak{#}", "frak(#)"),
    ("sf", "\\mathsf{#}", "sans(#)"),
]:
    _add("u", _name, _lx, _ty)

# Binary operators: `#1` and `#2` are the operands.
for _name, _lx, _ty in [
    ("frac", "\\frac{#1}{#2}", "(#1)/(#2)"),
    ("root", "\\sqrt[#1]{#2}", "root(#1, #2)"),
    ("stackrel", "\\overset{#1}{#2}", "limits(#2)^(#1)"),
    ("overset", "\\overset{#1}{#2}", "limits(#2)^(#1)"),
    ("underset", "\\underset{#1}{#2}", "limits(#2)_(#1)"),
]:
    _add("b", _name, _lx, _ty)

_NAMES_BY_LENGTH = sorted(_TABLE, key=len, reverse=True)

# ---------------------------------------------------------------------------------------------
# Tokenizer
# ---------------------------------------------------------------------------------------------

_TEXT_CALL_RE = re.compile(r"(?:text|mbox)\s*(?:\(([^)]*)\)|\[([^\]]*)\]|\{([^}]*)\})")
_NUMBER_RE = re.compile(r"\d+(?:\.\d+)?")


@dataclass(frozen=True)
class Token:
    """Lexical token: kind is num | id | text | one of the symbol kinds | other."""

    kind: str
    value: str


def tokenize(src: str) -> list[Token]:
    """Split *src* into tokens using longest-match against the symbol table."""
    tokens: list[Token] = []
    pos, length = 0, len(src)
    while pos < length:
        ch = src[pos]
        if ch.isspace():
            pos += 1
            continue
        if ch == '"':
            end = src.find('"', pos + 1)
            end = length if end == -1 else end
            tokens.append(Token("text", src[pos + 1 : end]))
            pos = min(end + 1, length)
            continue
        text_call = _TEXT_CALL_RE.match(src, pos)
        if text_call:
            inner = next(g for g in text_call.groups() if g is not None)
            tokens.append(Token("text", inner))
            pos = text_call.end()
            continue
        number = _NUMBER_RE.match(src, pos)
        if number:
            tokens.append(Token("num", number.group(0)))
            pos = number.end()
            continue
        for name in _NAMES_BY_LENGTH:
            if src.startswith(name, pos):
                tokens.append(Token(_TABLE[name].kind, name))
                pos += len(name)
                break
        else:
            kind = "id" if ch.isalpha() else "other"
            tokens.append(Token(kind, ch))
            pos += 1
    return tokens


# ---------------------------------------------------------------------------------------------
# AST
# ---------------------------------------------------------------------------------------------

_LATEX_ESCAPES = {
    "&": r"\&",
    "%": r"\%",
    "$": r"\$",
    "#": r"\#",
    "_": r"\_",
    "{": r"\{",
    "}": r"\}",
}
_LATEX_TEXT_ESCAPES = str.maketrans({**_LATEX_ESCAPES, "\\": r"\textbackslash{}"})
_LATEX_SYMBOL_ESCAPES = str.maketrans({**_LATEX_ESCAPES, "\\": r"\backslash"})


class Node:
    """Base class of AsciiMath AST nodes."""

    def latex(self) -> str:
        raise NotImplementedError

    def typst(self) -> str:
        raise NotImplementedError

    def to_dict(self) -> dict[str, Any]:
        """Serialize to plain dictionaries/lists (JSON friendly)."""
        return _to_plain(self)

    def is_tall(self) -> bool:
        """Whether delimiters around this node should stretch (LaTeX left/right pairs)."""
        return False


def _to_plain(value: Any) -> Any:
    if isinstance(value, Symbol):
        return value.name
    if is_dataclass(value) and not isinstance(value, type):
        out: dict[str, Any] = {"type": type(value).__name__.lower()}
        for f in fields(value):
            out[f.name] = _to_plain(getattr(value, f.name))
        return out
    if isinstance(value, (list, tuple)):
        return [_to_plain(v) for v in value]
    return value


def _join(parts: list[str]) -> str:
    return " ".join(p for p in parts if p)


@dataclass
class Leaf(Node):
    """Number, identifier, text or plain symbol."""

    kind: str
    value: str
    sym: Symbol | None = None

    def latex(self) -> str:
        if self.sym is not None:
            return self.sym.latex
        if self.kind == "text":
            # Math mode drops spaces between atoms, so pad the text like AsciiMath does.
            return "\\text{ " + self.value.strip().translate(_LATEX_TEXT_ESCAPES) + " }"
        return self.value.translate(_LATEX_SYMBOL_ESCAPES) if self.kind == "other" else self.value

    def is_tall(self) -> bool:
        return self.kind == "op"

    def typst(self) -> str:
        if self.sym is not None:
            return self.sym.typst
        if self.kind == "text":
            return '"' + self.value.replace("\\", "\\\\").replace('"', '\\"') + '"'
        if self.kind == "other" and self.value in "#$@`~\\_":
            return "\\" + self.value
        return self.value


@dataclass
class Seq(Node):
    """Horizontal sequence."""

    items: list[Node] = field(default_factory=list)

    def latex(self) -> str:
        return _join([i.latex() for i in self.items])

    def typst(self) -> str:
        return _join([i.typst() for i in self.items])

    def is_tall(self) -> bool:
        return any(i.is_tall() for i in self.items)


@dataclass
class Bracket(Node):
    """`l E r` group; *right* is None when the closing bracket is missing."""

    left: Symbol
    inner: Seq
    right: Symbol | None

    def latex(self) -> str:
        inner = self.inner.latex()
        if self.right is None:
            return _join([self.left.latex if self.left.latex != "." else "", inner])
        if self.inner.is_tall() or self.left.kind == "lr":
            return f"\\left{self.left.latex} {inner} \\right{self.right.latex}"
        left = "" if self.left.latex == "." else self.left.latex
        right = "" if self.right.latex == "." else self.right.latex
        if left[-1:].isalpha():  # a control word such as \langle must not swallow the content
            left += " "
        return f"{left}{inner}{right}"

    def typst(self) -> str:
        left = self.left.typst
        right = self.right.typst if self.right else ""
        if left[-1:].isalnum():  # a named symbol such as chevron.l must not run into the content
            left += " "
        if right[:1].isalpha():
            right = " " + right
        return f"{left}{self.inner.typst()}{right}"

    def is_tall(self) -> bool:
        return self.inner.is_tall()


@dataclass
class Frac(Node):
    num: Node
    den: Node

    def latex(self) -> str:
        return f"\\frac{{{self.num.latex()}}}{{{self.den.latex()}}}"

    def typst(self) -> str:
        return f"({self.num.typst()})/({self.den.typst()})"

    def is_tall(self) -> bool:
        return True


@dataclass
class Unary(Node):
    sym: Symbol
    arg: Node

    def latex(self) -> str:
        return self.sym.latex.replace("#", self.arg.latex())

    def typst(self) -> str:
        return self.sym.typst.replace("#", self.arg.typst())

    def is_tall(self) -> bool:
        return self.sym.name in ("sqrt", "abs", "floor", "ceil", "norm") or self.arg.is_tall()


@dataclass
class Binary(Node):
    sym: Symbol
    first: Node
    second: Node

    def latex(self) -> str:
        return self.sym.latex.replace("#1", self.first.latex()).replace("#2", self.second.latex())

    def typst(self) -> str:
        return self.sym.typst.replace("#1", self.first.typst()).replace("#2", self.second.typst())

    def is_tall(self) -> bool:
        return True


@dataclass
class Script(Node):
    """Base with optional subscript and superscript."""

    base: Node
    sub: Node | None = None
    sup: Node | None = None

    def _base_latex(self) -> str:
        if isinstance(self.base, (Leaf, Bracket, Unary)) or getattr(self.base, "atomic", False):
            return self.base.latex()
        text = self.base.latex()
        return "{" + text + "}" if text else "{}"

    def latex(self) -> str:
        out = self._base_latex()
        if self.sub is not None:
            out += "_{" + self.sub.latex() + "}"
        if self.sup is not None:
            out += "^{" + self.sup.latex() + "}"
        return out

    def is_tall(self) -> bool:
        parts = (self.base, self.sub, self.sup)
        return any(part is not None and part.is_tall() for part in parts)

    def typst(self) -> str:
        out = self.base.typst()
        if isinstance(self.base, (Frac, Seq)):
            out = f"({out})"
        if self.sub is not None:
            out += f"_({self.sub.typst()})"
        if self.sup is not None:
            out += f"^({self.sup.typst()})"
        return out


@dataclass
class Matrix(Node):
    rows: list[list[Node]]
    left: Symbol
    right: Symbol

    _ENVS = {"(": "pmatrix", "[": "bmatrix", "{": "Bmatrix", "|": "vmatrix", "||": "Vmatrix"}

    def latex(self) -> str:
        body = " \\\\ ".join(" & ".join(c.latex() for c in row) for row in self.rows)
        env = self._ENVS.get(self.left.name)
        if env:
            return f"\\begin{{{env}}} {body} \\end{{{env}}}"
        left, right = self.left.latex, self.right.latex
        return f"\\left{left} \\begin{{matrix}} {body} \\end{{matrix}} \\right{right}"

    def typst(self) -> str:
        body = "; ".join(", ".join(c.typst() for c in row) for row in self.rows)
        delim = {"(": "", "[": 'delim: "[", ', "{": 'delim: "{", ', "|": 'delim: "|", '}
        return f"mat({delim.get(self.left.name, '')}{body})"

    def is_tall(self) -> bool:
        return True


@dataclass
class Cases(Node):
    rows: list[list[Node]]

    def latex(self) -> str:
        body = " \\\\ ".join(" & ".join(c.latex() for c in row) for row in self.rows)
        return f"\\begin{{cases}} {body} \\end{{cases}}"

    def typst(self) -> str:
        rows = (" quad ".join(c.typst() for c in row) for row in self.rows)
        return "cases(" + ", ".join(rows) + ")"

    def is_tall(self) -> bool:
        return True


# ---------------------------------------------------------------------------------------------
# Parser
# ---------------------------------------------------------------------------------------------

_ARGUMENT_KINDS = {"num", "id", "text", "l", "u", "b", "fn"}
_OPENING_STRIPPABLE = {"(": ")", "[": "]", "{": "}"}


def _strip(node: Node) -> Node:
    """Drop redundant outer ( ), [ ] or { } around fraction/script/function operands."""
    if (
        isinstance(node, Bracket)
        and node.right is not None
        and _OPENING_STRIPPABLE.get(node.left.name) == node.right.name
    ):
        return node.inner
    return node


def _split_on_commas(items: list[Node]) -> list[list[Node]]:
    parts: list[list[Node]] = [[]]
    for item in items:
        if isinstance(item, Leaf) and item.kind == "other" and item.value == ",":
            parts.append([])
        else:
            parts[-1].append(item)
    return parts


class Parser:
    """Recursive-descent parser producing a `Node` tree from AsciiMath source."""

    def __init__(self, src: str) -> None:
        self.tokens = tokenize(src)
        self.pos = 0

    @staticmethod
    def lookup(name: str) -> Symbol:
        """Symbol for the table key *name*; the hybrid dialect extends this."""
        return _TABLE[name]

    def _starts_argument(self, nxt: Token) -> bool:
        """Whether *nxt* can be the argument of a preceding function name such as ``sin``."""
        return nxt.kind in _ARGUMENT_KINDS or (nxt.kind == "sym" and nxt.value in _GREEK)

    def peek(self) -> Token | None:
        return self.tokens[self.pos] if self.pos < len(self.tokens) else None

    def pop(self) -> Token | None:
        tok = self.peek()
        if tok is not None:
            self.pos += 1
        return tok

    def parse(self) -> Node:
        seq = self.parse_seq()
        return seq.items[0] if len(seq.items) == 1 else seq

    def parse_seq(self, in_group: bool = False, lr_close: str | None = None) -> Seq:
        items: list[Node] = []
        while (tok := self.peek()) is not None:
            if in_group and tok.kind == "r":
                break
            if in_group and lr_close and tok.kind == "lr" and tok.value == lr_close:
                break
            items.append(self.parse_expr())
        return Seq(items)

    def parse_expr(self) -> Node:
        left = self.parse_intermediate()
        while (tok := self.peek()) is not None and tok.kind == "other" and tok.value == "/":
            self.pop()
            right = self.parse_intermediate()
            left = Frac(_strip(left), _strip(right))
        return left

    def parse_intermediate(self) -> Node:
        base = self.parse_simple()
        sub: Node | None = None
        sup: Node | None = None
        for _ in range(2):
            tok = self.peek()
            if tok is None or tok.kind != "other" or tok.value not in ("_", "^"):
                break
            if (tok.value == "_" and sub is not None) or (tok.value == "^" and sup is not None):
                break
            self.pop()
            operand = _strip(self.parse_simple())
            if tok.value == "_":
                sub = operand
            else:
                sup = operand
        if sub is None and sup is None:
            return base
        return Script(base, sub, sup)

    def parse_simple(self) -> Node:
        tok = self.pop()
        if tok is None:
            return Seq([])
        kind = tok.kind
        if kind in ("num", "id", "text", "other"):
            return Leaf(kind, tok.value)
        if kind == "fn":
            return self._parse_function(tok)
        if kind in ("sym", "op", "r"):
            return Leaf(kind, tok.value, self.lookup(tok.value))
        if kind in ("l", "lr"):
            return self.parse_group(tok)
        sym = self.lookup(tok.value)
        if kind == "u":
            return Unary(sym, _strip(self.parse_simple()))
        first = _strip(self.parse_simple())
        second = _strip(self.parse_simple())
        return Binary(sym, first, second)

    def _parse_function(self, tok: Token) -> Node:
        """`sin x`, `cos(x)`: a function name applies to the simple expression that follows."""
        name = Leaf("fn", tok.value, self.lookup(tok.value))
        nxt = self.peek()
        if nxt is None or not self._starts_argument(nxt):
            return name
        return Seq([name, self.parse_simple()])

    def parse_group(self, opener: Token) -> Node:
        lr_close = opener.value if opener.kind == "lr" else None
        inner = self.parse_seq(in_group=True, lr_close=lr_close)
        left = self.lookup(opener.value)
        right: Symbol | None = None
        nxt = self.peek()
        if nxt is not None and (nxt.kind == "r" or (lr_close and nxt.value == lr_close)):
            self.pop()
            right = self.lookup(nxt.value)
        structured = self._as_table(left, inner, right)
        return structured or Bracket(left, inner, right)

    @staticmethod
    def _as_table(left: Symbol, inner: Seq, right: Symbol | None) -> Node | None:
        """Recognise `[[a,b],[c,d]]` matrices and `{(a,b),(c,d):}` piecewise definitions."""
        if right is None or left.kind != "l":
            return None
        rows_src = _split_on_commas(inner.items)
        if len(rows_src) < 2:
            return None
        rows: list[list[Node]] = []
        for part in rows_src:
            if len(part) != 1:
                return None
            cell = part[0]
            if not (
                isinstance(cell, Bracket)
                and cell.right is not None
                and cell.left.name in ("(", "[")
            ):
                return None
            rows.append([Seq(c) for c in _split_on_commas(cell.inner.items)])
        if len({len(r) for r in rows}) != 1:
            return None
        if left.name == "{" and right.name == ":}":
            return Cases(rows)
        return Matrix(rows, left, right)


# ---------------------------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------------------------


def _normalize_spacing(text: str) -> str:
    text = re.sub(r"\s+", " ", text).strip()
    return re.sub(r" ([,;])", r"\1", text)
