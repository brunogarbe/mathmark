"""The HTML table of contents: position (theme, front matter, call), nesting, edge cases."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from mathmark import render_mathmark
from mathmark.themes import ThemeError, load_theme_file, register_theme, resolve_theme
from mathmark.toc import collect, nest

DOC = """\
---
title: Doc
{front}
---

# Alpha

## Alpha one

### Alpha one A

## Alpha two

# Beta

Some text.

# Gamma
"""


def page(front: str = "", **kwargs) -> str:
    return render_mathmark(DOC.format(front=front), **kwargs)


def nav(html_page: str) -> str:
    return html_page.split("<nav", 1)[1].split("</nav>", 1)[0]


def links(html_page: str) -> list[str]:
    return re.findall(r'class="mm-toc-link" href="#([^"]+)"', html_page)


# --- position ------------------------------------------------------------------------------------


def test_default_theme_puts_the_toc_on_the_left():
    assert 'data-position="left"' in page()


def test_a_theme_with_position_none_has_no_toc_and_no_sheet(tmp_path: Path):
    theme = tmp_path / "quiet.toml"
    theme.write_text('extends = "default"\n[toc]\nposition = "none"\n')
    html_page = page(theme=str(theme))
    assert "mm-toc" not in html_page
    assert ".mm-toc-root" not in html_page  # the sheet is not loaded either
    assert 'data-position="right"' in page("toc: right", theme=str(theme))


@pytest.mark.parametrize("side", ["left", "right"])
def test_front_matter_sets_the_side(side):
    html_page = page(f"toc: {side}")
    assert f'<div class="mm-toc-root" data-position="{side}"' in html_page
    assert '<nav class="mm-toc" id="mm-toc" aria-label="Contents">' in html_page
    assert ".mm-toc-root" in html_page  # toc.css is embedded
    assert html_page.index("mm-toc-root") < html_page.index("<article>")


def test_none_in_front_matter_switches_it_off():
    assert 'mm-toc-root"' not in page("toc: none")
    assert 'class="mm-toc-root"' not in page("toc: false")


def test_call_beats_front_matter():
    assert 'data-position="right"' in page("toc: left", toc="right")
    assert 'class="mm-toc-root"' not in page("toc: left", toc="none")


def test_true_means_the_themes_side_or_right():
    assert 'data-position="right"' in page("toc: true")


def test_theme_file_sets_the_side(tmp_path: Path):
    theme = tmp_path / "side.toml"
    theme.write_text('extends = "default"\n[toc]\nposition = "left"\ntitle = "On this page"\n')
    html_page = page(theme=str(theme))
    assert 'data-position="left"' in html_page
    assert 'aria-label="On this page"' in html_page
    # ... and a document can still opt out
    assert 'class="mm-toc-root"' not in page("toc: none", theme=str(theme))


def test_registered_theme_inherits_toc_options(monkeypatch):
    from mathmark import themes

    monkeypatch.setattr(themes, "THEMES", dict(themes.THEMES))  # forget the registration after
    register_theme("toc-test", description="x", extends="default")
    assert resolve_theme("toc-test").toc["position"] == resolve_theme("default").toc["position"]
    assert resolve_theme("toc-test").toc["depth"] == 4


def test_bad_theme_values_are_named(tmp_path: Path):
    bad = tmp_path / "bad.toml"
    bad.write_text('extends = "default"\n[toc]\nposition = "top"\n')
    with pytest.raises(ThemeError, match=r"\[toc\] position 'top' is not one of right, left, none"):
        load_theme_file(bad)
    bad.write_text('extends = "default"\n[toc]\ndepth = 9\n')
    with pytest.raises(ThemeError, match=r"\[toc\] depth must be a whole number from 1 to 6"):
        load_theme_file(bad)
    bad.write_text('extends = "default"\n[toc]\ncollapsed = "yes"\n')
    with pytest.raises(ThemeError, match=r"\[toc\] collapsed must be true or false"):
        load_theme_file(bad)
    bad.write_text('extends = "default"\n[toc]\ncolour = "red"\n')
    with pytest.raises(ThemeError, match="no key 'colour'"):
        load_theme_file(bad)


def test_unknown_value_warns_and_keeps_the_theme():
    env: dict = {}
    html_page = render_mathmark(DOC.format(front="toc: sideways"), env=env)
    assert 'data-position="left"' in html_page  # the theme's side
    assert any(code == "toc" for code, _msg, _line in env["mm_warnings"])


def test_check_reports_an_unknown_toc_value():
    from mathmark.check import check_source

    found = check_source("---\ntitle: T\ntoc: sideways\n---\n\n# A\n\n# B\n")
    assert any(d.code == "toc" and "sideways" in d.message for d in found)
    assert not any(d.code == "toc" for d in check_source("---\ntitle: T\ntoc: left\n---\n\n# A\n"))


def test_check_reports_unknown_toc_options():
    from mathmark.check import check_source

    found = check_source("---\ntitle: T\ntoc:\n  depht: 3\n---\n\n# A\n\n# B\n")
    assert any(d.code == "toc" and "depht" in d.message for d in found)


def test_template_without_the_slot_gets_no_toc(tmp_path: Path):
    templates = tmp_path / "templates"
    templates.mkdir()
    (templates / "bare.html").write_text(
        "<html><head>{{head}}</head><body>{{content}}{{scripts}}</body></html>"
    )
    theme = tmp_path / "bare.toml"
    theme.write_text('extends = "default"\n[base]\ntemplate = "bare.html"\n')
    assert 'class="mm-toc-root"' not in page("toc: left", theme=str(theme))


# --- content -------------------------------------------------------------------------------------


def test_entries_nest_by_heading_level():
    html_page = page("toc: left")
    assert links(html_page) == [
        "alpha",
        "alpha-one",
        "alpha-one-a",
        "alpha-two",
        "beta",
        "gamma",
    ]
    # Alpha holds Alpha one and Alpha two; Alpha one holds Alpha one A.
    alpha = html_page.split('href="#alpha"')[1].split('href="#beta"')[0]
    assert alpha.count('<ul class="mm-toc-list"') == 2
    assert alpha.count("has-children") == 1  # Alpha one (Alpha's own <li> comes before)
    assert nav(html_page).count("has-children") == 2  # Alpha and Alpha one
    # every folding button points at a list that exists
    for ident in re.findall(r'aria-controls="(mm-toc-sub-\d+)"', html_page):
        assert f'id="{ident}"' in html_page


def test_fold_buttons_are_accessible():
    html_page = page("toc: left")
    assert re.search(
        r'<button type="button" class="mm-toc-fold" aria-expanded="true" '
        r'aria-controls="mm-toc-sub-1" aria-label="Sub-sections of Alpha"></button>',
        html_page,
    )
    assert "mm-toc-hide" not in html_page  # the sidebar cannot be hidden on wide screens
    assert 'class="mm-toc-open" aria-controls="mm-toc" aria-expanded="false"' in html_page


def test_links_use_the_ids_of_the_headings():
    html_page = page("toc: right")
    for ident in links(html_page):
        assert f'id="{ident}"' in html_page.split("</nav>")[1]


def test_explicit_ids_are_used():
    source = "---\ntoc: left\n---\n\n# One {#first}\n\n# Two {#second}\n"
    assert links(render_mathmark(source)) == ["first", "second"]


def test_numbers_follow_the_headings_and_can_be_left_out():
    assert '<span class="mm-toc-num">1.2</span> Alpha two' in page("toc: left")
    html_page = page("toc:\n  position: left\n  numbers: false")
    assert "mm-toc-num" not in nav(html_page)


def test_depth_limits_the_nesting():
    html_page = page("toc:\n  position: left\n  depth: 2")
    assert "alpha-one-a" not in links(html_page)
    assert "alpha-one" in links(html_page)


def test_collapsed_flag_reaches_the_script():
    assert 'data-collapsed="true"' in page("toc: left")
    assert 'data-collapsed="false"' in page("toc:\n  position: left\n  collapsed: false")


def test_math_code_and_markup_survive_in_entries():
    source = "---\ntoc: left\n---\n\n# Energy $E=mc^2$ and `code`\n\n# *Second* <b>one</b> & more\n"
    html_page = render_mathmark(source)
    entries = nav(html_page)
    assert "<code>code</code>" in entries
    assert "\\(" in entries  # MathJax typesets it like the heading
    assert "<em>Second</em>" in entries
    assert "&amp; more" in entries


def test_headings_marked_no_toc_are_left_out():
    source = "---\ntoc: left\n---\n\n# One\n\n# Two {.no-toc}\n\n# Three\n"
    assert links(render_mathmark(source)) == ["one", "three"]


def test_bibliography_heading_is_listed():
    source = (
        "---\ntoc: left\n---\n\n# Intro\n\nSee [@k].\n\n# Next\n\n"
        "::: bibtex\n@book{k, author={A B}, title={T}, year={2020}}\n:::\n"
    )
    assert "bibliography" in links(render_mathmark(source))


# --- no empty sidebar ----------------------------------------------------------------------------


def test_no_headings_no_toc():
    html_page = render_mathmark("---\ntitle: T\ntoc: left\n---\n\nJust a paragraph.\n")
    assert 'class="mm-toc-root"' not in html_page
    assert "mm-toc" not in html_page.split("<body>")[1]
    assert "<article>" in html_page


def test_a_single_heading_is_not_enough_by_default():
    assert 'class="mm-toc-root"' not in render_mathmark("---\ntoc: left\n---\n\n# Only\n\ntext\n")
    html_page = render_mathmark("---\ntoc:\n  position: left\n  min: 1\n---\n\n# Only\n")
    assert links(html_page) == ["only"]


def test_the_document_title_is_not_an_entry():
    html_page = render_mathmark("---\ntitle: Big Title\ntoc: left\n---\n\n# One\n\n# Two\n")
    assert "big-title" not in links(html_page)


def test_fragment_output_has_no_toc():
    assert "mm-toc" not in page("toc: left", standalone=False)


def test_other_formats_ignore_toc():
    for fmt in ("latex", "typst", "markdown", "plain"):
        assert "mm-toc" not in page("toc: left", output_format=fmt)


# --- the page ------------------------------------------------------------------------------------


def test_the_script_is_inline_and_the_sheet_hides_it_in_print():
    html_page = page("toc: left")
    assert "localStorage" not in html_page and "is-closed" not in html_page
    assert re.search(r"@media print\s*{\s*\.mm-toc-root\s*{\s*display:\s*none", html_page)
    assert "min-width: 64rem" in html_page  # the wide-screen layout; narrow ones get the drawer


def test_the_sidebar_is_hidden_until_the_script_has_placed_it():
    # no flash of an unfolded, unplaced list; inline, so any copy of the sheet works
    html_page = page("toc: left")
    assert 'data-collapsed="true" style="visibility:hidden">' in html_page  # from the first paint
    assert 'root.style.visibility = ""' in html_page  # shown again, even if the script fails
    assert "<noscript><style>.mm-toc-root { visibility: visible !important; }" in html_page
    assert 'addEventListener("readystatechange"' in html_page  # not held up by deferred scripts


def test_linked_css_page_links_toc_sheet():
    html_page = page("toc: left", inline_css=False)
    assert 'href="css/toc.css"' in html_page
    assert 'href="css/toc.css"' not in page("toc: none", inline_css=False)


def test_collect_and_nest_directly():
    found = collect('<h2 id="a">A</h2><h4 id="b">B</h4><h3>no id</h3><h2 id="c">C</h2>')
    assert [f[1] for f in found] == ["a", "b", "c"]
    roots, kept = nest(found, depth=4)
    assert kept == 3
    assert [r.ident for r in roots] == ["a", "c"]
    assert [c.ident for c in roots[0].children] == ["b"]  # a skipped level still nests
    roots, kept = nest(found, depth=1)
    assert kept == 2 and not roots[0].children


def test_sidebar_sits_next_to_the_text_when_there_is_room():
    html_page = page("toc: left")
    assert "is-near" in html_page  # the script and the sheet both know the state
    assert ".mm-toc-root.is-near .mm-toc" in html_page
