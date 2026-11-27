"""Additional tests covering plugin independence, renderers, CLI, includes and cross-references."""

from __future__ import annotations

import ast
import io
import re
import sys
from pathlib import Path

import pytest
from markdown_it import MarkdownIt

from mathmark import create_mathmark_parser, render_mathmark
from mathmark.cli import main
from mathmark.plugins.bibtex import parse_bibtex_entries
from mathmark.plugins.include import include_plugin
from mathmark.plugins.sections import section_wrapper_plugin, slugify

PLUGINS_DIR = Path(__file__).resolve().parents[1] / "src" / "mathmark" / "plugins"


def html(src: str, **kw: object) -> str:
    return render_mathmark(src, standalone=False, **kw)  # type: ignore[arg-type]


# ============================================================================
# Plugin independence
# ============================================================================


def _mathmark_imports(path: Path) -> set[str]:
    """Return the names of sibling plugin packages imported by *path*."""
    found: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.ImportFrom) and node.module:
            parts = node.module.split(".")
            if node.level == 0 and parts[:2] == ["mathmark", "plugins"] and len(parts) > 2:
                found.add(parts[2])
            elif node.level == 2 and parts[0] != "":  # `..sibling`; `...module` is core code
                found.add(parts[0])
        elif isinstance(node, ast.Import):
            for alias in node.names:
                parts = alias.name.split(".")
                if parts[:2] == ["mathmark", "plugins"] and len(parts) > 2:
                    found.add(parts[2])
    return found


ALLOWED_DEPENDENCIES = {
    "containers": {"attrs"}, "visual": {"plot"}, "poetry": {"attrs", "citations"},
}


@pytest.mark.parametrize(
    "package",
    sorted(p.name for p in PLUGINS_DIR.iterdir() if p.is_dir() and not p.name.startswith("__")),
)
def test_plugins_only_depend_on_allowed_siblings(package: str) -> None:
    imported: set[str] = set()
    for source in (PLUGINS_DIR / package).glob("*.py"):
        imported |= _mathmark_imports(source)
    imported.discard(package)
    assert imported <= ALLOWED_DEPENDENCIES.get(package, set()), (package, imported)


def test_every_plugin_registers_on_a_bare_parser() -> None:
    from mathmark import plugins

    for name in (
        "include_plugin",
        "yaml_front_matter_plugin",
        "advanced_attrs_plugin",
        "math_translate_plugin",
        "bibtex_plugin",
        "citation_plugin",
        "academic_containers_plugin",
        "poetry_plugin",
        "section_wrapper_plugin",
        "xref_plugin",
        "fretboard_plugin",
    ):
        md = MarkdownIt("commonmark").use(getattr(plugins, name))
        assert md.render("plain paragraph").strip() == "<p>plain paragraph</p>"


# ============================================================================
# Cross-references and citations
# ============================================================================


def test_xref_custom_label_default_label_and_missing() -> None:
    out = html("# A {#a}\n\nsee [[#a|Custom]], [[#a]] and [[#zzz]]")
    assert '<a href="#a" class="xref" data-ref="a">Custom</a>' in out
    assert '<a href="#a" class="xref" data-ref="a">A</a>' in out
    assert 'class="missing-ref" data-ref="zzz"' in out


def test_labeled_equation_is_numbered_and_referenced() -> None:
    out = html("$$ a = b $$\n\n$$ c = d $$ (eq-c)\n\nsee [[#eq-c]]")
    assert out.count("equation-number") == 1
    assert ">Equation 1</a>" in out


def test_number_equations_front_matter_numbers_everything() -> None:
    out = html("---\nnumber-equations: true\n---\n$$ a = b $$\n\n$$ c = d $$")
    assert "(1)" in out and "(2)" in out


def test_multiple_citations_and_missing_key() -> None:
    src = (
        "::: bibtex\n"
        "@article{a,author={X, Y},title={T},year=2000}\n"
        "@book{b,author={Z},title={U},year=2001}\n"
        ":::\n[@a; @b; @missing]"
    )
    out = html(src)
    assert "X, 2000" in out and "Z, 2001" in out
    assert 'class="citation-item missing"' in out
    assert out.count("<li id=") == 2


def test_bibtex_quoted_and_bare_fields_and_multiple_entries() -> None:
    entries = parse_bibtex_entries(
        '@article{a, author = "Doe, Jane", year = 1999, title = {T}}\n@misc{b, title={U}}'
    )
    assert set(entries) == {"a", "b"}
    assert entries["a"].fields["author"] == "Doe, Jane"
    assert entries["a"].fields["year"] == "1999"
    assert entries["a"].author_last() == "Doe"


# ============================================================================
# Sections
# ============================================================================


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Hello, World!", "hello-world"),
        ("  Spaces   and_underscores ", "spaces-and-underscores"),
        ("<b>Bold</b> text", "bold-text"),
        ("???", "section"),
        ("", "section"),
    ],
)
def test_slugify(text: str, expected: str) -> None:
    assert slugify(text) == expected


def test_sections_are_balanced_and_nested() -> None:
    out = html("# A\n\n## B\n\n### C\n\n## D\n\n# E\n")
    assert out.count("<section") == out.count("</section>") == 5
    depth = max_depth = 0
    for tag in re.findall(r"</?section", out):
        depth += -1 if tag.startswith("</") else 1
        max_depth = max(max_depth, depth)
    assert depth == 0 and max_depth == 3


def test_section_wrapper_without_wrapping_or_slugs() -> None:
    md = MarkdownIt("commonmark").use(section_wrapper_plugin, wrap_sections=False, auto_slug=False)
    out = md.render("# Title\n\n## Sub\n")
    assert "<section" not in out
    assert 'id="' not in out
    assert 'data-number="1.1"' in out


def test_explicit_heading_id_wins_over_slug() -> None:
    out = html("# Intro {#custom}")
    assert 'id="custom"' in out and 'id="intro"' not in out


# ============================================================================
# Includes
# ============================================================================


def _md(base: Path, **kw: object) -> MarkdownIt:
    return MarkdownIt("commonmark").use(include_plugin, base_dir=base, **kw)


def test_nested_includes_resolve_relative_to_including_file(tmp_path: Path) -> None:
    (tmp_path / "sub").mkdir()
    (tmp_path / "main.md").write_text("!include sub/b.md\n", encoding="utf-8")
    (tmp_path / "sub" / "b.md").write_text("B-START\n\n!include c.md\n", encoding="utf-8")
    (tmp_path / "sub" / "c.md").write_text("C-CONTENT\n", encoding="utf-8")
    out = _md(tmp_path).render("!include main.md\n")
    assert "B-START" in out and "C-CONTENT" in out


def test_circular_include_is_reported_not_recursed(tmp_path: Path) -> None:
    (tmp_path / "a.md").write_text("A\n\n!include b.md\n", encoding="utf-8")
    (tmp_path / "b.md").write_text("B\n\n!include a.md\n", encoding="utf-8")
    out = _md(tmp_path).render("!include a.md\n")
    assert "Circular reference detected" in out
    assert out.count("<p>A</p>") == 1


def test_missing_include_strict_raises(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        _md(tmp_path, strict=True).render("!include nope.md\n")


def test_include_emit_comments_markers(tmp_path: Path) -> None:
    (tmp_path / "x.md").write_text("X-BODY\n", encoding="utf-8")
    out = _md(tmp_path, emit_comments=True).render("!include x.md\n")
    assert "<!-- begin include:" in out and "<!-- end include:" in out
    assert "X-BODY" in out


def test_include_via_image_syntax(tmp_path: Path) -> None:
    (tmp_path / "part.md").write_text("PART-BODY\n", encoding="utf-8")
    out = _md(tmp_path).render("![x](part.md){as=include}\n")
    assert "PART-BODY" in out


# ============================================================================
# Renderers
# ============================================================================

DOC = (
    "---\ntitle: My Title\n---\n"
    "# Head {#h}\n\ntext *em* **st** `code` R&D 50%\n\n- a\n- b\n\n1. x\n2. y\n\n"
    "```py\nx = 1\n```\n"
)


def test_latex_structure_and_escaping() -> None:
    out = render_mathmark(DOC, output_format="latex")
    assert out.startswith("\\documentclass")
    assert out.rstrip().endswith("\\end{document}")
    for fragment in (
        "\\title{My Title}",
        "\\maketitle",
        "\\section{Head}\\label{h}",
        "\\textit{em}",
        "\\textbf{st}",
        "\\texttt{code}",
        "R\\&D 50\\%",
        "\\begin{itemize}",
        "\\begin{enumerate}",
        "\\begin{verbatim}",
    ):
        assert fragment in out, fragment


def test_latex_balances_environments() -> None:
    out = render_mathmark(DOC, output_format="latex")
    for env in ("itemize", "enumerate", "verbatim", "document"):
        assert out.count(f"\\begin{{{env}}}") == out.count(f"\\end{{{env}}}")


def test_typst_headings_and_labels() -> None:
    out = render_mathmark("# Head {#h}\n\n## Sub\n", output_format="typst")
    assert "= Head <h>" in out
    assert "== Sub" in out


def test_markdown_renderer_roundtrips_headings_and_fences() -> None:
    src = "# T\n\ntext *e* **s** `c`\n\n```py\nx=1\n```\n"
    out = render_mathmark(src, output_format="markdown")
    assert out.startswith("# T")
    assert "*e*" in out and "**s**" in out and "`c`" in out
    assert "```py\nx=1\n```" in out


def test_plain_text_title_underline_and_stripped_markup() -> None:
    out = render_mathmark("---\ntitle: Doc\n---\ntext *e* **s**", output_format="plain")
    assert out.startswith("Doc\n===")
    assert "text e s" in out


def test_unsupported_output_format_raises() -> None:
    with pytest.raises(ValueError, match="Unsupported output format"):
        render_mathmark("x", output_format="docx")


@pytest.mark.parametrize("fmt", ["plain", "markdown", "html", "latex", "typst"])
def test_empty_document_renders_in_every_format(fmt: str) -> None:
    assert isinstance(render_mathmark("", output_format=fmt), str)


def test_markdown_renderer_keeps_link_urls() -> None:
    out = render_mathmark("[label](http://example.org)", output_format="markdown")
    assert "[label](http://example.org)" in out


def test_markdown_renderer_keeps_multiple_links_and_titles() -> None:
    src = '[a](http://one.org) and [b](http://two.org "Two") and **[c](http://three.org)**'
    out = render_mathmark(src, output_format="markdown")
    assert "[a](http://one.org)" in out
    assert '[b](http://two.org "Two")' in out
    assert "**[c](http://three.org)**" in out


# ============================================================================
# Parser factory and misc markdown
# ============================================================================


def test_create_mathmark_parser_options() -> None:
    md = create_mathmark_parser(wrap_sections=False, auto_slug=False)
    out = md.render("# T\n")
    assert "<section" not in out and 'id="' not in out


def test_footnotes_are_supported() -> None:
    out = html("text[^1]\n\n[^1]: the note")
    assert "footnote-ref" in out and "the note" in out


def test_fenced_code_attributes_are_applied() -> None:
    out = html("```python {.hl #c1}\nprint(1)\n```")
    assert 'id="c1"' in out and "hl" in out and "language-python" in out


def test_gfm_tables_render() -> None:
    out = html("|a|b|\n|-|-|\n|1|2|\n")
    assert "<table>" in out and "<th>a</th>" in out and "<td>2</td>" in out


def test_render_mathmark_fills_env() -> None:
    env: dict = {}
    render_mathmark("---\ntitle: T\n---\n# H {#h}\n", env=env)
    assert env["front_matter"]["title"] == "T"
    assert env["mathmark_references"]["h"]["kind"] == "section"


# ============================================================================
# CLI
# ============================================================================


def test_cli_reads_stdin_and_writes_stdout(monkeypatch: pytest.MonkeyPatch, capsys) -> None:
    monkeypatch.setattr(sys, "stdin", io.StringIO("# From stdin\n"))
    assert main(["--fragment"]) == 0
    out = capsys.readouterr().out
    assert "From stdin" in out and "<html" not in out


def test_cli_latex_format(tmp_path: Path, capsys) -> None:
    src = tmp_path / "a.md"
    src.write_text("# Hi\n", encoding="utf-8")
    assert main([str(src), "-f", "latex"]) == 0
    assert "\\section{Hi}" in capsys.readouterr().out


def test_cli_resolves_includes_next_to_input(tmp_path: Path, capsys) -> None:
    (tmp_path / "part.md").write_text("PART-BODY\n", encoding="utf-8")
    src = tmp_path / "main.md"
    src.write_text("!include part.md\n", encoding="utf-8")
    assert main([str(src), "--fragment"]) == 0
    assert "PART-BODY" in capsys.readouterr().out


def test_cli_link_css_flag(tmp_path: Path) -> None:
    src = tmp_path / "a.md"
    src.write_text("# Hi\n", encoding="utf-8")
    out = tmp_path / "a.html"
    assert main([str(src), "--theme", "pubcss", "--link-css", "-o", str(out)]) == 0
    text = out.read_text(encoding="utf-8")
    assert 'href="css/pub.css"' in text and "<style>" not in text


def test_cli_allow_html_flag(tmp_path: Path) -> None:
    src = tmp_path / "a.md"
    src.write_text("<div class='x'>raw</div>\n", encoding="utf-8")
    safe = tmp_path / "safe.html"
    unsafe = tmp_path / "unsafe.html"
    assert main([str(src), "--fragment", "-o", str(safe)]) == 0
    assert main([str(src), "--fragment", "--allow-html", "-o", str(unsafe)]) == 0
    assert "&lt;div" in safe.read_text(encoding="utf-8")
    assert "<div class='x'>raw</div>" in unsafe.read_text(encoding="utf-8")


def test_cli_rejects_unknown_theme(tmp_path: Path) -> None:
    src = tmp_path / "a.md"
    src.write_text("# Hi\n", encoding="utf-8")
    with pytest.raises(SystemExit):
        main([str(src), "--theme", "nope"])


def test_cli_demo_renders_without_input(capsys) -> None:
    assert main(["--demo"]) == 0
    out = capsys.readouterr().out
    assert "<!DOCTYPE html>" in out and "Reusable Scientific Article Template" in out


# ============================================================================
# Packaging
# ============================================================================


@pytest.mark.parametrize("name", ["pub.css", "screen.css", "demo.css", "default.css"])
def test_bundled_stylesheets_exist(name: str) -> None:
    css = Path(__file__).resolve().parents[1] / "src" / "mathmark" / "renderers" / "css" / name
    assert css.is_file() and css.stat().st_size > 100


# ============================================================================
# LaTeX block quotes
# ============================================================================


def test_latex_block_quote_uses_quote_environment() -> None:
    src = "before\n\n> quoted *text*\n>\n> second para\n\nafter"
    out = render_mathmark(src, output_format="latex")
    assert "\\begin{quote}\nquoted \\textit{text}" in out
    assert "second para" in out
    assert out.count("\\begin{quote}") == out.count("\\end{quote}") == 1
    body = out.split("\\begin{quote}")[1].split("\\end{quote}")[0]
    assert "before" not in body and "after" not in body


def test_plain_text_block_quote_is_prefixed() -> None:
    src = "before\n\n> quoted *text*\n>\n> second para\n\nafter"
    out = render_mathmark(src, output_format="plain")
    assert out == "before\n\n> quoted text\n>\n> second para\n\nafter\n"


@pytest.mark.parametrize(
    "src",
    [
        "![Alt text](img/a.png)",
        '![Alt text](img/a.png "A title")',
        "![](x.png)",
        "![Alt *em* text](img/a.png)",
        "[![logo](l.png)](http://u)",
        "text ![x](a.png) and ![y](b.png) end",
        "> ![in quote](q.png)",
    ],
)
def test_markdown_renderer_keeps_images(src: str) -> None:
    out = render_mathmark(src, output_format="markdown")
    assert out == src + "\n"


def test_markdown_renderer_keeps_image_attributes() -> None:
    src = "![Sample](image.jpg){#f1 .img-fluid width=50%}"
    out = render_mathmark(src, output_format="markdown")
    assert out == '![Sample](image.jpg){#f1 .img-fluid width="50%"}\n'
    assert html(out) == html(src)


def test_markdown_renderer_keeps_link_attributes() -> None:
    out = render_mathmark("[a](http://u){.x #y}", output_format="markdown")
    assert out == "[a](http://u){#y .x}\n"


def test_markdown_renderer_keeps_boolean_and_multiple_classes() -> None:
    src = "![a](x.png){.one .two hidden}"
    out = render_mathmark(src, output_format="markdown")
    assert out == "![a](x.png){.one .two hidden}\n"


def test_markdown_renderer_keeps_figure_container() -> None:
    src = "::: figure\n![Sample](image.jpg){.img-fluid}\n\nCaption text\n:::\n"
    out = render_mathmark(src, output_format="markdown")
    assert out.startswith("::: figure\n\n![Sample](image.jpg){.img-fluid}")
    assert out.rstrip().endswith("Caption text\n\n:::")
    assert html(out) == html(src)
    assert "<figure" in html(out)


def test_markdown_renderer_keeps_figure_inside_block_quote() -> None:
    src = "> ::: figure\n> ![q](q.png){.a}\n> :::\n"
    out = render_mathmark(src, output_format="markdown")
    assert out == "> ::: figure\n>\n> ![q](q.png){.a}\n>\n> :::\n"
    assert html(out) == html(src)


def test_markdown_renderer_keeps_explicit_heading_attributes() -> None:
    src = "# Head {#h}\n\n## Plain heading\n\n### Cls {.a .b data-x=1}\n"
    out = render_mathmark(src, output_format="markdown")
    assert out == '# Head {#h}\n\n## Plain heading\n\n### Cls {.a .b data-x="1"}\n'
    assert html(out) == html(src)


def test_markdown_renderer_hides_generated_slugs_and_numbers() -> None:
    out = render_mathmark("# Intro\n\n## Sub section\n", output_format="markdown")
    assert out == "# Intro\n\n## Sub section\n"
    assert "data-number" not in out and "{#" not in out


def test_markdown_renderer_keeps_paragraph_attributes() -> None:
    out = render_mathmark("Para text {.note #p1}\n\nPlain para\n", output_format="markdown")
    assert out == "Para text {#p1 .note}\n\nPlain para\n"


def test_markdown_renderer_keeps_theorem_blocks_with_title() -> None:
    src = '::: theorem #thm-o .highlight title="Equal Temperament Ratio"\nBody with $x$.\n:::\n'
    out = render_mathmark(src, output_format="markdown")
    assert out.startswith('::: theorem #thm-o .highlight title="Equal Temperament Ratio"\n')
    assert out.rstrip().endswith("Body with $x$.\n\n:::")
    assert html(out) == html(src)


@pytest.mark.parametrize("kind", ["theorem", "lemma", "proposition", "corollary", "definition"])
def test_markdown_renderer_keeps_every_statement_kind(kind: str) -> None:
    src = f"::: {kind} #id1\nText.\n\nMore.\n:::\n"
    out = render_mathmark(src, output_format="markdown")
    assert out.startswith(f"::: {kind} #id1\n")
    assert html(out) == html(src)


def test_markdown_renderer_keeps_statement_without_attributes_and_in_quotes() -> None:
    assert render_mathmark("::: proof\nQED.\n:::\n", output_format="markdown").startswith(
        "::: proof\n\nQED."
    )
    src = "> ::: theorem #t\n> inside\n> :::\n"
    out = render_mathmark(src, output_format="markdown")
    assert out == "> ::: theorem #t\n>\n> inside\n>\n> :::\n"
    assert html(out) == html(src)


def test_markdown_renderer_escapes_quotes_in_titles() -> None:
    out = render_mathmark(r'![a](x.png "say \"hi\"")', output_format="markdown")
    assert out == '![a](x.png "say \\"hi\\"")\n'
    assert html(out) == html(r'![a](x.png "say \"hi\"")')


def test_markdown_images_roundtrip_to_same_html() -> None:
    src = '# T\n\nSee ![fig](img/f.png "Cap") and [![l](l.png)](http://u).\n'
    assert html(render_mathmark(src, output_format="markdown")) == html(src)


def test_markdown_block_quote_is_prefixed() -> None:
    src = "before\n\n> quoted *text*\n>\n> second para\n\nafter"
    out = render_mathmark(src, output_format="markdown")
    assert out == "before\n\n> quoted *text*\n>\n> second para\n\nafter\n"


def test_markdown_block_quote_with_code_and_nesting() -> None:
    src = "> intro\n>\n> ```py\n> x=1\n> ```\n>\n> > inner\n"
    out = render_mathmark(src, output_format="markdown")
    assert out == "> intro\n>\n> ```py\n> x=1\n> ```\n>\n> > inner\n"


def test_markdown_block_quote_roundtrips_to_same_html() -> None:
    src = "a\n\n> q *x* [l](http://u)\n>\n> > in\n\nb\n"
    again = render_mathmark(src, output_format="markdown")
    assert html(again) == html(src)


def test_plain_text_nested_block_quotes() -> None:
    out = render_mathmark("> outer\n>\n> > inner\n", output_format="plain")
    assert out == "> outer\n>\n> > inner\n"


def test_typst_block_quote_uses_quote_function() -> None:
    src = "before\n\n> quoted *text*\n>\n> second para\n\nafter"
    out = render_mathmark(src, output_format="typst")
    assert "#quote(block: true)[\nquoted _text_\n\nsecond para\n]" in out
    assert out.index("before") < out.index("#quote") < out.index("after")
    assert out.count("#quote(block: true)[") == 1 and out.count("\n]\n") == 1


def test_typst_nested_block_quotes_are_balanced() -> None:
    out = render_mathmark("> outer\n>\n> > inner\n", output_format="typst")
    assert out.count("#quote(block: true)[") == 2
    assert out.count("\n]") == 2


def test_latex_nested_block_quotes_are_balanced() -> None:
    out = render_mathmark("> outer\n>\n> > inner\n", output_format="latex")
    assert out.count("\\begin{quote}") == out.count("\\end{quote}") == 2
