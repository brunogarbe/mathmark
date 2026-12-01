"""Function names written against their argument: ``sinx``, ``sin^2x``, ``sinθ``, ``logx``, ``tgx``.

A function name is recognised wherever it starts, so it needs no space before its argument. The
function takes **one** operand (with that operand's own scripts); what follows is not part of the
application, which is why ``sin2π/x`` is ``sin 2`` followed by the fraction ``π/x``.
"""

from __future__ import annotations

import shutil
import subprocess

import pytest

from mathmark.plugins.math import hybrid_to_latex, hybrid_to_typst, interpret_hybrid


def latex(expr: str) -> str:
    result = interpret_hybrid(expr)
    assert result["diagnostics"] == [], result["diagnostics"]
    return result["latex"]


@pytest.mark.parametrize(
    ("expr", "expected"),
    [
        ("sinx", r"\sin x"),
        ("cosx", r"\cos x"),
        ("tgx", r"\operatorname{tg} x"),
        ("logx", r"\log x"),
        ("lnx", r"\ln x"),
        ("sinθ", r"\sin \theta"),
        ("cos2θ", r"\cos 2 \theta"),
        ("sin^2x", r"\sin^{2} x"),
        ("sin²x", r"\sin^{2} x"),
        ("arcsinx", r"\arcsin x"),
        ("sinhx", r"\sinh x"),
        ("log_2x", r"\log_{2} x"),
    ],
)
def test_a_function_name_needs_no_space_before_its_argument(expr: str, expected: str) -> None:
    assert latex(expr) == expected


@pytest.mark.parametrize(
    ("expr", "expected"),
    [
        ("sinx/x", r"\frac{\sin x}{x}"),
        ("sin(2π)/x", r"\frac{\sin (2 \pi)}{x}"),
        ("sin^2x/x", r"\frac{\sin^{2} x}{x}"),
        ("sin²x/x", r"\frac{\sin^{2} x}{x}"),
        ("sinx/cosx", r"\frac{\sin x}{\cos x}"),
        ("logx/y", r"\frac{\log x}{y}"),
        ("tgx/x", r"\frac{\operatorname{tg} x}{x}"),
        ("2sinx/x", r"\frac{2 \sin x}{x}"),
        ("sin^2(x)/x", r"\frac{\sin^{2} (x)}{x}"),
    ],
)
def test_a_function_with_its_argument_is_one_fraction_operand(expr: str, expected: str) -> None:
    assert latex(expr) == expected


@pytest.mark.parametrize(
    ("expr", "expected"),
    [
        ("sin2π/x", r"\sin 2 \frac{\pi}{x}"),
        ("sin 2π/x", r"\sin 2 \frac{\pi}{x}"),
        ("sinπx/x", r"\sin \pi \frac{x}{x}"),
        ("sin(x)cos(y)/z", r"\sin (x) \frac{\cos (y)}{z}"),
        ("1/sin2π", r"\frac{1}{\sin 2} \pi"),
    ],
)
def test_what_follows_the_argument_is_not_part_of_the_function(expr: str, expected: str) -> None:
    assert latex(expr) == expected


@pytest.mark.parametrize(
    ("expr", "expected"),
    [
        ("sinx^2", r"\sin x^{2}"),
        ("sin x_1^2", r"\sin x_{1}^{2}"),
        ("sin(x)^2", r"\sin (x)^{2}"),
        ("sinx+cosx", r"\sin x + \cos x"),
        ("sinx cosx", r"\sin x \cos x"),
        ("sin2x=2sinxcosx", r"\sin 2 x = 2 \sin x \cos x"),
        ("lim_(x->0)sinx/x", r"\lim_{x \to 0} \frac{\sin x}{x}"),
    ],
)
def test_arguments_keep_their_scripts_and_operators_end_the_application(
    expr: str, expected: str
) -> None:
    assert latex(expr) == expected


@pytest.mark.parametrize("name", ["tg", "ctg", "arctg", "arcctg"])
def test_tangent_and_cotangent_aliases(name: str) -> None:
    assert latex(f"{name}x") == rf"\operatorname{{{name}}} x"
    assert latex(f"{name}(x)") == rf"\operatorname{{{name}}} (x)"
    assert hybrid_to_typst(f"{name}x") == f'op("{name}") x'


def test_longer_names_win_over_their_prefixes() -> None:
    assert latex("arctgx") == r"\operatorname{arctg} x"
    assert latex("arcsinx") == r"\arcsin x"
    assert latex("sinhx") == r"\sinh x"
    assert latex("tanx") == r"\tan x"


def test_typst_output_has_no_literal_grouping_parentheses() -> None:
    assert hybrid_to_typst("sinx^2") == "sin x^(2)"
    assert hybrid_to_typst("sin2π/x") == "sin 2 (pi)/(x)"
    assert hybrid_to_typst("sinx/x") == "(sin x)/(x)"


TYPST_SAMPLES = [
    "sinx",
    "sin^2x",
    "sin²x/x",
    "sinx^2",
    "sin2π/x",
    "sin(2π)/x",
    "tgx + ctgx + arctgx + arcctgx",
    "logx/y",
    "sinθ",
]


@pytest.mark.skipif(shutil.which("typst") is None, reason="typst is not installed")
def test_joined_functions_compile_with_typst(tmp_path) -> None:
    source = "\n\n".join(f"$ {hybrid_to_typst(sample)} $" for sample in TYPST_SAMPLES) + "\n"
    (tmp_path / "functions.typ").write_text(source, encoding="utf-8")
    result = subprocess.run(
        ["typst", "compile", str(tmp_path / "functions.typ"), str(tmp_path / "functions.pdf")],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr[:800]


def test_latex_translation_is_stable_for_the_spaced_forms() -> None:
    assert hybrid_to_latex("sin x/x") == hybrid_to_latex("sinx/x")
    assert hybrid_to_latex("sin θ") == hybrid_to_latex("sinθ")
    assert hybrid_to_latex("log x") == hybrid_to_latex("logx")
