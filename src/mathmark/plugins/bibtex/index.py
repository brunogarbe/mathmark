"""Embedded `::: bibtex` block and external `.bib` loader plugin for markdown-it-py."""

from __future__ import annotations

import html
import re
import unicodedata
from collections.abc import MutableMapping, Sequence
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import yaml
from markdown_it import MarkdownIt
from markdown_it.renderer import RendererProtocol
from markdown_it.rules_block import StateBlock
from markdown_it.rules_core import StateCore
from markdown_it.token import Token
from markdown_it.utils import OptionsDict

_BIB_ENTRY_START_RE = re.compile(r"@(\w+)\s*\{\s*([^,\s]+)\s*,", re.DOTALL)

_FIELD_RE = re.compile(
    r"""
    (?P<name>[A-Za-z][A-Za-z0-9_-]*)
    \s*=\s*
    (?:
        \{(?P<braced>(?:[^{}]|\{[^{}]*\})*)\}
        |
        "(?P<quoted>(?:[^"\\]|\\.)*)"
        |
        (?P<bare>[^,\n}]+)
    )
    \s*,?
    """,
    re.VERBOSE | re.DOTALL,
)


_ACCENT_MARKS = {
    "`": "\u0300",
    "'": "\u0301",
    "^": "\u0302",
    "~": "\u0303",
    "=": "\u0304",
    "u": "\u0306",
    ".": "\u0307",
    '"': "\u0308",
    "r": "\u030a",
    "H": "\u030b",
    "v": "\u030c",
    "c": "\u0327",
    "k": "\u0328",
}
_SYMBOL_ACCENT_RE = re.compile(
    r"""\\(?P<acc>["'`^~=.])\s*(?:\{\s*(?P<braced>\\[ij]|[A-Za-z])\s*\}|(?P<plain>\\[ij]|[A-Za-z]))"""
)
_LETTER_ACCENT_RE = re.compile(
    r"\\(?P<acc>[cvuHkr])(?:\s*\{\s*(?P<braced>\\[ij]|[A-Za-z])\s*\}|\s+(?P<plain>[A-Za-z]))"
)
_LATEX_SYMBOLS = {
    r"\ss": "\u00df",
    r"\ae": "\u00e6",
    r"\AE": "\u00c6",
    r"\oe": "\u0153",
    r"\OE": "\u0152",
    r"\aa": "\u00e5",
    r"\AA": "\u00c5",
    r"\o": "\u00f8",
    r"\O": "\u00d8",
    r"\l": "\u0142",
    r"\L": "\u0141",
    r"\i": "i",
    r"\j": "j",
}
_LATEX_SYMBOL_RE = re.compile(
    r"\\(?:ss|ae|AE|oe|OE|aa|AA|o|O|l|L|i|j)(?![A-Za-z])(?:\s*\{\s*\}|\s+)?"
)
_LATEX_ESCAPED_RE = re.compile(r"\\([&%$#_{}])")
_LATEX_COMMAND_RE = re.compile(r"\\[A-Za-z]+\*?\s*")
_RAW_FIELDS = {"url", "doi", "file", "eprint", "urldate", "isbn", "issn"}


def clean_bibtex_text(text: str) -> str:
    """Convert common BibTeX/LaTeX markup in *text* to plain Unicode.

    Handles accents (`{\\"o}`, `\\'e`, `\\c{c}`), special letters (`\\ss`, `\\o`), `--`/`---`
    dashes, escaped symbols (`\\&`) and protective braces (`{Title}`).
    """

    def accent(match: re.Match[str]) -> str:
        letter = match.group("braced") or match.group("plain")
        letter = letter.lstrip("\\")
        return unicodedata.normalize("NFC", letter + _ACCENT_MARKS[match.group("acc")])

    text = _SYMBOL_ACCENT_RE.sub(accent, text)
    text = _LETTER_ACCENT_RE.sub(accent, text)
    text = _LATEX_SYMBOL_RE.sub(lambda m: _LATEX_SYMBOLS[m.group(0).split("{")[0].strip()], text)
    text = _LATEX_ESCAPED_RE.sub(r"\1", text)
    text = text.replace("---", "\u2014").replace("--", "\u2013")
    text = text.replace("~", "\u00a0")
    text = _LATEX_COMMAND_RE.sub("", text)
    text = text.replace("{", "").replace("}", "")
    return re.sub(r"\s+", " ", text).strip()


@dataclass
class BibEntry:
    """Structured representation of a BibTeX entry."""

    entry_type: str
    key: str
    fields: dict[str, str] = field(default_factory=dict)

    def author_last(self) -> str:
        """Return the primary author's surname."""
        author = self.fields.get("author", "")
        first_author = author.split(" and ")[0].strip()
        if "," in first_author:
            return first_author.split(",")[0].strip()
        tokens = first_author.split()
        return tokens[-1] if tokens else author

    def year(self) -> str:
        """Return publication year."""
        return self.fields.get("year", "")

    def title(self) -> str:
        """Return work title."""
        return self.fields.get("title", "")

    def journal_or_booktitle(self) -> str:
        """Return journal or booktitle."""
        return self.fields.get("journal", self.fields.get("booktitle", ""))

    def volume(self) -> str:
        """Return volume string."""
        return self.fields.get("volume", "")

    def number(self) -> str:
        """Return issue number."""
        return self.fields.get("number", "")

    def pages(self) -> str:
        """Return page range."""
        return self.fields.get("pages", "")

    def publisher(self) -> str:
        """Return publisher."""
        return self.fields.get("publisher", "")

    def url(self) -> str:
        """Return URL."""
        return self.fields.get("url", "")

    def format_html(self) -> str:
        """Format this entry as an HTML bibliography list item body."""
        authors = html.escape(self.fields.get("author", "Unknown").replace(" and ", ", "))
        title = html.escape(self.title())
        year = html.escape(self.year() or "n.d.")
        journal = html.escape(self.journal_or_booktitle())
        vol = html.escape(self.volume())
        num = html.escape(self.number())
        pages = html.escape(self.pages())
        pub = html.escape(self.publisher())
        url = self.url()

        parts = [f"<strong>{authors}</strong> ({year}). <em>{title}</em>."]
        if journal:
            detail = journal
            if vol:
                detail += f", {vol}"
                if num:
                    detail += f"({num})"
            if pages:
                detail += f", {pages}"
            parts.append(detail + ".")
        elif pub:
            parts.append(pub + ".")
        if url:
            safe_url = html.escape(url, quote=True)
            parts.append(f'<a href="{safe_url}">{html.escape(url)}</a>')
        return " ".join(parts)


def parse_bibtex_fields(body: str) -> dict[str, str]:
    """Parse key=value fields inside a BibTeX entry body."""
    fields: dict[str, str] = {}
    pos = 0
    while pos < len(body):
        match = _FIELD_RE.search(body, pos)
        if not match:
            break
        name = match.group("name").strip().lower()
        value = (
            match.group("braced")
            if match.group("braced") is not None
            else match.group("quoted")
            if match.group("quoted") is not None
            else match.group("bare")
        )
        value = re.sub(r"\s+", " ", (value or "").strip())
        fields[name] = value if name in _RAW_FIELDS else clean_bibtex_text(value)
        pos = match.end()
    return fields


def parse_bibtex_entries(text: str) -> dict[str, BibEntry]:
    """Parse raw BibTeX content into a mapping of key -> BibEntry."""
    pos = 0
    result: dict[str, BibEntry] = {}

    while True:
        match = _BIB_ENTRY_START_RE.search(text, pos)
        if not match:
            break

        entry_type = match.group(1).strip().lower()
        entry_key = match.group(2).strip()
        body_start = match.end()

        depth = 1
        i = body_start
        while i < len(text) and depth > 0:
            if text[i] == "{":
                depth += 1
            elif text[i] == "}":
                depth -= 1
            i += 1

        body = text[body_start : i - 1].strip()
        result[entry_key] = BibEntry(
            entry_type=entry_type,
            key=entry_key,
            fields=parse_bibtex_fields(body),
        )
        pos = i

    return result


def _bibtex_block_rule(state: StateBlock, startLine: int, endLine: int, silent: bool) -> bool:
    """Parse fenced `::: bibtex ... :::` blocks."""
    start = state.bMarks[startLine] + state.tShift[startLine]
    maximum = state.eMarks[startLine]
    line = state.src[start:maximum].strip()

    if not re.match(r"^:::[ \t]*bibtex\s*$", line, re.IGNORECASE):
        return False

    next_line = startLine + 1
    content_lines: list[str] = []

    while next_line < endLine:
        line_start = state.bMarks[next_line] + state.tShift[next_line]
        line_max = state.eMarks[next_line]
        current = state.src[line_start:line_max]

        if current.strip() == ":::":
            if silent:
                return True

            content = "\n".join(content_lines).strip()
            entries = parse_bibtex_entries(content)

            token = state.push("bibtex_block", "div", 0)
            token.block = True
            token.content = content
            token.meta = {
                "entries": {key: asdict(value) for key, value in entries.items()},
                "parsed": entries,
            }
            token.map = [startLine, next_line + 1]

            state.line = next_line + 1
            return True

        content_lines.append(current)
        next_line += 1

    return False


def _front_matter_of(state: StateCore) -> dict[str, Any]:
    """Return the document front matter regardless of core-rule registration order.

    The YAML plugin fills `env["front_matter"]` in its own core rule, which may run after this
    one, so fall back to parsing the `front_matter` token directly.
    """
    data = state.env.get("front_matter")
    if isinstance(data, dict):
        return data
    for token in state.tokens:
        if token.type == "front_matter":
            try:
                parsed = yaml.safe_load(token.content)
            except yaml.YAMLError:
                return {}
            return parsed if isinstance(parsed, dict) else {}
    return {}


def _bibtex_core_rule(state: StateCore) -> None:
    """Populate `state.env['bibliography']` from `bibtex_block` tokens and front matter."""
    bib: dict[str, BibEntry] = state.env.setdefault("bibliography", {})

    # Load from front matter `bibliography` paths if present
    front_matter = _front_matter_of(state)
    bib_files = front_matter.get("bibliography", [])
    if isinstance(bib_files, str):
        bib_files = [bib_files]

    base_dir = Path(state.env.get("base_dir", Path.cwd()))
    for rel_path in bib_files:
        candidate = (base_dir / str(rel_path)).resolve()
        if candidate.exists():
            bib.update(parse_bibtex_entries(candidate.read_text(encoding="utf-8")))

    # Load from inline ::: bibtex tokens
    for token in state.tokens:
        if token.type == "bibtex_block":
            parsed = token.meta.get("parsed") or parse_bibtex_entries(token.content)
            bib.update(parsed)


def render_bibliography_html(bibliography: dict[str, BibEntry]) -> str:
    """Render a dictionary of `BibEntry` items as an HTML `<section id="bibliography">`."""
    if not bibliography:
        return ""
    lines = ['<section id="bibliography">', "<h2>References</h2>", "<ol>"]
    for key, entry in bibliography.items():
        safe_key = html.escape(key, quote=True)
        if isinstance(entry, dict):
            entry = BibEntry(
                entry_type=entry.get("entry_type", "misc"),
                key=key,
                fields=entry.get("fields", entry),
            )
        lines.append(f'  <li id="ref-{safe_key}">{entry.format_html()}</li>')
    lines.extend(["</ol>", "</section>\n"])
    return "\n".join(lines)


def bibtex_plugin(
    md: MarkdownIt,
    *,
    render_in_place: bool = False,
    base_dir: str | Path | None = None,
) -> None:
    """Register the `::: bibtex` block parser and bibliography loader on *md*.

    Parameters
    ----------
    md:
        The MarkdownIt instance.
    render_in_place:
        If True, render the `<section id="bibliography">` HTML block where `::: bibtex` appears.
        If False (default), hide the raw block from HTML output
        (entries remain in `env["bibliography"]`).
    base_dir:
        Optional base directory for resolving relative `.bib` files from front matter.
    """
    default_base = Path(base_dir).resolve() if base_dir else None

    def _collect(state: StateCore) -> None:
        if default_base is not None:
            state.env.setdefault("base_dir", default_base)
        _bibtex_core_rule(state)

    def _render_bibtex_block(
        self: RendererProtocol,
        tokens: Sequence[Token],
        idx: int,
        options: OptionsDict,
        env: MutableMapping[str, Any],
    ) -> str:
        if not render_in_place and not env.get("render_bibtex_in_place", False):
            return ""
        bib = env.get("bibliography") or tokens[idx].meta.get("parsed", {})
        return render_bibliography_html(bib)

    md.block.ruler.before("fence", "bibtex_block", _bibtex_block_rule)
    md.core.ruler.after("block", "bibtex_collect", _collect)
    md.add_render_rule("bibtex_block", _render_bibtex_block)
