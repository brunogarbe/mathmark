"""Tests for the isolated `fretboard_plugin` and its multi-format rendering."""

from __future__ import annotations

from pathlib import Path

import pytest
from markdown_it import MarkdownIt

from mathmark import (
    FretboardError,
    advanced_attrs_plugin,
    fretboard_plugin,
    parse_fretboard,
    render_mathmark,
    to_svg,
    to_tikz,
    xref_plugin,
)


def test_demo1_string_line_scale_dsl() -> None:
    """Support Demo 1 (`demo01.py`) per-string fret lines (`e, B, G, D, A, E`)."""
    dsl = """\
title: A Minor Pentatonic (5th Position)
e: 5 8
B: 5 8
G: 5 7
D: 5 7
A: 5 7
E: 5 8
"""
    fb = parse_fretboard(dsl)
    assert fb.title == "A Minor Pentatonic (5th Position)"
    assert fb.strings == 6
    assert fb.frets == (5, 8)
    assert len(fb.dots) == 12

    svg = to_svg(fb)
    assert "<svg" in svg
    assert "A Minor Pentatonic (5th Position)" in svg
    assert "5fr" in svg


def test_demo2_root_intervals_and_spaced_chords() -> None:
    """Support Demo 2 (`fretboard_markdown.py`) `root`, `frets: 5..8`, and spaced chords."""
    dsl_barre = """\
title: A minor barre
root: A
frets: 5..8
chord: 577655
"""
    fb = parse_fretboard(dsl_barre)
    assert fb.root == "A"
    assert fb.frets == (5, 8)
    labels = {(d.string, d.fret): (d.label, d.is_root) for d in fb.dots}
    # Low E string (6) at fret 5 is A -> Root ('R')
    assert labels[(6, 5)] == ("R", True)
    # A string (5) at fret 7 is E -> 5th ('5')
    assert labels[(5, 7)] == ("5", False)
    # G string (3) at fret 6 is C# -> major 3rd ('3')
    assert labels[(3, 6)] == ("3", False)

    svg = to_svg(fb)
    assert "#a53c16" in svg  # Root highlight color
    assert "#294b72" in svg  # Other chord tone color

    # Multi-digit space-separated chord above 10th fret
    dsl_high = """\
title: High A minor (12th pos)
root: A
frets: 12..15
chord: x 12 14 14 13 12
"""
    fb_high = parse_fretboard(dsl_high)
    assert fb_high.frets == (12, 15)
    assert 6 in fb_high.mute_strings
    assert any(d.string == 5 and d.fret == 12 and d.is_root for d in fb_high.dots)


def test_demo3_rich_chord_barre_dots_ukulele_and_info_options() -> None:
    """Support Demo 3 (`mdit_fretboard.py`) chord, barre, dots, ukulele, and info options."""
    # F major barre chord
    fb_f = parse_fretboard("title: F major\nbarre: 1 6-1\ndots: 5:3 4:3 3:2")
    assert fb_f.frets == (1, 4)
    assert len(fb_f.barres) == 1
    assert fb_f.barres[0].fret == 1
    assert (fb_f.barres[0].from_string, fb_f.barres[0].to_string) == (1, 6)

    # Ukulele 4-string auto-detection from 4-char chord
    fb_uke = parse_fretboard("title: Ukulele F\nchord: 2010")
    assert fb_uke.strings == 4
    assert fb_uke.open_strings == frozenset({3, 1})

    # TikZ output
    tikz = to_tikz(fb_f)
    assert r"\begin{tikzpicture}" in tikz
    assert "F major" in tikz
    assert r"\end{tikzpicture}" in tikz


def test_isolated_plugin_html_inline_and_external_assets(tmp_path: Path) -> None:
    """Verify `fretboard_plugin` works isolated on `MarkdownIt('commonmark')`."""
    md = MarkdownIt("commonmark").use(fretboard_plugin, output_dir=tmp_path)
    env: dict = {}
    src = """\
```fretboard title="C Major"
chord: x32010
```
"""
    html_out = md.render(src, env)
    assert '<figure class="fretboard">' in html_out
    assert "<svg" in html_out
    assert "C Major" in html_out
    assert len(env["fretboard_assets"]) == 1
    fname = next(iter(env["fretboard_assets"]))
    assert (tmp_path / fname).exists()

    # External `<img>` mode
    md_img = MarkdownIt("commonmark").use(fretboard_plugin, inline_svg=False)
    html_img = md_img.render(src, {})
    assert f'<img class="fretboard-img" src="{fname}" alt="C Major"/>' in html_img


def test_no_conflict_with_custom_fence_rules_and_attrs() -> None:
    """Fretboard promotion does not collide with custom `fence` rules or `advanced_attrs_plugin`."""
    md = MarkdownIt("commonmark").use(fretboard_plugin).use(advanced_attrs_plugin).use(xref_plugin)
    md.add_render_rule(
        "fence",
        lambda self, tokens, idx, options, env: (
            f"<pre class='custom-code'>{tokens[idx].content}</pre>"
        ),
    )

    src = """\
See [[#fig-g]].

```fretboard {#fig-g .highlight}
title: G Major
chord: 320003
```

```python
print("ok")
```
"""
    out = md.render(src)
    assert '<figure id="fig-g" class="highlight fretboard">' in out
    assert 'href="#fig-g"' in out
    assert "Figure 1 (G Major)" in out
    assert "<pre class='custom-code'>print(\"ok\")\n</pre>" in out


def test_error_handling_strict_and_non_strict() -> None:
    """Verify `strict=False` renders `<pre class="fretboard-error">` and `strict=True` raises."""
    bad_md = "```fretboard\nchord: x32\nstrings: 6\n```\n"

    md_lenient = MarkdownIt("commonmark").use(fretboard_plugin, strict=False)
    out = md_lenient.render(bad_md)
    assert '<pre class="fretboard-error">' in out
    assert "expected 6 strings" in out

    md_strict = MarkdownIt("commonmark").use(fretboard_plugin, strict=True)
    with pytest.raises(FretboardError, match="expected 6 strings"):
        md_strict.render(bad_md)


def test_multi_format_render_mathmark_with_fretboard() -> None:
    """Verify `render_mathmark` renders fretboards across all 5 output formats."""
    doc = """\
# Guitar Chords

```fretboard
title: A minor
root: A
frets: 5..8
chord: 577655
```
"""
    html_doc = render_mathmark(doc, output_format="html", standalone=False)
    assert '<figure class="fretboard">' in html_doc
    assert "A minor" in html_doc

    latex_doc = render_mathmark(doc, output_format="latex")
    assert r"\usepackage{tikz}" in latex_doc
    assert r"\begin{tikzpicture}" in latex_doc

    md_doc = render_mathmark(doc, output_format="markdown")
    assert "![A minor](fretboard-" in md_doc

    typst_doc = render_mathmark(doc, output_format="typst")
    assert '#figure(image("fretboard-' in typst_doc
    assert "caption: [A minor]" in typst_doc

    plain_doc = render_mathmark(doc, output_format="plain")
    assert "[Fretboard: A minor]" in plain_doc
