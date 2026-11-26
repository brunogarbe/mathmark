"""Theme selection: bundled themes, custom stylesheets, registration and the CLI."""

from __future__ import annotations

import pytest

from mathmark import render_mathmark
from mathmark.cli import main
from mathmark.renderers import THEMES, list_themes, register_theme

DOC = "---\ntitle: T\n---\n# Hi\n"


@pytest.fixture()
def css_file(tmp_path):
    (tmp_path / "my.css").write_text("body{color:red}</style>", encoding="utf-8")
    return tmp_path


def test_list_themes_describes_every_theme():
    themes = list_themes()
    assert {"pubcss", "demo", "none"} <= set(themes)
    assert all(themes.values())


def test_none_theme_has_no_bundled_css():
    page = render_mathmark(DOC, theme="none")
    assert "<style>" not in page
    assert 'rel="stylesheet"' not in page


def test_extra_css_is_embedded_after_theme_and_escaped(css_file):
    page = render_mathmark(DOC, theme="none", css="my.css", base_dir=css_file)
    assert "body{color:red}<\\/style>" in page
    assert page.count("</style>") == 1


def test_extra_css_can_be_linked(css_file):
    page = render_mathmark(DOC, theme="demo", css=["my.css"], base_dir=css_file, inline_css=False)
    assert 'href="css/demo.css"' in page
    assert 'href="my.css"' in page


def test_front_matter_css_is_linked_never_read(tmp_path):
    source = "---\ntitle: T\ncss: [secret.css, 'javascript:alert(1)']\n---\nx\n"
    (tmp_path / "secret.css").write_text("SECRET-CONTENT", encoding="utf-8")
    page = render_mathmark(source, theme="none", base_dir=tmp_path)
    assert 'href="secret.css"' in page
    assert "SECRET-CONTENT" not in page
    assert "javascript" not in page


def test_register_theme_uses_custom_files(css_file):
    register_theme("brand", "my.css", description="brand look")
    try:
        page = render_mathmark(DOC, theme="brand", base_dir=css_file)
        assert "body{color:red}" in page
        assert list_themes()["brand"] == "brand look"
    finally:
        THEMES.pop("brand", None)


def test_register_theme_rejects_bad_names():
    with pytest.raises(ValueError):
        register_theme("bad name", "x.css")


def test_unknown_theme_still_errors():
    with pytest.raises(ValueError, match="Unknown theme"):
        render_mathmark(DOC, theme="nope")


def test_cli_list_themes(capsys):
    assert main(["--list-themes"]) == 0
    out = capsys.readouterr().out
    assert "pubcss" in out and "demo" in out and "none" in out


def test_cli_css_option(css_file, capsys):
    doc = css_file / "doc.md"
    doc.write_text(DOC, encoding="utf-8")
    assert main([str(doc), "--theme", "none", "--css", "my.css"]) == 0
    assert "body{color:red}" in capsys.readouterr().out


def test_default_theme_renders_with_variables_and_dark_mode() -> None:
    out = render_mathmark("# Hi\n\n$$ x^2 $$ {#eq-a}", theme="default")
    assert "--mm-accent" in out and "prefers-color-scheme: dark" in out
    assert "@page" not in out  # pub.css is not mixed in


def test_cli_links_default_css_file_next_to_output(tmp_path):
    src = tmp_path / "a.md"
    src.write_text("# Hi\n", encoding="utf-8")
    out = tmp_path / "site" / "a.html"
    out.parent.mkdir()
    assert main([str(src), "-o", str(out)]) == 0
    page = out.read_text(encoding="utf-8")
    assert '<link rel="stylesheet" href="css/default.css" />' in page
    assert "<style>" not in page
    assert "--mm-accent" in (out.parent / "css" / "default.css").read_text(encoding="utf-8")


def test_cli_embed_css_and_stdout_embed(tmp_path, capsys):
    src = tmp_path / "a.md"
    src.write_text("# Hi\n", encoding="utf-8")
    out = tmp_path / "a.html"
    assert main([str(src), "--embed-css", "-o", str(out)]) == 0
    assert "<style>" in out.read_text(encoding="utf-8")
    assert not (tmp_path / "css").exists()
    assert main([str(src)]) == 0
    assert "<style>" in capsys.readouterr().out


def test_cli_copies_user_css_when_linking(tmp_path):
    src = tmp_path / "a.md"
    src.write_text("# Hi\n", encoding="utf-8")
    (tmp_path / "brand.css").write_text("h1{color:teal}", encoding="utf-8")
    out = tmp_path / "out" / "a.html"
    assert main([str(src), "--css", "brand.css", "-o", str(out)]) == 0
    assert 'href="css/brand.css"' in out.read_text(encoding="utf-8")
    assert (out.parent / "css" / "brand.css").read_text(encoding="utf-8") == "h1{color:teal}"


def test_mathjax_font_matches_theme_and_inherits_text_font() -> None:
    page = render_mathmark("$x$", theme="pubcss")
    assert '"font": "mathjax-termes"' in page and '"mtextInheritFont": true' in page
    assert "mathjax@4/tex-chtml-nofont.js" in page
    default = render_mathmark("$x$")  # default theme: MathJax's own font, bundled in tex-chtml.js
    assert '"font": "mathjax-newcm"' in default and "tex-chtml.js" in default
    assert '"font": "mathjax-pagella"' in render_mathmark("$x$", theme="demo")


def test_mathjax_font_can_be_chosen_in_front_matter() -> None:
    page = render_mathmark("---\nmathjax_font: stix2\n---\n$x$")
    assert '"font": "mathjax-stix2"' in page
    default = render_mathmark("---\nmathjax_font: default\n---\n$x$")
    assert "tex-chtml.js" in default and "nofont" not in default
    unsafe = render_mathmark("---\nmathjax_font: 'a<b'\n---\n$x$")
    assert "a<b" not in unsafe and '"font": "mathjax-newcm"' in unsafe


def test_misspelt_mathjax_font_falls_back_and_check_reports_it() -> None:
    from mathmark.check import check_source

    source = "---\ntitle: T\nmathjax_font: dafault\n---\n$x$"
    page = render_mathmark(source)
    assert "dafault" not in page and '"font": "mathjax-newcm"' in page  # equations still draw
    diags = [d for d in check_source(source) if d.code == "mathjax-font"]
    assert len(diags) == 1 and "did you mean `default`" in diags[0].message
    assert not [
        d
        for d in check_source("---\ntitle: T\nmathjax_font: stix2\n---\n$x$")
        if d.code == "mathjax-font"
    ]
    custom = render_mathmark(
        "---\nmathjax_font: my-font\nmathjax_url: https://e.com/m.js\n---\n$x$"
    )
    assert '"font": "mathjax-my-font"' in custom


def test_custom_mathjax_url_is_kept_without_forcing_a_font() -> None:
    page = render_mathmark("---\nmathjax_url: https://example.com/mj.js\n---\n$x$")
    assert 'src="https://example.com/mj.js"' in page and '"font"' not in page


EXPECTED_MATHJAX_FONTS = {
    "newcm", "asana", "bonum", "dejavu", "fira", "modern", "pagella", "schola", "stix2",
    "termes", "tex",
}  # fmt: skip


def test_every_mathjax_font_has_a_stylesheet_and_theme() -> None:
    from mathmark.renderers import formats

    assert set(formats.MATHJAX_FONTS) == EXPECTED_MATHJAX_FONTS
    for name in EXPECTED_MATHJAX_FONTS:
        sheet = formats._CSS_DIR / f"mathjax-{name}.css"
        assert sheet.is_file() and "--mm-font:" in sheet.read_text(encoding="utf-8")
        assert formats.THEMES[f"mathjax-{name}"] == ("default.css", f"mathjax-{name}.css")
        assert f"mathjax-{name}" in list_themes()


@pytest.mark.parametrize("name", sorted(EXPECTED_MATHJAX_FONTS))
def test_font_theme_selects_the_matching_mathjax_font(name: str) -> None:
    page = render_mathmark("$x$", theme=f"mathjax-{name}")
    assert f'"font": "mathjax-{name}"' in page
    assert "--mm-accent" in page and "--mm-font:" in page  # default.css plus the font sheet


def test_font_theme_text_font_is_the_math_font_family() -> None:
    from mathmark.renderers import formats

    expected = {
        "termes": "TeX Gyre Termes",
        "pagella": "TeX Gyre Pagella",
        "stix2": "STIX Two Text",
        "fira": "Fira Sans",
        "modern": "Latin Modern Roman",
    }
    for name, family in expected.items():
        text = (formats._CSS_DIR / f"mathjax-{name}.css").read_text(encoding="utf-8")
        assert f'--mm-font: "{family}"' in text.replace("\n", " ")


STYLE_THEMES = {
    "functionplot": "mathjax-fira",
    "tufte": "mathjax-pagella",
    "stix": "mathjax-stix2",
    "latex": "mathjax-modern",
    "longform": "mathjax-pagella",
    "medium": "mathjax-termes",
}


@pytest.mark.parametrize("name", sorted(STYLE_THEMES))
def test_style_themes_layer_on_the_default_sheet(name: str) -> None:
    from mathmark.renderers import formats

    sheets = formats.THEMES[name]
    assert sheets[0] == "default.css" and sheets[-1] == f"{name}.css"
    assert all((formats._CSS_DIR / s).is_file() for s in sheets)
    assert name in list_themes() and list_themes()[name]
    page = render_mathmark("# Hi\n\n$x$\n", theme=name)
    assert f'"font": "{STYLE_THEMES[name]}"' in page
    assert "--mm-accent" in page and "prefers-color-scheme: dark" in page


def test_stix_theme_uses_stix_text_and_palatino_headings() -> None:
    from mathmark.renderers import formats

    assert formats.THEMES["stix"] == ("default.css", "mathjax-stix2.css", "stix.css")
    sheet = (formats._CSS_DIR / "stix.css").read_text(encoding="utf-8")
    assert "Palatino Linotype" in sheet and "TeX Gyre Pagella" in sheet and "P052" in sheet


COLOUR_ROLES = {
    "section-number", "equation-number", "abstract", "abstract-title", "caption", "subtitle",
    "author", "affiliation", "minor-heading", "quote", "footnote", "proof-mark", "chess-moves",
    "chess-move-number", "code-bar", "note",
}  # fmt: skip


def test_every_colour_role_has_its_own_variable() -> None:
    import re

    from mathmark.renderers import formats

    sheet = (formats._CSS_DIR / "default.css").read_text(encoding="utf-8")
    for role in COLOUR_ROLES:
        assert re.search(rf"--mm-{role}-color:\s*var\(--mm-(muted|text)\)", sheet), role


@pytest.mark.parametrize("name", ["default", *sorted(STYLE_THEMES)])
def test_sheets_colour_elements_through_roles_not_the_raw_muted_colour(name: str) -> None:
    """`color: var(--mm-muted)` belongs in the roles block only, never on an element."""
    import re

    from mathmark.renderers import formats

    sheet = (formats._CSS_DIR / f"{name}.css").read_text(encoding="utf-8")
    assert not re.findall(r"(?<![-\w])color:\s*var\(--mm-muted\)", sheet)
    used = set(re.findall(r"color:\s*var\(--mm-([a-z-]+)-color\)", sheet))
    defined = set(
        re.findall(r"--mm-([a-z-]+)-color:", (formats._CSS_DIR / "default.css").read_text("utf-8"))
    )
    assert used <= defined | {"ornament"}, used - defined


def test_cli_exports_a_theme_as_a_starting_point(tmp_path, capsys):
    assert main(["--theme", "tufte", "--export-theme", str(tmp_path / "mine")]) == 0
    names = sorted(p.name for p in (tmp_path / "mine").iterdir())
    assert names == ["default.css", "tufte.css"]
    assert "tufte.css" in capsys.readouterr().out


def test_cli_copies_font_stylesheets_to_the_output_directory(tmp_path):
    src = tmp_path / "a.md"
    src.write_text("# Hi\n\n$x$\n", encoding="utf-8")
    out = tmp_path / "site" / "a.html"
    out.parent.mkdir()
    assert main([str(src), "--theme", "mathjax-stix2", "-o", str(out)]) == 0
    page = out.read_text(encoding="utf-8")
    assert 'href="css/default.css"' in page and 'href="css/mathjax-stix2.css"' in page
    assert (out.parent / "css" / "default.css").is_file()
    assert "STIX Two Text" in (out.parent / "css" / "mathjax-stix2.css").read_text(encoding="utf-8")
