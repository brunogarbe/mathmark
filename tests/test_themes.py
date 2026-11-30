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
    from mathmark import themes

    assert set(themes.MATHJAX_FONTS) == EXPECTED_MATHJAX_FONTS
    for name in EXPECTED_MATHJAX_FONTS:
        sheet = themes.bundled_css_dir() / f"mathjax-{name}.css"
        assert sheet.is_file() and "--mm-font:" in sheet.read_text(encoding="utf-8")
        theme = themes.THEMES[f"mathjax-{name}"]
        assert theme.css == ("default.css", f"mathjax-{name}.css")
        assert theme.mathjax_font == f"mathjax-{name}"
        assert f"mathjax-{name}" in list_themes()


@pytest.mark.parametrize("name", sorted(EXPECTED_MATHJAX_FONTS))
def test_font_theme_selects_the_matching_mathjax_font(name: str) -> None:
    page = render_mathmark("$x$", theme=f"mathjax-{name}")
    assert f'"font": "mathjax-{name}"' in page
    assert "--mm-accent" in page and "--mm-font:" in page  # default.css plus the font sheet


def test_font_theme_text_font_is_the_math_font_family() -> None:
    from mathmark.themes import bundled_css_dir

    expected = {
        "termes": "TeX Gyre Termes",
        "pagella": "TeX Gyre Pagella",
        "stix2": "STIX Two Text",
        "fira": "Fira Sans",
        "modern": "Latin Modern Roman",
    }
    for name, family in expected.items():
        text = (bundled_css_dir() / f"mathjax-{name}.css").read_text(encoding="utf-8")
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
    from mathmark import themes

    sheets = themes.THEMES[name].css
    assert sheets[0] == "default.css" and sheets[-1] == f"{name}.css"
    assert all((themes.bundled_css_dir() / s).is_file() for s in sheets)
    assert name in list_themes() and list_themes()[name]
    page = render_mathmark("# Hi\n\n$x$\n", theme=name)
    assert f'"font": "{STYLE_THEMES[name]}"' in page
    assert "--mm-accent" in page and "prefers-color-scheme: dark" in page


def test_stix_theme_uses_stix_text_and_palatino_headings() -> None:
    from mathmark import themes

    assert themes.THEMES["stix"].css == ("default.css", "mathjax-stix2.css", "stix.css")
    sheet = (themes.bundled_css_dir() / "stix.css").read_text(encoding="utf-8")
    assert "Palatino Linotype" in sheet and "TeX Gyre Pagella" in sheet and "P052" in sheet


COLOUR_ROLES = {
    "section-number", "equation-number", "abstract", "abstract-title", "caption", "subtitle",
    "author", "affiliation", "minor-heading", "quote", "footnote", "proof-mark", "chess-moves",
    "chess-move-number", "code-bar", "note",
}  # fmt: skip


def test_every_colour_role_has_its_own_variable() -> None:
    import re

    from mathmark.themes import bundled_css_dir

    sheet = (bundled_css_dir() / "default.css").read_text(encoding="utf-8")
    for role in COLOUR_ROLES:
        assert re.search(rf"--mm-{role}-color:\s*var\(--mm-(muted|text)\)", sheet), role


@pytest.mark.parametrize("name", ["default", *sorted(STYLE_THEMES)])
def test_sheets_colour_elements_through_roles_not_the_raw_muted_colour(name: str) -> None:
    """`color: var(--mm-muted)` belongs in the roles block only, never on an element."""
    import re

    from mathmark.themes import bundled_css_dir

    sheet = (bundled_css_dir() / f"{name}.css").read_text(encoding="utf-8")
    assert not re.findall(r"(?<![-\w])color:\s*var\(--mm-muted\)", sheet)
    used = set(re.findall(r"color:\s*var\(--mm-([a-z-]+)-color\)", sheet))
    defined = set(
        re.findall(r"--mm-([a-z-]+)-color:", (bundled_css_dir() / "default.css").read_text("utf-8"))
    )
    assert used <= defined | {"ornament"}, used - defined


def test_cli_exports_a_theme_as_a_starting_point(tmp_path, capsys):
    mine = tmp_path / "mine"
    assert main(["--theme", "tufte", "--export-theme", str(mine)]) == 0
    assert sorted(p.name for p in mine.glob("*.toml")) == ["default.toml", "tufte.toml"]
    sheets = {p.name for p in (mine / "css").iterdir()}
    assert {"default.css", "tufte.css", "code.css", "visual.css", "chess.css"} <= sheets
    assert "tufte.toml" in capsys.readouterr().out
    # the copy is a theme of its own: edit it and use it by path
    (mine / "tufte.toml").write_text(
        (mine / "tufte.toml").read_text(encoding="utf-8").replace("pagella", "stix2"),
        encoding="utf-8",
    )
    doc = tmp_path / "doc.md"
    doc.write_text("$x$\n", encoding="utf-8")
    assert main([str(doc), "--theme", str(mine / "tufte.toml")]) == 0
    assert '"font": "mathjax-stix2"' in capsys.readouterr().out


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


def test_cli_renders_beside_an_exported_theme_without_replacing_its_sheets(tmp_path, capsys):
    style = tmp_path / "style"
    assert main(["--theme", "tufte", "--export-theme", str(style)]) == 0
    capsys.readouterr()
    sheet = style / "css" / "tufte.css"
    edited = sheet.read_text(encoding="utf-8") + "\nh1{color:teal}\n"
    sheet.write_text(edited, encoding="utf-8")
    src = tmp_path / "doc.md"
    src.write_text("```python\nx = 1\n```\n```chess\nmoves: e4\n```\n", encoding="utf-8")
    out = style / "out.html"
    assert main([str(src), "--theme", str(style / "tufte.toml"), "-o", str(out)]) == 0
    page = out.read_text(encoding="utf-8")
    for name in ("default.css", "tufte.css", "code.css", "chess.css"):
        assert f'href="css/{name}"' in page
    assert sheet.read_text(encoding="utf-8") == edited


# ============================================================================
# Theme files (themes/*.toml)
# ============================================================================


def _theme_file(folder, name: str, text: str):
    path = folder / f"{name}.toml"
    path.write_text(text, encoding="utf-8")
    return path


def test_every_bundled_theme_file_loads_and_lists_existing_sheets() -> None:
    from mathmark import themes

    files = sorted(themes.theme_dir().glob("*.toml"))
    assert {p.stem for p in files} == set(themes.THEMES)
    listed: set[str] = set()
    for theme in themes.THEMES.values():
        assert theme.title and theme.description
        for sheet in theme.sheets():
            assert (themes.bundled_css_dir() / sheet).is_file(), (theme.name, sheet)
            listed.add(sheet)
    # no sheet is left behind in themes/css
    assert {p.name for p in themes.bundled_css_dir().glob("*.css")} == listed


def test_default_theme_file_is_the_standard_the_others_fall_back_to() -> None:
    from mathmark import themes

    default = themes.THEMES["default"]
    assert default.css == ("default.css",)
    assert set(default.extension_css) == set(themes.EXTENSIONS)
    assert (default.mathjax_font, default.prism) == ("mathjax-newcm", "github")
    # the default theme sets every chess option, so any theme can fall back to it
    assert {"board", *themes.CHESS_OPTIONS} == set(default.chess)
    assert default.chess["layout"] in ("bottom", "side")
    # a theme that extends nothing and leaves a section out gets the standard one
    assert themes.THEMES["pubcss"].extension_css["visual"] == ("visual.css",)
    assert themes.THEMES["pubcss"].chess == default.chess
    assert themes.THEMES["none"].extension_css["chess"] == ()  # switched off


def test_extends_adds_css_and_replaces_other_values(tmp_path) -> None:
    from mathmark import themes

    path = _theme_file(
        tmp_path, "mine",
        'extends = "tufte"\n[base]\ncss = "mine.css"\nmathjax_font = "stix2"\n'
        '[code]\nprism = "okaidia"\n'
        '[chess]\nboard = "green"\nlayout = "side"\ncss = "more-chess.css"\n',
    )  # fmt: skip
    theme = themes.load_theme_file(path)
    assert theme.css == ("default.css", "tufte.css", "mine.css")
    assert theme.mathjax_font == "mathjax-stix2"
    assert (theme.prism, theme.chess_board) == ("okaidia", "green")
    assert theme.chess["layout"] == "side"
    assert theme.chess["size"] == themes.THEMES["tufte"].chess["size"]  # inherited
    assert theme.extension_css["chess"] == ("chess.css", "more-chess.css")
    assert theme.extension_css["code"] == ("code.css",)  # inherited


def test_bad_theme_files_name_the_file_and_the_key(tmp_path) -> None:
    from mathmark import themes

    cases = {
        'colour = "red"': "unknown key or section 'colour'",
        '[base]\ncolor = "x"': "[base] has no key 'color'",
        "[base]\ncss = 3": "css must be a file name",
        '[base]\nmathjax_font = "comic"': "mathjax_font",
        '[code]\nprism = "neon"': "prism 'neon'",
        'extends = "nope"': "extends unknown theme 'nope'",
        "[base": "bad.toml",
    }
    for text, expected in cases.items():
        path = _theme_file(tmp_path, "bad", text)
        with pytest.raises(themes.ThemeError, match="bad.toml") as info:
            themes.load_theme_file(path)
        assert expected in str(info.value) or expected == "bad.toml"
    _theme_file(tmp_path, "a", 'extends = "b"')
    _theme_file(tmp_path, "b", 'extends = "a"')
    with pytest.raises(themes.ThemeError, match="circle"):
        themes.load_theme_file(tmp_path / "a.toml")


def test_extension_sheets_load_only_on_pages_that_use_them() -> None:
    plain = render_mathmark("# Hi\n")
    assert ".mm-code-bar" not in plain and "chess-svg" not in plain and ".poem-line" not in plain
    code = render_mathmark("```python\nx = 1\n```\n")
    assert ".mm-code-bar" in code and "chess-svg" not in code
    chess = render_mathmark("```chess\nmoves: e4 e5\n```\n")
    assert "figure.chess > svg.chess-svg" in chess and ".mm-code-bar" not in chess
    fret = render_mathmark("```fretboard\nchord: Am\nshape: x02210\n```\n")
    assert "figure.fretboard svg" in fret and "figure.chess" not in fret
    # every page theme shares the chess layout; `none` switches it off
    assert "figure.chess > svg.chess-svg" in render_mathmark(
        "```chess\nmoves: e4 e5\n```\n", theme="pubcss"
    )
    assert "figure.chess > svg.chess-svg" not in render_mathmark(
        "```chess\nmoves: e4 e5\n```\n", theme="none"
    )


def test_linked_pages_link_the_extension_sheets_and_the_cli_copies_them(tmp_path) -> None:
    src = tmp_path / "a.md"
    src.write_text("```python\nx = 1\n```\n\n```chess\nmoves: e4\n```\n", encoding="utf-8")
    out = tmp_path / "site" / "a.html"
    out.parent.mkdir()
    assert main([str(src), "-o", str(out)]) == 0
    page = out.read_text(encoding="utf-8")
    for sheet in ("default.css", "code.css", "chess.css"):
        assert f'href="css/{sheet}"' in page and (out.parent / "css" / sheet).is_file()
    assert "visual.css" not in page and not (out.parent / "css" / "visual.css").exists()


def test_the_theme_sets_the_default_chess_board_and_code_colours(tmp_path) -> None:
    from mathmark import themes
    from mathmark.plugins.chess import BOARD_THEMES

    board = "```chess\nmoves: e4\n```\n"
    default_dark = BOARD_THEMES[themes.THEMES["default"].chess_board][1]
    assert default_dark in render_mathmark(board)  # the default theme's board
    toml = 'extends = "default"\n[chess]\nboard = "purple"\n[code]\nprism = "okaidia"\n'
    path = _theme_file(tmp_path, "purples", toml)
    page = render_mathmark(board + "\n```python\nx = 1\n```\n", theme=str(path))
    assert BOARD_THEMES["purple"][1] in page and default_dark not in page
    assert "#272822" in page  # okaidia
    # the front matter and an explicit highlight_theme still win over the theme
    again = render_mathmark(
        "---\nhighlight_theme: coy\n---\n```python\nx = 1\n```\n", theme=str(path)
    )
    assert "#272822" not in again
    # a board written in the document wins too
    brown = render_mathmark("```chess\ntheme: brown\nmoves: e4\n```\n", theme=str(path))
    assert BOARD_THEMES["brown"][1] in brown


def test_theme_files_are_accepted_from_the_caller_but_never_from_front_matter(tmp_path) -> None:
    path = _theme_file(tmp_path, "mine", 'extends = "default"\n[base]\ncss = "mine.css"\n')
    (tmp_path / "mine.css").write_text("h1{color:teal}", encoding="utf-8")
    page = render_mathmark(DOC, theme="mine.toml", base_dir=tmp_path)
    assert "h1{color:teal}" in page  # next to the theme file, found by name
    with pytest.raises(ValueError, match="Unknown theme"):
        render_mathmark(f"---\ntheme: {path.as_posix()}\n---\nx\n")
    with pytest.raises(ValueError, match="Unknown theme"):
        render_mathmark("---\ntheme: mine.toml\n---\nx\n", base_dir=tmp_path)


def test_register_theme_can_extend_a_bundled_theme(css_file) -> None:
    from mathmark import themes

    themes.register_theme("brand2", "my.css", extends="tufte", description="tufte plus mine")
    try:
        theme = themes.THEMES["brand2"]
        assert theme.css == ("default.css", "tufte.css", "my.css")
        page = render_mathmark(DOC, theme="brand2", base_dir=css_file)
        assert "body{color:red}" in page and "--mm-accent" in page
    finally:
        themes.THEMES.pop("brand2", None)
    with pytest.raises(ValueError, match="Unknown theme"):
        themes.register_theme("brand3", extends="nope")


def test_cli_rejects_a_missing_theme_file(tmp_path, capsys) -> None:
    doc = tmp_path / "doc.md"
    doc.write_text("x\n", encoding="utf-8")
    with pytest.raises(SystemExit):
        main([str(doc), "--theme", "missing.toml"])
    assert "Unknown theme" in capsys.readouterr().err


# ============================================================================
# Page templates (themes/templates/*.html)
# ============================================================================

PAGE = (
    '<html lang="{{lang}}"><head><title>{{ title }}</title>{{css}}{{head}}</head>'
    '<body class="mine">{{header}}<main>{{content}}</main>{{bibliography}}{{scripts}}'
    "<footer>{{fm.author}}</footer></body></html>\n"
)


def _template_theme(folder, template: str, text: str = PAGE, extra: str = ""):
    (folder / "templates").mkdir(exist_ok=True)
    (folder / "templates" / template).write_text(text, encoding="utf-8")
    return _theme_file(
        folder, "paged", f'extends = "default"\n[base]\ntemplate = "{template}"\n{extra}'
    )


def test_the_default_page_is_a_template_file() -> None:
    from mathmark import themes

    default = themes.THEMES["default"]
    assert default.template == "page.html"
    text = default.page_template()
    assert default.find_template() == themes.bundled_template_dir() / "page.html"
    themes.check_template(text, "page.html")
    # every theme inherits it
    assert {t.template for t in themes.THEMES.values()} == {"page.html"}


def test_a_theme_template_puts_the_document_in_its_own_page(tmp_path) -> None:
    from mathmark import themes

    theme = themes.load_theme_file(_template_theme(tmp_path, "mine.html"))
    assert theme.template == "mine.html"
    page = render_mathmark(
        "---\ntitle: T & U\nauthor: Ann <b>\nlang: pt\n---\n\nhello $x$\n",
        theme=str(theme.files[-1]),
    )
    assert page.startswith('<html lang="pt"><head><title>T &amp; U</title>')
    assert '<body class="mine">' in page and "<footer>Ann &lt;b&gt;</footer>" in page
    assert "<main>" in page and "hello" in page and "window.MathJax" in page
    assert "<!DOCTYPE" not in page and "<article>" not in page


def test_a_template_is_found_beside_the_theme_file_and_the_cli_uses_it(tmp_path, capsys) -> None:
    path = _template_theme(tmp_path, "mine.html")
    doc = tmp_path / "doc.md"
    doc.write_text("---\ntitle: Hi\n---\n\ntext\n", encoding="utf-8")
    out = tmp_path / "out.html"
    assert main([str(doc), "--theme", str(path), "-o", str(out)]) == 0
    assert '<body class="mine">' in out.read_text(encoding="utf-8")


def test_content_in_the_document_is_never_expanded_as_a_placeholder(tmp_path) -> None:
    from mathmark import themes

    theme = themes.load_theme_file(_template_theme(tmp_path, "mine.html"))
    page = themes.fill_template(
        theme.page_template(),
        {k: "" for k in ("lang", "title", "css", "head", "header", "bibliography", "scripts")}
        | {"content": "{{head}} {{fm.author}} {{nope}}"},
        {"author": "X"},
    )
    assert "<main>{{head}} {{fm.author}} {{nope}}</main>" in page


@pytest.mark.parametrize(
    ("text", "message"),
    [
        (PAGE.replace("{{content}}", ""), r"needs \{\{content\}\}"),
        ("{{content}}{{scripts}}", r"needs \{\{head\}\}"),
        ("{{content}}{{head}}", r"needs \{\{scripts\}\}"),
        ("{{head}}{{scripts}}", r"needs \{\{content\}\}"),
        (PAGE + "{{colour}}", r"unknown \{\{colour\}\}"),
        (PAGE + "{{ fm.bad key }}", r"unknown \{\{fm\.bad key\}\}"),
        (PAGE + "{{fm.}}", r"unknown \{\{fm\.\}\}"),
        (PAGE + "{{}}", r"unknown \{\{\}\}"),
    ],
)
def test_a_template_with_a_missing_or_unknown_placeholder_is_an_error(
    tmp_path, text, message
) -> None:
    from mathmark import themes

    path = _template_theme(tmp_path, "bad.html", text)
    with pytest.raises(themes.ThemeError, match=message) as info:
        themes.load_theme_file(path)
    assert "paged.toml: [base] template 'bad.html'" in str(info.value)


def test_template_name_must_exist_be_plain_and_small(tmp_path) -> None:
    from mathmark import themes

    for name, message in (
        ("../x.html", "must be a file name"),
        ("sub/x.html", "must be a file name"),
        (".hidden", "must be a file name"),
        ("absent.html", "was not found"),
    ):
        path = _theme_file(tmp_path, "t", f'extends = "default"\n[base]\ntemplate = "{name}"\n')
        with pytest.raises(themes.ThemeError, match=message):
            themes.load_theme_file(path)
    path = _template_theme(tmp_path, "big.html", PAGE + " " * themes.TEMPLATE_MAX_CHARS)
    with pytest.raises(themes.ThemeError, match="is over"):
        themes.load_theme_file(path)
    (tmp_path / "templates" / "bin.html").write_bytes(b"\xff\xfe{{content}}")
    path = _theme_file(tmp_path, "u", 'extends = "default"\n[base]\ntemplate = "bin.html"\n')
    with pytest.raises(themes.ThemeError, match="not UTF-8"):
        themes.load_theme_file(path)
    path = _theme_file(tmp_path, "v", 'extends = "default"\n[base]\ntemplate = 3\n')
    with pytest.raises(themes.ThemeError, match="template must be a non-empty string"):
        themes.load_theme_file(path)


def test_a_child_theme_inherits_the_template_and_the_default_must_set_one(tmp_path) -> None:
    from mathmark import themes

    _template_theme(tmp_path, "mine.html")
    child = _theme_file(tmp_path, "child", 'extends = "paged"\n[base]\nmathjax_font = "stix2"\n')
    assert themes.load_theme_file(child).template == "mine.html"
    plain = _theme_file(tmp_path, "default", "[base]\ncss = []\n")
    with pytest.raises(themes.ThemeError, match="default theme must set"):
        themes.load_theme_file(plain)
    assert themes.register_theme("plain-reg", extends="tufte").template == "page.html"
    themes.THEMES.pop("plain-reg", None)


def test_export_theme_copies_the_template_and_it_can_be_edited(tmp_path, capsys) -> None:
    style = tmp_path / "style"
    assert main(["--theme", "tufte", "--export-theme", str(style)]) == 0
    capsys.readouterr()
    template = style / "templates" / "page.html"
    assert template.is_file()
    template.write_text(
        template.read_text(encoding="utf-8").replace("<article>", '<article id="edited">'),
        encoding="utf-8",
    )
    doc = tmp_path / "doc.md"
    doc.write_text("hi\n", encoding="utf-8")
    out = tmp_path / "out.html"
    assert main([str(doc), "--theme", str(style / "tufte.toml"), "-o", str(out)]) == 0
    assert '<article id="edited">' in out.read_text(encoding="utf-8")
    # the bundled page is unchanged
    assert 'id="edited"' not in render_mathmark("hi\n")


def test_a_fragment_ignores_the_template(tmp_path) -> None:
    path = _template_theme(tmp_path, "mine.html")
    out = render_mathmark("hi\n", standalone=False, theme=str(path))
    assert "<html" not in out and "hi" in out


def test_the_page_template_is_part_of_the_wheel_layout() -> None:
    from pathlib import Path

    text = (Path(__file__).resolve().parents[1] / "pyproject.toml").read_text(encoding="utf-8")
    assert '"themes" = "mathmark/themes_data"' in text  # the whole folder, templates/ included
