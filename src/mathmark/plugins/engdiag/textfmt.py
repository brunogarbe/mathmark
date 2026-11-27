"""Labels for EngDiag: a small, safe subset of LaTeX math, typeset with Unicode.

``$v_{out}$``, ``$\\omega_n$``, ``$f_c = 1/(2\\pi RC)$`` and ``$\\frac{K}{s+1}$`` become text runs
with subscripts, superscripts and italics. No TeX runs and nothing is evaluated. Text outside
``$...$`` is literal. The same label goes to SVG (``<tspan>``), HTML, plain text and TikZ.
"""

from __future__ import annotations

import html as _html
import re
import unicodedata
from dataclasses import dataclass


@dataclass(frozen=True)
class Run:
    """A piece of a label: ``pos`` is ``""``, ``"sub"`` or ``"sup"``."""

    text: str
    pos: str = ""
    italic: bool = False


_SYMBOLS = {
    "cdot": "·",
    "times": "×",
    "div": "÷",
    "pm": "±",
    "mp": "∓",
    "infty": "∞",
    "partial": "∂",
    "nabla": "∇",
    "approx": "≈",
    "neq": "≠",
    "ne": "≠",
    "leq": "≤",
    "le": "≤",
    "geq": "≥",
    "ge": "≥",
    "to": "→",
    "rightarrow": "→",
    "leftarrow": "←",
    "leftrightarrow": "↔",
    "Rightarrow": "⇒",
    "Leftarrow": "⇐",
    "uparrow": "↑",
    "downarrow": "↓",
    "circ": "°",
    "degree": "°",
    "angle": "∠",
    "sum": "∑",
    "prod": "∏",
    "int": "∫",
    "sqrt": "√",
    "ldots": "…",
    "dots": "…",
    "cdots": "⋯",
    "ell": "ℓ",
    "hbar": "ℏ",
    "prime": "′",
    "propto": "∝",
    "perp": "⊥",
    "parallel": "∥",
    "sim": "∼",
    "equiv": "≡",
    "star": "⋆",
    "ast": "∗",
    "bullet": "•",
    "oplus": "⊕",
    "otimes": "⊗",
    "neg": "¬",
    "land": "∧",
    "lor": "∨",
    "in": "∈",
    "Re": "ℜ",
    "Im": "ℑ",
}
_FUNCTIONS = {
    "sin",
    "cos",
    "tan",
    "cot",
    "sec",
    "csc",
    "sinh",
    "cosh",
    "tanh",
    "arcsin",
    "arccos",
    "arctan",
    "log",
    "ln",
    "exp",
    "min",
    "max",
    "lim",
    "det",
    "arg",
    "dB",
    "Hz",
}
_SPACES = {",": " ", ";": " ", ":": " ", "!": "", " ": " ", "quad": " "}
_ACCENTS = {
    "hat": "̂",
    "bar": "̄",
    "overline": "̄",
    "vec": "⃗",
    "dot": "̇",
    "ddot": "̈",
    "tilde": "̃",
}
_GREEK_VARIANTS = {
    "varepsilon": "ε",
    "epsilon": "ε",
    "varphi": "φ",
    "phi": "φ",
    "vartheta": "ϑ",
    "varrho": "ρ",
    "varsigma": "ς",
    "varpi": "ϖ",
}
_TEXTLIKE = {"mathrm", "text", "textrm", "operatorname", "mathbf", "textbf", "mathit"}
_SUB_DIGITS = str.maketrans("0123456789+-=()", "₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎")
_SUP_DIGITS = str.maketrans("0123456789+-=()n", "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾ⁿ")


def _greek(name: str) -> str | None:
    if name in _GREEK_VARIANTS:
        return _GREEK_VARIANTS[name]
    kind = "CAPITAL" if name[:1].isupper() else "SMALL"
    try:
        return unicodedata.lookup(f"GREEK {kind} LETTER {name.upper()}")
    except KeyError:
        return None


def _command(name: str) -> str | None:
    """The character a LaTeX command stands for (``None`` when it is not a symbol)."""
    return _SYMBOLS.get(name) or _greek(name)


class _Math:
    """Recursive-descent reader for the supported math subset."""

    def __init__(self, source: str) -> None:
        self.s = source
        self.runs: list[Run] = []

    def emit(self, text: str, pos: str, upright: bool) -> None:
        for ch in text:
            latin = unicodedata.name(ch, "").startswith("LATIN")
            italic = not upright and ch.isalpha() and (ch.islower() or latin)
            self.runs.append(Run(ch, pos, italic))

    def group(self, i: int) -> tuple[str, int]:
        """Text of the braced group starting at ``s[i] == '{'`` and the index after it."""
        depth, j = 0, i
        while j < len(self.s):
            if self.s[j] == "\\":
                j += 2
                continue
            if self.s[j] == "{":
                depth += 1
            elif self.s[j] == "}":
                depth -= 1
                if depth == 0:
                    return self.s[i + 1 : j], j + 1
            j += 1
        return self.s[i + 1 :], len(self.s)

    def argument(self, i: int) -> tuple[str, int]:
        """The next atom: a braced group, a command with its name, or a single character."""
        while i < len(self.s) and self.s[i] == " ":
            i += 1
        if i >= len(self.s):
            return "", i
        if self.s[i] == "{":
            return self.group(i)
        if self.s[i] == "\\":
            m = re.match(r"\\([A-Za-z]+|.)", self.s[i:])
            assert m
            return m.group(0), i + len(m.group(0))
        return self.s[i], i + 1

    def parse(self, s: str, pos: str = "", upright: bool = False) -> None:
        saved = self.s
        self.s = s
        i = 0
        while i < len(s):
            ch = s[i]
            if ch in "_^":
                arg, i = self.argument(i + 1)
                new = pos or ("sub" if ch == "_" else "sup")
                self.parse(arg, new, upright)
                self.s = s
            elif ch == "{":
                inner, i = self.group(i)
                self.parse(inner, pos, upright)
                self.s = s
            elif ch == "\\":
                i = self.command(s, i, pos, upright)
            elif ch in " \t\n":
                i += 1
            elif ch in "+-" and not pos and self.runs and self.runs[-1].text[-1:] not in "( {":
                self.runs.append(Run(f" {'−' if ch == '-' else '+'} ", pos, False))  # binary
                i += 1
            elif ch == "-":
                self.runs.append(Run("−", pos, False))
                i += 1
            elif ch in "=<>" and not pos:
                self.runs.append(Run(f" {ch} ", pos, False))
                i += 1
            elif ch == "'":
                self.runs.append(Run("′", pos, False))
                i += 1
            else:
                self.emit(ch, pos, upright)
                i += 1
        self.s = saved

    def command(self, s: str, i: int, pos: str, upright: bool) -> int:
        m = re.match(r"\\([A-Za-z]+|.)", s[i:], re.DOTALL)
        assert m
        name = m.group(1)
        i += len(m.group(0))
        if name in _SPACES:
            self.runs.append(Run(_SPACES[name], pos, False))
        elif name in ("left", "right", "big", "Big", "bigl", "bigr", "displaystyle"):
            if name in ("left", "right") and i < len(s) and s[i] == ".":
                i += 1  # \left. is an invisible delimiter
        elif name == "frac":
            self.s = s
            num, i = self.argument(i)
            den, i = self.argument(i)
            for text, tail in ((num, "/"), (den, "")):
                inner = _Math(text)
                inner.parse(text, pos, upright)
                wrap = len("".join(r.text for r in inner.runs)) > 1
                if wrap:
                    self.runs.append(Run("(", pos, False))
                self.runs.extend(inner.runs)
                if wrap:
                    self.runs.append(Run(")", pos, False))
                if tail:
                    self.runs.append(Run(tail, pos, False))
        elif name == "sqrt":
            arg, i = self.argument(i)
            self.runs.append(Run("√", pos, False))
            inner = _Math(arg)
            inner.parse(arg, pos, upright)
            if len(inner.runs) > 1:
                self.runs.append(Run("(", pos, False))
                self.runs.extend(inner.runs)
                self.runs.append(Run(")", pos, False))
            else:
                self.runs.extend(inner.runs)
        elif name in _ACCENTS:
            arg, i = self.argument(i)
            inner = _Math(arg)
            inner.parse(arg, pos, upright)
            for r in inner.runs[:-1]:
                self.runs.append(r)
            if inner.runs:
                last = inner.runs[-1]
                self.runs.append(Run(last.text + _ACCENTS[name], last.pos, last.italic))
        elif name in _TEXTLIKE:
            arg, i = self.argument(i)
            self.parse(arg, pos, True)
            self.s = s
        elif name in _FUNCTIONS:
            self.runs.append(Run(name, pos, False))
        elif (char := _command(name)) is not None:
            italic = (not upright) and name[:1].islower() and name in _greek_names()
            self.runs.append(Run(char, pos, italic))
        elif len(name) == 1:
            self.runs.append(Run(name, pos, False))  # \% \{ \& \$ ...
        else:
            self.runs.append(Run(name, pos, False))  # unknown command: show its name
        return i


_GREEK_NAMES: set[str] | None = None


def _greek_names() -> set[str]:
    global _GREEK_NAMES
    if _GREEK_NAMES is None:
        names = "alpha beta gamma delta epsilon zeta eta theta iota kappa lambda mu nu xi omicron "
        names += "pi rho sigma tau upsilon phi chi psi omega"
        _GREEK_NAMES = set(names.split()) | set(_GREEK_VARIANTS)
    return _GREEK_NAMES


def _merge(runs: list[Run]) -> list[Run]:
    out: list[Run] = []
    for run in runs:
        if out and out[-1].pos == run.pos and out[-1].italic == run.italic:
            out[-1] = Run(out[-1].text + run.text, run.pos, run.italic)
        else:
            out.append(run)
    return out


_MATH_SPLIT = re.compile(r"(?<!\\)\$((?:[^$\\]|\\.)*)\$")


def parse_rich(text: str) -> list[Run]:
    """Split a label into styled runs. ``$...$`` is math; the rest is literal text."""
    text = str(text)
    runs: list[Run] = []
    last = 0
    for m in _MATH_SPLIT.finditer(text):
        if m.start() > last:
            runs.append(Run(text[last : m.start()].replace("\\$", "$")))
        math = _Math(m.group(1))
        math.parse(m.group(1))
        runs.extend(math.runs)
        last = m.end()
    if last < len(text):
        runs.append(Run(text[last:].replace("\\$", "$")))
    return _merge([r for r in runs if r.text])


def plain(text: str) -> str:
    """The label as plain text (``v_out``, ``x²``): for text output and accessibility."""
    out: list[str] = []
    for run in parse_rich(text):
        if run.pos == "sub":
            small = run.text.translate(_SUB_DIGITS)
            out.append(small if all(c in "₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎" for c in small) else "_" + run.text)
        elif run.pos == "sup":
            small = run.text.translate(_SUP_DIGITS)
            out.append(small if all(c in "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾ⁿ" for c in small) else "^" + run.text)
        else:
            out.append(run.text)
    return "".join(out)


def to_html(text: str) -> str:
    """The label as safe HTML with ``<i>``, ``<sub>`` and ``<sup>``."""
    out: list[str] = []
    for run in parse_rich(text):
        piece = _html.escape(run.text)
        if run.italic:
            piece = f"<i>{piece}</i>"
        if run.pos:
            piece = f"<{run.pos}>{piece}</{run.pos}>"
        out.append(piece)
    return "".join(out)


def text_width(text: str, size: float) -> float:
    """Approximate width of a label in pixels at font *size* (no font metrics are available)."""
    total = 0.0
    for run in parse_rich(text):
        scale = 0.7 if run.pos else 1.0
        for ch in run.text:
            if ch in "iljt.,;:'|!()[] ":
                w = 0.32
            elif ch in "mwMW@%":
                w = 0.86
            elif ch.isupper():
                w = 0.68
            elif ch.isdigit():
                w = 0.56
            elif ord(ch) > 0x2000:
                w = 0.7
            else:
                w = 0.54
            total += w * size * scale
    return total


_TEX_SPECIAL = {
    "\\": r"\textbackslash{}",
    "&": r"\&",
    "%": r"\%",
    "#": r"\#",
    "_": r"\_",
    "{": r"\{",
    "}": r"\}",
    "~": r"\textasciitilde{}",
    "^": r"\textasciicircum{}",
    "$": r"\$",
}
#: Characters outside Latin-1 (and a few inside it) as math macros.
_TEX_MACROS = {
    "Ω": r"\Omega",
    "µ": r"\mu",
    "μ": r"\mu",
    "°": r"^\circ",
    "±": r"\pm",
    "∓": r"\mp",
    "−": "-",
    "×": r"\times",
    "÷": r"\div",
    "·": r"\cdot",
    "⋅": r"\cdot",
    "∠": r"\angle",
    "≤": r"\leq",
    "≥": r"\geq",
    "≈": r"\approx",
    "≠": r"\neq",
    "≡": r"\equiv",
    "∼": r"\sim",
    "→": r"\rightarrow",
    "←": r"\leftarrow",
    "↔": r"\leftrightarrow",
    "⇒": r"\Rightarrow",
    "∞": r"\infty",
    "√": r"\surd",
    "′": "'",
    "″": "''",
    "∂": r"\partial",
    "∇": r"\nabla",
    "∑": r"\sum",
    "∏": r"\prod",
    "∫": r"\int",
    "…": r"\ldots",
    "ℓ": r"\ell",
    "ℏ": r"\hbar",
    "∝": r"\propto",
    "⊥": r"\perp",
    "∥": r"\parallel",
    "∈": r"\in",
    "\u2009": r"\,",
    "⁻": "^{-}",
    "ⁿ": "^{n}",
}
_TEX_GREEK_VARIANTS = {
    "ϑ": r"\vartheta",
    "ϕ": r"\phi",
    "ϖ": r"\varpi",
    "ϱ": r"\varrho",
    "ς": r"\varsigma",
    "ϵ": r"\epsilon",
    "ε": r"\varepsilon",
    "φ": r"\varphi",
}
_TEX_LATIN_CAPITALS = {
    "ALPHA": "A",
    "BETA": "B",
    "EPSILON": "E",
    "ZETA": "Z",
    "ETA": "H",
    "IOTA": "I",
    "KAPPA": "K",
    "MU": "M",
    "NU": "N",
    "OMICRON": "O",
    "RHO": "P",
    "TAU": "T",
    "CHI": "X",
}


def _tex_macro(c: str) -> str | None:
    """A math macro for *c* (a symbol, a sub/superscript digit or a Greek letter), else ``None``."""
    if c in _TEX_MACROS:
        return _TEX_MACROS[c]
    if c in _TEX_GREEK_VARIANTS:
        return _TEX_GREEK_VARIANTS[c]
    if c in "₀₁₂₃₄₅₆₇₈₉":
        return "_{" + str("₀₁₂₃₄₅₆₇₈₉".index(c)) + "}"
    if c in "⁰⁴⁵⁶⁷⁸⁹":
        return "^{" + str("⁰¹²³⁴⁵⁶⁷⁸⁹".index(c)) + "}"
    m = re.fullmatch(r"GREEK (SMALL|CAPITAL) LETTER (\w+)", unicodedata.name(c, ""))
    if m:
        name = m.group(2)
        if m.group(1) == "CAPITAL":
            return _TEX_LATIN_CAPITALS.get(name) or "\\" + name.capitalize()
        return "o" if name == "OMICRON" else "\\" + name.lower()
    return None


def tex(text: str) -> str:
    """The label as LaTeX: math segments pass through, the rest is escaped."""
    out: list[str] = []
    text = str(text)
    last = 0
    for m in _MATH_SPLIT.finditer(text):
        out.append(_tex_text(text[last : m.start()]))
        out.append("$" + _tex_math(m.group(1)) + "$")
        last = m.end()
    out.append(_tex_text(text[last:]))
    return "".join(out)


def _tex_math(source: str) -> str:
    """The source of a math segment with any non-ASCII symbol turned into a macro."""
    out: list[str] = []
    for c in source:
        macro = _tex_macro(c) if ord(c) > 127 else None
        out.append((macro + " " if macro and macro[-1:].isalpha() else macro) if macro else c)
    return "".join(out)


def _tex_text(text: str) -> str:
    out: list[str] = []
    for c in text.replace("\\$", "$"):
        if c in _TEX_SPECIAL:
            out.append(_TEX_SPECIAL[c])
        elif ord(c) < 128:
            out.append(c)
        elif (macro := _tex_macro(c)) is not None:
            out.append(f"${macro}$")
        else:
            out.append(c if ord(c) < 256 else "?")  # Latin-1 is fine with utf8 input
    return "".join(out)
