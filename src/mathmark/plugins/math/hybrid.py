r"""The ``hybrid`` math dialect: AsciiMath grammar, Unicode spellings and LaTeX structures.

``hybrid`` is a strict superset of AsciiMath (see ``docs/plugins/math-hybrid.md``). Each token is
resolved in this order:

1. ``\name`` is a LaTeX command; brace arguments are parsed recursively as hybrid.
2. ``"..."`` is text; ``tex"..."`` and ``\latex{...}`` are opaque LaTeX.
3. A Unicode math character maps to its LaTeX and Typst equivalent.
4. An AsciiMath word or operator from the standard table.
5. A short whitelist of LaTeX names usable without a backslash when followed by ``(``
   (``binom``, ``cancel``, ``box``, ``cfrac``, ``color``, ``pre``, ``align``, ``mat``, ``cases``,
   and ``op"name"``); switch off with ``bare=False``.
6. Anything else is a variable or number.

Problems (unknown commands, conflicting scripts, unterminated groups, opaque LaTeX that has no Typst
form) never raise: they are collected in the ``diagnostics`` list of the result.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING, Any

from . import unicode_map as um
from .asciimath import (
    _GREEK,
    _NAMES_BY_LENGTH,
    _TABLE,
    _TEXT_CALL_RE,
    Frac,
    Leaf,
    Node,
    Parser,
    Seq,
    Symbol,
    Token,
    _normalize_spacing,
)
from .limits import MAX_NESTING, MAX_SOURCE_LENGTH, MAX_TOKENS
from .typst_names import TYPST_NAMES

if TYPE_CHECKING:
    from .styles import SymbolStyles

# ---------------------------------------------------------------------------------------------
# Symbol registry
# ---------------------------------------------------------------------------------------------

_EXTRA: dict[str, Symbol] = {}

_LATEX_TO_AM: dict[str, Symbol] = {}
for _sym in _TABLE.values():
    if _sym.kind in ("sym", "op", "fn") and re.fullmatch(r"\\[A-Za-z]+", _sym.latex):
        _LATEX_TO_AM.setdefault(_sym.latex, _sym)

_GREEK_LATEX = {_s.latex for _g in _GREEK if (_s := _TABLE.get(_g))} | {
    r"\varepsilon",
    r"\epsilon",
    r"\varphi",
    r"\vartheta",
    r"\varpi",
    r"\varrho",
    r"\varsigma",
    r"\varkappa",
}

_FUNCTION_NAMES = set(
    "sin cos tan cot sec csc arcsin arccos arctan sinh cosh tanh coth sech csch log ln lg exp det "
    "dim gcd lcm min max lim liminf limsup sup inf arg deg hom ker Pr".split()
)
_FUNCTION_TYPST = {"lg": "lg", "liminf": "liminf", "limsup": "limsup", "Pr": "Pr", "sup": "sup"}
_BIG_OPERATORS = set(
    "sum prod coprod int iint iiint oint oiint bigcup bigcap bigsqcup bigvee "
    "bigwedge bigodot bigoplus bigotimes biguplus".split()
)

# LaTeX symbol names that have no Unicode table entry; the Typst form defaults to the same name.
_KNOWN_NAMES = set(
    """
    ldots cdots vdots ddots iddots dots dotsb dotsc dotsm dotsi dotso hbar ell wp Re Im aleph beth
    gimel daleth imath jmath mho eth angle measuredangle sphericalangle triangle vartriangle
    blacktriangle square blacksquare Box diamond Diamond lozenge blacklozenge bigstar star bullet
    circ ast cdot centerdot bigcirc dagger ddagger S P copyright pounds flat natural sharp
    clubsuit diamondsuit heartsuit spadesuit surd top bot Vert vert lVert rVert lvert rvert
    backslash checkmark maltese degree prime backprime infty partial nabla emptyset varnothing
    forall exists nexists neg lnot land lor smallsetminus setminus wr amalg uplus sqcap sqcup
    dotplus ltimes rtimes boxplus boxminus boxtimes boxdot barwedge veebar curlywedge curlyvee
    oplus ominus otimes oslash odot circledast circledcirc circleddash pm mp times div
    triangleleft triangleright lhd rhd unlhd unrhd between pitchfork therefore because bowtie Join
    smile frown equiv sim simeq approx approxeq cong ncong propto asymp doteq lt gt leq le geq ge
    ll gg lll ggg leqslant geqslant lesssim gtrsim prec succ preceq succeq precsim succsim
    sqsubset sqsupset sqsubseteq sqsupseteq subset supset subseteq supseteq subsetneq supsetneq
    nsubseteq nsupseteq in notin ni mid nmid parallel nparallel perp vdash dashv models vDash
    Vdash bmod rightarrow leftarrow leftrightarrow Rightarrow Leftarrow Leftrightarrow uparrow
    downarrow updownarrow Uparrow Downarrow Updownarrow mapsto longmapsto hookrightarrow
    hookleftarrow longrightarrow longleftarrow longleftrightarrow Longrightarrow Longleftarrow
    Longleftrightarrow implies impliedby iff to gets nearrow searrow swarrow nwarrow
    rightleftharpoons leftharpoonup leftharpoondown rightharpoonup rightharpoondown
    twoheadrightarrow twoheadleftarrow rightsquigarrow leadsto curvearrowright curvearrowleft
    circlearrowleft circlearrowright leftrightsquigarrow nrightarrow nleftarrow lbrace rbrace
    langle rangle lfloor rfloor lceil rceil varepsilon vartheta varpi varrho varsigma varphi
    varkappa digamma colon limits nolimits displaystyle textstyle scriptstyle scriptscriptstyle
    notag nonumber not ldotp cdotp smallint
    """.split()
)

_ESCAPED_SYMBOLS: dict[str, tuple[str, str]] = {
    ",": (r"\,", "thin"),
    ";": (r"\;", "thick"),
    ":": (r"\:", "med"),
    "!": (r"\!", "#h(-1em/6)"),
    " ": (r"\ ", "med"),
    "{": (r"\{", r"\{"),
    "}": (r"\}", r"\}"),
    "|": (r"\|", "||"),
    "%": (r"\%", "%"),
    "&": (r"\&", r"\&"),
    "$": (r"\$", r"\$"),
    "#": (r"\#", r"\#"),
    "_": (r"\_", r"\_"),
}
# Zero-argument LaTeX commands that are written as-is; the value is the Typst form.
_SPACING_NAMES = {
    "quad": "quad",
    "qquad": "wide",
    "hline": "",  # a rule in an array; Typst's mat() has none
    "mathstrut": "",
    "mod": 'quad "mod"',
    "dag": "dagger",
    "ddag": "dagger.double",
    "bigtriangleup": "triangle.stroked.t",
    "bigtriangledown": "triangle.stroked.b",
}
_SPACING_NAMES.update(
    {
        f"var{name}": f"italic({name})"
        for name in "Gamma Delta Theta Lambda Xi Pi Sigma Upsilon Phi Psi Omega".split()
    }
)


def _register(key: str, kind: str, latex: str, typst: str) -> Symbol:
    symbol = _EXTRA.get(key)
    if symbol is None:
        symbol = _EXTRA[key] = Symbol(key, kind, latex, typst)
    return symbol


def _unicode_symbol(char: str) -> Symbol | None:
    entry = um.lookup(char)
    if entry is None or entry.kind == "id":
        return None
    return _register(char, entry.kind, entry.latex, entry.typst)


_LATEX_ONLY = re.compile(r"\\[A-Za-z]+")


def _symbol_token(name: str) -> HToken | None:
    """Token for a zero-argument LaTeX symbol ``\\name``, or None when it is not known."""
    key = "\\" + name
    if key in _EXTRA:
        return HToken(_EXTRA[key].kind, key)
    known = um.latex_aliases().get(key)
    if (
        known is not None
        and _LATEX_ONLY.fullmatch(known.latex)
        and known.kind in ("l", "r", "sym", "op")
    ):
        symbol = _register(key, known.kind, known.latex, known.typst)
        return HToken(symbol.kind, key)
    am = _LATEX_TO_AM.get(key)
    if am is not None:
        return HToken(am.kind, am.name)
    if name in _FUNCTION_NAMES:
        _register(key, "fn", key, _FUNCTION_TYPST.get(name, name))
        return HToken("fn", key)
    if name in _BIG_OPERATORS:
        _register(key, "op", key, TYPST_NAMES.get(name, name))
        return HToken("op", key)
    if name in _SPACING_NAMES:
        _register(key, "sym", key, _SPACING_NAMES[name])
        return HToken("sym", key)
    if name in _KNOWN_NAMES:
        _register(key, "sym", key, TYPST_NAMES.get(name, name))
        return HToken("sym", key)
    return None


# ---------------------------------------------------------------------------------------------
# LaTeX command specifications
# ---------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class CmdSpec:
    """Arguments and output templates of a command.

    *pattern* has one letter per argument: ``o`` optional ``[..]`` math, ``m`` math group, ``p``
    parenthesised math group, ``r``/``t``/``c`` raw text, text and colour (taken verbatim from the
    source). Templates use ``#o`` and ``#1``, ``#2``, ... for the arguments. *split* makes a
    single parenthesised group supply that many comma-separated arguments.
    """

    pattern: str
    latex: str
    typst: str
    latex0: str | None = None
    typst0: str | None = None
    split: int = 0


_COMMANDS: dict[str, CmdSpec] = {}


def _spec(names: str, pattern: str, latex: str, typst: str, **kw: Any) -> None:
    for name in names.split():
        _COMMANDS[name] = CmdSpec(
            pattern,
            latex.replace("@", "\\" + name),
            typst.replace("@", name),
            **kw,
        )


for _name, _typst in {
    "mathbb": "bb",
    "mathcal": "cal",
    "mathfrak": "frak",
    "mathbf": "bold",
    "mathit": "italic",
    "mathsf": "sans",
    "mathtt": "mono",
    "mathscr": "scr",
    "boldsymbol": "bold",
    "bm": "bold",
    "mathrm": "upright",
}.items():
    _spec(_name, "m", "@{#1}", f"{_typst}(#1)")
_spec("text textrm mbox", "t", "@{#1}", '"#1"')
_spec("textbf", "t", "@{#1}", 'bold("#1")')
_spec("textit", "t", "@{#1}", 'italic("#1")')
_spec("textsf", "t", "@{#1}", 'sans("#1")')
_spec("texttt", "t", "@{#1}", 'mono("#1")')
_spec("operatorname", "r", "@{#1}", 'op("#1")')
_spec("operatorname*", "r", r"\operatorname*{#1}", 'op("#1", limits: #true)')
_spec("frac dfrac tfrac cfrac", "mm", "@{#1}{#2}", "(#1)/(#2)")
_spec("binom dbinom tbinom", "mm", "@{#1}{#2}", "binom(#1, #2)")
_spec("sqrt", "om", r"\sqrt[#o]{#1}", "root(#o, #1)", latex0=r"\sqrt{#1}", typst0="sqrt(#1)")
_spec("overset stackrel", "mm", "@{#1}{#2}", "limits(#2)^(#1)")
_spec("underset", "mm", "@{#1}{#2}", "limits(#2)_(#1)")
for _name, _typst in {
    "hat": "hat",
    "widehat": "hat",
    "tilde": "tilde",
    "widetilde": "tilde",
    "bar": "macron",
    "vec": "arrow",
    "dot": "dot",
    "ddot": "dot.double",
    "dddot": "dot.triple",
    "check": "caron",
    "breve": "breve",
    "acute": "acute",
    "grave": "grave",
    "mathring": "circle",
    "overline": "overline",
    "underline": "underline",
    "overrightarrow": "arrow",
    "overleftarrow": "arrow.l",
    "overbrace": "overbrace",
    "underbrace": "underbrace",
}.items():
    _spec(_name, "m", "@{#1}", f"{_typst}(#1)")
_spec("boxed", "m", r"\boxed{#1}", "#box(stroke: 0.5pt, inset: 3pt, $#1$)")
_spec("cancel bcancel xcancel", "m", "@{#1}", "cancel(#1)")
for _name, _arrow in {
    "xrightarrow": "arrow.r.long",
    "xleftarrow": "arrow.l.long",
    "xleftrightarrow": "arrow.l.r.long",
    "xRightarrow": "arrow.r.double.long",
    "xLeftarrow": "arrow.l.double.long",
}.items():
    _spec(
        _name,
        "om",
        "@[#o]{#1}",
        f"limits({_arrow})^(#1)_(#o)",
        latex0="@{#1}".replace("@", "\\" + _name),
        typst0=f"limits({_arrow})^(#1)",
    )
_spec("textcolor color", "cm", "@{#1}{#2}", "#text(fill: #1, $#2$)")
_spec("colorbox", "cm", r"\colorbox{#1}{#2}", "#highlight(fill: #1, $#2$)")
_spec("fcolorbox", "ccm", r"\fcolorbox{#1}{#2}{#3}", "#box(stroke: #1, fill: #2, inset: 2pt, $#3$)")
_spec("pmod", "m", r"\pmod{#1}", "quad (mod #1)")
_spec("tag", "r", r"\tag{#1}", "")
_spec("tag*", "r", r"\tag*{#1}", "")
_spec("substack", "s", r"\substack{#1}", "#1")
_spec("phantom hphantom vphantom", "m", "@{#1}", "#hide($#1$)")
_spec("smash", "m", r"\smash{#1}", "#box(height: 0pt, $#1$)")
_spec("hspace", "t", r"\hspace{#1}", "#h(#1)")
_spec("prescript", "mmm", r"{}_{#2}^{#1}{#3}", "attach(#3, tl: #1, bl: #2)")
for _name, _kind in {
    "mathop": "large",
    "mathrel": "relation",
    "mathbin": "binary",
    "mathord": "normal",
    "mathpunct": "punctuation",
    "mathopen": "opening",
    "mathclose": "closing",
}.items():
    _spec(_name, "m", "@{#1}", f'#math.class("{_kind}", $#1$)')

_BARE: dict[str, CmdSpec] = {
    "binom": CmdSpec("p", r"\binom{#1}{#2}", "binom(#1, #2)", split=2),
    "box": CmdSpec("p", r"\boxed{#1}", "#box(stroke: 0.5pt, inset: 3pt, $#1$)"),
    "cancel": CmdSpec("p", r"\cancel{#1}", "cancel(#1)"),
    "cfrac": CmdSpec("pp", r"\cfrac{#1}{#2}", "(#1)/(#2)"),
    "color": CmdSpec("cp", r"\textcolor{#1}{#2}", "#text(fill: #1, $#2$)"),
    "pre": CmdSpec("pp", r"{}^{#1}#2", "attach(#2, tl: #1)"),
}
_BARE_TABLES = {"align", "mat", "cases"}
_BARE_NAMES = set(_BARE) | _BARE_TABLES
_BARE_RE = re.compile(r"(?<![A-Za-z])(" + "|".join(sorted(_BARE_NAMES)) + r")(?=\s*\()")

_ENV_TYPST_MATRIX = {
    "pmatrix": "",
    "matrix": "delim: #none, ",
    "smallmatrix": "",
    "bmatrix": 'delim: "[", ',
    "Bmatrix": 'delim: "{", ',
    "vmatrix": 'delim: "|", ',
    "Vmatrix": 'delim: "‖", ',
}
_ENV_ALIGNED = {
    "aligned", "align", "align*", "alignat", "alignat*", "alignedat", "gathered", "gather",
    "gather*", "split", "flalign", "flalign*", "multline", "eqnarray", "equation", "array",
}  # fmt: skip
_ENV_WITH_ARGUMENT = {"alignedat", "alignat", "alignat*", "array", "subarray"}
_KNOWN_ENVS = set(_ENV_TYPST_MATRIX) | _ENV_ALIGNED | {"cases", "rcases", "dcases", "subarray"}
_SIZE_COMMANDS = {
    f"{base}{side}" for base in ("big", "Big", "bigg", "Bigg") for side in ("", "l", "r", "m")
}
_DELIMITER_TYPST = {
    "(": "(",
    ")": ")",
    "[": "[",
    "]": "]",
    "|": "|",
    ".": "",
    "/": "/",
    "<": "chevron.l",
    ">": "chevron.r",
    r"\{": r"\{",
    r"\}": r"\}",
    r"\|": "||",
    r"\langle": "chevron.l",
    r"\rangle": "chevron.r",
    r"\lfloor": "floor.l",
    r"\rfloor": "floor.r",
    r"\lceil": "ceil.l",
    r"\rceil": "ceil.r",
    r"\vert": "|",
    r"\Vert": "||",
    r"\lvert": "|",
    r"\rvert": "|",
    r"\lVert": "||",
    r"\rVert": "||",
    r"\backslash": "\\",
    r"\uparrow": "arrow.t",
    r"\downarrow": "arrow.b",
}

# ---------------------------------------------------------------------------------------------
# Tokenizer
# ---------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class HToken(Token):
    """Token with raw (verbatim) source arguments taken at tokenization time."""

    raws: tuple[str, ...] = ()


_TEX_RE = re.compile(r'(?<![A-Za-z])tex"((?:[^"\\]|\\.)*)"', re.S)
_OP_RE = re.compile(r'(?<![A-Za-z])op"([^"]*)"')
_NUMBER_RE = re.compile(r"[0-9]+(?:\.[0-9]+)?")
_NAME_RE = re.compile(r"\\([A-Za-z]+)")


def _raw_group(src: str, pos: int, opener: str) -> tuple[str, int] | None:
    """Balanced raw text between *opener* and its closer, skipping leading whitespace."""
    closer = {"{": "}", "(": ")", "[": "]"}[opener]
    n = len(src)
    while pos < n and src[pos].isspace():
        pos += 1
    if pos >= n or src[pos] != opener:
        return None
    depth, i = 0, pos
    while i < n:
        char = src[i]
        if char == "\\":
            i += 2
            continue
        if char == opener:
            depth += 1
        elif char == closer:
            depth -= 1
            if depth == 0:
                return src[pos + 1 : i], i + 1
        i += 1
    return None


class _Lexer:
    def __init__(self, src: str, bare: bool, diagnostics: list[str]) -> None:
        self.src = unicodedata.normalize("NFC", src)
        self.bare = bare
        self.diagnostics = diagnostics
        self.out: list[HToken] = []
        self.pos = 0

    # -- helpers ------------------------------------------------------------------------------
    def emit(self, kind: str, value: str, raws: tuple[str, ...] = ()) -> None:
        self.out.append(HToken(kind, value, raws))

    def tokens(self) -> list[HToken]:
        src, n = self.src, len(self.src)
        space = False
        while self.pos < n:
            ch = src[self.pos]
            if ch.isspace():
                space = True
                self.pos += 1
                continue
            start = len(self.out)
            if ch == '"':
                end = src.find('"', self.pos + 1)
                end = n if end == -1 else end
                self.emit("text", src[self.pos + 1 : end])
                self.pos = min(end + 1, n)
            elif ch == "\\":
                self.backslash()
            elif not self.special():
                self.ordinary()
            if space and len(self.out) > start:  # whitespace came before what was just read
                self.out[start] = replace(self.out[start], space_before=True)
                space = False
        return self.out

    # -- backslash constructs -----------------------------------------------------------------
    def backslash(self) -> None:
        src, pos = self.src, self.pos
        if src.startswith("\\\\", pos):
            self.emit("sym", "\\\\")
            self.pos += 2
            return
        match = _NAME_RE.match(src, pos)
        if not match:
            char = src[pos + 1 : pos + 2]
            if char in _ESCAPED_SYMBOLS:
                latex, typst = _ESCAPED_SYMBOLS[char]
                self.emit("sym", _register("\\" + char, "sym", latex, typst).name)
                self.pos += 2
            else:
                self.emit("other", "\\")  # a lone backslash keeps its AsciiMath meaning
                self.pos += 1
            return
        name, end = match.group(1), match.end()
        self.pos = end
        if name in ("operatorname", "tag") and src.startswith("*", end):
            name, self.pos = name + "*", end + 1
        if name in _INFIX:
            self.emit("infix", name)
        elif name in ("begin", "end"):
            self.environment(name)
        elif name in ("left", "right", "middle"):
            self.delimiter(name, name)
        elif name in _SIZE_COMMANDS:
            self.delimiter("size", name)
        elif name == "latex":
            group = _raw_group(src, self.pos, "{")
            if group is None:
                self.diagnostics.append(r"\latex needs a {...} argument")
            else:
                self.emit("raw", group[0])
                self.pos = group[1]
        elif name in _COMMANDS:
            self.command(name, "{")
        else:
            token = _symbol_token(name)
            if token is not None:
                self.out.append(token)
            else:
                self.unknown(name)

    def command(self, name: str, opener: str) -> None:
        raws: list[str] = []
        for letter in _COMMANDS[name].pattern if opener == "{" else _BARE[name].pattern:
            if letter not in "rtc":
                break
            group = _raw_group(self.src, self.pos, opener)
            if group is None:
                self.diagnostics.append(f"\\{name} is missing an argument")
                break
            raws.append(group[0])
            self.pos = group[1]
        self.emit("cmd" if opener == "{" else "bare", name, tuple(raws))

    def unknown(self, name: str) -> None:
        raws: list[str] = []
        while True:
            for opener, closer in (("{", "}"), ("[", "]")):
                group = _raw_group(self.src, self.pos, opener)
                if group is not None:
                    raws.append(opener + group[0] + closer)
                    self.pos = group[1]
                    break
            else:
                break
        self.emit("cmd", name, tuple(raws))

    def environment(self, which: str) -> None:
        group = _raw_group(self.src, self.pos, "{")
        if group is None:
            self.diagnostics.append(f"\\{which} needs an environment name")
            return
        env, self.pos = group[0].strip(), group[1]
        raws: tuple[str, ...] = ()
        if which == "begin" and env in _ENV_WITH_ARGUMENT:
            arg = _raw_group(self.src, self.pos, "{")
            if arg is not None:
                raws, self.pos = (arg[0],), arg[1]
        self.emit(which, env, raws)

    def delimiter(self, kind: str, name: str) -> None:
        src, pos = self.src, self.pos
        while pos < len(src) and src[pos].isspace():
            pos += 1
        if pos >= len(src):
            self.diagnostics.append(f"\\{name} is missing its delimiter")
            return
        if src[pos] == "\\":
            match = _NAME_RE.match(src, pos)
            delim = match.group(0) if match else src[pos : pos + 2]
        else:
            delim = src[pos]
            entry = um.lookup(delim)
            if entry is not None and entry.kind in ("l", "r", "sym"):
                delim = entry.latex
        self.pos = pos + (len(delim) if src[pos] == "\\" else 1)
        self.emit(kind, name if kind == "size" else delim, (delim,) if kind == "size" else ())

    # -- Unicode ------------------------------------------------------------------------------
    def special(self) -> bool:
        """Constructs that must be recognised before the AsciiMath names."""
        src, pos = self.src, self.pos
        match = _TEX_RE.match(src, pos)
        if match:
            self.emit("raw", match.group(1).replace('\\"', '"'))
            self.pos = match.end()
            return True
        match = _OP_RE.match(src, pos)
        if match:
            self.emit("cmd", "operatorname", (match.group(1),))
            self.pos = match.end()
            return True
        if self.bare:
            match = _BARE_RE.match(src, pos)
            if match:
                name = match.group(1)
                self.pos = match.end()
                if name in _BARE_TABLES:
                    self.emit("bare", name)
                else:
                    self.command(name, "(")
                return True
        if src.startswith("-->", pos):
            self.emit("xarrow", "->")
            self.pos += 3
            return True
        return self.accent()

    def accent(self) -> bool:
        src, pos, n = self.src, self.pos, len(self.src)
        nfd = unicodedata.normalize("NFD", src[pos])
        marks = list(nfd[1:])
        end = pos + 1
        while end < n and unicodedata.combining(src[end]):
            marks.append(src[end])
            end += 1
        if not marks or not all(m in um.ACCENTS for m in marks):
            return False
        for mark in reversed(marks):
            self.emit("cmd", um.ACCENTS[mark])
        self.pos = end
        self.char(nfd[0])
        return True

    def ordinary(self) -> None:
        src, pos, n = self.src, self.pos, len(self.src)
        ch = src[pos]
        if ord(ch) >= 0x80:
            script = um.script_of(ch)
            if script is not None:
                mark = script[0]
                run = ""
                while pos < n and (found := um.script_of(src[pos])) and found[0] == mark:
                    run += found[1]
                    pos += 1
                self.pos = pos
                self.emit("other", mark)
                if len(run) > 1:
                    self.emit("l", "(")
                    self.out.extend(_Lexer(run, False, self.diagnostics).tokens())
                    self.emit("r", ")")
                else:
                    self.out.extend(_Lexer(run, False, self.diagnostics).tokens())
                return
            fraction = um.fraction_of(ch)
            if fraction is not None:
                self.emit("frac", "/", fraction)
                self.pos += 1
                return
        number = _NUMBER_RE.match(src, pos)
        if number:
            self.emit("num", number.group(0))
            self.pos = number.end()
            return
        text_call = _TEXT_CALL_RE.match(src, pos)
        if text_call:
            self.emit("text", next(g for g in text_call.groups() if g is not None))
            self.pos = text_call.end()
            return
        if ord(ch) < 0x80:
            for name in _NAMES_BY_LENGTH:
                if src.startswith(name, pos):
                    self.emit(_TABLE[name].kind, name)
                    self.pos += len(name)
                    return
        self.pos += 1
        self.char(ch)

    def char(self, ch: str) -> None:
        entry = um.lookup(ch)
        if entry is not None and entry.kind == "id":
            self.emit("id", entry.latex)
        elif entry is not None:
            symbol = _unicode_symbol(ch)
            assert symbol is not None
            self.emit(symbol.kind, ch)
        elif ch in _TABLE:
            self.emit(_TABLE[ch].kind, ch)
        else:
            self.emit("id" if ch.isalpha() else "other", ch)


def tokenize_hybrid(
    src: str, *, bare: bool = True, diagnostics: list[str] | None = None
) -> list[HToken]:
    """Split *src* into hybrid tokens."""
    return _Lexer(src, bare, [] if diagnostics is None else diagnostics).tokens()


# ---------------------------------------------------------------------------------------------
# AST nodes
# ---------------------------------------------------------------------------------------------

_PLACEHOLDER = re.compile(r"#([o1-9])(?![A-Za-z0-9])")


_TYPST_COLORS = frozenset(
    "black gray silver white navy blue aqua teal eastern purple fuchsia maroon red orange yellow "
    "olive green lime".split()
)
_CSS_COLORS = {
    "pink": "#ffc0cb", "crimson": "#dc143c", "royalblue": "#4169e1", "seagreen": "#2e8b57",
    "brown": "#a52a2a", "gold": "#ffd700", "coral": "#ff7f50", "indigo": "#4b0082",
    "violet": "#ee82ee", "salmon": "#fa8072", "turquoise": "#40e0d0", "cyan": "#00ffff",
    "magenta": "#ff00ff", "grey": "#808080", "darkgray": "#a9a9a9", "lightgray": "#d3d3d3",
}  # fmt: skip
_HEX_COLOR = re.compile(r"#(?:[0-9A-Fa-f]{3,4}|[0-9A-Fa-f]{6}|[0-9A-Fa-f]{8})")


def _typst_color(name: str) -> str:
    """A Typst colour expression for a LaTeX colour name; anything unrecognised becomes black.

    The argument is never copied into the Typst source unchanged, so it cannot carry code.
    """
    text = name.strip()
    if text.lower() in _TYPST_COLORS:
        return text.lower()
    if text.lower() in _CSS_COLORS:
        return f'rgb("{_CSS_COLORS[text.lower()]}")'
    if _HEX_COLOR.fullmatch(text):
        return f'rgb("{text}")'
    return "black"


def _typst_string(text: str) -> str:
    return text.replace("\\", "\\\\").replace('"', '\\"')


_LENGTH = re.compile(r"\s*(-?(?:\d+\.?\d*|\.\d+))\s*(em|pt|mm|cm|in|ex)\s*")


def _typst_length(text: str) -> str:
    """A Typst length for a LaTeX one (``1em``, ``-3pt``); anything else becomes ``0pt``.

    The argument is never copied into the Typst source unchanged, so it cannot carry code.
    """
    match = _LENGTH.fullmatch(text)
    if match is None:
        return "0pt"
    number, unit = float(match.group(1)), match.group(2)
    if unit == "ex":  # Typst has no ex unit; one ex is about half an em
        number, unit = number / 2, "em"
    return f"{number:g}{unit}"


def _latex_to_typst(text: str) -> str:
    """Best-effort Typst form of opaque LaTeX (the same approximation the latex dialect uses)."""
    return '"' + _typst_string("[unsupported LaTeX: " + text + "]") + '"'


@dataclass
class Raw(Node):
    """Opaque LaTeX passed through unchanged."""

    code: str
    typst_code: str | None = None

    atomic = True

    def latex(self) -> str:
        return self.code

    def typst(self) -> str:
        return _latex_to_typst(self.code) if self.typst_code is None else self.typst_code


@dataclass
class Cmd(Node):
    """A command with arguments, rendered through LaTeX and Typst templates."""

    name: str
    latex_template: str
    typst_template: str
    args: list[Any] = field(default_factory=list)
    opt: Node | None = None

    atomic = True

    def _fill(self, template: str, lang: str) -> str:
        def sub(match: re.Match[str]) -> str:
            key = match.group(1)
            if key == "o":
                node = self.opt
                return "" if node is None else getattr(node, lang)()
            index = int(key) - 1
            if index >= len(self.args):
                return ""
            arg = self.args[index]
            before = template[: match.start()]
            if isinstance(arg, Node):
                value = getattr(arg, lang)()
                if lang == "typst" and not value and before.endswith(": "):
                    return "zws"  # an empty named argument such as `tl: ` is a Typst syntax error
                return value
            if lang == "latex":
                return arg
            if before.endswith(("fill: ", "stroke: ")):
                return _typst_color(arg)
            if before.endswith("#h("):
                return _typst_length(arg)
            return _typst_string(arg) if '"#' in template else arg

        return _PLACEHOLDER.sub(sub, template)

    def brace(self) -> tuple[str, Node] | None:
        """``("under" | "over", content)`` for ``\\underbrace`` and ``\\overbrace``."""
        if self.name in ("underbrace", "overbrace") and self.args:
            if isinstance(self.args[0], Node):
                return ("under" if self.name == "underbrace" else "over"), self.args[0]
        return None

    def latex(self) -> str:
        return self._fill(self.latex_template, "latex")

    def typst(self) -> str:
        return self._fill(self.typst_template, "typst")

    def is_tall(self) -> bool:
        return self.name in (
            "frac", "dfrac", "tfrac", "cfrac", "binom", "dbinom", "tbinom", "sqrt", "atop",
        )  # fmt: skip


@dataclass
class Infix(Node):
    r"""A TeX infix primitive (``\over``, ``\atop``, ``\choose``) before its operands are known."""

    name: str

    def latex(self) -> str:
        return "\\" + self.name

    def typst(self) -> str:
        return ""


_INFIX: dict[str, tuple[str, str, str]] = {
    "over": ("frac", r"\frac{#1}{#2}", "(#1)/(#2)"),
    "choose": ("binom", r"\binom{#1}{#2}", "binom(#1, #2)"),
    "atop": ("atop", r"{#1 \atop #2}", "vec(delim: #none, #1, #2)"),
}


@dataclass
class Stack(Node):
    r"""Rows of a substack: LaTeX keeps the row breaks, Typst separates the rows with a break."""

    rows: list[list[Node]]

    atomic = True

    def latex(self) -> str:
        return " \\\\ ".join(" ".join(c.latex() for c in row) for row in self.rows)

    def typst(self) -> str:
        return " \\ ".join(" ".join(c.typst() for c in row) for row in self.rows)


@dataclass
class Delimited(Node):
    r"""``\left X ... \right Y`` with explicit, always-stretching delimiters."""

    left: str
    inner: Seq
    right: str

    atomic = True

    def latex(self) -> str:
        return f"\\left{self.left} {self.inner.latex()} \\right{self.right}".replace("  ", " ")

    def typst(self) -> str:
        left = _DELIMITER_TYPST.get(self.left, "")
        right = _DELIMITER_TYPST.get(self.right, "")
        return f"lr({left} {self.inner.typst()} {right})".replace("( ", "(").replace(" )", ")")

    def is_tall(self) -> bool:
        return True


@dataclass
class Env(Node):
    r"""``\begin{name} ... \end{name}`` and the ``align(...)``/``mat(...)``/``cases(...)`` forms."""

    name: str
    rows: list[list[Node]]
    arg: str = ""

    atomic = True

    def latex(self) -> str:
        body = " \\\\ ".join(" & ".join(c.latex() for c in row) for row in self.rows)
        arg = "{" + self.arg + "}" if self.arg else ""
        return f"\\begin{{{self.name}}}{arg} {body} \\end{{{self.name}}}"

    def typst(self) -> str:
        if self.name in _ENV_TYPST_MATRIX or self.name in ("array", "subarray"):
            delim = _ENV_TYPST_MATRIX.get(self.name, "")
            body = "; ".join(", ".join(c.typst() for c in row) for row in self.rows)
            return f"mat({delim}{body})"
        if self.name in ("cases", "dcases", "rcases"):
            rows = (" quad ".join(c.typst() for c in row) for row in self.rows)
            return "cases(" + ", ".join(rows) + ")"
        return " \\ ".join(" & ".join(c.typst() for c in row) for row in self.rows)

    def is_tall(self) -> bool:
        return True


# ---------------------------------------------------------------------------------------------
# Parser
# ---------------------------------------------------------------------------------------------

_ROW_BREAK = ("sym", "\\\\")


class HybridParser(Parser):
    """AsciiMath parser extended with LaTeX commands, environments and Unicode symbols."""

    def __init__(self, tokens: list[HToken], diagnostics: list[str]) -> None:
        self.tokens = list(tokens)
        self.pos = 0
        self.diagnostics = diagnostics

    def lookup(self, name: str) -> Symbol:  # type: ignore[override]
        return _EXTRA.get(name) or _TABLE[name]

    def _starts_argument(self, nxt: Token) -> bool:
        if super()._starts_argument(nxt) or nxt.kind in ("cmd", "bare", "left", "raw", "frac"):
            return True
        return nxt.kind == "sym" and self.lookup(nxt.value).latex in _GREEK_LATEX

    def sub(self, tokens: list[HToken]) -> Node:
        return HybridParser(tokens, self.diagnostics).parse()

    # -- groups -------------------------------------------------------------------------------
    def _group(self, opener: str, closer: str) -> list[HToken] | None:
        """Tokens between the next *opener* and its matching *closer*, or None if absent."""
        tok = self.peek()
        if tok is None or tok.kind != "l" or tok.value != opener:
            return None
        self.pop()
        depth, out = 1, []
        while (tok := self.peek()) is not None:
            if tok.kind == "l" and tok.value == opener:
                depth += 1
            elif tok.kind == "r" and tok.value == closer:
                depth -= 1
                if depth == 0:
                    self.pop()
                    return out
            out.append(self.pop())  # type: ignore[arg-type]
        self.diagnostics.append(f"unterminated {opener!r} group")
        return out

    def _math_arg(self, opener: str, closer: str) -> Node:
        group = self._group(opener, closer)
        if group is not None:
            return self.sub(group)
        if self.peek() is None or self.peek().kind in {"r", "end", "right"}:
            self.diagnostics.append("missing required math argument")
            return Seq([])
        simple = self.parse_simple()
        return simple

    def _optional(self) -> Node | None:
        group = self._group("[", "]")
        return None if group is None else self.sub(group)

    # -- dispatch -----------------------------------------------------------------------------
    def parse_simple(self) -> Node:
        tok = self.peek()
        if tok is None:
            return Seq([])
        handler = getattr(self, "_h_" + tok.kind, None)
        if handler is not None:
            self.pop()
            return handler(tok)
        if tok.kind == "l" and tok.value == "{":
            after = self.tokens[self.pos + 1 : self.pos + 2]
            if after and after[0].kind == "r" and after[0].value == "}":
                self.pos += 2
                return Raw("{}", "zws")
        if tok.kind == "lr" and not self._has_closing_bar(tok.value):
            self.pop()
            return Leaf("sym", tok.value, self.lookup(tok.value))
        return super().parse_simple()

    def _has_closing_bar(self, value: str) -> bool:
        """Whether a ``|`` opened here is closed before the enclosing group ends."""
        depth = 0
        for tok in self.tokens[self.pos + 1 :]:
            if tok.kind == "l":
                depth += 1
            elif tok.kind == "r":
                depth -= 1
                if depth < 0:
                    return False
            elif tok.kind == "lr" and tok.value == value and depth == 0:
                return True
        return False

    def parse_intermediate(self) -> Node:
        node = super().parse_intermediate()
        tok = self.peek()
        if (
            tok is not None
            and tok.kind == "other"
            and tok.value in ("^", "_")
            and getattr(node, "sup" if tok.value == "^" else "sub", None) is not None
        ):
            kind = "super" if tok.value == "^" else "sub"
            self.diagnostics.append(f"conflicting {kind}scripts; group them explicitly")
        return node

    # -- infix primitives ---------------------------------------------------------------------
    _OPERAND_KINDS = Parser._OPERAND_KINDS | {"cmd", "bare", "raw", "frac", "left", "begin"}
    _DELIMITED_KINDS = Parser._DELIMITED_KINDS | {"left"}

    def parse_seq(
        self,
        in_group: bool = False,
        lr_close: str | None = None,
        stop: Callable[[Token], bool] | None = None,
    ) -> Seq:
        seq = super().parse_seq(in_group, lr_close, stop)
        seq.items = self._resolve_infix(seq.items)
        return seq

    def _resolve_infix(self, items: list[Node]) -> list[Node]:
        r"""Turn ``a \over b`` into one node: the first infix splits the whole group, as in TeX."""
        at = next((i for i, item in enumerate(items) if isinstance(item, Infix)), None)
        if at is None:
            return items
        marker = items[at]
        assert isinstance(marker, Infix)
        right = items[at + 1 :]
        if any(isinstance(item, Infix) for item in right):
            self.diagnostics.append(f"ambiguous \\{marker.name}: group the operands explicitly")
            right = [item for item in right if not isinstance(item, Infix)]
        name, latex, typst = _INFIX[marker.name]
        return [Cmd(name, latex, typst, [Seq(items[:at]), Seq(right)])]

    # -- handlers -----------------------------------------------------------------------------
    def _h_infix(self, tok: Token) -> Node:
        return Infix(tok.value)

    def _h_raw(self, tok: Token) -> Node:
        self.diagnostics.append("opaque LaTeX has no exact Typst form; a best-effort one is used")
        return Raw(tok.value)

    def _h_frac(self, tok: HToken) -> Node:  # type: ignore[override]
        return Frac(Leaf("num", tok.raws[0]), Leaf("num", tok.raws[1]))

    def _h_end(self, tok: Token) -> Node:
        self.diagnostics.append(f"\\end{{{tok.value}}} without a matching \\begin")
        return Seq([])

    def _h_right(self, tok: Token) -> Node:
        self.diagnostics.append(r"\right without a matching \left")
        return Raw("\\right" + tok.value, "")

    def _h_middle(self, tok: Token) -> Node:
        return Raw("\\middle" + tok.value, _DELIMITER_TYPST.get(tok.value, ""))

    def _h_size(self, tok: HToken) -> Node:  # type: ignore[override]
        delim = tok.raws[0]
        return Raw(f"\\{tok.value}{delim}", _DELIMITER_TYPST.get(delim, ""))

    def _h_left(self, tok: Token) -> Node:
        items = self.parse_seq(stop=lambda nxt: nxt.kind == "right").items
        right = "."
        nxt = self.peek()
        if nxt is not None and nxt.kind == "right":
            right = self.pop().value  # type: ignore[union-attr]
        else:
            self.diagnostics.append(r"\left without a matching \right")
        return Delimited(tok.value, Seq(items), right)

    def _h_xarrow(self, tok: Token) -> Node:
        above = self._optional()
        below = self._optional() if above is not None else None
        if above is None:
            return Leaf(
                "sym",
                "\\longrightarrow",
                _register("\\longrightarrow", "sym", "\\longrightarrow", "arrow.r.long"),
            )
        spec = _COMMANDS["xrightarrow"]
        if below is None:
            return Cmd("xrightarrow", spec.latex0 or "", spec.typst0 or "", [above])
        return Cmd("xrightarrow", spec.latex, spec.typst, [above], below)

    def _h_cmd(self, tok: HToken) -> Node:  # type: ignore[override]
        name = tok.value
        if tok.kind == "cmd" and name in _COMMANDS:
            return self._build(name, _COMMANDS[name], tok.raws, "{", "}")
        self.diagnostics.append(f"unknown LaTeX command \\{name}")
        return Raw("\\" + name + "".join(tok.raws))

    def _h_bare(self, tok: HToken) -> Node:  # type: ignore[override]
        name = tok.value
        if name in _BARE_TABLES:
            return self._table_call(name)
        return self._build(name, _BARE[name], tok.raws, "(", ")")

    def _build(
        self, name: str, spec: CmdSpec, raws: tuple[str, ...], opener: str, closer: str
    ) -> Node:
        pending = list(raws)
        args: list[Any] = []
        opt: Node | None = None
        for letter in spec.pattern:
            if letter in "rtc":
                args.append(pending.pop(0) if pending else "")
            elif letter == "o":
                opt = self._optional()
            elif letter == "s":
                rows = self._rows(
                    self._group("{", "}") or [], rows_on=(), cells_on="\x00", brackets=False
                )
                args.append(Stack(rows))
            elif letter in "mp":
                if spec.split and letter == "p":
                    group = self._group("(", ")") or []
                    args.extend(self.sub(part) for part in _split_commas(group, spec.split))
                else:
                    args.append(
                        self._math_arg(
                            opener if letter == "m" else "(", closer if letter == "m" else ")"
                        )
                    )
        latex, typst = spec.latex, spec.typst
        if opt is None and "o" in spec.pattern:
            latex, typst = spec.latex0 or latex, spec.typst0 or typst
        blackboard = {"C": "CC", "N": "NN", "Q": "QQ", "R": "RR", "Z": "ZZ"}
        if (
            name == "mathbb"
            and len(args) == 1
            and isinstance(args[0], Leaf)
            and args[0].value in blackboard
        ):
            letter = args[0].value
            key = "\\mathbb{" + letter + "}"
            symbol = _register(key, "sym", key, blackboard[letter])
            return Leaf("sym", symbol.name, symbol)
        return Cmd(name, latex, typst, args, opt)

    def _h_begin(self, tok: HToken) -> Node:  # type: ignore[override]
        names, body = [tok.value], []
        while (nxt := self.peek()) is not None:
            if nxt.kind == "begin":
                names.append(nxt.value)
            elif nxt.kind == "end":
                expected = names.pop()
                if nxt.value != expected:
                    self.diagnostics.append(
                        f"mismatched environment: expected {expected!r}, got {nxt.value!r}"
                    )
                if not names:
                    self.pop()
                    break
            body.append(self.pop())  # type: ignore[arg-type]
        else:
            self.diagnostics.append(f"\\begin{{{tok.value}}} is never closed")
        if tok.value not in _KNOWN_ENVS:
            self.diagnostics.append(f"unknown environment {tok.value!r}")
        rows = self._rows(body, rows_on=(), cells_on="&", brackets=True)
        return Env(tok.value, rows, tok.raws[0] if tok.raws else "")

    def _table_call(self, name: str) -> Node:
        group = self._group("(", ")")
        if group is None:
            self.diagnostics.append(f"{name}(...) needs a parenthesised body")
            return Seq([])
        if name == "mat":
            return Env("pmatrix", self._rows(group, rows_on=(";",), cells_on=","))
        if name == "cases":
            return Env("cases", self._rows(group, rows_on=(",", ";"), cells_on="&"))
        return Env("aligned", self._rows(group, rows_on=(";",), cells_on="&"))

    def _rows(
        self,
        tokens: list[HToken],
        *,
        rows_on: tuple[str, ...],
        cells_on: str,
        brackets: bool = True,
    ) -> list[list[Node]]:
        rows: list[list[list[HToken]]] = [[[]]]
        depth = nest = 0
        for tok in tokens:
            if tok.kind == "begin":
                nest += 1
            elif tok.kind == "end":
                nest -= 1
            elif brackets and tok.kind == "l":
                depth += 1
            elif brackets and tok.kind == "r":
                depth -= 1
            if nest == 0 and depth <= 0:
                if (tok.kind, tok.value) == _ROW_BREAK or (
                    tok.kind == "other" and tok.value in rows_on
                ):
                    rows.append([[]])
                    continue
                if tok.kind == "other" and tok.value == cells_on:
                    rows[-1].append([])
                    continue
            rows[-1][-1].append(tok)
        parsed = [[self.sub(cell) for cell in row] for row in rows]
        if len(parsed) > 1 and all(not c.latex() for c in parsed[-1]):
            parsed.pop()
        return parsed


def _split_commas(tokens: list[HToken], parts: int) -> list[list[HToken]]:
    out: list[list[HToken]] = [[]]
    depth = 0
    for tok in tokens:
        if tok.kind == "l":
            depth += 1
        elif tok.kind == "r":
            depth -= 1
        if depth == 0 and tok.kind == "other" and tok.value == "," and len(out) < parts:
            out.append([])
        else:
            out[-1].append(tok)
    while len(out) < parts:
        out.append([])
    return out


# ---------------------------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------------------------


def parse_hybrid(src: str, *, bare: bool = True) -> tuple[Node, list[str]]:
    """Parse hybrid *src*; return the AST and the list of diagnostics."""
    diagnostics: list[str] = []
    if len(src) > MAX_SOURCE_LENGTH:
        return Raw(src), [f"math input exceeds {MAX_SOURCE_LENGTH} characters"]
    tokens = tokenize_hybrid(src, bare=bare, diagnostics=diagnostics)
    if len(tokens) > MAX_TOKENS:
        return Raw(src), [f"math input exceeds {MAX_TOKENS} tokens"]
    depth = 0
    for token in tokens:
        if token.kind in {"l", "left", "begin"}:
            depth += 1
            if depth > MAX_NESTING:
                return Raw(src), [f"math nesting exceeds {MAX_NESTING} levels"]
        elif token.kind in {"r", "right", "end"}:
            depth = max(0, depth - 1)
    try:
        return HybridParser(tokens, diagnostics).parse(), diagnostics
    except RecursionError:
        return Raw(src), [*diagnostics, "math expression exceeds recursion limit"]


def hybrid_to_latex(src: str, *, bare: bool = True, styles: SymbolStyles | None = None) -> str:
    """Translate hybrid *src* to LaTeX math."""
    return interpret_hybrid(src, bare=bare, styles=styles)["latex"]


def hybrid_to_typst(src: str, *, bare: bool = True, styles: SymbolStyles | None = None) -> str:
    """Translate hybrid *src* to Typst math."""
    return interpret_hybrid(src, bare=bare, styles=styles)["typst"]


def interpret_hybrid(
    src: str, *, bare: bool = True, styles: SymbolStyles | None = None
) -> dict[str, Any]:
    """Interpret *src* and return the metadata dict used by MathMark math tokens.

    *styles* (see `mathmark.plugins.math.styles`) draws chosen symbols bold, upright or as
    vectors; it is applied to the parsed tree, so the grammar is unaffected.
    """
    source = src.strip()
    ast, diagnostics = parse_hybrid(source, bare=bare)
    try:
        if styles:
            ast = styles.apply(ast)
        latex = _normalize_spacing(ast.latex())
        typst = _normalize_spacing(ast.typst())
        ast_data = ast.to_dict()
    except RecursionError:
        diagnostics.append("math serialization exceeds recursion limit")
        ast = Raw(source)
        latex, typst, ast_data = ast.latex(), ast.typst(), ast.to_dict()
    return {
        "source": source,
        "normalized": latex,
        "latex": latex,
        "typst": typst,
        "dialect": "hybrid",
        "ast": ast_data,
        "diagnostics": list(dict.fromkeys(diagnostics)),
        "conversion_status": "unsupported" if diagnostics else "supported",
        "diagnostic_details": [
            {
                "code": "math.parse",
                "severity": "warning",
                "message": message,
                "start": 0,
                "end": len(source),
            }
            for message in dict.fromkeys(diagnostics)
        ],
    }
