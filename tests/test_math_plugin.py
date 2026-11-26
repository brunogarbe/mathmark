"""Tests for the unified math plugin (`mathmark.plugins.math`)."""

from __future__ import annotations

import pytest
from markdown_it import MarkdownIt

from mathmark import render_mathmark
from mathmark.plugins.math import math_plugin


def render(src: str, **kw: object) -> tuple[str, dict]:
    md = MarkdownIt("commonmark").use(math_plugin, **kw)
    env: dict = {}
    return md.render(src, env), env


def test_one_numbering_sequence_across_dollar_and_fences() -> None:
    src = (
        "$$a=1$$ {eq1}\n\n"
        "```math {#eq2}\nb^2\n```\n\n"
        "```asciimath (eq3)\nx/y\n```\n\n"
        "$$ c $$ (eq4)\n"
    )
    out, env = render(src)
    numbers = [env["mathmark_references"][k]["number"] for k in ("eq1", "eq2", "eq3", "eq4")]
    assert numbers == ["1", "2", "3", "4"]
    assert out.count("equation-number") == 4


def test_label_forms_are_uniform_for_dollar_and_fences() -> None:
    for src in (
        "$$a=1$$ {eq}",
        "$$a=1$$ {#eq}",
        "$$a=1$$ (eq)",
        "```math (eq)\na=1\n```",
        "```math {eq}\na=1\n```",
        "```asciimath {#eq}\na=1\n```",
    ):
        out, env = render(src)
        assert 'id="eq"' in out, src
        assert env["mathmark_references"]["eq"]["number"] == "1", src


def test_unlabelled_math_fence_has_no_stray_label() -> None:
    out, env = render("```math\nx^2\n```")
    assert 'id="math"' not in out and "equation-number" not in out
    assert "mathmark_references" not in env


def test_latex_and_other_fences_stay_code() -> None:
    out, _ = render("```latex\n\frac{a}{b}\n```\n\n```python\nx = 1\n```")
    assert out.count("<pre") == 2 and "math-block" not in out


@pytest.mark.parametrize(
    ("dialect", "expr", "expected"),
    [
        ("latex", r"\frac{a}{b}", r"\frac{a}{b}"),
        ("hybrid", "x/y", r"\frac{x}{y}"),
        ("typst", "mat(1, 2; 3, 4)", "bmatrix"),
    ],
)
def test_dialect_option_forces_a_converter(dialect: str, expr: str, expected: str) -> None:
    out, _ = render(f"${expr}$", dialect=dialect)
    assert expected in out and f'data-dialect="{dialect}"' in out


def test_front_matter_math_key_sets_document_dialect() -> None:
    out = render_mathmark("---\nmath: hybrid\n---\n$a/b$", standalone=False)
    assert 'data-dialect="hybrid"' in out
    legacy = render_mathmark("---\nmath: asciimath\n---\n$a/b$", standalone=False)
    assert 'data-dialect="hybrid"' in legacy  # removed name, kept as an alias


def test_invalid_dialect_is_rejected() -> None:
    with pytest.raises(ValueError, match="Unknown math dialect"):
        MarkdownIt("commonmark").use(math_plugin, dialect="mathml")


def test_github_style_dollar_backtick_is_always_hybrid() -> None:
    out, _ = render("$`x/y`$ and $x$")
    assert out.count('data-dialect="hybrid"') >= 1 and r"\frac{x}{y}" in out


def test_currency_and_escapes_stay_text() -> None:
    out, _ = render(r"costs $5 and $10, \$x\$ and $ y $")
    assert "math-inline" not in out


def test_reconfiguring_replaces_rules_instead_of_duplicating() -> None:
    md = MarkdownIt("commonmark").use(math_plugin).use(math_plugin, dollar_math=False)
    assert "math-inline" not in md.render("$x/y$")
    assert md.core.ruler.get_all_rules().count("math_translate") == 1


def test_math_in_headings_and_lists_is_converted() -> None:
    out, _ = render("# T $x/y$\n\n- item $a^2$\n")
    assert out.count("math-inline") == 2 and r"\frac{x}{y}" in out


@pytest.mark.parametrize(
    ("src", "is_math"),
    [
        ("$x$", True),
        ("$2x$", True),  # digits are fine inside
        ("$5$", True),
        ("a $x + y$ b", True),
        ("$ x$", False),  # whitespace after the opening $
        ("$x $", False),  # whitespace before the closing $
        ("$x$5", False),  # closing $ followed by a digit
        ("costs $5 and $10", False),
        ("$20,000 and $30,000", False),
        (r"\$x\$", False),  # escaped dollars
        (r"$a\$b$", True),  # escaped dollar inside math
        ("$x", False),  # unclosed
        ("$$", False),
        ("$x$.", True),  # punctuation after is fine
        ("($x$)", True),
    ],
)
def test_pandoc_dollar_rules(src: str, is_math: bool) -> None:
    out, _ = render(src)
    assert ("math-inline" in out) is is_math, (src, out)


def test_inline_math_may_span_a_soft_line_break() -> None:
    out, _ = render("see $a +\nb$ here")
    assert out.count("math-inline") == 1


def test_escaped_dollar_stays_a_dollar_in_text() -> None:
    out, _ = render(r"cost \$5 total and $x$")
    assert "cost $5 total" in out and out.count("math-inline") == 1
