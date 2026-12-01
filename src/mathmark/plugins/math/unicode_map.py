"""Unicode math characters mapped to LaTeX and Typst, for the ``hybrid`` math dialect.

The table has three parts:

* a curated list of symbols, operators, relations, arrows and brackets (``_CURATED``);
* rules derived from the Unicode database (``unicodedata``) for Greek letters, the letter-like
  alphabets (blackboard bold, script, black-letter) and the Mathematical Alphanumeric block;
* helpers for super/subscript characters, vulgar fractions and combining accents.

Only canonical (NFC) normalisation is ever applied. Compatibility normalisation would erase the
distinction between ``A``, ``𝐀``, ``𝒜`` and ``𝔸``.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

__all__ = [
    "ACCENTS",
    "UEntry",
    "fraction_of",
    "has_unicode_math",
    "latex_aliases",
    "lookup",
    "script_of",
]


@dataclass(frozen=True)
class UEntry:
    """A Unicode character's math meaning; *kind* is sym | op | l | r | lr | u | id."""

    kind: str
    latex: str
    typst: str


# char  kind  latex  typst
_CURATED = r"""
≤ sym \leq lt.eq
≥ sym \geq gt.eq
≠ sym \neq eq.not
≡ sym \equiv equiv
≢ sym \not\equiv equiv.not
≈ sym \approx approx
≅ sym \cong tilde.equiv
∼ sym \sim tilde.op
≃ sym \simeq tilde.eq
∝ sym \propto prop
≪ sym \ll lt.double
≫ sym \gg gt.double
⋘ sym \lll lt.triple
⋙ sym \ggg gt.triple
≺ sym \prec prec
≻ sym \succ succ
⪯ sym \preceq prec.eq
⪰ sym \succeq succ.eq
∈ sym \in in
∉ sym \notin in.not
∋ sym \ni in.rev
⊂ sym \subset subset
⊃ sym \supset supset
⊆ sym \subseteq subset.eq
⊇ sym \supseteq supset.eq
⊄ sym \not\subset subset.not
⊈ sym \nsubseteq subset.eq.not
⊏ sym \sqsubset subset.sq
⊑ sym \sqsubseteq subset.eq.sq
∣ sym \mid divides
∤ sym \nmid divides.not
∥ sym \parallel parallel
⊥ sym \perp bot
⊤ sym \top top
⊢ sym \vdash tack.r
⊣ sym \dashv tack.l
⊨ sym \models models
± sym \pm plus.minus
∓ sym \mp minus.plus
× sym \times times
÷ sym \div div
⋅ sym \cdot dot.op
· sym \cdot dot.op
∗ sym \ast ast.op
∘ sym \circ compose
∙ sym \bullet bullet
• sym \bullet bullet
∧ sym \wedge and
∨ sym \vee or
∩ sym \cap sect
∪ sym \cup union
⊕ sym \oplus plus.circle
⊖ sym \ominus minus.circle
⊗ sym \otimes times.circle
⊘ sym \oslash ⊘
⊙ sym \odot dot.circle
∖ sym \setminus without
⊎ sym \uplus union.plus
⊓ sym \sqcap inter.sq
⊔ sym \sqcup union.sq
⋆ sym \star star.op
† sym \dagger dagger
‡ sym \ddagger dagger.double
∞ sym \infty infinity
∂ sym \partial partial
∇ sym \nabla nabla
∅ sym \emptyset emptyset
∀ sym \forall forall
∃ sym \exists exists
∄ sym \nexists exists.not
¬ sym \neg not
ℏ sym \hbar planck.reduce
ℓ sym \ell ell
℘ sym \wp ℘
ℵ sym \aleph aleph
ℶ sym \beth beth
ℜ sym \Re Re
ℑ sym \Im Im
∠ sym \angle angle
∴ sym \therefore therefore
∵ sym \because because
… sym \ldots dots.h
⋯ sym \cdots dots.h.c
⋮ sym \vdots dots.v
⋱ sym \ddots dots.down
′ sym \prime prime
″ sym \prime\prime prime.double
° sym \degree degree
§ sym \S section
¶ sym \P pilcrow
✓ sym \checkmark checkmark
♭ sym \flat flat
♮ sym \natural natural
♯ sym \sharp sharp
△ sym \triangle triangle.stroked.t
□ sym \square square.stroked
◇ sym \diamond diamond.stroked
→ sym \to arrow.r
← sym \leftarrow arrow.l
↔ sym \leftrightarrow arrow.l.r
↑ sym \uparrow arrow.t
↓ sym \downarrow arrow.b
↕ sym \updownarrow arrow.t.b
⇒ sym \Rightarrow arrow.r.double
⇐ sym \Leftarrow arrow.l.double
⇔ sym \Leftrightarrow arrow.l.r.double
⇑ sym \Uparrow arrow.t.double
⇓ sym \Downarrow arrow.b.double
↦ sym \mapsto arrow.r.bar
↪ sym \hookrightarrow arrow.r.hook
↠ sym \twoheadrightarrow arrow.r.twohead
⟶ sym \longrightarrow arrow.r.long
⟵ sym \longleftarrow arrow.l.long
⟷ sym \longleftrightarrow arrow.l.r.long
⟹ sym \Longrightarrow arrow.r.double.long
⟸ sym \Longleftarrow arrow.l.double.long
⟺ sym \Longleftrightarrow arrow.l.r.double.long
⟼ sym \longmapsto arrow.r.long.bar
⇀ sym \rightharpoonup harpoon.rt
⇌ sym \rightleftharpoons harpoons.rtlb
↗ sym \nearrow arrow.tr
↘ sym \searrow arrow.br
↝ sym \rightsquigarrow arrow.r.squiggly
∑ op \sum sum
∏ op \prod product
∐ op \coprod product.co
∫ op \int integral
∬ op \iint integral.double
∭ op \iiint integral.triple
∮ op \oint integral.cont
⋀ op \bigwedge and.big
⋁ op \bigvee or.big
⋂ op \bigcap sect.big
⋃ op \bigcup union.big
⨁ op \bigoplus plus.circle.big
⨂ op \bigotimes times.circle.big
⟨ l \langle chevron.l
⟩ r \rangle chevron.r
⌊ l \lfloor floor.l
⌋ r \rfloor floor.r
⌈ l \lceil ceil.l
⌉ r \rceil ceil.r
‖ lr \| ||
√ u \sqrt{#} sqrt(#)
∛ u \sqrt[3]{#} root(3,#)
∜ u \sqrt[4]{#} root(4,#)
ℂ sym \mathbb{C} CC
ℕ sym \mathbb{N} NN
ℚ sym \mathbb{Q} QQ
ℝ sym \mathbb{R} RR
ℤ sym \mathbb{Z} ZZ
ε sym \varepsilon epsilon.alt
ϵ sym \epsilon epsilon
θ sym \theta theta
ϑ sym \vartheta theta.alt
φ sym \varphi phi.alt
ϕ sym \phi phi
ϖ sym \varpi pi.alt
ϱ sym \varrho rho.alt
ς sym \varsigma sigma.alt
ϰ sym \varkappa kappa.alt
"""

# Extra LaTeX spellings of curated entries: alias -> canonical LaTeX name.
_ALIASES = {
    "rightarrow": "to",
    "gets": "leftarrow",
    "le": "leq",
    "ge": "geq",
    "ne": "neq",
    "land": "wedge",
    "lor": "vee",
    "lnot": "neg",
    "varnothing": "emptyset",
    "implies": "Longrightarrow",
    "impliedby": "Longleftarrow",
    "iff": "Longleftrightarrow",
    "Updownarrow": "updownarrow",
    "centerdot": "cdot",
    "dotsc": "ldots",
    "dotsb": "cdots",
    "dotsm": "cdots",
    "dotsi": "cdots",
    "dots": "ldots",
    "vert": "mid",
    "Vert": "|",
    "lbrace": "{",
    "rbrace": "}",
    "triangleq": "triangle",
    "thicksim": "sim",
    "leadsto": "rightsquigarrow",
}

_BY_CHAR: dict[str, UEntry] = {}
_BY_LATEX: dict[str, UEntry] = {}
for _line in _CURATED.strip().splitlines():
    _char, _kind, _latex, _typst = _line.split(" ")
    _entry = UEntry(_kind, _latex, _typst)
    _BY_CHAR[_char] = _entry
    _BY_LATEX.setdefault(_latex, _entry)
for _alias, _target in _ALIASES.items():
    _target_entry = _BY_LATEX.get("\\" + _target)
    if _target_entry is not None:
        _BY_LATEX.setdefault("\\" + _alias, _target_entry)


def latex_aliases() -> dict[str, UEntry]:
    """Curated entries by LaTeX spelling (``\\leq`` and aliases such as ``\\le``)."""
    return _BY_LATEX


# ---------------------------------------------------------------------------------------------
# Rules from the Unicode database
# ---------------------------------------------------------------------------------------------

_GREEK_NAMES = {
    "ALPHA": "alpha",
    "BETA": "beta",
    "GAMMA": "gamma",
    "DELTA": "delta",
    "EPSILON": "epsilon",
    "ZETA": "zeta",
    "ETA": "eta",
    "THETA": "theta",
    "IOTA": "iota",
    "KAPPA": "kappa",
    "LAMDA": "lambda",
    "MU": "mu",
    "NU": "nu",
    "XI": "xi",
    "OMICRON": "omicron",
    "PI": "pi",
    "RHO": "rho",
    "SIGMA": "sigma",
    "TAU": "tau",
    "UPSILON": "upsilon",
    "PHI": "phi",
    "CHI": "chi",
    "PSI": "psi",
    "OMEGA": "omega",
}
# Capital Greek letters that look exactly like a Latin capital have no LaTeX command.
_LATIN_LOOKALIKE = {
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

_STYLE_TEMPLATES: dict[str, tuple[str, str]] = {
    "BOLD": (r"\mathbf{#}", "bold(#)"),
    "BOLD ITALIC": (r"\boldsymbol{#}", "bold(#)"),
    "SCRIPT": (r"\mathcal{#}", "cal(#)"),
    "BOLD SCRIPT": (r"\boldsymbol{\mathcal{#}}", "bold(cal(#))"),
    "FRAKTUR": (r"\mathfrak{#}", "frak(#)"),
    "BOLD FRAKTUR": (r"\boldsymbol{\mathfrak{#}}", "bold(frak(#))"),
    "DOUBLE-STRUCK": (r"\mathbb{#}", "bb(#)"),
    "SANS-SERIF": (r"\mathsf{#}", "sans(#)"),
    "SANS-SERIF ITALIC": (r"\mathsf{#}", "sans(#)"),
    "SANS-SERIF BOLD": (r"\boldsymbol{\mathsf{#}}", "bold(sans(#))"),
    "SANS-SERIF BOLD ITALIC": (r"\boldsymbol{\mathsf{#}}", "bold(sans(#))"),
    "MONOSPACE": (r"\mathtt{#}", "mono(#)"),
}
# Styles of the letter-like block (U+2100..) as they appear in the character names.
_LETTERLIKE_STYLES = {
    "DOUBLE-STRUCK": "DOUBLE-STRUCK",
    "SCRIPT": "SCRIPT",
    "BLACK-LETTER": "FRAKTUR",
}
_DIGITS = "ZERO ONE TWO THREE FOUR FIVE SIX SEVEN EIGHT NINE".split()


def _greek(word: str, capital: bool) -> tuple[str, str] | None:
    """LaTeX and Typst spelling of a Greek letter named *word*."""
    name = _GREEK_NAMES.get(word)
    if name is None:
        return None
    if capital:
        if word in _LATIN_LOOKALIKE:
            return _LATIN_LOOKALIKE[word], _LATIN_LOOKALIKE[word]
        cap = name.capitalize()
        return "\\" + cap, cap
    if name == "omicron":
        return "o", "o"
    return "\\" + name, name


def _from_name(char: str) -> UEntry | None:
    try:
        name = unicodedata.name(char)
    except ValueError:
        return None
    if name.startswith("GREEK CAPITAL LETTER ") or name.startswith("GREEK SMALL LETTER "):
        greek = _greek(name.rsplit(" ", 1)[1], "CAPITAL" in name)
        return UEntry("id" if greek and greek[0].isalpha() else "sym", *greek) if greek else None
    match = re.fullmatch(
        r"(?:MATHEMATICAL )?([A-Z][A-Z \-]*?) (CAPITAL|SMALL|DIGIT) ([A-Z]+)", name
    )
    if not match:
        return None
    style, case, letter = match.groups()
    if name.startswith("MATHEMATICAL "):
        pass
    elif style in _LETTERLIKE_STYLES and len(letter) == 1:
        style = _LETTERLIKE_STYLES[style]
    else:
        return None
    if case == "DIGIT":
        if letter not in _DIGITS:
            return None
        base_latex = base_typst = str(_DIGITS.index(letter))
    elif len(letter) == 1:
        base_latex = base_typst = letter if case == "CAPITAL" else letter.lower()
    else:
        greek = _greek(letter, case == "CAPITAL")
        if greek is None:
            return None
        base_latex, base_typst = greek
    if style == "ITALIC":
        # Italic is the default math style, so the plain letter is the faithful spelling.
        return UEntry("id" if len(base_latex) == 1 else "sym", base_latex, base_typst)
    template = _STYLE_TEMPLATES.get(style)
    if template is None:
        return None
    return UEntry("sym", template[0].replace("#", base_latex), template[1].replace("#", base_typst))


_CACHE: dict[str, UEntry | None] = {}


def lookup(char: str) -> UEntry | None:
    """Math meaning of the single Unicode character *char*, or None."""
    if char in _BY_CHAR:
        return _BY_CHAR[char]
    if len(char) != 1 or ord(char) < 0x80:
        return None
    if char not in _CACHE:
        _CACHE[char] = _from_name(char)
    return _CACHE[char]


# ---------------------------------------------------------------------------------------------
# Scripts, fractions, accents
# ---------------------------------------------------------------------------------------------


def script_of(char: str) -> tuple[str, str] | None:
    """Return ``("^" | "_", plain character)`` for a Unicode super/subscript character."""
    if ord(char) < 0xA0:
        return None
    decomposition = unicodedata.decomposition(char)
    for tag, mark in (("<super> ", "^"), ("<sub> ", "_")):
        if decomposition.startswith(tag):
            parts = decomposition[len(tag) :].split()
            if len(parts) == 1:
                base = chr(int(parts[0], 16))
                if char in "ªº":  # ordinal indicators are text, not exponents
                    return None
                return mark, base
    return None


def fraction_of(char: str) -> tuple[str, str] | None:
    """Numerator and denominator of a vulgar fraction such as ``½``."""
    decomposition = unicodedata.decomposition(char)
    if decomposition.startswith("<fraction> "):
        codes = decomposition[len("<fraction> ") :].split()
        if len(codes) == 3 and codes[1] == "2044":
            return chr(int(codes[0], 16)), chr(int(codes[2], 16))
        if len(codes) == 2:  # ↉ etc. spelled without the fraction slash
            return chr(int(codes[0], 16)), chr(int(codes[1], 16))
    return None


# Combining mark -> (LaTeX command name without backslash).
ACCENTS: dict[str, str] = {
    "̀": "grave",
    "́": "acute",
    "̂": "hat",
    "̃": "tilde",
    "̄": "bar",
    "̆": "breve",
    "̇": "dot",
    "̈": "ddot",
    "̊": "mathring",
    "̌": "check",
    "⃗": "vec",
    "⃛": "dddot",
}


def has_unicode_math(text: str) -> bool:
    """Whether *text* contains characters the hybrid dialect treats as math notation."""
    for char in text:
        if ord(char) < 0xA0:
            continue
        if lookup(char) or script_of(char) or fraction_of(char) or char in ACCENTS:
            return True
    return False
