"""AsciiMath grammar as read by the hybrid dialect (`mathmark.plugins.math`)."""

from __future__ import annotations

import json
import random
import re

import pytest
from markdown_it import MarkdownIt

from mathmark import render_mathmark
from mathmark.plugins.math import (
    hybrid_to_latex,
    hybrid_to_typst,
    interpret_hybrid,
    math_plugin,
    math_translate_plugin,
    parse_hybrid,
)

# ============================================================================
# Interpreter: LaTeX
# ============================================================================

LATEX_CASES = [
    # scripts and big operators
    ("x_1^2", r"x_{1}^{2}"),
    ("sum_(i=1)^n i^3", r"\sum_{i = 1}^{n} i^{3}"),
    ("int_0^1 x^2 dx", r"\int_{0}^{1} x^{2} d x"),
    ("e^(i pi) + 1 = 0", r"e^{i \pi} + 1 = 0"),
    # fractions: outer parentheses of numerator/denominator are dropped
    ("1/3", r"\frac{1}{3}"),
    ("(a+b)/(c+d)", r"\frac{a + b}{c + d}"),
    ("a/b/c", r"\frac{\frac{a}{b}}{c}"),
    ("frac a b", r"\frac{a}{b}"),
    ("x = (-b +- sqrt(b^2 - 4ac))/(2a)", r"x = \frac{- b \pm \sqrt{b^{2} - 4 a c}}{2 a}"),
    # unary / binary operators
    ("sqrt x + sqrt(x+1)", r"\sqrt{x} + \sqrt{x + 1}"),
    ("root(3)(x)", r"\sqrt[3]{x}"),
    ("hat x + bar y + vec v + bb R", r"\hat{x} + \overline{y} + \vec{v} + \mathbf{R}"),
    ("stackrel(a)(b)", r"\overset{a}{b}"),
    # functions apply to the following simple expression
    ("sin x", r"\sin x"),
    ("lim_(x->0) sin(x)/x = 1", r"\lim_{x \to 0} \frac{\sin (x)}{x} = 1"),
    ("sin^2 x + cos^2 x = 1", r"\sin^{2} x + \cos^{2} x = 1"),
    # symbols
    ("alpha beta Gamma oo", r"\alpha \beta \Gamma \infty"),
    ("AA x in RR, EE y: y > x", r"\forall x \in \mathbb{R}, \exists y : y > x"),
    ("a <= b != c >= d", r"a \le b \ne c \ge d"),
    ("A xx B -: C", r"A \times B \div C"),
    ("x -> y => z", r"x \to y \Rightarrow z"),
    ("a nn b uu c", r"a \cap b \cup c"),
    ("a and b or c", r"a \text{ and } b \text{ or } c"),
    # text
    ("text(hello world) + x", r"\text{ hello world } + x"),
    ('"if" x', r"\text{ if } x"),
    ("a & b", r"a \& b"),
    # absolute value and norm
    ("|x| <= 1", r"\left| x \right| \le 1"),
    ("abs(y) < 2", r"\left|y\right| < 2"),
    ("floor(x) + ceil(y)", r"\left\lfloor x\right\rfloor + \left\lceil y\right\rceil"),
    ("norm(v)", r"\left\|v\right\|"),
    # tall content stretches its brackets, short content does not
    ("((n(n+1))/2)^2", r"\left( \frac{n (n + 1)}{2} \right)^{2}"),
    ("(a+b)^2", r"(a + b)^{2}"),
    # angle brackets and invisible brackets
    ("(:a, b:)", r"\langle a, b\rangle"),
]


@pytest.mark.parametrize(("src", "expected"), LATEX_CASES)
def test_hybrid_to_latex(src: str, expected: str) -> None:
    assert hybrid_to_latex(src) == expected


@pytest.mark.parametrize("src", ["floor(x)", "ceil(y)", "(:a, b:)", "floor x", "(:x:)"])
def test_control_words_are_never_glued_to_following_letters(src: str) -> None:
    """A glued control word (for example lfloor followed by x) is an unknown LaTeX command."""
    out = hybrid_to_latex(src)
    assert not re.search(r"\\(?:lfloor|lceil|langle|rfloor|rceil|rangle)[A-Za-z0-9]", out), out


def test_matrix() -> None:
    assert hybrid_to_latex("[[a,b],[c,d]]") == r"\begin{bmatrix} a & b \\ c & d \end{bmatrix}"
    assert hybrid_to_latex("((1,0),(0,1))") == r"\begin{pmatrix} 1 & 0 \\ 0 & 1 \end{pmatrix}"
    assert hybrid_to_latex("[[x],[y],[z]]") == (r"\begin{bmatrix} x \\ y \\ z \end{bmatrix}")


def test_piecewise_cases() -> None:
    out = hybrid_to_latex('f(x) = {(x^2, "if" x >= 0),(-x, "otherwise"):}')
    assert out == (
        r"f (x) = \begin{cases} x^{2} & \text{ if } x \ge 0 \\ - x & \text{ otherwise } \end{cases}"
    )


def test_ragged_rows_are_not_a_matrix() -> None:
    assert "matrix" not in hybrid_to_latex("[[1,2],[3]]")


def test_no_stretchy_command_for_single_unmatched_bracket() -> None:
    assert hybrid_to_latex("(") == "("
    assert hybrid_to_latex("(x") == "( x"
    assert hybrid_to_latex("x)") == "x )"


# ============================================================================
# Interpreter: Typst
# ============================================================================

TYPST_CASES = [
    ("sum_(i=1)^n i", "sum_(i = 1)^(n) i"),
    ("(a+b)/(c+d)", "(a + b)/(c + d)"),
    ("sqrt(x+1)", "sqrt(x + 1)"),
    ("root(3)(x)", "root(3, x)"),
    ("x -> oo", "x arrow.r infinity"),
    ("a <= b", "a <= b"),
    ("a < b", "a < b"),
    ("AA x in RR", "forall x in RR"),
    ("hat x", "hat(x)"),
    ("[[a,b],[c,d]]", 'mat(delim: "[", a, b; c, d)'),
    ("((1,0),(0,1))", "mat(1, 0; 0, 1)"),
    ("text(abc) + x", '"abc" + x'),
    ('f(x) = {(1, "a"),(2, "b"):}', 'f (x) = cases(1 quad "a", 2 quad "b")'),
    ("a, b", "a, b"),
]


@pytest.mark.parametrize(("src", "expected"), TYPST_CASES)
def test_hybrid_to_typst(src: str, expected: str) -> None:
    assert hybrid_to_typst(src) == expected


# ============================================================================
# Interpreter: structure and robustness
# ============================================================================


def test_interpret_returns_math_token_metadata() -> None:
    info = interpret_hybrid("  x^2  ")
    assert info["source"] == "x^2"
    assert info["normalized"] == info["latex"] == "x^{2}"
    assert info["typst"] == "x^(2)"
    assert info["dialect"] == "hybrid"


def test_ast_is_json_serializable() -> None:
    ast = interpret_hybrid("sum_(i=1)^n [[a,b],[c,d]] + sqrt(x)/y")["ast"]
    assert json.loads(json.dumps(ast))["type"] in {"seq", "script", "frac", "leaf"}


def test_parse_returns_navigable_tree() -> None:
    tree, _ = parse_hybrid("a/b")
    assert type(tree).__name__ == "Frac"
    assert tree.num.value == "a" and tree.den.value == "b"


@pytest.mark.parametrize(
    "src", ["", "   ", "(", ")", "x^", "_2", "frac", "sqrt", "[[", "{:", '"open']
)
def test_malformed_input_never_raises(src: str) -> None:
    assert isinstance(hybrid_to_latex(src), str)
    assert isinstance(hybrid_to_typst(src), str)


def test_random_input_never_raises_and_keeps_braces_balanced() -> None:
    pieces = [
        "x", "1", "2.5", "(", ")", "[", "]", "{", "}", "(:", ":)", "{:", ":}", "|", "||", "^",
        "_", "/", "sum", "int", "sqrt", "frac", "root", "hat", "bb", "text(a b)", '"q"', "sin",
        "lim", "alpha", "oo", "->", "<=", "=", ",", ";", "+", "-", "*", " ", "\\", "#", "$", "&",
        "%", "`", "~", "@", "abs", "floor", "stackrel", "=>", "!in", "...",
    ]  # fmt: skip
    rng = random.Random(7)
    for _ in range(3000):
        src = "".join(rng.choice(pieces) for _ in range(rng.randint(0, 14)))
        latex = hybrid_to_latex(src)
        hybrid_to_typst(src)
        plain = latex.replace("\\{", "").replace("\\}", "")
        assert plain.count("{") == plain.count("}"), (src, latex)


# ============================================================================
# Plugin: inline math
# ============================================================================


def md_with(*, fence: bool = True, **kw: object) -> MarkdownIt:
    kw.setdefault("fence_names", ("math", "asciimath", "am") if fence else ())
    return MarkdownIt("commonmark").use(math_plugin, **kw)


def test_inline_dollar_backtick_is_interpreted() -> None:
    out = md_with().render("Sum: $`sum_(i=1)^n i`$ done")
    assert 'data-dialect="hybrid"' in out
    assert r"\(\sum_{i = 1}^{n} i\)" in out


def test_inline_leaves_code_spans_and_plain_dollars_alone() -> None:
    out = md_with().render("a `code` b $5 and $10 c")
    assert "<code>code</code>" in out
    assert "math-inline" not in out
    assert "$5 and $10" in out


def test_backticks_option_claims_code_spans() -> None:
    out = md_with(backticks=True).render("a `x^2` b ``literal`` c")
    assert out.count("math-inline") == 1
    assert "<code>literal</code>" in out


def test_inline_rules_can_be_disabled() -> None:
    out = md_with(dollar_backtick=False, dollar_math=False).render("$`x`$")
    assert "math-inline" not in out


@pytest.mark.parametrize("src", ["$``$", "$` `$", "$`x", "$`a\nb`$"])
def test_incomplete_or_empty_inline_math_is_text(src: str) -> None:
    assert "math-inline" not in md_with().render(src)


# ============================================================================
# Plugin: fenced blocks
# ============================================================================


def test_fenced_block_renders_display_equation() -> None:
    out = md_with().render("```asciimath\nx = (-b +- sqrt(b^2-4ac))/(2a)\n```\n")
    assert 'class="math-block equation"' in out
    assert r"\[x = \frac{- b \pm \sqrt{b^{2} - 4 a c}}{2 a}\]" in out
    assert "equation-number" not in out  # unlabeled blocks are not numbered


@pytest.mark.parametrize(
    "info", ["asciimath {#eq-a}", "am {#eq-a}", "asciimath (eq-a)", "am (eq-a)"]
)
def test_fenced_block_label_gets_id_and_number(info: str) -> None:
    out = md_with().render(f"```{info}\nx = 1/2\n```\n")
    assert 'id="eq-a"' in out
    assert '<span class="equation-number">(1)</span>' in out


def test_labels_register_cross_references() -> None:
    md = md_with()
    env: dict = {}
    md.render("```asciimath {#eq-a}\na=b\n```\n\n```am {#eq-b}\nc=d\n```\n", env)
    assert env["mathmark_references"]["eq-a"]["number"] == "1"
    assert env["mathmark_references"]["eq-b"]["number"] == "2"
    assert env["mathmark_references"]["eq-b"]["kind"] == "equation"


def test_number_equations_option_numbers_unlabeled_blocks() -> None:
    out = md_with(number_equations=True).render("```asciimath\na=b\n```\n")
    assert "(1)" in out


def test_other_fences_are_untouched() -> None:
    out = md_with().render("```python\nx = 1\n```\n\n```asciimathx\ny\n```\n")
    assert "language-python" in out
    assert "math-block" not in out


def test_fence_support_can_be_disabled() -> None:
    out = md_with(fence=False).render("```asciimath\nx\n```\n")
    assert "math-block" not in out and "<code" in out


# ============================================================================
# Plugin: integration with the rest of MathMark
# ============================================================================


def test_works_alongside_math_translate_and_shares_numbering() -> None:
    md = MarkdownIt("commonmark").use(math_translate_plugin).use(math_plugin)
    src = (
        "$$ a = b $$ (eq-one)\n\n"
        "```asciimath {#eq-two}\nc = d\n```\n\n"
        "$$ e = f $$ (eq-three)\n\n"
        "Inline $`x/y`$ and $z^2$.\n"
    )
    env: dict = {}
    out = md.render(src, env)
    assert [env["mathmark_references"][k]["number"] for k in ("eq-one", "eq-two", "eq-three")] == [
        "1",
        "2",
        "3",
    ]
    assert out.count("equation-number") == 3
    assert 'data-dialect="hybrid" data-source="x/y"' in out


def test_full_pipeline_html() -> None:
    src = (
        "# T\n\nInline $`sum_(i=1)^n i`$.\n\n"
        "```asciimath {#eq-s}\nsum_(i=1)^n i = (n(n+1))/2\n```\n\nSee [[#eq-s]].\n"
    )
    out = render_mathmark(src, standalone=False)
    assert r"\sum_{i = 1}^{n} i = \frac{n (n + 1)}{2}" in out
    assert ">Equation 1</a>" in out


def test_full_pipeline_latex_typst_markdown_and_plain() -> None:
    src = "Inline $`x/y`$.\n\n```asciimath {#eq-s}\na = sqrt(b)\n```\n"
    latex = render_mathmark(src, output_format="latex")
    assert r"$\frac{x}{y}$" in latex
    assert "\\begin{equation}\\label{eq-s}\na = \\sqrt{b}\n\\end{equation}" in latex

    typst = render_mathmark(src, output_format="typst")
    assert "$(x)/(y)$" in typst
    assert "$ a = sqrt(b) $" in typst

    markdown = render_mathmark(src, output_format="markdown")
    assert r"$\frac{x}{y}$" in markdown

    plain = render_mathmark(src, output_format="plain")
    assert "x/y" in plain and "a = sqrt(b)" in plain


def test_math_translate_still_handles_dollar_math() -> None:
    out = render_mathmark("Euler $e^(i pi) + 1 = 0$ and costs $5 and $10", standalone=False)
    assert out.count("math-inline") == 1
    assert "$5 and $10" in out


# --- dollar math ($ inline, $$ display, labels) ------------------------------------------------


def test_single_dollar_inline_and_currency() -> None:
    out = md_with().render("costs $5 and $10, but $x/y$ is math")
    assert out.count("math-inline") == 1 and "\\frac{x}{y}" in out
    assert "costs $5 and $10" in out


def test_double_dollar_display_single_and_multi_line() -> None:
    out = md_with().render("$$ sqrt(x) $$\n\n$$\nsum_(i=1)^n i\n=\n(n(n+1))/2\n$$")
    assert out.count("math-block") == 2 and "\\sum_{i = 1}^{n}" in out


@pytest.mark.parametrize("suffix", ["{eq1}", "{#eq1}", "(eq1)"])
def test_allow_labels_captures_label_suffix(suffix: str) -> None:
    out = md_with().render(f"$$a=1$$ {suffix}")
    assert 'id="eq1"' in out and "(1)" in out


def test_labels_can_be_disabled() -> None:
    out = md_with(allow_labels=False).render("$$a=1$$ {eq1}")
    assert 'id="eq1"' not in out


def test_dollar_math_can_be_disabled() -> None:
    out = md_with(dollar_math=False).render("$x/y$\n\n$$a=1$$ {eq1}")
    assert "math-inline" not in out and "math-block" not in out


def test_labelled_dollar_equation_is_referencable() -> None:
    out = render_mathmark("$$a=1$$ {eq1}\n\nsee [[#eq1]]", standalone=False)
    assert 'id="eq1"' in out and 'href="#eq1"' in out
