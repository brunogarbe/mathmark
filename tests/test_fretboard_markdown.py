"""Language and geometry contracts for Fretboard Markdown."""

from dataclasses import replace
from xml.etree import ElementTree as ET

import pytest
from markdown_it import MarkdownIt

from mathmark import FretboardError, fretboard_plugin, parse_fretboard, to_svg, to_tikz
from mathmark.plugins.fretboard import svg_filename

MATRIX = """\
title: A Minor Pentatonic
root: A
frets: 5..8
notes:
    [ R  -  - b3 ]
    [ 5  -  - b7 ]
    [b3  -  4  - ]
    [b7  -  R  - ]
    [ 4  -  5  - ]
    [ R  -  - b3 ]
"""
SVG = "{http://www.w3.org/2000/svg}"


def test_matrix_order_labels_and_orientation_are_independent() -> None:
    horizontal = parse_fretboard(MATRIX)
    vertical = parse_fretboard(MATRIX, orientation="vertical")
    assert horizontal.dots == vertical.dots
    assert [(d.string, d.fret, d.label) for d in horizontal.dots[:2]] == [(1, 5, "R"), (1, 8, "b3")]
    assert [(d.string, d.fret) for d in horizontal.dots if d.is_root] == [(1, 5), (4, 7), (6, 5)]
    h = ET.fromstring(to_svg(horizontal)).findall(f"{SVG}circle")
    v = ET.fromstring(to_svg(vertical)).findall(f"{SVG}circle")
    assert h[0].get("cy") == h[1].get("cy")
    assert float(h[0].get("cx")) < float(h[1].get("cx"))
    assert v[0].get("cx") == v[1].get("cx")
    assert float(v[0].get("cy")) < float(v[1].get("cy"))
    assert float(v[0].get("cx")) > float(v[-1].get("cx"))
    assert to_tikz(horizontal) != to_tikz(vertical)


def test_symbolic_chord_and_shape_keep_legacy_chords() -> None:
    fb = parse_fretboard("chord: Am\nshape: x02210")
    legacy = parse_fretboard("chord: x02210")
    assert fb.chord == fb.title == "Am"
    assert fb.dots == legacy.dots
    assert fb.open_strings == frozenset({1, 5})
    assert fb.mute_strings == frozenset({6})
    assert parse_fretboard("chord: x 12 14 14 13 12").frets == (12, 15)


def test_background_forms_and_repetitions_preserve_order() -> None:
    fb = parse_fretboard("""\
frets: 3..10
background: 1@5 1@8 2@8 2@5 color=y
background: 1..2 @5..8 color=y
background: 3@7 2@8 1@8 1@10 2@10 3@9 color=b
""")
    assert len(fb.backgrounds) == 3
    assert fb.backgrounds[0] == fb.backgrounds[1]
    assert len(fb.backgrounds[2].points) == 6
    assert fb.backgrounds[0].opacity == 0.35
    svg = to_svg(fb)
    assert svg.count("<polygon") == 3
    assert svg.index("<polygon") < svg.index('class="fretboard-grid"')
    tikz = to_tikz(fb)
    assert tikz.count("-- cycle;") == 3
    assert tikz.index(r"\path") < tikz.index(r"\draw")


def test_background_defaults_styles_and_safe_hex_colors() -> None:
    fb = parse_fretboard("""\
colors:
    background: '#123'
    notes: b
    R: y
background-opacity: 0.6
notes: 6@5:R 5@7:5
background: 1..2 @5..8
background: 3..5 @5..7 color=g opacity=0.2 stroke=k width=2 dash=true
""")
    a, b = fb.backgrounds
    assert (a.color, a.opacity) == ("#123", 0.6)
    assert (b.opacity, b.stroke, b.width, b.dash) == (0.2, "#111827", 2, True)
    svg = to_svg(fb)
    assert 'stroke-dasharray="5 3"' in svg
    circles = ET.fromstring(svg).findall(f"{SVG}circle")
    assert [c.get("fill") for c in circles] == ["#F5D547", "#294b72"]
    assert "fill opacity=0.6" in to_tikz(fb)


def test_relative_mode_normalizes_every_coordinate_once() -> None:
    source = """\
frets: 5..8
notes: 6@1:R 5:3:5
barre: 6..1 @1
background: 1..2 @1..4
arrows:
    6@1 > 6@4 color=r
layers:
    I:
        notes: 2@2
        background: 2..3 @1..2
"""
    relative = parse_fretboard(source, **{"fret-mode": "relative"})
    assert [(d.string, d.fret) for d in relative.dots] == [(6, 5), (5, 7)]
    assert relative.barres[0].fret == 5
    assert relative.backgrounds[0].points == ((1, 5), (1, 8), (2, 8), (2, 5))
    assert relative.arrows[0].end == (6, 8)
    assert relative.layers[0].dots[0].fret == 6
    assert relative.layers[0].backgrounds[0].points[0] == (2, 5)
    absolute = parse_fretboard("frets: 5..8\nnotes: 6@5:R 5@7:5")
    assert relative.dots == absolute.dots
    # Matrix columns already correspond to visible absolute frets, in either mode.
    assert parse_fretboard(MATRIX, **{"fret-mode": "relative"}).dots == parse_fretboard(MATRIX).dots


def test_layer_visibility_inheritance_and_paint_order() -> None:
    fb = parse_fretboard("""\
root: A
frets: 5..8
harmony: minor-pentatonic
colors:
    background: y
layers:
    I:
        root: A
        harmony: major
        color: b
        notes: 4@7 3@6 2@5
        background: 4@7 3@6 2@5 2@7
    IV:
        root: D
        color: g
        visible: false
        notes: 4@7:HIDDEN
        barre: 4..2 @7
        background: 4..2 @6..7
        arrows: 4@7 > 2@7
""")
    first, second = fb.layers
    assert first.root == "A" and second.root == "D"
    assert first.dots[0].label == "R"
    assert first.backgrounds[0].color == first.color
    svg, tikz = to_svg(fb), to_tikz(fb)
    assert 'data-layer="I"' in svg
    assert "HIDDEN" not in svg + tikz
    assert svg.count("<polygon") == 1
    assert "->,draw=" not in tikz
    shown = replace(fb, layers=(first, replace(second, visible=True)))
    assert "HIDDEN" in to_svg(shown) and "HIDDEN" in to_tikz(shown)
    assert svg_filename(shown) != svg_filename(fb)


def test_fret_inference_includes_backgrounds_and_layers() -> None:
    fb = parse_fretboard("""\
background: 1..2 @7..9
layers:
    CAGED-A:
        notes: 3@12
""")
    assert fb.frets == (7, 12)


def test_background_declaration_order_crosses_layer_boundaries() -> None:
    fb = parse_fretboard("""\
background: 1..2 @5..8 color=r
layers:
    I:
        color: g
        background: 1..2 @5..8
background: 1..2 @5..8 color=b
""")
    assert fb.background_order == ((0, 0), (1, 0), (0, 1))
    root = ET.fromstring(to_svg(fb))
    polygons = root.findall(f"{SVG}g/{SVG}polygon")
    assert [p.get("fill") for p in polygons] == ["#a53c16", "#26834a", "#294b72"]
    tikz = to_tikz(fb)
    assert tikz.index("red,165") < tikz.index("red,38") < tikz.index("red,41")


def test_local_layer_defaults_override_inherited_defaults() -> None:
    fb = parse_fretboard("""\
colors:
    background: r
    notes: m
layers:
    CAGED-A:
        color: b
        colors:
            background: y
            R: g
        notes: 1@5:R 1@8:b3
        background: 1..2 @5..8
""")
    assert fb.layers[0].backgrounds[0].color == "#F5D547"
    circles = ET.fromstring(to_svg(fb)).findall(f"{SVG}g/{SVG}circle")
    assert [p.get("fill") for p in circles] == ["#26834a", "#294b72"]


@pytest.mark.parametrize(
    "body",
    [
        "frets: 5..8\nnotes:\n    [R - - -]",
        MATRIX.replace("[ R  -  - b3 ]", "[R - -]", 1),
        MATRIX.replace("frets: 5..8\n", ""),
        "background: 1@5 2@6",
        "background: 1@5 2@6 3@7",
        "background: 1@5 2@8 1@8 2@5",  # crossed boundary
        "background: 1..1 @5..8",
        "background: 1..7 @5..8",
        "background: 1..2 @5..8 opacity=1.1",
        "background: 1..2 @5..8 opacity=nan",
        "background: 1..2 @5..8 width=-1",
        "background: 1..2 @5..8 dash=yes",
        "background: 1..2 @5..8 color=url(javascript:alert)",
        "background: 1..2 @5..8 fill=b",
        "background: 1..2 @5..8 color=b color=r",
        "backgrounds: 1..2 @5..8",
        "region: 1..2 @5..8",
        "rectangle: 1..2 @5..8",
        "stack: 1..2 @5..8",
        "orientation: diagonal",
        "fret-mode: relative",
        "fret-mode: other",
        "notes: 0@5",
        "notes: 1@0",
        "barre: 6..1 @0",
        "barre: 0 6-1",
        "shape: x02210\nstrings: 4",
        "strings: 13",
        "frets: 0",
        "title: first\ntitle: second",
        "arrows: 1@5 > 1@5",
        "arrows:\n    wrong: 1@5 > 1@8",
        "layers:\n    I:\n        notes: 1@5\n    I:\n        notes: 2@5",
        "colors:\n    R: r\n  b3: b",
        "notes:\n\t[R - - -]",
    ],
)
def test_invalid_language_reports_fretboard_error(body: str) -> None:
    with pytest.raises(FretboardError):
        parse_fretboard(body)


def test_standard_fences_core_promotion_and_info_precedence() -> None:
    md = MarkdownIt().use(fretboard_plugin)
    baseline = MarkdownIt()
    assert md.block.ruler.get_active_rules() == baseline.block.ruler.get_active_rules()
    source = '```fretboard frets=5-8 title="Info title"\n' + MATRIX + "```\n"
    token = md.parse(source)[0]
    assert token.type == "fretboard"
    assert token.content == MATRIX
    assert token.map == [0, len(source.splitlines())]
    assert token.meta["fretboard"].title == "Info title"
    ordinary = md.render('```python\nprint("hello")\n```')
    assert 'class="language-python"' in ordinary


def test_labels_and_titles_are_escaped_in_both_renderers() -> None:
    fb = parse_fretboard("title: <A_#&>\nnotes: 1@5:<R&>")
    svg = to_svg(fb)
    ET.fromstring(svg)
    assert "&lt;A_#&amp;&gt;" in svg and "&lt;R&amp;&gt;" in svg
    tikz = to_tikz(fb)
    assert r"<A\_\#\&>" in tikz and r"<R\&>" in tikz


@pytest.mark.parametrize(
    "info",
    [
        'fretboard title="unfinished',
        "fretboard title=one title=two",
        "fretboard unknown",
        'fretboard background="1..2 @5..8"',
    ],
)
def test_bad_info_options_follow_strict_and_lenient_error_handling(info: str) -> None:
    source = f"```{info}\nchord: Am\nshape: x02210\n```"
    assert 'class="fretboard-error"' in MarkdownIt().use(fretboard_plugin).render(source)
    with pytest.raises(FretboardError):
        MarkdownIt().use(fretboard_plugin, strict=True).render(source)
