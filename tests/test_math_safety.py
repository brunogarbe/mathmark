r"""Untrusted math must not run scripts, read files or inject Typst code."""

from __future__ import annotations

import re
import shutil
import subprocess
import warnings
from html.parser import HTMLParser

import pytest
from markdown_it import MarkdownIt

from mathmark import render_mathmark
from mathmark.plugins.math import (
    hybrid_to_latex,
    hybrid_to_typst,
    math_plugin,
    normalize_math,
)
from mathmark.plugins.math.safety import UNSAFE_COMMANDS, neutralize_latex

HREF = r"\href{javascript:alert(1)}{x}"


def strip_source(page: str) -> str:
    """Drop the ``data-source`` attributes: they hold the author's text, escaped, as inert data."""
    return re.sub(r' data-source="[^"]*"', "", page)


def render(src: str, *, html: bool = False, **options: object) -> tuple[str, list[str]]:
    md = MarkdownIt("commonmark", {"html": html}).use(math_plugin, **options)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        out = md.render(src)
    return strip_source(out), [str(w.message) for w in caught]


# --- neutralize_latex ------------------------------------------------------------------------


@pytest.mark.parametrize("name", sorted(UNSAFE_COMMANDS))
def test_every_unsafe_command_is_replaced_by_literal_text(name: str) -> None:
    safe, blocked = neutralize_latex("a \\" + name + "{b} c")
    assert blocked == [name]
    assert "\\" + name + "{" not in safe
    assert "\\text{$\\backslash$" + name + "}" in safe


def test_safe_commands_and_escaped_backslashes_are_untouched() -> None:
    text = r"\frac{a}{b} \hrefs \\href \text{x} \mathbb{R}"
    assert neutralize_latex(text) == (text, [])


def test_longer_names_that_start_with_an_unsafe_one_are_safe() -> None:
    assert neutralize_latex(r"\classical \inputs \writer") == (r"\classical \inputs \writer", [])


# --- plugin ----------------------------------------------------------------------------------


class MathHTML(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.tags: list[str] = []
        self.text: list[str] = []

    def handle_starttag(self, tag, attrs) -> None:
        self.tags.append(tag)

    def handle_data(self, data) -> None:
        self.text.append(data)


@pytest.mark.parametrize("wrapper", ["${}$", "$$ {} $$", "```math\n{}\n```"])
@pytest.mark.parametrize("dialect", ["latex", "hybrid"])
@pytest.mark.parametrize("trusted", [False, True])
def test_math_content_is_html_text(wrapper, dialect, trusted) -> None:
    expr = r"\text{<img src=x onerror=alert(1)>}"
    out, _ = render(wrapper.format(expr), dialect=dialect, html=trusted)
    page = MathHTML()
    page.feed(out)
    assert "img" not in page.tags and "script" not in page.tags
    assert expr in "".join(page.text)


def test_full_pipeline_escapes_math_without_changing_its_text() -> None:
    expr = r"\text{a < b & c > d}"
    out = render_mathmark(f"${expr}$", standalone=False)
    page = MathHTML()
    page.feed(out)
    assert "".join(page.text).strip() == rf"\({expr}\)"
    assert "&lt;" in out and "&amp;" in out and "&gt;" in out


@pytest.mark.parametrize("dialect", ["auto", "latex", "hybrid"])
def test_untrusted_math_is_neutralised_in_every_dialect(dialect: str) -> None:
    out, messages = render(f"${HREF}$", dialect=dialect)
    assert "\\href{" not in out and "javascript:alert(1)}" in out  # shown, not executed
    assert "\\text{$\\backslash$href}" in out
    assert any("blocked unsafe LaTeX command \\href" in m for m in messages)


def test_other_math_constructs_are_covered() -> None:
    out, _ = render(
        "$$\n\\input{/etc/passwd}\n$$\n\n```math\n\\write18{x}\n```\n\n$`\\class{a}{b}`$"
    )
    for name in ("input", "write", "class"):
        assert "\\" + name + "{" not in out and "\\" + name + "18" not in out


def test_mml_token_and_bbox_bypasses_are_blocked() -> None:
    out, _ = render(
        r"$\mmlToken{mi}[href=javascript:alert(1)]{x}$ $\bbox[background:url(//e/p)]{y}$"
    )
    assert "\\mmlToken{" not in out and "\\bbox[" not in out


def test_trusted_input_keeps_the_commands() -> None:
    out, _ = render(f"${HREF}$", html=True)
    assert "\\href{javascript:alert(1)}{x}" in out
    out, _ = render(f"${HREF}$", allow_unsafe_latex=True)
    assert "\\href{" in out
    out, _ = render(f"${HREF}$", html=True, allow_unsafe_latex=False)
    assert "\\href{" not in out


def test_normal_math_is_unchanged_and_silent() -> None:
    out, messages = render(r"$\frac{a}{b} + \mathbb{R}$ and $x^2$")
    assert "\\frac{a}{b}" in out and not messages


def test_full_pipeline_html_has_no_href_and_has_the_link_guard() -> None:
    page = strip_source(render_mathmark(f"${HREF}$"))
    assert "\\href{" not in page and "data-mjx-href" in page  # the guard script is present
    trusted = strip_source(render_mathmark(f"${HREF}$", allow_html=True))
    assert "\\href{javascript" in trusted and "data-mjx-href" not in trusted


def test_latex_output_cannot_read_or_write_files() -> None:
    tex = render_mathmark("$$\n\\input{secret}\\immediate\\write18{rm}\n$$", output_format="latex")
    assert "\\input{" not in tex and "\\immediate\\" not in tex and "\\write18" not in tex
    trusted = render_mathmark("$$\n\\input{secret}\n$$", output_format="latex", allow_html=True)
    assert "\\input{secret}" in trusted


def test_front_matter_math_is_neutralised() -> None:
    source = "---\ntitle: T\nabstract: 'A $\\href{javascript:1}{y}$'\n---\nbody"
    page = strip_source(render_mathmark(source))
    assert "\\href{" not in page and "backslash$href" in page


# --- Typst -----------------------------------------------------------------------------------

PAYLOAD = '#panic(read("secret.txt"))'


@pytest.mark.parametrize("dialect", ["auto", "latex", "hybrid", "typst"])
@pytest.mark.parametrize("prefix", ["", "x ", r"\alpha ", r"\text{a} ", '"a" '])
def test_hash_never_starts_typst_code(dialect: str, prefix: str) -> None:
    typst = normalize_math(prefix + PAYLOAD, dialect)["typst"]
    assert "#panic" not in typst and "# panic" not in typst.replace("\\#", "")


def test_substack_is_parsed_not_copied_raw() -> None:
    typst = hybrid_to_typst('\\substack{a #panic(read("secret.txt"))}')
    assert "#panic" not in typst and "\\#" in typst
    assert hybrid_to_latex(r"\substack{a \\ b}") == r"\substack{a \\ b}"
    assert hybrid_to_typst(r"\substack{a \\ b}") == "a \\ b"


def test_colour_arguments_never_reach_typst_unchecked() -> None:
    typst = hybrid_to_typst('\\textcolor{x), #panic("z"), y}{z}')
    assert typst == "#text(fill: black, $z$)"
    assert hybrid_to_typst(r"\textcolor{red}{x}") == "#text(fill: red, $x$)"
    assert hybrid_to_typst(r"\textcolor{#cc3300}{x}") == '#text(fill: rgb("#cc3300"), $x$)'
    assert hybrid_to_typst(r"\colorbox{pink}{x}") == '#highlight(fill: rgb("#ffc0cb"), $x$)'
    assert hybrid_to_typst("color(blue)(x)") == "#text(fill: blue, $x$)"


def test_delimiter_text_is_not_echoed_into_typst() -> None:
    assert hybrid_to_typst(r"\Big# x") == "x"
    assert hybrid_to_typst(r"\left# x \right#") == "lr(x)"


def test_quoted_text_escapes_backslashes_in_the_typst_dialect() -> None:
    typst = normalize_math('"a\\" ', "typst")["typst"]
    assert typst == '"a\\\\"'


@pytest.mark.skipif(shutil.which("typst") is None, reason="typst is not installed")
@pytest.mark.parametrize(
    "source",
    [
        r"\textcolor{red}{x}",
        r"\textcolor{#cc3300}{x}",
        r"\colorbox{pink}{x}",
        r"\fcolorbox{red}{blue}{x}",
        "color(green)(x)",
        r"\sum_{\substack{0 \le i \le m \\ 0 < j < n}} P",
        r"\textcolor{x), #panic(1), y}{z}",
    ],
)
def test_typst_output_compiles(source: str, tmp_path) -> None:
    (tmp_path / "t.typ").write_text(f"$ {hybrid_to_typst(source)} $\n", encoding="utf-8")
    result = subprocess.run(
        [
            "typst",
            "compile",
            "--root",
            str(tmp_path),
            str(tmp_path / "t.typ"),
            str(tmp_path / "t.pdf"),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
