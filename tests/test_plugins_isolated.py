"""Unit tests verifying each MathMark plugin in complete isolation."""

from __future__ import annotations

from pathlib import Path

from markdown_it import MarkdownIt

from mathmark.plugins.attrs import advanced_attrs_plugin, extract_trailing_attr_block, parse_attrs
from mathmark.plugins.bibtex import bibtex_plugin
from mathmark.plugins.citations import citation_plugin
from mathmark.plugins.containers import csv_table_plugin, figure_plugin, theorem_plugin
from mathmark.plugins.front_matter_ex import yaml_front_matter_plugin
from mathmark.plugins.include import include_plugin
from mathmark.plugins.math import math_translate_plugin
from mathmark.plugins.sections import section_wrapper_plugin
from mathmark.plugins.xref import xref_plugin

# ============================================================================
# 1. advanced_attrs_plugin (isolated)
# ============================================================================


def test_attrs_parse_basic() -> None:
    parsed = parse_attrs('#x .a .b key=value other="hello" disabled')
    assert parsed.attrs == {
        "id": "x",
        "class": "a b",
        "key": "value",
        "other": "hello",
        "disabled": "",
    }


def test_attrs_extract_trailing() -> None:
    cleaned, parsed = extract_trailing_attr_block("Hello {.x #y}")
    assert cleaned == "Hello"
    assert parsed is not None
    assert parsed.attrs == {"class": "x", "id": "y"}


def test_attrs_heading_and_paragraph_isolated() -> None:
    md = MarkdownIt("commonmark").use(advanced_attrs_plugin)
    html = md.render("# Title {#x .hero}\n\nParagraph text {.lead}")
    assert '<h1 id="x" class="hero">Title</h1>' in html
    assert '<p class="lead">Paragraph text</p>' in html


def test_attrs_inline_elements_isolated() -> None:
    md = MarkdownIt("commonmark").use(advanced_attrs_plugin)
    html = md.render(
        '[go](https://example.com){.btn target="_blank"}\n\n'
        "![logo](logo.png){.img-fluid width=200}\n\n"
        "`a+b`{.eq} *em*{.emph} **strong**{.str}"
    )
    assert 'href="https://example.com"' in html
    assert 'class="btn"' in html
    assert 'target="_blank"' in html
    assert 'src="logo.png"' in html and 'class="img-fluid"' in html and 'width="200"' in html
    assert '<code class="eq">a+b</code>' in html
    assert '<em class="emph">em</em>' in html
    assert '<strong class="str">strong</strong>' in html


def test_attrs_blockquote_and_table_and_fence_isolated() -> None:
    md = MarkdownIt("gfm-like").enable("table").use(advanced_attrs_plugin)
    html = md.render(
        "> hi\n\n{.note #q1}\n\n"
        "|A|B|\n|---|---|\n|1|2|\n\n{.tbl #t1}\n\n"
        "```python {.x #y linenos=true}\nprint(1)\n```"
    )
    assert '<blockquote class="note" id="q1">' in html
    assert '<table class="tbl" id="t1">' in html
    assert 'id="y"' in html
    assert 'linenos="true"' in html


# ============================================================================
# 2. include_plugin (isolated)
# ============================================================================


def test_include_plugin_isolated(tmp_path: Path) -> None:
    sub = tmp_path / "part.md"
    sub.write_text("## Included Heading\n\nIncluded paragraph.\n", encoding="utf-8")

    md = MarkdownIt("commonmark").use(include_plugin, base_dir=tmp_path)
    html = md.render("# Main\n\n!insert part.md\n\nFooter.")
    assert "<h1>Main</h1>" in html
    assert "<h2>Included Heading</h2>" in html
    assert "<p>Included paragraph.</p>" in html


def test_include_plugin_circular_protection(tmp_path: Path) -> None:
    a_file = tmp_path / "a.md"
    b_file = tmp_path / "b.md"
    a_file.write_text("From A\n!include b.md\n", encoding="utf-8")
    b_file.write_text("From B\n!include a.md\n", encoding="utf-8")

    md = MarkdownIt("commonmark").use(include_plugin, base_dir=tmp_path)
    env = {"source_file": str(a_file)}
    html = md.render(a_file.read_text(encoding="utf-8"), env)
    assert "From A" in html
    assert "From B" in html
    assert "Circular reference detected" in html


# ============================================================================
# 3. yaml_front_matter_plugin (isolated)
# ============================================================================


def test_yaml_front_matter_isolated() -> None:
    md = MarkdownIt("commonmark").use(yaml_front_matter_plugin)
    env: dict = {}
    html = md.render("---\ntitle: Test Doc\nauthor: Alice\n---\n\n# Body\n", env)
    assert env["front_matter"]["title"] == "Test Doc"
    assert env["front_matter"]["author"] == "Alice"
    assert "<h1>Body</h1>" in html


# ============================================================================
# 4. math_translate_plugin (isolated)
# ============================================================================


def test_math_translate_plugin_isolated() -> None:
    md = MarkdownIt("commonmark").use(math_translate_plugin)
    html = md.render(
        "Inline $sum_(i=1)^n i = (n(n+1))/2$ and LaTeX $\\frac{a}{b}$.\n\n"
        "$$\nforall x in RR: x^2 >= 0\n$$ (eq-pos)\n"
    )
    assert r"\sum_{i = 1}^{n} i = \frac{n (n + 1)}{2}" in html
    assert r"\frac{a}{b}" in html
    assert 'id="eq-pos"' in html
    assert r"\forall x \in \mathbb{R} : x^{2} \ge 0" in html


# ============================================================================
# 5. bibtex_plugin & 6. citation_plugin (isolated & combined)
# ============================================================================


def test_bibtex_plugin_isolated() -> None:
    md = MarkdownIt("commonmark").use(bibtex_plugin, render_in_place=True)
    env: dict = {}
    bib_src = (
        "::: bibtex\n"
        "@article{doe99,\n"
        "  author = {Doe, Jane},\n"
        "  title = {Parsers},\n"
        "  year = {1999}\n"
        "}\n"
        ":::\n"
    )
    html = md.render(bib_src, env)
    assert "doe99" in env["bibliography"]
    assert env["bibliography"]["doe99"].author_last() == "Doe"
    assert '<section id="bibliography">' in html
    assert 'id="ref-doe99"' in html


def test_citation_plugin_completely_isolated_without_bibtex() -> None:
    md = MarkdownIt("commonmark").use(citation_plugin)
    env: dict = {}
    html = md.render("See [@doe99; @smith2000].", env)
    assert env["cited_keys"] == ["doe99", "smith2000"]
    assert 'href="#ref-doe99"' in html
    assert "@doe99" in html


def test_citation_and_bibtex_combined() -> None:
    md = MarkdownIt("commonmark").use(bibtex_plugin).use(citation_plugin)
    env: dict = {}
    src = (
        "Claim [@doe99; @missing2025].\n\n"
        "::: bibtex\n"
        "@article{doe99,\n"
        "  author = {Doe, Jane},\n"
        "  title = {Parsers},\n"
        "  year = {1999}\n"
        "}\n"
        ":::\n"
    )
    html = md.render(src, env)
    assert "Doe, 1999" in html
    assert env["missing_citations"] == ["missing2025"]


# ============================================================================
# 7. academic_containers_plugin (theorem, figure, csv_table isolated)
# ============================================================================


def test_theorem_plugin_isolated() -> None:
    md = MarkdownIt("commonmark").use(theorem_plugin)
    html = md.render("::: theorem #thm-1\nEvery $x$ is good.\n:::\n")
    assert '<div class="statement theorem" id="thm-1">' in html
    assert '<div class="statement-title"></div>' in html


def test_figure_plugin_isolated() -> None:
    md = MarkdownIt("commonmark").use(figure_plugin)
    html = md.render("::: figure\n![alt](img.png)\n:::\n")
    assert "<figure>" in html
    assert "</figure>" in html


def test_csv_table_plugin_isolated(tmp_path: Path) -> None:
    csv_file = tmp_path / "data.csv"
    csv_file.write_text("Name,Score\nAlice,95\nBob,88\n", encoding="utf-8")

    md = MarkdownIt("commonmark").enable("table").use(csv_table_plugin)
    env = {"base_dir": tmp_path}
    html = md.render("![Results](data.csv){#tbl-res as=table}\n", env)
    assert '<table id="tbl-res">' in html
    assert "<th>Name</th>" in html
    assert "<td>Alice</td>" in html


# ============================================================================
# 8. section_wrapper_plugin & 9. xref_plugin (isolated)
# ============================================================================


def test_section_wrapper_plugin_isolated() -> None:
    md = MarkdownIt("commonmark").use(section_wrapper_plugin)
    env: dict = {}
    html = md.render("# First\n\n## Sub\n\n# Second\n", env)
    assert html.count("<section>") == 3
    assert html.count("</section>") == 3
    assert 'id="first"' in html
    assert env["mathmark_references"]["sub"]["number"] == "1.1"


def test_xref_plugin_isolated() -> None:
    md = MarkdownIt("commonmark").use(section_wrapper_plugin).use(xref_plugin)
    html = md.render(
        "# Introduction\n\nSee [[#introduction]] and [[#introduction|Intro Section]].\n"
    )
    assert '<a href="#introduction" class="xref" data-ref="introduction">Introduction</a>' in html
    assert '<a href="#introduction" class="xref" data-ref="introduction">Intro Section</a>' in html


def test_citation_prefix_and_locator() -> None:
    md = MarkdownIt("commonmark").use(citation_plugin)
    env: dict = {}
    out = md.render("[see @knuth1984, pp. 99-101] and [@a; @b, sec. 2]", env)
    assert "(see <a" in out and ", pp. 99-101)" in out
    assert ", sec. 2)" in out
    assert env["cited_keys"] == ["knuth1984", "a", "b"]


def test_citation_does_not_hijack_links_or_emails() -> None:
    md = MarkdownIt("commonmark").use(citation_plugin)
    out = md.render("[see @k](http://x) and [a@b.com]")
    assert 'href="http://x"' in out and "citation" not in out
