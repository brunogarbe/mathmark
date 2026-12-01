"""Symbol styles configured from the front matter: ``math-bb``, ``math-bbb``, ``math-rm``,
``math-vec`` and ``math-vec-style``."""

from __future__ import annotations

import shutil
import subprocess

import pytest

from mathmark import render_mathmark
from mathmark.check import check_source
from mathmark.plugins.math import SymbolStyles, interpret_hybrid, normalize_math, parse_hybrid
from mathmark.plugins.math.limits import MAX_STYLE_SYMBOLS
from mathmark.plugins.math.styles import symbol_key

FM = {"math-bb": ["F", "v"], "math-bbb": "N", "math-rm": ["d", "e", "i"], "math-vec": ["r", "a"]}


@pytest.fixture(scope="module")
def styles() -> SymbolStyles:
    found, notes = SymbolStyles.from_front_matter(FM)
    assert notes == []
    return found


def render(expr: str, styles: SymbolStyles) -> dict:
    result = interpret_hybrid(expr, styles=styles)
    assert result["diagnostics"] == [], result["diagnostics"]
    return result


# ---- what the styles produce -------------------------------------------------------------------

CASES = [
    ("F = m a", r"\mathbf{F} = m \vec{a}", "bold(F) = m arrow(a)"),
    ("dx/dy", r"\frac{\mathrm{d} x}{\mathrm{d} y}", "(upright(d) x)/(upright(d) y)"),
    (
        "d^2y/dx^2",
        r"\frac{\mathrm{d}^{2} y}{\mathrm{d} x^{2}}",
        "(upright(d)^(2) y)/(upright(d) x^(2))",
    ),
    (
        "d²y/dx²",
        r"\frac{\mathrm{d}^{2} y}{\mathrm{d} x^{2}}",
        "(upright(d)^(2) y)/(upright(d) x^(2))",
    ),
    (
        "e^(i pi) + 1 = 0",
        r"\mathrm{e}^{\mathrm{i} \pi} + 1 = 0",
        "upright(e)^(upright(i) pi) + 1 = 0",
    ),
    ("v_1 + v^2", r"\mathbf{v}_{1} + \mathbf{v}^{2}", "bold(v)_(1) + bold(v)^(2)"),
    ("N + n", r"\mathbb{N} + n", "bb(N) + n"),
    (
        "int_0^1 e^(-x) dx",
        r"\int_{0}^{1} \mathrm{e}^{- x} \mathrm{d} x",
        "integral_(0)^(1) upright(e)^(- x) upright(d) x",
    ),
    (
        "hat(a) + bar(d)",
        r"\hat{\vec{a}} + \overline{\mathrm{d}}",
        "hat(arrow(a)) + overline(upright(d))",
    ),
    (
        "sqrt(d) + abs(a)",
        r"\sqrt{\mathrm{d}} + \left|\vec{a}\right|",
        "sqrt(upright(d)) + abs(arrow(a))",
    ),
    (
        r"\begin{pmatrix} a & d \\ r & e \end{pmatrix}",
        r"\begin{pmatrix} \vec{a} & \mathrm{d} \\ \vec{r} & \mathrm{e} \end{pmatrix}",
        "mat(arrow(a), upright(d); arrow(r), upright(e))",
    ),
    ("sin d", r"\sin \mathrm{d}", "sin upright(d)"),
]


@pytest.mark.parametrize(("expr", "latex", "typst"), CASES)
def test_listed_symbols_are_restyled_in_latex_and_typst(
    styles: SymbolStyles, expr: str, latex: str, typst: str
) -> None:
    result = render(expr, styles)
    assert result["latex"] == latex
    assert result["typst"] == typst


def test_greek_letters_by_any_spelling_and_bold_greek_uses_boldsymbol() -> None:
    styles, notes = SymbolStyles.from_front_matter({"math-bb": ["alpha"], "math-rm": ["∇", "\\mu"]})
    assert notes == []
    for spelling in ("alpha", "α", r"\alpha"):
        assert render(spelling, styles)["latex"] == r"\boldsymbol{\alpha}"
    assert render("α", styles)["typst"] == "bold(alpha)"
    assert render("mu + ∇", styles)["latex"] == r"\mathrm{\mu} + \mathrm{\nabla}"


@pytest.mark.parametrize(
    ("entry", "key"),
    [
        ("v", "v"),
        ("α", r"\alpha"),
        (r"\alpha", r"\alpha"),
        ("alpha", r"\alpha"),
        ("grad", r"\nabla"),
        ("pi", r"\pi"),
    ],
)
def test_an_entry_resolves_to_the_symbol_it_denotes(entry: str, key: str) -> None:
    assert symbol_key(entry) == key


@pytest.mark.parametrize(
    "entry", ["", "sin", "RR", "+", "->", "xy", "12", "sum", "x" * 100, "(", r"\frac"]
)
def test_an_entry_that_is_not_one_ordinary_symbol_is_rejected(entry: str) -> None:
    assert symbol_key(entry) is None


# ---- explicit markup wins ----------------------------------------------------------------------


@pytest.mark.parametrize(
    ("expr", "latex"),
    [
        ("bb(d) + bb(v)", r"\mathbf{d} + \mathbf{v}"),
        (r"\mathbf{d} + \mathit{i} + \mathrm{e}", r"\mathbf{d} + \mathit{i} + \mathrm{e}"),
        (r"\boldsymbol{i} \mathbb{e} \mathcal{d}", r"\boldsymbol{i} \mathbb{e} \mathcal{d}"),
        ("vec(a) + vec(r)", r"\vec{a} + \vec{r}"),
        (r"\vec{a} + \overrightarrow{r}", r"\vec{a} + \overrightarrow{r}"),
        ("text(d a) d", r"\text{ d a } \mathrm{d}"),
        ("RR + d", r"\mathbb{R} + \mathrm{d}"),
    ],
)
def test_nothing_is_wrapped_twice(styles: SymbolStyles, expr: str, latex: str) -> None:
    assert render(expr, styles)["latex"] == latex


def test_a_font_inside_an_explicit_vec_and_an_arrow_inside_an_explicit_font_still_apply(
    styles: SymbolStyles,
) -> None:
    assert render("vec(v)", styles)["latex"] == r"\vec{\mathbf{v}}"
    assert render("bb(a)", styles)["latex"] == r"\mathbf{\vec{a}}"


def test_other_symbols_numbers_and_operators_are_untouched(styles: SymbolStyles) -> None:
    assert render("m + 2 = x", styles)["latex"] == "m + 2 = x"
    assert render("sum_(k=1)^n k", styles)["latex"] == r"\sum_{k = 1}^{n} k"


# ---- combinations ------------------------------------------------------------------------------


def test_a_vector_symbol_with_a_font_keeps_both() -> None:
    styles, notes = SymbolStyles.from_front_matter({"math-bb": "v", "math-vec": "v"})
    assert notes == []
    assert render("v_1", styles)["latex"] == r"\vec{\mathbf{v}}_{1}"
    assert render("v", styles)["typst"] == "arrow(bold(v))"


def test_vec_style_bold_draws_vectors_bold_instead_of_with_an_arrow() -> None:
    styles, notes = SymbolStyles.from_front_matter({"math-vec": "a b", "math-vec-style": "bold"})
    assert notes == []
    assert render("a + b", styles)["latex"] == r"\mathbf{a} + \mathbf{b}"
    assert render("a", styles)["typst"] == "bold(a)"
    assert render("vec(a)", styles)["latex"] == r"\vec{\mathbf{a}}"  # an explicit arrow stays


def test_a_symbol_in_two_fonts_uses_the_first_and_is_reported() -> None:
    styles, notes = SymbolStyles.from_front_matter(
        {"math-rm": ["x", "y"], "math-bb": ["x"], "math-bbb": ["x", "y"]}
    )
    assert render("x + y", styles)["latex"] == r"\mathbf{x} + \mathbb{y}"
    assert len(notes) == 2
    assert "`x` is listed in math-bb and math-bbb; math-bb is used" in notes
    assert "`y` is listed in math-bbb and math-rm; math-bbb is used" in notes


def test_vec_style_bold_overrides_another_font_and_says_so() -> None:
    styles, notes = SymbolStyles.from_front_matter(
        {"math-vec": "a", "math-rm": "a", "math-vec-style": "bold"}
    )
    assert render("a", styles)["latex"] == r"\mathbf{a}"
    assert notes == ["`a` is a vector symbol drawn in bold; its entry in math-rm is ignored"]


# ---- the grammar is not affected ---------------------------------------------------------------


@pytest.mark.parametrize(
    "expr",
    ["dx/dy", "d^2y/dx^2", "a+c/d", "a c/d", "sin d/x", "sin2π/e", "(a+d)/e", "1/2π e^i"],
)
def test_styling_never_changes_how_the_expression_is_grouped(
    styles: SymbolStyles, expr: str
) -> None:
    plain = interpret_hybrid(expr)["latex"]
    styled = render(expr, styles)["latex"]
    strip = (r"\mathbf{", r"\mathbb{", r"\mathrm{", r"\vec{")
    for opener in strip:
        # drop each wrapper and its closing brace, leaving the bare letter
        while opener in styled:
            start = styled.index(opener)
            end = styled.index("}", start)
            styled = styled[:start] + styled[start + len(opener) : end] + styled[end + 1 :]
    assert styled == plain


def test_applying_styles_leaves_the_parsed_tree_untouched(styles: SymbolStyles) -> None:
    tree, _ = parse_hybrid("F = d/dx")
    before = tree.to_dict()
    restyled = styles.apply(tree)
    assert tree.to_dict() == before
    assert restyled is not tree
    assert restyled.latex() != tree.latex()


def test_no_styles_change_nothing() -> None:
    empty, notes = SymbolStyles.from_front_matter({"title": "x", "math": "hybrid"})
    assert notes == []
    assert not empty
    assert interpret_hybrid("F = d/dx", styles=empty) == interpret_hybrid("F = d/dx")
    styled = normalize_math("F = d/dx", "hybrid", styles=empty)
    assert styled == normalize_math("F = d/dx", "hybrid")


def test_latex_and_typst_dialects_are_passed_through_as_written(styles: SymbolStyles) -> None:
    assert normalize_math(r"\frac{d x}{d y}", "latex", styles=styles)["latex"] == r"\frac{d x}{d y}"
    styled = normalize_math("a + d", "typst", styles=styles)
    assert styled["latex"] == normalize_math("a + d", "typst")["latex"]


# ---- reading the front matter ------------------------------------------------------------------


@pytest.mark.parametrize(
    "value", [["d", "e", "i"], "d e i", "d, e, i", "d,e,i", ["d e", "i"], ("d", "e", "i")]
)
def test_a_list_or_a_separated_string_is_accepted(value) -> None:  # type: ignore[no-untyped-def]
    styles, notes = SymbolStyles.from_front_matter({"math-rm": value})
    assert notes == []
    assert styles.fonts == {"d": "roman", "e": "roman", "i": "roman"}


@pytest.mark.parametrize("value", [None, [], "", "  "])
def test_an_empty_value_is_not_an_error(value) -> None:  # type: ignore[no-untyped-def]
    styles, notes = SymbolStyles.from_front_matter({"math-rm": value})
    assert notes == []
    assert not styles


def test_problems_are_reported_and_the_valid_entries_still_apply() -> None:
    styles, notes = SymbolStyles.from_front_matter(
        {
            "math-bold": ["x"],
            "math_rm": ["x"],
            "math-rm": ["d", "sin", "+", True, 3],
            "math-vec": {"a": 1},
            "math-vec-style": "wavy",
            "mathjax_font": "stix2",  # not a math-* key
        }
    )
    assert styles.fonts == {"d": "roman"}
    assert styles.vector_style == "arrow"
    assert notes == [
        "unknown front-matter key `math-bold`; did you mean `math-bb`?",
        "unknown front-matter key `math_rm`; did you mean `math-rm`?",
        "math-rm: 'sin' is not a single letter or ordinary symbol",
        "math-rm: '+' is not a single letter or ordinary symbol",
        "math-rm: True is not text; quote the symbol in the YAML",
        "math-rm: 3 is not text; quote the symbol in the YAML",
        "math-vec must be a list or a string of symbols, not {'a': 1}",
        "math-vec-style must be one of arrow, bold, not 'wavy'; using arrow",
    ]


def test_a_huge_list_is_cut_off() -> None:
    names = [chr(0x4E00 + n) for n in range(MAX_STYLE_SYMBOLS + 50)]  # more than the limit
    styles, notes = SymbolStyles.from_front_matter({"math-rm": names})
    assert len(styles.fonts) <= MAX_STYLE_SYMBOLS
    assert any(f"only the first {MAX_STYLE_SYMBOLS}" in note for note in notes)


def test_a_missing_front_matter_is_fine() -> None:
    assert SymbolStyles.from_front_matter(None) == (SymbolStyles(), [])
    assert SymbolStyles.from_front_matter({}) == (SymbolStyles(), [])


# ---- through the whole pipeline ----------------------------------------------------------------

DOC = """---
title: "Styled $F = m a$"
math: hybrid
math-bb: [F]
math-rm: [d]
math-vec: [a]
---

Inline $F = m a$ and $dx/dy$.

$$
F = m a
$$

```asciimath
F = m a
```
"""


def test_html_latex_and_typst_outputs_use_the_styles() -> None:
    html = render_mathmark(DOC, standalone=False)
    # inline, display and fence, each in its attribute and its content
    assert html.count(r"\mathbf{F} = m \vec{a}") >= 6
    assert r"\frac{\mathrm{d} x}{\mathrm{d} y}" in html
    latex = render_mathmark(DOC, output_format="latex")
    assert r"\title{Styled $\mathbf{F} = m \vec{a}$}" in latex  # the header is styled as well
    assert r"\[" + "\n" + r"\mathbf{F} = m \vec{a}" in latex
    typst = render_mathmark(DOC, output_format="typst")
    assert "$bold(F) = m arrow(a)$" in typst
    assert "(upright(d) x)/(upright(d) y)" in typst


def test_a_document_without_the_keys_is_unchanged() -> None:
    plain = DOC.replace("math-bb: [F]\nmath-rm: [d]\nmath-vec: [a]\n", "")
    assert r"\mathbf" not in render_mathmark(plain, standalone=False)


def test_check_is_clean_for_a_valid_configuration() -> None:
    assert check_source(DOC) == []


def test_check_reports_problems_once_on_the_front_matter() -> None:
    source = DOC.replace("math-rm: [d]", "math-rm: [d, sin]\nmath-bold: [x]")
    found = [d for d in check_source(source) if d.code == "math-styles"]
    assert [d.severity for d in found] == ["warning", "warning"]
    assert [d.line for d in found] == [1, 1]
    assert any("did you mean `math-bb`" in d.message for d in found)
    assert any("'sin' is not a single letter" in d.message for d in found)


def test_check_says_when_the_dialect_cannot_use_the_styles() -> None:
    source = DOC.replace("math: hybrid", "math: latex")
    found = [d for d in check_source(source) if d.code == "math-styles"]
    assert len(found) == 1
    assert "only apply to the hybrid dialect" in found[0].message


def test_a_fence_in_a_latex_document_is_still_hybrid_and_styled() -> None:
    html = render_mathmark(DOC.replace("math: hybrid", "math: latex"), standalone=False)
    assert 'data-source="F = m a" data-normalized="\\mathbf{F} = m \\vec{a}"' in html  # the fence


# ---- the generated Typst is valid ---------------------------------------------------------------

TYPST_SAMPLES = [case[0] for case in CASES if "pmatrix" not in case[0]] + [
    "vec(v) + bb(a)",
    "alpha + mu",
]


@pytest.mark.skipif(shutil.which("typst") is None, reason="typst is not installed")
def test_styled_output_compiles_with_typst(tmp_path) -> None:  # type: ignore[no-untyped-def]
    fm = {**FM, "math-bb": ["F", "v", "alpha"], "math-rm": ["d", "e", "i", "mu"]}
    styles, _ = SymbolStyles.from_front_matter(fm)
    typst = [interpret_hybrid(sample, styles=styles)["typst"] for sample in TYPST_SAMPLES]
    source = "\n\n".join(f"$ {line} $" for line in typst)
    (tmp_path / "styles.typ").write_text(source + "\n", encoding="utf-8")
    result = subprocess.run(
        ["typst", "compile", str(tmp_path / "styles.typ"), str(tmp_path / "styles.pdf")],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr[:800]
