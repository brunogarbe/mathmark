"""How ``/`` builds a fraction: the tight run of operands on each side, not a single symbol.

A *tight run* is written without spaces and without operators between its parts, so ``abc/d`` is
one fraction while ``a c/d`` and ``a+c/d`` only fraction the part next to the slash.
"""

from __future__ import annotations

import pytest

from mathmark.plugins.math import hybrid_to_latex, hybrid_to_typst, interpret_hybrid
from mathmark.plugins.math.asciimath import Token, tokenize


def latex(expr: str) -> str:
    result = interpret_hybrid(expr)
    assert result["diagnostics"] == [], result["diagnostics"]
    return result["latex"]


@pytest.mark.parametrize(
    ("expr", "expected"),
    [
        ("abc/d", r"\frac{a b c}{d}"),
        ("dx/dy", r"\frac{d x}{d y}"),
        ("1/2π", r"\frac{1}{2 \pi}"),
        ("d^2y/dx^2", r"\frac{d^{2} y}{d x^{2}}"),
        ("d²y/dx²", r"\frac{d^{2} y}{d x^{2}}"),
    ],
)
def test_a_tight_run_on_each_side_is_the_fraction(expr: str, expected: str) -> None:
    assert latex(expr) == expected


@pytest.mark.parametrize(
    ("expr", "expected"),
    [
        ("a+c/d", r"a + \frac{c}{d}"),
        ("a c/d", r"a \frac{c}{d}"),
        ("a-c/d", r"a - \frac{c}{d}"),
        ("a=c/d", r"a = \frac{c}{d}"),
        ("a<=c/d", r"a \le \frac{c}{d}"),
        ("a xx c/d", r"a \times \frac{c}{d}"),
        ("a in c/d", r"a \in \frac{c}{d}"),
        ("a,c/d", r"a, \frac{c}{d}"),
        ("c/d+e", r"\frac{c}{d} + e"),
        ("c/d e", r"\frac{c}{d} e"),
        ("c/d=e", r"\frac{c}{d} = e"),
        ("a/b+c/d", r"\frac{a}{b} + \frac{c}{d}"),
    ],
)
def test_spaces_and_operators_end_the_run(expr: str, expected: str) -> None:
    assert latex(expr) == expected


@pytest.mark.parametrize(
    ("expr", "expected"),
    [
        ("a / b", r"\frac{a}{b}"),
        ("a /b", r"\frac{a}{b}"),
        ("a/ b", r"\frac{a}{b}"),
        ("a c / d e", r"a \frac{c}{d} e"),
    ],
)
def test_spaces_around_the_slash_itself_are_allowed(expr: str, expected: str) -> None:
    assert latex(expr) == expected


@pytest.mark.parametrize(
    ("expr", "expected"),
    [
        ("(a+c)/d", r"\frac{a + c}{d}"),
        ("a/(b+c)", r"\frac{a}{b + c}"),
        ("x(a+b)/c", r"\frac{x (a + b)}{c}"),
        ("n(n+1)/2", r"\frac{n (n + 1)}{2}"),
        ("n!/k!", r"\frac{n !}{k !}"),
        ("f'(x)/g'(x)", r"\frac{f ' (x)}{g ' (x)}"),
        ("x^2/y^2", r"\frac{x^{2}}{y^{2}}"),
        ("e^(-x)/2", r"\frac{e^{- x}}{2}"),
        ("sqrt(x)/2", r"\frac{\sqrt{x}}{2}"),
        ("|x|/2", r"\frac{\left| x \right|}{2}"),
        ("∂²f/∂x²", r"\frac{\partial^{2} f}{\partial x^{2}}"),
        ("a/-b", r"\frac{a}{- b}"),
        ("-x/y", r"- \frac{x}{y}"),
    ],
)
def test_operands_are_groups_scripts_functions_and_ordinary_symbols(
    expr: str, expected: str
) -> None:
    assert latex(expr) == expected


@pytest.mark.parametrize(
    ("expr", "expected"),
    [
        ("a/b/c", r"\frac{\frac{a}{b}}{c}"),
        ("a/(b/c)", r"\frac{a}{\frac{b}{c}}"),
        ("(dy)/(du)(du)/(dx)", r"\frac{d y}{d u} \frac{d u}{d x}"),
    ],
)
def test_chains_nest_to_the_left_and_a_fraction_ends_a_run(expr: str, expected: str) -> None:
    assert latex(expr) == expected


def test_a_bracketed_denominator_ends_at_its_bracket() -> None:
    assert latex("1/(2π) e^x") == r"\frac{1}{2 \pi} e^{x}"
    assert latex("1/(2π)e^x") == r"\frac{1}{2 \pi} e^{x}"
    assert latex("a/(b)c") == r"\frac{a}{b} c"


@pytest.mark.parametrize(
    "denominator",
    [r"\left(b\right)", r"\left[b\right]", r"\left|b\right|"],
)
def test_explicit_latex_delimiters_end_the_denominator(denominator: str) -> None:
    result = interpret_hybrid(f"a/{denominator}c")
    assert result["diagnostics"] == []
    group = interpret_hybrid(denominator)
    assert result["latex"] == rf"\frac{{a}}{{{group['latex']}}} c"
    assert result["typst"] == f"(a)/({group['typst']}) c"


@pytest.mark.parametrize("bars", ["||", "‖"])
def test_norm_delimiters_group_a_complete_denominator(bars: str) -> None:
    expr = f"1/{bars}x{bars}y"
    assert latex(expr) == r"\frac{1}{\left\| x \right\|} y"
    assert hybrid_to_typst(expr) == "(1)/(||x||) y"


def test_function_and_its_argument_form_one_operand() -> None:
    assert latex("sin x/x") == r"\frac{\sin x}{x}"
    assert latex("sin(x)/x") == r"\frac{\sin (x)}{x}"
    assert latex("2 sin x/x") == r"2 \frac{\sin x}{x}"


def test_limits_and_big_operators_are_not_part_of_the_numerator() -> None:
    assert latex("lim_(x->0)(sin x)/x") == r"\lim_{x \to 0} \frac{\sin x}{x}"
    assert latex("max_i a_i/n") == r"\max_{i} \frac{a_{i}}{n}"
    assert latex("sum_(i=1)^n i/n") == r"\sum_{i = 1}^{n} \frac{i}{n}"
    assert latex("int_0^1 x/2 dx") == r"\int_{0}^{1} \frac{x}{2} d x"


def test_inside_brackets_and_environments() -> None:
    assert latex("(a+bc/d)") == r"\left( a + \frac{b c}{d} \right)"
    assert latex(r"\left( ab/c \right)") == r"\left( \frac{a b}{c} \right)"
    assert latex(r"\begin{aligned} ab/c &= d \\ e &= fg/h \end{aligned}") == (
        r"\begin{aligned} \frac{a b}{c} & = d \\ e & = \frac{f g}{h} \end{aligned}"
    )
    assert latex(r"\frac{ab/c}{d}") == r"\frac{\frac{a b}{c}}{d}"


def test_double_slash_is_a_plain_slash() -> None:
    assert latex("a//b") == "a / b"


def test_typst_follows_the_same_grouping() -> None:
    assert hybrid_to_typst("abc/d") == "(a b c)/(d)"
    assert hybrid_to_typst("a+c/d") == "a + (c)/(d)"
    assert hybrid_to_latex("1/2π") == r"\frac{1}{2 \pi}"


def test_tokens_remember_whitespace_but_compare_equal_without_it() -> None:
    tokens = tokenize("a b/c")
    assert [t.space_before for t in tokens] == [False, True, False, False]
    assert tokenize("a b") == [Token("id", "a"), Token("id", "b")]
