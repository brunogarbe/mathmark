"""Poetry preserves authored layout and shares the normal inline/citation pipeline."""

from pathlib import Path

import pytest
from markdown_it import MarkdownIt

from mathmark import create_mathmark_parser, poetry_plugin, render_mathmark
from mathmark.check import check_source

FRONT = "---\ntitle: Poetry\n---\n\n"
BIB = """
::: bibtex
@incollection{vale2026,
  author = {Vale, Mara},
  title = {At the Window},
  booktitle = {Small Weather},
  year = {2026},
  pages = {12--13}
}
@book{other,
  author = {Other, One and Else, Someone},
  title = {An Anthology},
  year = {2020}
}
:::
"""
POEM = """::: poem #window .lyric title="At the Window" cite="[@vale2026, ll. 1–4]"
Rain  taps the window.
  The room *keeps* its reply.

A small, **unhurried** light
    stays with the evening.
:::
"""


def test_poetry_isolated_and_full_pipeline_preserve_lines_stanzas_and_inline_markup():
    isolated = MarkdownIt().use(poetry_plugin).render(POEM)
    output = render_mathmark(FRONT + POEM + BIB, standalone=False)
    for page in (isolated, output):
        assert page.count('class="poem-stanza"') == 2
        assert page.count('class="poem-line"') == 4
        assert 'style="--poem-indent: 2ch"' in page
        assert 'style="--poem-indent: 4ch"' in page
        assert "Rain  taps" in page
        assert "<em>keeps</em>" in page
        assert "<strong>unhurried</strong>" in page
    assert "— Mara Vale" in output
    assert 'href="#ref-vale2026"' in output and "ll. 1–4" in output
    assert check_source(FRONT + POEM + BIB) == []


def test_block_markers_are_verse_text_and_code_fences_remain_code():
    source = "::: poem\n# a heading\n- a list\n> a quote\n```python\n  x = 1\n```\n:::\n"
    page = render_mathmark(source, standalone=False)
    assert "<h1" not in page and "<ul" not in page and "<blockquote" not in page
    assert "# a heading" in page and "- a list" in page and "&gt; a quote" in page
    assert "```python" in page
    literal = render_mathmark("````markdown\n" + source + "````\n", standalone=False)
    assert 'class="poem"' not in literal


@pytest.mark.parametrize("prefix", ["> ", "  "])
def test_nested_poems_remove_only_structural_indentation(prefix):
    source = "::: poem\nFirst\n  Indented\n:::\n"
    if prefix == "  ":
        source = "- A list item\n\n" + "".join(prefix + line for line in source.splitlines(True))
    else:
        source = "".join(prefix + line for line in source.splitlines(True))
    page = render_mathmark(source, standalone=False)
    assert 'style="--poem-indent: 0ch">First' in page
    assert 'style="--poem-indent: 2ch">Indented' in page


def test_explicit_author_wins_and_multiple_sources_do_not_infer_an_author():
    page = render_mathmark(POEM.replace("cite=", 'author="A Different Poet" cite=') + BIB,
                           standalone=False)
    assert "— A Different Poet" in page and "— Mara Vale" not in page
    page = render_mathmark(POEM.replace("[@vale2026, ll. 1–4]", "[@vale2026; @other]") + BIB,
                           standalone=False)
    assert 'class="poem-author"' not in page
    page = render_mathmark('::: poem cite="[@other]"\nx\n:::\n' + BIB, standalone=False)
    assert "— One Other, Someone Else" in page


def test_external_bibliography_and_included_poems(tmp_path):
    (tmp_path / "poem.md").write_text(POEM, encoding="utf-8")
    (tmp_path / "refs.bib").write_text(
        "@book{vale2026, author={Vale, Mara}, title={Small Weather}, year={2026}}",
        encoding="utf-8",
    )
    source = "---\ntitle: Included\nbibliography: refs.bib\n---\n\n!include poem.md\n"
    page = render_mathmark(source, base_dir=tmp_path, standalone=False)
    assert "— Mara Vale" in page and "Rain  taps" in page
    assert check_source(source, base_dir=tmp_path) == []


def test_poem_cross_references_and_footnotes_use_existing_inline_rules():
    source = FRONT + POEM.replace("Rain  taps", "A note[^rain] about $x^2$; [[#window]]. Rain taps")
    source += "\nSee [[#window]].\n\n[^rain]: A note about the rain.\n" + BIB
    page = render_mathmark(source, standalone=False)
    assert 'href="#window" class="xref"' in page
    assert 'class="footnote-ref"' in page and "A note about the rain." in page
    assert check_source(source) == []


@pytest.mark.parametrize("fmt", ["plain", "markdown", "latex", "typst"])
def test_all_exporters_keep_citation_locators_and_poem_content(fmt):
    output = render_mathmark(FRONT + POEM + BIB, output_format=fmt)
    assert "ll. 1–4" in output
    assert "At the Window" in output and "Rain" in output and "taps the window." in output
    if fmt == "plain":
        assert "Rain  taps the window.\n  The room keeps its reply.\n\n" in output
        assert "    stays with the evening." in output and "— Mara Vale" in output
    elif fmt == "latex":
        assert r"\begin{verse}" in output and r"\cite[ll. 1–4]{vale2026}" in output
        assert r"\hspace*{2em}stays" in output
    elif fmt == "typst":
        assert "hanging-indent: 1.5em" in output and "#pad(left: 2em)" in output
        assert "#link(<ref-vale2026>)" in output and "<ref-vale2026>" in output


def test_markdown_round_trip_keeps_poem_source_citation_and_bibliography():
    output = render_mathmark(FRONT + POEM + BIB, output_format="markdown")
    assert POEM.strip() in output
    assert "@incollection{vale2026," in output
    again = render_mathmark(output, standalone=False)
    assert "— Mara Vale" in again and "ll. 1–4" in again
    assert again.count('class="poem-line"') == 4


@pytest.mark.parametrize("bad, code, line", [
    ('::: poem cite="[@missing]"\nx\n:::\n', "citation", 5),
    ('::: poem cite="@missing"\nx\n:::\n', "poem", 5),
    ('::: poem title="unfinished\nx\n:::\n', "poem", 5),
    ("::: poem\nx\n", "poem", 5),
])
def test_invalid_poems_have_actionable_diagnostics(bad, code, line):
    diagnostics = check_source(FRONT + bad)
    assert any(item.code == code and item.line == line for item in diagnostics)


def test_citation_missing_from_existing_bibliography_is_reported():
    diagnostics = check_source(FRONT + POEM.replace("@vale2026", "@missing") + BIB)
    assert [(item.code, item.line) for item in diagnostics] == [("citation", 5)]


def test_escaping_and_poetry_layout_in_each_theme():
    source = ('::: poem title="<script>" author="<img src=x>" onclick="bad()"\n'
              '<script>x</script>\n:::\n')
    page = render_mathmark(source)
    assert '<div onclick=' not in page and 'onclick="bad()"' not in page
    assert "&lt;script&gt;" in page and "&lt;img src=x&gt;" in page
    for theme in ("default", "pubcss", "demo", "tufte"):
        page = render_mathmark(POEM, theme=theme)
        assert ".poem-line {" in page and "white-space: pre-wrap" in page
        assert 'href="css/poetry.css"' in render_mathmark(POEM, theme=theme, inline_css=False)
    assert ".poem-line {" not in render_mathmark(POEM, theme="none")
    assert "poetry.css" not in render_mathmark(POEM, theme="none", inline_css=False)


def test_empty_poem_and_tabs_do_not_corrupt_the_next_paragraph():
    page = render_mathmark("::: poem\n\n:::\n\nNext.\n", standalone=False)
    assert 'class="poem-stanza"' not in page and "<p>Next.</p>" in page
    tokens = create_mathmark_parser().parse("::: poem\n\tIndented\n:::\n")
    assert next(t for t in tokens if t.type == "poem_line_open").meta["indent"] == 4


@pytest.mark.parametrize("fmt", ["plain", "markdown", "latex", "typst"])
def test_poem_footnotes_survive_export(fmt):
    source = "::: poem\nA note[^rain] about *rain*.\n:::\n\n[^rain]: Footnote body.\n"
    output = render_mathmark(source, output_format=fmt)
    assert "Footnote body." in output
    if fmt == "markdown":
        assert "[^rain]: Footnote body." in output
        assert 'class="footnote-ref"' in render_mathmark(output, standalone=False)
    elif fmt == "latex":
        assert r"\footnotemark[1]" in output and r"\footnotetext[1]{" in output
    elif fmt == "typst":
        assert "#link(<fn-1>)[#super[1]]" in output and "<fn-1>" in output
    else:
        assert "A note[1] about rain." in output


def test_longer_delimiters_literal_attributes_and_nested_containers():
    source = (
        FRONT + "Before.\n\n::::: figure\n:::: poem #nested\n"
        "# a literal heading {#x}\n\n::: ordinary verse\n::::\n:::::\n"
    )
    page = render_mathmark(source, standalone=False)
    assert "<p>Before.</p>" in page and "# a literal heading {#x}" in page
    assert "::: ordinary verse" in page
    assert check_source(source) == []


def test_literal_id_text_in_poems_does_not_trigger_duplicate_id_diagnostics():
    source = (
        FRONT + "Before. {#used}\n\n::: poem title='Literal {#used}'\n"
        "First {#used}\nSecond {#used}\n:::\n"
    )
    assert check_source(source) == []


def test_example_is_valid():
    path = Path(__file__).resolve().parents[1] / "examples/42_poetry.md"
    assert check_source(path.read_text(encoding="utf-8"), base_dir=path.parent) == []
