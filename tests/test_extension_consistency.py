"""Regression coverage for extension interactions and conventional syntax."""

from html.parser import HTMLParser

import pytest

from mathmark import create_mathmark_parser, render_mathmark


def test_markdown_links_and_cross_references_have_separate_registries():
    env = {}
    source = "[REF]: https://example.com\n\n[link][REF] [[#REF]]\n\n# Heading {#REF}"
    output = create_mathmark_parser().render(source, env)
    assert 'href="https://example.com"' in output
    assert 'href="#REF"' in output
    assert env["references"]["REF"]["href"] == "https://example.com"
    assert env["mathmark_references"]["REF"]["kind"] == "section"


def test_link_definition_is_not_a_cross_reference():
    output = create_mathmark_parser().render("[REF]: https://example.com\n\n[[#REF]]")
    assert 'class="missing-ref"' in output


class BalancedHTML(HTMLParser):
    def __init__(self):
        super().__init__()
        self.stack = []

    def handle_starttag(self, tag, attrs):
        self.stack.append(tag)

    def handle_endtag(self, tag):
        assert self.stack.pop() == tag


@pytest.mark.parametrize(
    "source",
    [
        "> # Quoted\n> text\n\nafter",
        "# Outer\n\n> ## Quoted\n> text\n\n## Next",
        "- # Listed\n\n  text\n\nafter",
        "::: theorem\n# Inside\ntext\n:::\n\nafter",
    ],
)
def test_sections_stay_inside_their_containers(source):
    checker = BalancedHTML()
    checker.feed(create_mathmark_parser().render(source))
    assert checker.stack == []


def test_generated_slugs_reserve_explicit_ids():
    source = "# Repeat\n\n# Repeat\n\n# Explicit {#repeat}\n\n[[#repeat-1]]"
    output = create_mathmark_parser().render(source)
    assert 'id="repeat-1"' in output
    assert 'id="repeat-2"' in output
    assert output.count('id="repeat"') == 1
    assert 'href="#repeat-1"' in output


def test_duplicate_explicit_ids_are_reported():
    with pytest.raises(ValueError, match="Duplicate explicit ID"):
        create_mathmark_parser().render("# One {#same}\n\n# Two {#same}")


@pytest.mark.parametrize(
    "element, tag",
    [
        ("[link](https://example.com)", "a"),
        ("*emphasis*", "em"),
        ("**strong**", "strong"),
        ("`code`", "code"),
    ],
)
def test_inline_attributes_preserve_following_text(element, tag):
    output = create_mathmark_parser().render(f"{element}{{.marked}} continues")
    assert 'class="marked"' in output
    assert f"</{tag}> continues" in output
    assert "{.marked}" not in output


def test_space_before_attributes_targets_paragraph():
    output = create_mathmark_parser().render("*emphasis* {.marked}")
    assert '<p class="marked"><em>emphasis</em>' in output


@pytest.mark.parametrize(
    "source",
    [
        "```md\n!include inner.md\n```",
        "~~~~md\n!include inner.md\n~~~~",
        "    !include inner.md\n",
        "> ```md\n> !include inner.md\n> ```",
    ],
)
def test_includes_in_code_are_literal(tmp_path, source):
    (tmp_path / "inner.md").write_text("EXPANDED", encoding="utf-8")
    output = create_mathmark_parser(base_dir=tmp_path).render(source)
    assert "!include inner.md" in output
    assert "EXPANDED" not in output


def test_recursive_include_preserves_code(tmp_path):
    (tmp_path / "inner.md").write_text("```md\n!include missing.md\n```", encoding="utf-8")
    output = create_mathmark_parser(base_dir=tmp_path).render("!include inner.md")
    assert "!include missing.md" in output
    assert "Error:" not in output


def test_nested_statements_roundtrip():
    source = ":::: theorem #outer\nOuter\n\n::: proof\nInner\n:::\n\nOuter again\n::::"
    output = create_mathmark_parser().render(source)
    assert output.index("statement theorem") < output.index("statement proof")
    assert output.index("Inner") < output.index("</div>\n<p>Outer again")
    assert "<p>:::" not in output
    normalized = render_mathmark(source, output_format="markdown")
    assert normalized.startswith(":::: theorem")
    assert create_mathmark_parser().render(normalized) == output


@pytest.mark.parametrize(
    "info, body",
    [
        (
            'chess {#fig-x caption="Cap"}',
            "fen: rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1",
        ),
        (
            'chess caption="Cap" {#fig-x}',
            "fen: rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1",
        ),
        ('fretboard {#fig-x caption="Cap"}', "chord: C\nshape: x32010"),
        ('fretboard caption="Cap" {#fig-x}', "chord: C\nshape: x32010"),
        ('fretboard title="Cap" {#fig-x}', "chord: C\nshape: x32010"),
    ],
)
def test_fence_caption_and_id_work_inside_and_outside_braces(info, body):
    output = create_mathmark_parser().render(f"```{info}\n{body}\n```\n\n[[#fig-x]]\n")
    assert 'id="fig-x"' in output
    assert "Cap" in output
    assert "missing-ref" not in output


def test_visual_extensions_follow_the_dark_colour_scheme():
    from pathlib import Path

    import mathmark

    fretboard = create_mathmark_parser().render("```fretboard\nchord: C\nshape: x32010\n```\n")
    assert "prefers-color-scheme: dark" in fretboard
    assert 'class="fb-s-string"' in fretboard and 'class="fb-f-ink"' in fretboard

    block = '```eng-block\nr: input\nG: tf "Plant" = 1/(s+1)\ny: output\nr -> G -> y\n```\n'
    engdiag = create_mathmark_parser().render(block)
    assert "Canvas))" in engdiag  # the box fill falls back to the page background, not white

    renderers = Path(mathmark.__file__).parent / "renderers"
    sheets = Path(mathmark.__file__).resolve().parents[2] / "themes" / "css"
    assert "prefers-color-scheme" in (sheets / "default.css").read_text("utf8")
    assert "color-scheme: light dark" in (sheets / "default.css").read_text("utf8")
    assert "mainGlyphColor" in (renderers / "js" / "mm-media.js").read_text("utf8")
    assert "prefers-color-scheme: dark" in (sheets / "visual.css").read_text("utf8")


def test_score_toolbar_classes_of_the_script_are_styled_and_labelled() -> None:
    from pathlib import Path

    import mathmark

    root = Path(mathmark.__file__).resolve().parents[2]
    script = (root / "src" / "mathmark" / "renderers" / "js" / "mm-media.js").read_text("utf8")
    sheet = (root / "themes" / "css" / "visual.css").read_text("utf8")
    names = ("mm-score-play", "mm-score-icon", "mm-score-group", "mm-score-field")
    names += ("mm-score-tracks",)
    for name in names:
        assert name in script and f".{name}" in sheet, name
    # icon-only buttons keep a text name; the other tests and screen readers rely on it
    for label in ('button("Play"', 'button("Stop"', 'button("Loop selection"'):
        assert label in script
    assert "mm-btn-text" in script and ".mm-btn-text" in sheet
    assert ".mm-score-toolbar:empty" in sheet  # playback=off leaves no empty bar
