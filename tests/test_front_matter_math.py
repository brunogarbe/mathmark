"""Title, subtitle and abstract may contain inline Markdown and math."""

from __future__ import annotations

from mathmark import render_mathmark

SRC = (
    "---\n"
    'title: "Energy $E = m c^2$ and *more*"\n'
    'subtitle: "On $x/y$"\n'
    'abstract: "We show $a_1 + b_2 = c$."\n'
    "---\n\n# Body\n"
)


def test_html_header_renders_math_and_markdown() -> None:
    out = render_mathmark(SRC)
    assert '<h1>Energy <span class="math-inline"' in out and "<em>more</em>" in out
    assert out.count('class="math-inline"') >= 3
    assert 'On <span class="math-inline"' in out


def test_html_title_tag_is_plain_text() -> None:
    out = render_mathmark(SRC)
    assert "<title>Energy E = m c^2 and more</title>" in out


def test_env_has_rendered_and_token_fields() -> None:
    env: dict = {}
    render_mathmark(SRC, env=env)
    assert set(env["front_matter_rendered"]) == {"title", "subtitle", "abstract"}
    assert env["front_matter_tokens"]["title"]


def test_front_matter_math_does_not_affect_equation_numbering() -> None:
    out = render_mathmark(SRC + "\n$$a=1$$ {eq1}\n")
    assert '<span class="equation-number">(1)</span>' in out


def test_latex_and_plain_formats() -> None:
    tex = render_mathmark(SRC, output_format="latex")
    assert r"\title{Energy $" in tex and r"\large" in tex
    assert r"\begin{abstract}" in tex and r"\$" not in tex.split(r"\maketitle")[0]
    plain = render_mathmark(SRC, output_format="plain")
    assert plain.startswith("Energy E = m c^2 and more\n====")


def test_html_in_title_is_escaped_by_default() -> None:
    out = render_mathmark('---\ntitle: "A <b>b</b> $x$"\n---\nx')
    assert "<b>b</b>" not in out and "&lt;b&gt;" in out
