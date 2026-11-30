"""Code blocks: Prism highlighting, Copy/Download buttons, settings and the page resources."""

from __future__ import annotations

import re

import pytest

from mathmark import render_mathmark
from mathmark.check import check_source
from mathmark.resources import (
    export_resources,
    page_tags,
    prism_bundle,
    prism_css,
    prism_language,
)

PY = "```python\nprint(1)\n```"


def frag(source: str, **kw) -> str:
    return render_mathmark(source, standalone=False, **kw)


def page(source: str, **kw) -> str:
    return render_mathmark(source, **kw)


def test_block_structure_and_buttons():
    out = frag(PY)
    assert '<div class="mm-code-block" data-lang="python">' in out
    assert (
        '<pre class="language-python"><code class="language-python">print(1)\n</code></pre>' in out
    )
    assert 'data-mm-action="copy"' in out and 'data-mm-action="download"' in out
    assert '<span class="mm-code-actions" hidden>' in out  # only shown by the script
    assert '<span class="mm-code-lang">python</span>' in out


def test_code_is_escaped():
    out = frag('```html\n<script>alert("x")</script> & more\n```')
    assert "<script>alert" not in out
    assert "&lt;script&gt;alert(&quot;x&quot;)&lt;/script&gt; &amp; more" in out


def test_fence_without_language_is_plain():
    out = frag("```\njust text\n```")
    assert "<pre><code>just text\n</code></pre>" in out and 'data-lang=""' in out


@pytest.mark.parametrize(
    "written, canonical",
    [
        ("js", "javascript"),
        ("py", "python"),
        ("sh", "bash"),
        ("html", "markup"),
        ("tex", "latex"),
        ("ts", "typescript"),
        ("yml", "yaml"),
        ("c++", "cpp"),
        ("rs", "rust"),
        ("md", "markdown"),
    ],
)
def test_language_aliases(written, canonical):
    assert prism_language(written) == canonical
    assert f'class="language-{canonical}"' in frag(f"```{written}\nx\n```")


def test_unknown_language_still_has_its_class_and_no_prism_grammar():
    out = frag("```fortran77x\nx\n```")
    assert 'class="language-fortran77x"' in out
    assert prism_language("fortran77x") == ""


def test_the_alpha_prism_examples():
    """alpha/prism.html: line numbers; alpha/prism2.html: numbers starting at 50."""
    out = frag(
        "```python {.numberLines}\nprint(1)\n```\n\n```python {.numberLines startFrom=50}\nx\n```"
    )
    assert out.count('class="language-python line-numbers"') == 2
    assert 'data-start="50"' in out
    assert "numberLines" not in out.split("<pre")[1]  # the marker class is not left on the block


def test_highlighted_lines_and_title():
    out = frag('```python {hl=2,4-6 title="solver.py"}\na\nb\n```')
    assert 'data-line="2,4-6"' in out and 'data-filename="solver.py"' in out
    assert '<span class="mm-code-title">solver.py</span>' in out


def test_title_that_is_not_a_file_name_is_only_a_title():
    out = frag('```python {title="An example"}\na\n```')
    assert "data-filename" not in out and "An example" in out


def test_attributes_land_on_the_wrapper():
    out = frag("```python {.hl #c1}\nprint(1)\n```")
    assert re.search(r'<div class="hl mm-code-block" id="c1" data-lang="python">', out)


def test_bad_options_are_reported_not_fatal():
    source = "```python {startFrom=x hl=zz}\na\n```"
    out = frag(source)
    assert "data-start" not in out and "data-line" not in out
    codes = [d.code for d in check_source(source)]
    assert codes.count("code") == 2


def test_unsafe_attributes_are_still_dropped():
    out = frag('```python {onclick="x()" #ok}\na\n```')
    assert "onclick" not in out and 'id="ok"' in out


# --- settings ------------------------------------------------------------------------------------


def test_highlighter_none_by_cli_front_matter_and_block():
    assert "mm-prism" not in page(PY, highlighter="none")
    out = page("---\ntitle: T\nhighlighter: none\n---\n" + PY, inline_css=False)
    assert "mm-prism" not in out and "mm-code.js" in out  # the buttons still work
    mixed = page("```python {highlighter=none}\na\n```\n\n```js\nb\n```", inline_css=False)
    assert 'class="language-javascript"' in mixed and 'data-lang="python"' in mixed
    assert "mm-prism-" in mixed


def test_cli_beats_front_matter():
    out = page(
        "---\ntitle: T\nhighlighter: none\n---\n" + PY, highlighter="prism", inline_css=False
    )
    assert "mm-prism-" in out


def test_theme_setting_and_bad_values():
    css = prism_css("okaidia", False, False)
    assert "#272822" in css  # the okaidia background
    out = page(PY, highlight_theme="okaidia")
    assert "#272822" in out
    diags = check_source("---\ntitle: T\nhighlighter: shiny\nhighlight_theme: neon\n---\n" + PY)
    assert {d.code for d in diags} >= {"highlighter", "highlight-theme"}


def test_default_colours_follow_the_page_in_light_and_dark():
    out = page(PY)
    assert "--mm-tok-keyword" in out and "#2d2d2d" not in out
    # light and dark palettes, a light one for print, and the block takes the page's own colours
    assert out.count("--mm-tok-bg:") >= 2 and "prefers-color-scheme: dark" in out
    assert "var(--mm-code-bg, var(--mm-tok-bg))" in out
    assert "var(--mm-text, var(--mm-tok-fg))" in out
    assert "#2d2d2d" in page(PY, highlight_theme="tomorrow")  # the fixed dark scheme is still there


def test_code_line_numbers_for_every_block_by_front_matter():
    out = frag("---\ntitle: T\ncode_line_numbers: true\n---\n" + PY)
    assert "line-numbers" in out


# --- page resources --------------------------------------------------------------------------


def test_prism_bundle_resolves_dependencies_first():
    bundle = prism_bundle(["cpp", "markdown"], numbers=False, lines=False)
    assert bundle.index("Prism.languages.c=") < bundle.index("languages.cpp=")
    assert "languages.markdown=" in bundle
    assert "line-numbers" not in bundle
    assert "Prism.plugins.lineNumbers" in prism_bundle(["python"], True, False)
    assert "Prism.plugins.lineHighlight" in prism_bundle(["python"], False, True)


def test_page_without_code_has_no_resources():
    out = page("# Title\n\nText only.")
    for needle in ("Prism.languages", "mm-code.js", "mm-code-block", "mm-config", "mm-visuals.js"):
        assert needle not in out


def test_inline_and_linked_pages():
    env: dict = {}
    inline = render_mathmark(PY, env=env)
    assert "languages.python=" in inline and 'src="js/' not in inline
    env2: dict = {}
    linked = render_mathmark(PY, env=env2, inline_css=False)
    assert re.search(r'<script src="js/mm-prism-[0-9a-f]{8}\.js"></script>', linked)
    assert '<script src="js/mm-code.js"></script>' in linked


def test_export_writes_the_linked_scripts(tmp_path):
    env: dict = {}
    render_mathmark(PY, env=env, inline_css=False)
    written = {p.name for p in export_resources(env, tmp_path / "js")}
    assert "mm-code.js" in written and any(n.startswith("mm-prism-") for n in written)
    assert not export_resources(env, tmp_path / "js2", packs_only=True)


def test_page_tags_are_empty_without_state():
    assert page_tags({}, True) == ("", "")


def test_other_formats_keep_plain_code():
    for fmt, needle in (
        ("latex", "\\begin{verbatim}"),
        ("typst", "```python"),
        ("markdown", "```python"),
        ("plain", "print(1)"),
    ):
        assert needle in render_mathmark(PY, output_format=fmt)


# --- line numbers from the theme -------------------------------------------------------------


def test_theme_can_number_every_code_block_and_documents_and_blocks_override(tmp_path):
    toml = tmp_path / "numbered.toml"
    toml.write_text('extends = "default"\n[code]\nline_numbers = true\n', encoding="utf-8")
    numbered = str(toml)
    assert "line-numbers" not in frag(PY)  # the default theme does not number lines
    assert 'class="language-python line-numbers"' in frag(PY, theme=numbered)
    # the front matter beats the theme, a block beats both
    off = frag("---\ncode_line_numbers: false\n---\n" + PY, theme=numbered)
    assert "line-numbers" not in off
    block_off = frag("```python {numbers=false}\nprint(1)\n```", theme=numbered)
    assert "line-numbers" not in block_off
    block_on = frag("```python {numbers=true}\nprint(1)\n```")
    assert "line-numbers" in block_on
    # the line-number stylesheet and script are added to the page
    assert ".line-numbers-rows" in page(PY, theme=numbered)
    assert ".line-numbers-rows" not in page(PY)


def test_line_numbers_setting_is_inherited_and_must_be_a_boolean(tmp_path):
    from mathmark import themes

    parent = tmp_path / "numbered.toml"
    parent.write_text('extends = "default"\n[code]\nline_numbers = true\n', encoding="utf-8")
    child = tmp_path / "child.toml"
    child.write_text('extends = "numbered"\n[base]\ncss = "x.css"\n', encoding="utf-8")
    assert themes.load_theme_file(child).line_numbers is True
    assert themes.THEMES["default"].line_numbers is False
    bad = tmp_path / "bad.toml"
    bad.write_text('[code]\nline_numbers = "yes"\n', encoding="utf-8")
    with pytest.raises(themes.ThemeError, match="line_numbers must be true or false"):
        themes.load_theme_file(bad)
