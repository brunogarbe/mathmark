"""Malformed input and export recovery contracts."""

import pytest

from mathmark import render_mathmark
from mathmark.plugins.math.ast import normalize_math
from mathmark.plugins.math.hybrid import hybrid_to_latex, hybrid_to_typst, interpret_hybrid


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


@pytest.mark.parametrize("dialect", ["auto", "typst", "hybrid", "latex", "asciimath"])
@pytest.mark.parametrize(
    "source, message",
    [
        ("(" * 400 + "x" + ")" * 400, "nesting"),
        ("x" * 100001, "characters"),
        ("x " * 10001, "tokens"),
        ("a" + "/a" * 1000, "recursion"),
    ],
)
def test_limits_apply_to_every_dialect(dialect, source, message):
    result = normalize_math(source, dialect)
    assert result["conversion_status"] == "unsupported"
    assert any(message in item for item in result["diagnostics"])
    assert result["diagnostic_details"][0]["end"] == len(source.strip())


@pytest.mark.parametrize(
    "translate, field", [(hybrid_to_latex, "latex"), (hybrid_to_typst, "typst")]
)
def test_direct_translators_recover_from_serialization_recursion(translate, field):
    source = "a" + "/a" * 1000
    result = interpret_hybrid(source)
    assert result["conversion_status"] == "unsupported"
    assert translate(source) == result[field]


def test_default_render_recovers_from_deep_math():
    source = "(" * 400 + "x" + ")" * 400
    with pytest.warns(UserWarning, match="nesting"):
        output = render_mathmark(f"${source}$", standalone=False)
    assert "math-inline" in output
