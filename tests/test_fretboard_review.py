"""Regression tests for the fretboard review: geometry, limits, overrides and error output."""

from __future__ import annotations

import math
import re
import shutil
import warnings
from xml.etree import ElementTree as ET

import pytest
from markdown_it import MarkdownIt

from mathmark import (
    FretboardError,
    fretboard_plugin,
    parse_fretboard,
    render_mathmark,
    svg_filename,
    to_svg,
    to_tikz,
    xref_plugin,
)
from mathmark.cli import main
from mathmark.plugins.fretboard import describe, fretboard_warnings
from mathmark.plugins.fretboard.render import (
    DOT_RADIUS,
    _label_is_dark,
    _Layout,
    _trim_arrow,
    md_alt,
)

SVG = "{http://www.w3.org/2000/svg}"
FENCE = "`" * 3


def fence(body: str, info: str = "fretboard") -> str:
    return f"{FENCE}{info}\n{body}\n{FENCE}\n"


# --- arrows -----------------------------------------------------------------------------------


def test_arrow_is_trimmed_so_its_head_is_not_hidden_by_the_end_dot() -> None:
    fb = parse_fretboard("frets: 5..8\nnotes: 6@5 6@8\narrows: 6@5 > 6@8")
    layout = _Layout(fb)
    a, b = layout.note((6, 5)), layout.note((6, 8))
    start, end = _trim_arrow(a, b)
    assert math.dist(start, a) > DOT_RADIUS and math.dist(end, b) > DOT_RADIUS
    svg = ET.fromstring(to_svg(fb))
    head = next(p for p in svg.findall(f"{SVG}polygon") if p.get("fill") == "#111827")
    coords = [tuple(map(float, pt.split(","))) for pt in head.get("points").split()]
    # Every point of the head lies outside both note circles, so no dot paints over it.
    assert all(math.dist(c, b) > DOT_RADIUS for c in coords)


def test_short_arrows_keep_their_endpoints() -> None:
    assert _trim_arrow((0, 0), (10, 0)) == ((0, 0), (10, 0))


def test_tikz_arrow_uses_the_trimmed_endpoints() -> None:
    fb = parse_fretboard("frets: 5..8\nnotes: 6@5 6@8\narrows: 6@5 > 6@8")
    layout = _Layout(fb)
    _, end = _trim_arrow(layout.note((6, 5)), layout.note((6, 8)))
    assert f"({end[0]:.1f},{end[1]:.1f});" in to_tikz(fb)


# --- limits -----------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "body",
    [
        "frets: 1..49",
        "frets: 1..20000",
        "frets: 47",
        "notes: 6@99999999999999999999999",
        "frets: 40..44\nfret-mode: relative\nnotes: 6@10",
        "barre: 6..1 @60",
    ],
)
def test_frets_beyond_the_maximum_are_rejected(body: str) -> None:
    with pytest.raises(FretboardError):
        parse_fretboard(body)


def test_the_maximum_fret_is_still_allowed() -> None:
    fb = parse_fretboard("frets: 45..48\nnotes: 6@48")
    assert fb.frets == (45, 48) and fb.dots[0].fret == 48


# --- open and muted strings -------------------------------------------------------------------


def test_string_line_open_overrides_a_shape_mute() -> None:
    fb = parse_fretboard("shape: x02210\nE: 0")
    assert 6 in fb.open_strings and 6 not in fb.mute_strings


def test_explicit_lists_override_the_shape_and_mute_wins_over_open() -> None:
    fb = parse_fretboard("shape: x02210\nopen: 6\nmute: 1 6")
    assert fb.open_strings == frozenset({5}) and fb.mute_strings == frozenset({1, 6})
    assert not fb.open_strings & fb.mute_strings


def test_open_string_with_fretted_notes_is_still_valid() -> None:
    fb = parse_fretboard("e: 0 3 5")
    assert 1 in fb.open_strings and [d.fret for d in fb.dots] == [3, 5]


# --- fence option case ------------------------------------------------------------------------


def test_string_option_names_keep_their_case() -> None:
    fb = parse_fretboard("E: 5", e="3")
    assert sorted((d.string, d.fret) for d in fb.dots) == [(1, 3), (6, 5)]
    md = MarkdownIt().use(fretboard_plugin)
    token = md.parse(fence("e: 3", 'fretboard E="5"'))[0]
    assert [(d.string, d.fret) for d in token.meta["fretboard"].dots] == [(1, 3), (6, 5)]


def test_other_option_names_are_still_case_insensitive() -> None:
    assert parse_fretboard("chord: Am\nshape: x02210", TITLE="Hi").title == "Hi"


# --- rendering twice --------------------------------------------------------------------------


def test_rendering_the_same_tokens_twice_does_not_repeat_the_class() -> None:
    md = MarkdownIt().use(fretboard_plugin)
    tokens = md.parse(fence("chord: Am\nshape: x02210"))
    first = md.renderer.render(tokens, md.options, {})
    second = md.renderer.render(tokens, md.options, {})
    assert re.search(r'<figure class="fretboard">', first)
    assert first == second


# --- label contrast ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("fill", "dark"),
    [
        ("#F5D547", True),
        ("#ffffff", True),
        ("#ffff00", True),
        ("#ccc", True),
        ("#e58b28", True),
        ("#9ca3af", True),
        ("#a53c16", False),
        ("#294b72", False),
        ("#111827", False),
        ("#000", False),
    ],
)
def test_label_text_follows_the_fill_contrast(fill: str, dark: bool) -> None:
    assert _label_is_dark(fill) is dark


def test_svg_and_tikz_use_the_same_label_rule() -> None:
    fb = parse_fretboard("colors:\n    R: '#ffff00'\n    5: b\nnotes: 6@5:R 5@7:5")
    svg, tikz = to_svg(fb), to_tikz(fb)
    assert re.search(r'fill="#111827">R<', svg) and re.search(r'fill="#ffffff">5<', svg)
    assert re.search(r"black,font=\\tiny\\bfseries\] at \([\d.]+,[\d.]+\) \{R\}", tikz)
    assert re.search(r"white,font=\\tiny\\bfseries\] at \([\d.]+,[\d.]+\) \{5\}", tikz)


# --- viewport warnings ------------------------------------------------------------------------


def test_cropped_diagrams_report_what_is_not_drawn() -> None:
    nothing = parse_fretboard("frets: 5..8\nchord: x32010")
    assert "nothing is visible" in fretboard_warnings(nothing)[0]
    partial = parse_fretboard("frets: 5..8\nnotes: 6@5 6@12")
    assert fretboard_warnings(partial) == [
        "1 of 2 element(s) lie outside frets 5..8 and are not drawn"
    ]
    assert fretboard_warnings(parse_fretboard("chord: Am\nshape: x02210")) == []


def test_hidden_layers_and_backgrounds_are_counted_correctly() -> None:
    hidden = parse_fretboard(
        "frets: 5..8\nlayers:\n    I:\n        visible: false\n        notes: 6@20"
    )
    assert fretboard_warnings(hidden) == []  # hidden layers are not drawn anyway
    bg = parse_fretboard("frets: 1..4\nbackground: 1..2 @10..12")
    assert "nothing is visible" in fretboard_warnings(bg)[0]


def test_plugin_warns_and_records_the_notice() -> None:
    md = MarkdownIt().use(fretboard_plugin)
    env: dict = {}
    with pytest.warns(UserWarning, match="nothing is visible"):
        tokens = md.parse(fence("frets: 5..8\nchord: x32010"), env)
    assert tokens[0].meta["fretboard_warnings"] and env["fretboard_warnings"]
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        md.parse(fence("chord: Am\nshape: x02210"))  # a clean diagram stays silent


# --- parser details ---------------------------------------------------------------------------


def test_arrow_lines_containing_a_colon_get_an_arrow_error() -> None:
    with pytest.raises(FretboardError, match="Invalid arrow"):
        parse_fretboard("arrows:\n    6:5 > 6:8")


def test_background_that_folds_back_on_itself_is_rejected() -> None:
    for geometry in ("1@1 1@5 1@3 2@3", "1@1 1@5 1@2 2@4"):
        with pytest.raises(FretboardError, match="no crossings"):
            parse_fretboard(f"frets: 1..6\nbackground: {geometry}")
    parse_fretboard("frets: 1..6\nbackground: 1@1 1@3 3@2")  # a plain triangle is fine


# --- accessibility ----------------------------------------------------------------------------


def test_svg_has_a_description_of_the_notes() -> None:
    fb = parse_fretboard("title: T\nroot: A\nfrets: 5..8\nshape: x02210\nnotes: 6@5:R 5@7:5")
    text = describe(fb)
    assert "6-string fretboard, frets 5 to 8." in text
    assert "string 6 fret 5 R" in text and "Muted strings: 6." in text
    root = ET.fromstring(to_svg(fb))
    desc = root.find(f"{SVG}desc")
    assert desc is not None and desc.text == text
    title_id = root.find(f"{SVG}title").get("id")
    assert root.get("aria-labelledby") == f"{title_id} {desc.get('id')}"


def test_description_is_limited_and_lists_layers() -> None:
    fb = parse_fretboard("frets: 1..12\nnotes: " + " ".join(f"1@{f}" for f in range(1, 13)))
    assert "and 2 more" in describe(fb, limit=10)
    layered = parse_fretboard("frets: 5..8\nlayers:\n    I:\n        notes: 4@7")
    assert "layer I: string 4 fret 7" in describe(layered)


# --- asset names ------------------------------------------------------------------------------


def test_asset_name_hashes_the_svg_and_matches_the_plugin() -> None:
    fb = parse_fretboard("chord: Am\nshape: x02210")
    svg = to_svg(fb)
    assert svg_filename(fb) == svg_filename(fb, svg)
    md = MarkdownIt().use(fretboard_plugin)
    token = md.parse(fence("chord: Am\nshape: x02210"))[0]
    assert token.meta["fretboard_filename"] == svg_filename(fb)
    other = parse_fretboard("chord: Am\nshape: x02210\norientation: vertical")
    assert svg_filename(other) != svg_filename(fb)


# --- TikZ sizes -------------------------------------------------------------------------------


def test_tikz_sizes_follow_the_svg_geometry() -> None:
    fb = parse_fretboard("frets: 5..8\nroot: A\nnotes: 6@5:R\nbarre: 6..1 @5")
    tikz = to_tikz(fb)
    assert "line width=9.22pt,line cap=round" in tikz  # 18 units, as in SVG
    assert "circle (5.12pt)" in tikz
    assert r"[x=0.018cm,y=-0.018cm," in tikz


# --- error output in every format -------------------------------------------------------------

BAD = "# T\n\n" + fence("notes: 6@x", "fretboard {#fig-bad}") + "\nSee [[#fig-bad]].\n"


def test_failed_diagram_is_not_a_figure_and_leaves_no_dangling_reference() -> None:
    md = MarkdownIt().use(fretboard_plugin).use(xref_plugin)
    env: dict = {}
    out = md.render(BAD, env)
    assert "fig-bad" not in env.get("mathmark_references", {})
    assert 'href="#fig-bad"' not in out and "missing-ref" in out
    assert 'class="fretboard-error"' in out


def test_error_numbering_skips_the_failed_diagram() -> None:
    src = (
        BAD
        + "\n"
        + fence("chord: Am\nshape: x02210", "fretboard {#fig-ok}")
        + "\nSee [[#fig-ok]].\n"
    )
    out = render_mathmark(src, standalone=False)
    assert "Figure 1 (Am)" in out


def test_every_format_reports_the_error() -> None:
    assert "% fretboard error: Invalid dot" in render_mathmark(BAD, output_format="latex")
    assert "// fretboard error: Invalid dot" in render_mathmark(BAD, output_format="typst")
    assert "[Fretboard error: Invalid dot" in render_mathmark(BAD, output_format="plain")
    assert "fretboard {#fig-bad}" in render_mathmark(BAD, output_format="markdown")


def test_error_comments_stay_on_one_line() -> None:
    from mathmark import LaTeXRenderer, PlainTextRenderer, TypstRenderer

    md = MarkdownIt().use(fretboard_plugin)
    tokens = md.parse(fence("notes: 6@x"))
    tokens[0].meta["fretboard_error"] = "first\nsecond"
    for renderer, expected in (
        (LaTeXRenderer(), "% fretboard error: first second"),
        (TypstRenderer(), "// fretboard error: first second"),
        (PlainTextRenderer(), "[Fretboard error: first second]"),
    ):
        out = renderer.render(tokens, {})
        assert expected in out and "\nsecond" not in out


def test_typst_figure_gets_a_label_for_references() -> None:
    src = fence("chord: Am\nshape: x02210", "fretboard {#fig-am}") + "\nSee [[#fig-am]].\n"
    typst = render_mathmark(src, output_format="typst")
    assert re.search(
        r'#figure\(image\("fretboard-[0-9a-f]{12}\.svg"\), caption: \[Am\]\) <fig-am>', typst
    )
    assert "@fig-am" in typst


def test_markdown_alt_text_is_escaped() -> None:
    assert md_alt("Em [open] \\ chord") == r"Em \[open\] \\ chord"
    md = render_mathmark(
        fence("chord: 022000", 'fretboard title="Em ] chord"'), output_format="markdown"
    )
    assert r"![Em \] chord](fretboard-" in md


# --- CLI asset export -------------------------------------------------------------------------


@pytest.mark.parametrize(("fmt", "name"), [("markdown", "doc.md"), ("typst", "doc.typ")])
def test_cli_saves_referenced_svgs_next_to_the_output(tmp_path, fmt: str, name: str) -> None:
    src = tmp_path / "in.md"
    src.write_text(fence("chord: Am\nshape: x02210"), encoding="utf-8")
    out = tmp_path / "site" / name
    out.parent.mkdir()
    assert main([str(src), "-f", fmt, "-o", str(out)]) == 0
    svgs = list(out.parent.glob("fretboard-*.svg"))
    assert len(svgs) == 1 and svgs[0].name in out.read_text(encoding="utf-8")
    assert svgs[0].read_text(encoding="utf-8").startswith("<svg")


def test_cli_does_not_write_svgs_for_inline_html_or_stdout(tmp_path, capsys) -> None:
    src = tmp_path / "in.md"
    src.write_text(fence("chord: Am\nshape: x02210"), encoding="utf-8")
    out = tmp_path / "out.html"
    assert main([str(src), "-o", str(out)]) == 0
    assert not list(tmp_path.glob("fretboard-*.svg"))
    assert main([str(src), "-f", "markdown"]) == 0
    assert not list(tmp_path.glob("fretboard-*.svg"))
    assert "fretboard-" in capsys.readouterr().out


@pytest.mark.skipif(shutil.which("typst") is None, reason="typst is not installed")
def test_typst_output_with_reference_compiles(tmp_path) -> None:
    import subprocess

    src = tmp_path / "in.md"
    src.write_text(
        fence("chord: Am\nshape: x02210", "fretboard {#fig-am}") + "\nSee [[#fig-am]].\n",
        encoding="utf-8",
    )
    out = tmp_path / "doc.typ"
    assert main([str(src), "-f", "typst", "-o", str(out)]) == 0
    result = subprocess.run(
        ["typst", "compile", str(out), str(tmp_path / "doc.pdf")],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
