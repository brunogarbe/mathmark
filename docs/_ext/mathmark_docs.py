"""Bridge the Sphinx manual to real MathMark examples and command-line help."""

from __future__ import annotations

import contextlib
import html
import io
import re
import warnings
from dataclasses import is_dataclass
from pathlib import Path
from urllib.parse import unquote, urlsplit

import yaml
from docutils import nodes
from markdown_it import MarkdownIt
from pygments.lexers.data import YamlLexer
from sphinx.errors import ExtensionError
from sphinx.util import logging
from sphinx.util.docutils import SphinxDirective

LOGGER = logging.getLogger(__name__)
LINK = re.compile(r"(?<!!)\[([^\]\n]+)\]\((<?[^)\s]+>?)\)")
INLINE_CODE = re.compile(r"(`+).*?\1")


def example_label(path: Path) -> str:
    return "example-" + path.stem.replace("_", "-")


def example_title(path: Path) -> str:
    source = path.read_text(encoding="utf-8")
    if source.startswith("---\n"):
        front = yaml.safe_load(source.split("---", 2)[1])
        if isinstance(front, dict) and front.get("title"):
            title = str(front["title"])
            title = re.sub(r"^Example\s+\d+:\s*", "", title)
            return re.sub(r"\\\((.*?)\\\)", r"`\1`", title)
    heading = re.search(r"^# (.+)$", source, re.MULTILINE)
    title = heading[1] if heading else path.stem.replace("_", " ")
    return re.sub(r"\s+\{#[^{}]*\}\s*$", "", title)


def _write_changed(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists() or path.read_text(encoding="utf-8") != content:
        path.write_text(content, encoding="utf-8")


def prepare_examples(app) -> None:
    """Generate gallery source and render independent HTML pages with local resources."""
    root = Path(app.confdir).resolve().parent
    examples = sorted((root / "examples").glob("[0-9][0-9]_*.md"))
    sections = []
    for path in examples:
        title = example_title(path)
        sections.append(
            f"({example_label(path)})=\n## {path.stem[:2]}. {title}\n\n"
            f"{{download}}`Download Markdown source </../examples/{path.name}>`\n\n"
            ":::{only} html\n"
            f'<div class="mathmark-example"><a href="../_examples/{path.stem}.html">'
            f"Open rendered example {html.escape(path.stem[:2])}</a></div>\n"
            ":::\n"
        )
    _write_changed(Path(app.confdir) / "_generated/examples.md", "\n".join(sections))
    if app.builder.format != "html":
        return

    from mathmark.cli import main

    destination = Path(app.outdir) / "_examples"
    destination.mkdir(parents=True, exist_ok=True)
    if not destination.resolve().is_relative_to(Path(app.outdir).resolve()):
        raise ExtensionError("Example output must stay within the documentation output directory")
    LOGGER.info("Rendering %d MathMark examples", len(examples))
    # Some existing examples intentionally exercise unsupported math commands.
    # Their renderer diagnostics remain in the output; they are not Sphinx source warnings.
    with warnings.catch_warnings(record=True):
        warnings.simplefilter("always")
        for path in examples:
            if main([str(path), "-o", str(destination / (path.stem + ".html"))]) != 0:
                raise ExtensionError(f"Could not render MathMark example {path.name}")


def adapt_repository_links(app, docname: str, source: list[str]) -> None:
    """Resolve repository Markdown links for the site while preserving literal code."""
    if Path(app.env.doc2path(docname)).suffix != ".md":
        return
    root = Path(app.confdir).resolve().parent
    docs = Path(app.confdir).resolve()
    current = Path(app.env.doc2path(docname)).resolve()
    protected: set[int] = set()
    for token in MarkdownIt("commonmark").parse(source[0]):
        if token.type in {"fence", "code_block"} and token.map:
            protected.update(range(*token.map))

    def adapt(match: re.Match[str], code_spans: list[tuple[int, int]]) -> str:
        if any(start <= match.start() < end for start, end in code_spans):
            return match[0]
        label, href = match[1], match[2].strip("<>")
        url = urlsplit(href)
        if url.scheme or url.netloc or not url.path:
            return match[0]
        target = (current.parent / unquote(url.path)).resolve()
        if not target.exists() or target.is_relative_to(docs) or not target.is_relative_to(root):
            return match[0]
        title = label.replace("`", "")
        if target.parent == root / "examples" and re.fullmatch(r"\d\d_.+\.md", target.name):
            return f"{{ref}}`{title} <{example_label(target)}>`"
        if target == root / "examples":
            return f"{{doc}}`{title} </examples/index>`"
        if target.is_file():
            relative = target.relative_to(root).as_posix()
            return f"{{download}}`{title} </../{relative}>`"
        return match[0]

    lines = []
    for index, line in enumerate(source[0].splitlines(keepends=True)):
        if index not in protected:
            spans = [(match.start(), match.end()) for match in INLINE_CODE.finditer(line)]
            line = LINK.sub(lambda match, spans=spans: adapt(match, spans), line)
        lines.append(line)
    source[0] = "".join(lines)


class CliHelp(SphinxDirective):
    """Show real argparse help without duplicating the command's option definitions."""

    required_arguments = 1
    has_content = False

    def run(self) -> list[nodes.Node]:
        command = self.arguments[0]
        if command == "render":
            from mathmark.cli import build_argparser

            help_text = build_argparser().format_help()
        elif command in {"check", "serve"}:
            if command == "check":
                from mathmark.check import main
            else:
                from mathmark.serve import main
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                try:
                    main(["--help"])
                except SystemExit as exc:
                    if exc.code != 0:
                        raise self.error(f"Could not generate {command} help") from exc
            help_text = output.getvalue()
        else:
            raise self.error("mathmark-cli expects render, check or serve")
        literal = nodes.literal_block(help_text, help_text)
        literal["language"] = "text"
        return [literal]


def remove_generated_dataclass_doc(app, what, name, obj, options, lines) -> None:
    """Avoid parsing the redundant signature Python synthesizes as a dataclass docstring."""
    if what == "class" and is_dataclass(obj):
        doc = obj.__doc__ or ""
        if doc.startswith(obj.__name__ + "(") and "\n" not in doc:
            lines.clear()


def setup(app):
    # The bodies are literal language examples, not live Sphinx renderers.
    for name in ("map", "jsxgraph"):
        app.add_lexer(name, YamlLexer)
    app.add_directive("mathmark-cli", CliHelp)
    app.connect("builder-inited", prepare_examples)
    app.connect("source-read", adapt_repository_links)
    app.connect("autodoc-process-docstring", remove_generated_dataclass_doc)
    return {"version": "1", "parallel_read_safe": True, "parallel_write_safe": True}
