"""Malformed input and export recovery contracts."""

import pytest

from mathmark.plugins.math.ast import normalize_math
from mathmark.plugins.math.hybrid import interpret_hybrid


@pytest.mark.parametrize(
    "source, message",
    [
        (r"\frac{a}", "missing required"),
        (r"\begin{matrix}a\end{cases}", "mismatched environment"),
        ("(" * 400 + "x" + ")" * 400, "nesting"),
        ("x" * 100001, "characters"),
    ],
)
def test_invalid_input_has_diagnostics(source, message):
    result = interpret_hybrid(source)
    assert any(message in item for item in result["diagnostics"])
    assert result["conversion_status"] == "unsupported"
    assert result["diagnostic_details"][0]["end"] == len(source)


def test_unknown_command_survives_typst_export():
    result = interpret_hybrid(r"\unknown{x}")
    assert "unsupported LaTeX" in result["typst"]
    assert "unknown" in result["typst"]


def test_nested_latex_fraction_uses_structural_conversion():
    result = normalize_math(r"\frac{a}{\frac{b}{c}}", dialect="latex")
    assert result["typst"] == "(a)/((b)/(c))"
    assert result["diagnostics"] == []


def test_environment_does_not_split_grouped_alignment_character():
    result = interpret_hybrid(r"\begin{aligned}\frac{a&b}{c}&=d\end{aligned}")
    assert not result["diagnostics"]
    assert len(result["ast"]["rows"][0]) == 2


def test_empty_argument_is_explicit():
    assert interpret_hybrid(r"\frac{a}{}")["diagnostics"] == []
