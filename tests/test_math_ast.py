"""Unit tests for the Math AST parser and dialect normalizer."""

from __future__ import annotations

from mathmark.plugins.math import guess_math_dialect, normalize_math


def check_latex(expr: str, expected: str) -> None:
    info = normalize_math(expr)
    assert info["normalized"] == expected


def check_typst(expr: str, expected: str) -> None:
    info = normalize_math(expr)
    assert info["typst"] == expected


def test_sum() -> None:
    check_latex("sum_(i=1)^n i", r"\sum_{i = 1}^{n} i")
    check_typst("sum_(i=1)^n i", "sum_(i = 1)^(n) i")


def test_sqrt_and_root() -> None:
    check_latex("sqrt(x^2 + y^2)", r"\sqrt{x^{2} + y^{2}}")
    check_latex("root(3, x + 1)", r"\sqrt[3]{x + 1}")


def test_curried_roots_use_hybrid_grouping_in_auto_mode() -> None:
    for source in ("root(3)(27)", "root (3) (27)", "root(1+(2))(27)"):
        info = normalize_math(source)
        assert guess_math_dialect(source) == "hybrid"
        assert info["latex"].startswith(r"\sqrt[")
        assert info["latex"].endswith("{27}")
        assert info["diagnostics"] == []
    check_latex("root(3)(27)", r"\sqrt[3]{27}")
    check_typst("root(3)(27)", "root(3, 27)")


def test_floor_ceil_abs_norm() -> None:
    check_latex(
        "floor(x/2) + ceil(y/2)",
        r"\lfloor \frac{x}{2} \rfloor + \lceil \frac{y}{2} \rceil",
    )
    check_latex("abs(alpha - beta) <= epsilon", r"\left|\alpha - \beta\right| \le \epsilon")
    check_latex("norm(x)", r"\left\lVert x \right\rVert")


def test_relations_and_sets() -> None:
    check_latex("x -> y in RR", r"x \to y \in \mathbb{R}")


def test_accents() -> None:
    check_latex("hat(x) + bar(y) + vec(v)", r"\hat{x} + \bar{y} + \vec{v}")
    check_latex("dot(x) + ddot(x) + tilde(z)", r"\dot{x} + \ddot{x} + \tilde{z}")


def test_matrix() -> None:
    check_latex(
        "mat((1, 2), (3, 4))",
        r"\begin{bmatrix} 1 & 2 \\ 3 & 4 \end{bmatrix}",
    )
    check_typst("mat((1, 2), (3, 4))", "mat((1, 2), (3, 4))")


def test_cases() -> None:
    check_latex(
        "cases((x^2, x >= 0), (-x, x < 0))",
        r"\begin{cases} x^{2} & x \ge 0 \\ - x & x < 0 \end{cases}",
    )


def test_latex_passthrough() -> None:
    info = normalize_math(r"\sum_{i=1}^{n} i = \frac{n(n+1)}{2}")
    assert info["dialect"] == "latex"
    assert info["normalized"] == r"\sum_{i=1}^{n} i = \frac{n(n+1)}{2}"
