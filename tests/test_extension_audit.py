"""Integration regressions for DSL envelopes, includes, metadata and native exports."""

from __future__ import annotations

import base64
import re
from html.parser import HTMLParser

import pytest

from mathmark import create_mathmark_parser, parse_engdiag, render_mathmark
from mathmark.cli import main

PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAIAAACQd1PeAAAADElEQVR4nGP4//8/AAX+Av4N70a4AAAAAElFTkSuQmCC"
)


def fence(name, body, attrs=""):
    return f"```{name}{' ' + attrs if attrs else ''}\n{body}\n```"


@pytest.mark.parametrize(
    "name, body", [("chess", "fen: start"), ("fretboard", "chord: C\nshape: x32010")]
)
@pytest.mark.parametrize("marks", ["", "#figure .wide "])
def test_quoted_caption_words_do_not_become_attributes(name, body, marks):
    source = fence(name, body, "{" + marks + 'caption="Example #1 .not-a-class"}')
    env = {}
    tokens = create_mathmark_parser().parse(source, env)
    diagram = tokens[0]
    assert not any(k.endswith("_error") for k in diagram.meta)
    assert diagram.attrGet("id") == ("figure" if marks else None)
    assert diagram.attrGet("class") == ("wide" if marks else None)
    title = diagram.meta["chess_caption"] if name == "chess" else diagram.meta["fretboard"].title
    assert title == "Example #1 .not-a-class"
    if marks:
        assert env["mathmark_references"]["figure"]["kind"] == "figure"


@pytest.mark.parametrize("fmt", ["markdown", "typst"])
def test_engineering_exports_preserve_different_fence_overrides(fmt):
    body = "R1 1 0 1k; down"
    source = (
        fence("eng-circuit", body, "width=200 theme=light")
        + "\n\n"
        + fence("eng-circuit", body, "width=400 theme=dark")
    )
    env = {}
    output = render_mathmark(source, output_format=fmt, env=env)
    assets = env["engdiag_assets"]
    assert len(assets) == 2
    assert len(set(assets.values())) == 2
    assert all(name in output for name in assets)
    assert any('width="200"' in svg for svg in assets.values())
    assert any('width="400"' in svg for svg in assets.values())


@pytest.mark.parametrize("marker", ["```", "````", "~~~", "~~~~"])
@pytest.mark.parametrize("newline", ["\n", "\r\n"])
def test_engineering_api_accepts_complete_commonmark_fences(marker, newline):
    source = newline.join(
        [f'{marker}eng-circuit width=320 caption="A resistor"', "R1 1 0 1k; down", marker, ""]
    )
    diagram = parse_engdiag(source)
    assert diagram.header.width == 320
    assert diagram.caption == "A resistor"
    assert "<svg" in diagram.svg


def test_engineering_api_keeps_legacy_name_and_body_form():
    assert parse_engdiag("eng-circuit\nR1 1 0 1k; down").dialect == "circuit"


@pytest.mark.parametrize("search", ["data", "[data]"])
def test_front_matter_search_paths_apply_before_recursive_includes(tmp_path, search):
    data = tmp_path / "data"
    data.mkdir()
    (data / "chapter.md").write_text("Chapter\n\n!include note.md", encoding="utf-8")
    (data / "note.md").write_text("Nested note", encoding="utf-8")
    source = f"---\ntitle: Test\nresource-path: {search}\n---\n\n!include chapter.md"
    out = render_mathmark(source, base_dir=tmp_path, standalone=False)
    assert "Chapter" in out and "Nested note" in out
    assert "Error:" not in out


def test_explicit_environment_search_paths_override_front_matter(tmp_path):
    for folder in ("chosen", "ignored"):
        (tmp_path / folder).mkdir()
        (tmp_path / folder / "note.md").write_text(folder, encoding="utf-8")
    env = {"resource_paths": ["chosen"]}
    source = "---\nresource-path: ignored\n---\n\n!include note.md"
    out = create_mathmark_parser(base_dir=tmp_path).render(source, env)
    assert "chosen" in out and "ignored" not in out


@pytest.mark.parametrize("extension", ["md", "markdown", "sm", "smark"])
def test_image_style_include_needs_no_attribute_block(tmp_path, extension):
    (tmp_path / f"chapter.{extension}").write_text("Expanded chapter", encoding="utf-8")
    src = f"![Chapter](chapter.{extension})\n\n![Picture](image.png)"
    out = create_mathmark_parser(base_dir=tmp_path).render(src)
    assert "Expanded chapter" in out
    assert f'src="chapter.{extension}"' not in out
    assert 'src="image.png"' in out


def test_parser_base_directory_is_shared_with_tables_and_bibliographies(tmp_path):
    (tmp_path / "values.csv").write_text("Name,Value\nSample,23\n", encoding="utf-8")
    (tmp_path / "refs.bib").write_text(
        "@book{source, author={Doe, Jane}, title={A book}, year={2020}}", encoding="utf-8"
    )
    src = (
        "---\ntitle: Test\nbibliography: refs.bib\n---\n\n"
        "![Values](values.csv){as=table}\n\n[@source]"
    )
    env = {}
    out = create_mathmark_parser(base_dir=tmp_path).render(src, env)
    assert "<table" in out and "<td>23</td>" in out
    assert "Doe, 2020" in out and "source" in env["bibliography"]


@pytest.mark.parametrize("field", ["title", "subtitle", "abstract"])
def test_metadata_resolves_forward_references_without_mutating_document_state(field):
    src = (
        f'---\n{field}: "See [[#later]] and [@source] and $x^2$."\n---\n\n'
        "# Later {#later}\n\n$$x=1$$ {#equation}\n\n"
        "::: bibtex\n@book{source, author={Doe, Jane}, title={Book}, year={2020}}\n:::"
    )
    env = {}
    create_mathmark_parser().render(src, env)
    rendered = env["front_matter_rendered"][field]
    assert 'href="#later"' in rendered and "missing-ref" not in rendered
    assert "Doe, 2020" in rendered
    assert env["equation_counter"] == 1
    assert not env.get("cited_keys")


SOURCES = {
    "math": "$$x=1$$ {#target}",
    "chess": fence("chess", "fen: start\ncaption: A position", "{#target}"),
    "fretboard": fence("fretboard", "chord: C\nshape: x32010", "{#target}"),
    "engineering": fence("eng-circuit", "R1 1 0 1k; down", "{#target}"),
    "theorem": '::: theorem #target title="Named result"\nThe body.\n:::',
    "figure": '::: figure #target caption="Named picture"\n![Diagram](image.png)\n:::',
}


class Anchors(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.targets = set()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.ids.add(attrs["id"])
        if attrs.get("href", "").startswith("#"):
            self.targets.add(attrs["href"][1:])


@pytest.mark.parametrize("kind", SOURCES)
@pytest.mark.parametrize("fmt", ["latex", "typst", "markdown"])
def test_cross_format_references_have_targets(kind, fmt):
    out = render_mathmark(SOURCES[kind] + "\n\nSee [[#target]].", output_format=fmt)
    if fmt == "latex":
        assert r"\label{target}" in out and r"\ref{target}" in out
    elif fmt == "typst":
        assert "<target>" in out and "@target" in out
        if kind == "math":
            assert "numbering:" in out
    else:
        html = create_mathmark_parser().render(out)
        anchors = Anchors()
        anchors.feed(html)
        assert "target" in anchors.targets
        assert anchors.targets <= anchors.ids


@pytest.mark.parametrize("fmt", ["latex", "typst", "plain"])
def test_nested_statements_keep_titles_and_bodies(fmt):
    src = (
        ':::: theorem #outer title="Outer title"\nOuter body.\n\n'
        '::: lemma #inner title="Inner title"\nInner body.\n:::\n::::'
    )
    out = render_mathmark(src, output_format=fmt)
    for text in ("Outer title", "Outer body.", "Inner title", "Inner body."):
        assert text in out
    if fmt == "latex":
        assert r"\begin{mmtheorem}" in out and r"\begin{mmlemma}" in out
        assert out.index(r"\end{mmlemma}") < out.index(r"\end{mmtheorem}")


@pytest.mark.parametrize("fmt, suffix", [("latex", "tex"), ("typst", "typ")])
def test_figure_images_and_captions_are_exported_with_native_documents(tmp_path, fmt, suffix):
    (tmp_path / "image.png").write_bytes(PNG)
    src = tmp_path / "source.md"
    src.write_text(SOURCES["figure"] + "\n\nSee [[#target]].", encoding="utf-8")
    dest = tmp_path / "export" / f"document.{suffix}"
    dest.parent.mkdir()
    assert main([str(src), "-f", fmt, "-o", str(dest)]) == 0
    out = dest.read_text(encoding="utf-8")
    assert "Named picture" in out
    name = re.search(r"image-[0-9a-f]+\.png", out)[0]
    assert (dest.parent / name).read_bytes() == PNG
    assert (r"\includegraphics" if fmt == "latex" else "#image(") in out


@pytest.mark.parametrize("fmt", ["latex", "typst"])
def test_remote_figure_images_keep_a_link_fallback(fmt):
    src = SOURCES["figure"].replace("image.png", "https://example.com/diagram.png")
    out = render_mathmark(src, output_format=fmt)
    assert "https://example.com/diagram.png" in out
    assert "Diagram" in out and "Named picture" in out


def test_repaired_typst_targets_compile(tmp_path):
    typst = pytest.importorskip("typst")
    (tmp_path / "image.png").write_bytes(PNG)
    parts = []
    for kind, source in SOURCES.items():
        parts.append(source.replace("#target", f"#target-{kind}"))
        parts.append(f"See [[#target-{kind}]].")
    env = {}
    text = render_mathmark("\n\n".join(parts), output_format="typst", env=env, base_dir=tmp_path)
    for key in ("fretboard_assets", "engdiag_assets", "visual_assets"):
        for name, content in env.get(key, {}).items():
            data = content if isinstance(content, bytes) else content.encode("utf-8")
            (tmp_path / name).write_bytes(data)
    document = tmp_path / "document.typ"
    document.write_text(text, encoding="utf-8")
    assert typst.compile(str(document), root=str(tmp_path)).startswith(b"%PDF-")
