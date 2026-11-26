"""Regression tests for path confinement, inline math, Typst escaping and front matter."""

from __future__ import annotations

from pathlib import Path

import pytest
from markdown_it import MarkdownIt

from mathmark import render_mathmark
from mathmark.plugins.containers import csv_table_plugin
from mathmark.plugins.front_matter_ex import yaml_front_matter_plugin
from mathmark.plugins.include import include_plugin
from mathmark.plugins.math import math_translate_plugin

# --- 1. path confinement ----------------------------------------------------


@pytest.fixture
def sandbox(tmp_path: Path) -> Path:
    base = tmp_path / "base"
    base.mkdir()
    (base / "inner.md").write_text("INNER-CONTENT\n", encoding="utf-8")
    (base / "data.csv").write_text("a,b\n1,2\n", encoding="utf-8")
    (tmp_path / "secret.md").write_text("SECRET-CONTENT\n", encoding="utf-8")
    (tmp_path / "secret.csv").write_text("x,y\n9,9\n", encoding="utf-8")
    return base


def _include_md(base: Path, **kw: object) -> MarkdownIt:
    return MarkdownIt("commonmark").use(include_plugin, base_dir=base, **kw)


def test_include_inside_base_works(sandbox: Path) -> None:
    assert "INNER-CONTENT" in _include_md(sandbox).render("!include inner.md\n")


def test_include_parent_escape_blocked(sandbox: Path) -> None:
    out = _include_md(sandbox).render("!include ../secret.md\n")
    assert "SECRET-CONTENT" not in out
    assert "outside allowed directories" in out


def test_include_absolute_path_blocked(sandbox: Path) -> None:
    secret = (sandbox.parent / "secret.md").as_posix()
    out = _include_md(sandbox).render(f"!include {secret}\n")
    assert "SECRET-CONTENT" not in out


def test_include_escape_strict_raises(sandbox: Path) -> None:
    with pytest.raises(PermissionError):
        _include_md(sandbox, strict=True).render("!include ../secret.md\n")


def test_include_escape_allowed_when_opted_in(sandbox: Path) -> None:
    out = _include_md(sandbox, allow_outside_base=True).render("!include ../secret.md\n")
    assert "SECRET-CONTENT" in out


def test_include_resource_path_allowed(sandbox: Path) -> None:
    md = _include_md(sandbox)
    out = md.render("!include secret.md\n", {"resource_paths": [".."]})
    assert "SECRET-CONTENT" in out


def test_csv_inside_base_works(sandbox: Path) -> None:
    md = MarkdownIt("commonmark").enable("table").use(csv_table_plugin, base_dir=sandbox)
    assert "<table" in md.render("![c](data.csv){as=table}\n")


def test_csv_escape_blocked(sandbox: Path) -> None:
    md = MarkdownIt("commonmark").enable("table").use(csv_table_plugin, base_dir=sandbox)
    out = md.render("![c](../secret.csv){as=table}\n")
    assert "<table" not in out
    assert "9" not in out.replace("secret.csv", "")


def test_csv_escape_allowed_when_opted_in(sandbox: Path) -> None:
    md = (
        MarkdownIt("commonmark")
        .enable("table")
        .use(csv_table_plugin, base_dir=sandbox, allow_outside_base=True)
    )
    assert "<table" in md.render("![c](../secret.csv){as=table}\n")


# --- 2. inline math dollar rule ---------------------------------------------


def _math(src: str) -> str:
    return MarkdownIt("commonmark").use(math_translate_plugin).render(src)


def test_currency_is_not_math() -> None:
    out = _math("costs $5 and $10 total")
    assert "math-inline" not in out
    assert "$5 and $10" in out


@pytest.mark.parametrize("src", ["$ $", "$ x$", "$x $", "$a$5"])
def test_invalid_dollar_spans_are_text(src: str) -> None:
    assert "math-inline" not in _math(src)


@pytest.mark.parametrize("src", ["$x$", "$x^2$ and $y$", "($a+b$)", "$5x+1$"])
def test_valid_inline_math_still_works(src: str) -> None:
    assert "math-inline" in _math(src)


# --- 3. Typst escaping ------------------------------------------------------


def test_typst_escapes_markup_in_text() -> None:
    out = render_mathmark("price #set x and a_b *c* @ref", output_format="typst")
    assert "\\#set" in out
    assert "a\\_b" in out
    assert "\\@ref" in out
    # emphasis markup emitted by the renderer itself stays unescaped
    assert "_c_" in out


def test_typst_math_not_escaped() -> None:
    out = render_mathmark("$x^2$", output_format="typst")
    assert "$x^(2)$" in out or "$x^2$" in out


def test_typst_escapes_bibliography() -> None:
    src = "::: bibtex\n@article{a,title={A_B #1},year=2000,author={X, Y}}\n:::\n[@a]"
    out = render_mathmark(src, output_format="typst")
    assert "A\\_B \\#1" in out


# --- 4. front matter errors -------------------------------------------------

BAD_FM = "---\ntitle: [unclosed\n---\nBody text\n"


def test_bad_front_matter_warns_and_renders_body() -> None:
    md = MarkdownIt("commonmark").use(yaml_front_matter_plugin)
    env: dict = {}
    with pytest.warns(UserWarning, match="Invalid YAML front matter"):
        out = md.render(BAD_FM, env)
    assert "Body text" in out
    assert env["front_matter"] == {}
    assert "front_matter_error" in env


def test_bad_front_matter_strict_raises() -> None:
    md = MarkdownIt("commonmark").use(yaml_front_matter_plugin, strict=True)
    with pytest.raises(ValueError, match="Invalid YAML front matter"):
        md.render(BAD_FM)


def test_bad_front_matter_full_pipeline() -> None:
    with pytest.warns(UserWarning):
        out = render_mathmark(BAD_FM, standalone=False)
    assert "Body text" in out


# --- 5. raw HTML and unsafe attributes --------------------------------------

from mathmark.plugins.attrs import advanced_attrs_plugin  # noqa: E402


def test_raw_html_escaped_by_default() -> None:
    out = render_mathmark("<script>alert(1)</script>\n\nhi <b>x</b>", standalone=False)
    assert "<script>" not in out
    assert "&lt;script&gt;" in out
    assert "<b>" not in out


def test_raw_html_allowed_when_opted_in() -> None:
    out = render_mathmark("<div>ok</div>", standalone=False, allow_html=True)
    assert "<div>ok</div>" in out


def test_event_handler_attrs_dropped() -> None:
    out = render_mathmark("Para {onclick=alert(1) #x .c}", standalone=False)
    assert "onclick" not in out
    assert 'id="x"' in out and 'class="c"' in out


def test_event_handler_on_link_dropped() -> None:
    out = render_mathmark('[a](http://x){onclick="alert(1)" .l}', standalone=False)
    assert "onclick" not in out
    assert 'href="http://x"' in out and 'class="l"' in out


def test_javascript_url_attr_dropped() -> None:
    out = render_mathmark('Para {href="java\tscript:alert(1)" #p}', standalone=False)
    assert "javascript" not in out.replace("\t", "")
    assert 'id="p"' in out


def test_unsafe_attrs_allowed_when_opted_in() -> None:
    out = render_mathmark("Para {onclick=alert(1)}", standalone=False, allow_unsafe_attrs=True)
    assert 'onclick="alert(1)"' in out


def test_attrs_plugin_isolated_sanitizes_and_opts_out() -> None:
    safe = MarkdownIt("commonmark").use(advanced_attrs_plugin).render("P {onmouseover=x #a}")
    assert "onmouseover" not in safe and 'id="a"' in safe
    unsafe = (
        MarkdownIt("commonmark")
        .use(advanced_attrs_plugin, allow_unsafe=True)
        .render("P {onmouseover=x}")
    )
    assert "onmouseover" in unsafe


# --- 6. include status comments stay invisible comments ---------------------


def test_include_error_is_real_html_comment() -> None:
    out = render_mathmark("before\n!include nofile.md\nafter", standalone=False)
    assert "<!-- Error: File not found: nofile.md -->" in out
    assert "&lt;!--" not in out
    assert "<p>before</p>" in out and "<p>after</p>" in out


def test_user_comment_lookalike_cannot_break_out() -> None:
    out = render_mathmark("<!-- Error: x --><script>alert(1)</script> -->", standalone=False)
    assert "<script>" not in out
    out2 = render_mathmark("<!-- Error: x --> <b>y</b> -->", standalone=False)
    assert "<b>" not in out2


def test_plain_user_html_comment_still_escaped() -> None:
    out = render_mathmark("<!-- my note -->", standalone=False)
    assert "&lt;!-- my note --&gt;" in out


# --- 7. embedded CSS --------------------------------------------------------


def test_html_embeds_css_by_default() -> None:
    out = render_mathmark("# Hi", theme="pubcss")
    assert out.count("<style>") == 2
    assert 'rel="stylesheet"' not in out
    assert "@media screen" in out


def test_html_can_link_css_instead() -> None:
    out = render_mathmark("# Hi", inline_css=False, theme="pubcss")
    assert '<link rel="stylesheet" href="css/pub.css" />' in out
    assert '<link rel="stylesheet" href="css/screen.css" />' in out
    assert "<style>" not in out


def test_front_matter_pubcss_path_is_linked() -> None:
    out = render_mathmark("---\ntheme: pubcss\npubcss_path: my/custom.css\n---\n# Hi")
    assert 'href="my/custom.css"' in out
    assert out.count("<style>") == 1  # screen.css still embedded


def test_fragment_has_no_css() -> None:
    out = render_mathmark("# Hi", standalone=False)
    assert "<style>" not in out and "<link" not in out


# --- 8. rendering bugs found in the full-pipeline example -------------------


def test_display_math_with_attr_id_multiline() -> None:
    out = render_mathmark("$$\nx^2 + y^2\n$$ {#eq-pyth}\n", standalone=False)
    assert 'id="eq-pyth"' in out
    assert "$$" not in out


def test_display_math_with_attr_id_single_line() -> None:
    out = render_mathmark("$$ a = b $$ {#eq-one}\n", standalone=False)
    assert 'id="eq-one"' in out
    assert "$$" not in out


def test_display_math_with_paren_label_still_works() -> None:
    out = render_mathmark("$$\ne^(i pi) + 1 = 0\n$$ (eq-euler)\n", standalone=False)
    assert 'id="eq-euler"' in out


def test_theorem_closing_fence_does_not_leak() -> None:
    out = render_mathmark("::: theorem #t1\nLast line of text.\n:::\n\nAfter.\n", standalone=False)
    assert ":::" not in out
    assert "Last line of text.</p>" in out
    assert "<p>After.</p>" in out


def test_headings_carry_section_numbers() -> None:
    out = render_mathmark("# A\n\n## B\n\n## C\n\n# D\n", standalone=False)
    for number in ("1", "1.1", "1.2", "2"):
        assert f'data-number="{number}"' in out


def test_document_header_headings_are_not_numbered() -> None:
    out = render_mathmark("---\ntitle: T\nabstract: A\n---\n# Intro\n")
    header = out.split("<body>")[1].split("</header>")[0]
    assert "data-number" not in header


# --- 9. HTML themes ---------------------------------------------------------


def test_default_theme_is_default() -> None:
    out = render_mathmark("# Hi")
    assert "--mm-accent" in out  # default.css
    assert "@page" not in out  # not pub.css
    assert "#f5f3ee" not in out  # not demo.css


def test_demo_theme_embeds_demo_css_only() -> None:
    out = render_mathmark("# Hi", theme="demo")
    assert "#f5f3ee" in out
    assert "@page" not in out
    assert out.count("<style>") == 1


def test_theme_from_front_matter_and_override() -> None:
    src = "---\ntheme: demo\n---\n# Hi"
    assert "#f5f3ee" in render_mathmark(src)
    assert "@page" in render_mathmark(src, theme="pubcss")


def test_demo_theme_linked_mode() -> None:
    out = render_mathmark("# Hi", theme="demo", inline_css=False)
    assert '<link rel="stylesheet" href="css/demo.css" />' in out
    assert "<style>" not in out


def test_unknown_theme_raises() -> None:
    with pytest.raises(ValueError, match="Unknown theme"):
        render_mathmark("# Hi", theme="nope")


def test_cli_theme_option(tmp_path: Path) -> None:
    from mathmark.cli import main

    src = tmp_path / "a.md"
    src.write_text("# Hi\n", encoding="utf-8")
    out = tmp_path / "a.html"
    assert main([str(src), "--theme", "demo", "-o", str(out)]) == 0
    assert 'href="css/demo.css"' in out.read_text(encoding="utf-8")
    assert "#f5f3ee" in (tmp_path / "css" / "demo.css").read_text(encoding="utf-8")


# --- 10. theorem titles -----------------------------------------------------


def test_theorem_title_is_rendered_and_escaped() -> None:
    src = '::: theorem #t1 title="Euler <b>& co</b>"\nText.\n:::\n'
    out = render_mathmark(src, standalone=False)
    assert '<div class="statement-title">Euler &lt;b&gt;&amp; co&lt;/b&gt;</div>' in out


def test_theorem_without_title_has_empty_title_div() -> None:
    out = render_mathmark("::: lemma\nText.\n:::\n", standalone=False)
    assert '<div class="statement-title"></div>' in out


# --- 11. bibliography from front matter -------------------------------------


def test_front_matter_bib_file_is_loaded(tmp_path: Path) -> None:
    (tmp_path / "refs.bib").write_text(
        "@article{k84,author={Knuth, D},title={Lit Prog},year={1984}}", encoding="utf-8"
    )
    src = "---\nbibliography: refs.bib\n---\nSee [@k84].\n"
    out = render_mathmark(src, standalone=False, base_dir=tmp_path)
    assert 'id="bibliography"' in out
    assert 'id="ref-k84"' in out
    assert "Knuth" in out


# --- 12. BibTeX/LaTeX markup cleaning ---------------------------------------

from mathmark.plugins.bibtex import clean_bibtex_text, parse_bibtex_entries  # noqa: E402


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (r"K{\"o}rper", "Körper"),
        (r"K\"orper", "Körper"),
        (r"caf\'e and {\'e}lan", "café and élan"),
        (r"Fran\c{c}ois", "François"),
        (r"\v{S}koda", "Škoda"),
        (r"Stra\ss e", "Straße"),
        (r"{\o}", "ø"),
        (r"\'{\i}", "í"),
        ("97--111", "97–111"),
        ("a---b", "a—b"),
        (r"R\&D 50\%", "R&D 50%"),
        ("{LaTeX} and {TeX}nology", "LaTeX and TeXnology"),
        (r"\textit{Emph} text", "Emph text"),
        ("plain", "plain"),
    ],
)
def test_clean_bibtex_text(raw: str, expected: str) -> None:
    assert clean_bibtex_text(raw) == expected


def test_bib_fields_cleaned_but_url_untouched() -> None:
    entries = parse_bibtex_entries(
        r"@article{k, author={M{\"u}ller, A}, title={On {R}--{S}}, pages={1--9},"
        " url={http://x.org/a--b_c}}"
    )
    fields = entries["k"].fields
    assert fields["author"] == "Müller, A"
    assert fields["title"] == "On R–S"
    assert fields["pages"] == "1–9"
    assert fields["url"] == "http://x.org/a--b_c"
