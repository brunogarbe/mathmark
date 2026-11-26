"""Figure containers and chess boards are cross-reference targets with captions."""

from __future__ import annotations

from markdown_it import MarkdownIt

from mathmark import create_mathmark_parser, render_mathmark
from mathmark.plugins.containers import figure_plugin

FENCE = "`" * 3


def test_figure_container_takes_id_and_caption_from_its_parameters() -> None:
    src = (
        '::: figure #fig-flow .wide caption="Request <flow>"\n'
        "![Flow](https://example.com/flow.png)\n:::\n\nSee [[#fig-flow]].\n"
    )
    out = render_mathmark(src, standalone=False)
    assert '<figure id="fig-flow" class="wide">' in out
    assert "<figcaption>Request &lt;flow&gt;</figcaption>\n</figure>" in out
    assert 'href="#fig-flow"' in out and "Figure 1 (Request &lt;flow&gt;)" in out


def test_figure_attribute_block_form_and_plain_figures_still_work() -> None:
    md = create_mathmark_parser()
    out = md.render(
        "::: figure {#fig-a}\n![x](https://e.com/x.png)\n:::\n\n::: figure\n![y](https://e.com/y.png)\n:::\n"
    )
    assert '<figure id="fig-a">' in out and out.count("<figure>") == 1
    assert "<figcaption>" not in out


def test_figures_are_numbered_in_document_order_with_other_figure_kinds() -> None:
    src = (
        "::: figure #fig-one caption=One\n![a](https://e.com/a.png)\n:::\n\n"
        f"{FENCE}fretboard {{#fig-two}}\ntitle: Two\nchord: Am\nshape: x02210\n{FENCE}\n\n"
        f"{FENCE}chess {{#fig-three}}\ncaption: Three\nmoves: e4 e5\n{FENCE}\n\n"
        "[[#fig-one]], [[#fig-two]], [[#fig-three]].\n"
    )
    out = render_mathmark(src, standalone=False)
    assert "Figure 1 (One)" in out and "Figure 2 (Two)" in out and "Figure 3 (Three)" in out


def test_chess_board_without_caption_is_a_plain_figure_reference() -> None:
    src = f"{FENCE}chess {{#fig-c}}\nmoves: e4\n{FENCE}\n\nSee [[#fig-c]].\n"
    assert "Figure 1" in render_mathmark(src, standalone=False)


def test_failed_chess_board_is_not_a_figure() -> None:
    src = (
        f"{FENCE}chess {{#fig-bad}}\nfen: nope\n{FENCE}\n\n"
        f"{FENCE}chess {{#fig-ok}}\nmoves: e4\n{FENCE}\n\nSee [[#fig-bad]] and [[#fig-ok]].\n"
    )
    out = render_mathmark(src, standalone=False)
    assert 'class="missing-ref" data-ref="fig-bad"' in out
    assert "Figure 1" in out and "Figure 2" not in out


def test_isolated_figure_plugin_keeps_working() -> None:
    md = MarkdownIt("commonmark").use(figure_plugin)
    out = md.render('::: figure #a caption="Cap"\n![x](i.png)\n:::\n')
    assert '<figure id="a">' in out and "<figcaption>Cap</figcaption>" in out
