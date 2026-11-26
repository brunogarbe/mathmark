"""The ``hybrid`` math dialect: AsciiMath grammar, Unicode spellings and LaTeX structures."""

from __future__ import annotations

import pytest
from markdown_it import MarkdownIt

from mathmark import render_mathmark
from mathmark.plugins.math import (
    guess_math_dialect,
    hybrid_to_latex,
    hybrid_to_typst,
    interpret_hybrid,
    math_plugin,
    normalize_math,
)
from mathmark.plugins.math import unicode_map as um

EXPECTED_ASCIIMATH = {
    "sum_(i=1)^n i = (n(n+1))/2": r"\sum_{i = 1}^{n} i = \frac{n (n + 1)}{2}",
    "x = (-b +- sqrt(b^2-4ac))/(2a)": r"x = \frac{- b \pm \sqrt{b^{2} - 4 a c}}{2 a}",
    "[[a,b],[c,d]]": r"\begin{bmatrix} a & b \\ c & d \end{bmatrix}",
    '{(x^2, "if" x >= 0), (-x, "otherwise"):}': (
        r"\begin{cases} x^{2} & \text{ if } x \ge 0 \\ - x & \text{ otherwise } \end{cases}"
    ),
    "sin(x+y) + sqrt(x^2+y^2)": r"\sin (x + y) + \sqrt{x^{2} + y^{2}}",
    "alpha + beta <= oo": r"\alpha + \beta \le \infty",
}


@pytest.mark.parametrize("expr", sorted(EXPECTED_ASCIIMATH))
def test_hybrid_reads_the_asciimath_grammar(expr: str) -> None:
    assert interpret_hybrid(expr)["diagnostics"] == []
    assert hybrid_to_latex(expr) == EXPECTED_ASCIIMATH[expr]


@pytest.mark.parametrize(
    ("variants", "latex"),
    [
        (("alpha", "α", r"\alpha"), r"\alpha"),
        (("oo", "∞", r"\infty"), r"\infty"),
        (("in", "∈", r"\in"), r"\in"),
        (("xx", "×", r"\times"), r"\times"),
        (("sum", "∑", r"\sum"), r"\sum"),
        (("del", "∂", r"\partial"), r"\partial"),
        (("RR", "ℝ", r"\mathbb{R}"), r"\mathbb{R}"),
    ],
)
def test_symbol_spellings_are_equivalent(variants: tuple[str, ...], latex: str) -> None:
    assert {hybrid_to_latex(v) for v in variants} == {latex}
    assert len({hybrid_to_typst(v) for v in variants}) == 1


@pytest.mark.parametrize(
    ("expr", "latex"),
    [
        ("∀ x ∈ ℝ, x² ≥ 0", r"\forall x \in \mathbb{R}, x^{2} \geq 0"),
        ("∫_0^∞ e^(-x²) dx = √π/2", r"\int_{0}^{\infty} e^{- x^{2}} d x = \frac{\sqrt{\pi}}{2}"),
        ("ℝⁿ → ℝᵐ", r"\mathbb{R}^{n} \to \mathbb{R}^{m}"),
        ("x²³", r"x^{23}"),
        ("aₙ₊₁", r"a_{n + 1}"),
        ("½ + ¾", r"\frac{1}{2} + \frac{3}{4}"),
        ("x̂ + v⃗ + ȳ + ẍ", r"\hat{x} + \vec{v} + \bar{y} + \ddot{x}"),
        ("∛x", r"\sqrt[3]{x}"),
    ],
)
def test_unicode_notation(expr: str, latex: str) -> None:
    assert hybrid_to_latex(expr) == latex


def test_unicode_delimiters_pair_up() -> None:
    assert "\\langle" in hybrid_to_latex("⟨ψ|φ⟩") and "\\rangle" in hybrid_to_latex("⟨ψ|φ⟩")
    assert hybrid_to_typst("⟨ψ|φ⟩") == "chevron.l psi | phi.alt chevron.r"
    floors = hybrid_to_latex("⌊x⌋ ≤ x ≤ ⌈x⌉")
    assert "\\lfloor" in floors and "\\rceil" in floors


def test_mathematical_alphanumerics_keep_their_style() -> None:
    out = hybrid_to_latex("𝐀 𝒜 𝔸 𝔄 𝑥 𝟏")
    assert out == r"\mathbf{A} \mathcal{A} \mathbb{A} \mathfrak{A} x \mathbf{1}"
    assert hybrid_to_typst("𝐀 𝒜 𝔸") == "bold(A) cal(A) bb(A)"


def test_greek_letters_and_variants() -> None:
    assert hybrid_to_latex("α β Γ Ω") == r"\alpha \beta \Gamma \Omega"
    assert hybrid_to_latex("φ ϕ ε ϵ") == r"\varphi \phi \varepsilon \epsilon"
    assert hybrid_to_latex("Α Β") == "A B"  # capitals that look Latin need no command


def test_compatibility_normalisation_is_not_applied() -> None:
    assert um.lookup("𝔸") is not None
    assert hybrid_to_latex("𝔸") != hybrid_to_latex("A")


@pytest.mark.parametrize(
    ("expr", "latex"),
    [
        (r"\binom{n}{k}", r"\binom{n}{k}"),
        (r"\boxed{x^2}", r"\boxed{x^{2}}"),
        (r"\operatorname{argmax}_(x ∈ ℝ) f(x)", r"\operatorname{argmax}_{x \in \mathbb{R}} f (x)"),
        (r"\mathcal{F}(ω)", r"\mathcal{F} (\omega)"),
        (r"A \xrightarrow{f ∘ g} B", r"A \xrightarrow{f \circ g} B"),
        (r"\sqrt[3]{27}", r"\sqrt[3]{27}"),
        (r"\sqrt{x}", r"\sqrt{x}"),
        (r"\textcolor{red}{x}", r"\textcolor{red}{x}"),
        (r"\text{if } x", r"\text{if } x"),
        (r"a \pmod{n}", r"a \pmod{n}"),
    ],
)
def test_latex_commands(expr: str, latex: str) -> None:
    assert hybrid_to_latex(expr) == latex


@pytest.mark.parametrize(
    ("expr", "latex"),
    [
        ("binom(n,k) = (n!)/(k!(n-k)!)", r"\binom{n}{k} = \frac{n !}{k ! (n - k) !}"),
        ("box(E=mc^2)", r"\boxed{E = m c^{2}}"),
        ("cancel(x)", r"\cancel{x}"),
        ("color(red)(x)", r"\textcolor{red}{x}"),
        ("a -->[f][g] b", r"a \xrightarrow[g]{f} b"),
        ("a -->[f] b", r"a \xrightarrow{f} b"),
        ('op"rank" A', r"\operatorname{rank} A"),
        ("cfrac(1)(1 + x)", r"\cfrac{1}{1 + x}"),
        ("{}^14 C", r"{}^{14} C"),
        ("pre(14)(C)", r"{}^{14}C"),
    ],
)
def test_bare_names(expr: str, latex: str) -> None:
    assert hybrid_to_latex(expr) == latex


def test_bare_names_can_be_switched_off() -> None:
    assert hybrid_to_latex("box(x)") == r"\boxed{x}"
    assert hybrid_to_latex("box(x)", bare=False) != r"\boxed{x}"


def test_bare_names_need_a_parenthesis() -> None:
    assert "boxed" not in hybrid_to_latex("a box + cancel")


def test_environments_and_shorthand() -> None:
    aligned = r"\begin{aligned} a &= b \\ c &= d \end{aligned}"
    assert hybrid_to_latex(aligned) == r"\begin{aligned} a & = b \\ c & = d \end{aligned}"
    assert hybrid_to_latex("align(a &= b ; c &= d)") == hybrid_to_latex(aligned)
    assert hybrid_to_latex("mat(1,2;3,4)") == r"\begin{pmatrix} 1 & 2 \\ 3 & 4 \end{pmatrix}"
    cases = r"\begin{cases} x² & \text{if } x ≥ 0 \\ -x & \text{otherwise} \end{cases}"
    assert hybrid_to_latex(cases) == (
        r"\begin{cases} x^{2} & \text{if } x \geq 0 \\ - x & \text{otherwise} \end{cases}"
    )
    assert hybrid_to_typst(cases) == 'cases(x^(2) quad "if " x gt.eq 0, - x quad "otherwise")'
    assert hybrid_to_typst("mat(1,2;3,4)") == "mat(1, 2; 3, 4)"


def test_row_break_only_inside_environments() -> None:
    assert hybrid_to_latex(r"A \\ B") == r"A \backslash B"
    nested = r"\begin{aligned} \begin{matrix} a & b \end{matrix} \\ c \end{aligned}"
    assert hybrid_to_latex(nested).count(r"\\") == 1


def test_left_right_and_sized_delimiters() -> None:
    assert hybrid_to_latex(r"\left. (df)/(dx) \right|_(x=0)") == (
        r"\left. \frac{d f}{d x} \right|_{x = 0}"
    )
    assert hybrid_to_latex(r"\left\langle a \middle| b \right\rangle") == (
        r"\left\langle a \middle| b \right\rangle"
    )
    assert hybrid_to_latex(r"\Big( x \Big)") == r"\Big( x \Big)"
    assert hybrid_to_typst(r"\left. f \right|") == "lr(f |)"


def test_scripts_attach_to_commands() -> None:
    out = hybrid_to_latex(r'\underbrace{a + b}_{n "terms"}')
    assert out.startswith(r"\underbrace{a + b}_{n") and "{\\underbrace" not in out


def test_opaque_latex_and_diagnostics() -> None:
    raw = interpret_hybrid(r'tex"\begin{array}{c|c} a & b \end{array}"')
    assert raw["latex"] == r"\begin{array}{c|c} a & b \end{array}"
    assert any("Typst" in d for d in raw["diagnostics"])
    assert interpret_hybrid(r"\latex{\weird{x}} + y")["latex"] == r"\weird{x} + y"
    unknown = interpret_hybrid(r"\foo{x} + 1")
    assert unknown["latex"] == r"\foo{x} + 1"
    assert unknown["diagnostics"] == [r"unknown LaTeX command \foo"]
    assert interpret_hybrid(r"\alpha + 1")["diagnostics"] == []


def test_conflicting_scripts_and_unbalanced_input_never_raise() -> None:
    assert interpret_hybrid("x²^3")["diagnostics"]
    for broken in (r"\begin{aligned} a", r"\end{x}", r"\left( x", r"\right)", r"\frac{a", "((("):
        assert isinstance(interpret_hybrid(broken)["latex"], str)


def test_vertical_bar_without_a_partner_stays_a_symbol() -> None:
    assert hybrid_to_latex("|x|") == r"\left| x \right|"
    assert hybrid_to_latex("a | b") == "a | b"


def test_routing_and_dialect_option() -> None:
    assert guess_math_dialect("∀ x ∈ ℝ") == "hybrid"
    assert guess_math_dialect(r"\frac{a}{b}") == "latex"
    assert guess_math_dialect("é") == "plain"
    assert normalize_math("root(3)(27)", "hybrid")["latex"] == r"\sqrt[3]{27}"
    assert normalize_math("x/y")["dialect"] == "hybrid"  # guessed AsciiMath is read as hybrid
    assert normalize_math("x/y", "asciimath")["dialect"] == "hybrid"  # removed name, kept as alias
    assert normalize_math(r"\binom{n}{k}", "hybrid")["dialect"] == "hybrid"


def test_plugin_uses_hybrid_for_backtick_dollar_and_fences() -> None:
    md = MarkdownIt("commonmark").use(math_plugin)
    out = md.render("$`binom(n,k)`$ and $`∑_(i=1)^n i`$\n\n```am\nbox(x²)\n```\n")
    assert r"\binom{n}{k}" in out and r"\sum_{i = 1}^{n} i" in out and r"\boxed{x^{2}}" in out
    assert out.count('data-dialect="hybrid"') == 3


def test_front_matter_selects_hybrid_for_latex_style_input() -> None:
    page = render_mathmark("---\nmath: hybrid\n---\n$\\mathbb{R} ∈ \\binom{n}{k}$")
    assert r"\mathbb{R} \in \binom{n}{k}" in page


def test_diagnostics_are_warned_and_recorded() -> None:
    md = MarkdownIt("commonmark").use(math_plugin, dialect="hybrid")
    env: dict = {}
    with pytest.warns(UserWarning, match="unknown LaTeX command"):
        md.render(r"$\nosuchthing x$", env)
    assert env["math_diagnostics"]


def test_typst_output_for_unicode_and_commands() -> None:
    assert hybrid_to_typst("∑_(i=1)^n x²") == "sum_(i = 1)^(n) x^(2)"
    assert hybrid_to_typst(r"\binom{n}{k}") == "binom(n, k)"
    assert hybrid_to_typst(r"\textcolor{#cc3300}{x}") == '#text(fill: rgb("#cc3300"), $x$)'


def test_strict_asciimath_mode_is_gone() -> None:
    import mathmark
    import mathmark.plugins
    import mathmark.plugins.math as math_package
    from mathmark.plugins.math import DIALECTS

    assert "asciimath" not in DIALECTS and "hybrid" in DIALECTS
    removed = ("asciimath_plugin", "asciimath_to_latex", "asciimath_to_typst")
    removed += ("interpret_asciimath", "parse_asciimath")
    for module in (math_package, mathmark.plugins, mathmark):
        for name in removed:
            assert not hasattr(module, name), (module.__name__, name)


def test_asciimath_name_is_an_alias_of_hybrid() -> None:
    assert normalize_math("sum_(i=1)^n x", "asciimath")["dialect"] == "hybrid"
    md = MarkdownIt("commonmark").use(math_plugin, dialect="asciimath")
    assert 'data-dialect="hybrid"' in md.render("$x/y$")
    page = render_mathmark("---\nmath: asciimath\n---\n$x/y$")
    assert 'data-dialect="hybrid"' in page
    with pytest.raises(ValueError, match="Unknown math dialect"):
        normalize_math("x", "mathml")


def test_guessed_asciimath_is_labelled_hybrid() -> None:
    assert guess_math_dialect("x/y") == "hybrid"
    assert guess_math_dialect("a_1^2") == "hybrid"
    assert guess_math_dialect("plain words") == "plain"
