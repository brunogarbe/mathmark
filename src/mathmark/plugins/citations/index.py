"""Pandoc-style inline citation plugin ([see @key1, p. 3; @key2]) for markdown-it-py."""

from __future__ import annotations

import html
import re
from collections.abc import MutableMapping, Sequence
from dataclasses import asdict, dataclass
from typing import Any

from markdown_it import MarkdownIt
from markdown_it.renderer import RendererProtocol
from markdown_it.rules_core import StateCore
from markdown_it.rules_inline import StateInline
from markdown_it.token import Token
from markdown_it.utils import OptionsDict

_KEY = r"[A-Za-z0-9_][A-Za-z0-9_:\-.]*"
# One item: optional prefix text, `@key`, optional suffix text (locator). No `@ ; [ ]` in the text.
_ITEM_RE = re.compile(rf"^(?P<prefix>[^@;\[\]]*?)(?<![\w@])@(?P<key>{_KEY})(?P<suffix>[^@;\[\]]*)$")
_CITATION_GROUP_RE = re.compile(r"^\[([^\[\]]*@[^\[\]]*)\](?![(\[:])")
_CITATION_SPLIT_RE = re.compile(r"\s*;\s*")


@dataclass
class CitationItem:
    """Single citation reference item inside a citation group."""

    key: str
    prefix: str = ""
    suffix: str = ""


def parse_citation_group(raw: str) -> list[CitationItem]:
    """Parse `[see @doe99, p. 3; @smith2000]` into a list of `CitationItem` objects.

    Each `;`-separated item is `[prefix] @key [, suffix]`; the prefix and suffix are free text
    without `@`, `;` or brackets. Returns `[]` when any item has no valid `@key`.
    """
    if not (raw.startswith("[") and raw.endswith("]")):
        return []

    inner = raw[1:-1].strip()
    if "@" not in inner:
        return []

    items: list[CitationItem] = []
    for part in _CITATION_SPLIT_RE.split(inner):
        match = _ITEM_RE.match(part.strip())
        if not match:
            return []
        key = match.group("key")
        stripped_key = key.rstrip(".:-")  # trailing punctuation belongs to the text
        if not stripped_key:
            return []
        suffix = (key[len(stripped_key) :] + match.group("suffix")).strip()
        items.append(
            CitationItem(
                key=stripped_key,
                prefix=match.group("prefix").strip(),
                suffix=suffix[1:].strip() if suffix.startswith(",") else suffix,
            )
        )
    return items


def _citation_inline_rule(state: StateInline, silent: bool) -> bool:
    """Tokenize Pandoc citation groups `[@key1; @key2]`."""
    pos = state.pos
    src = state.src

    if pos >= len(src) or src[pos] != "[":
        return False

    match = _CITATION_GROUP_RE.match(src[pos:])
    if not match:
        return False

    raw = match.group(0)
    items = parse_citation_group(raw)
    if not items:
        return False

    if not silent:
        token = state.push("citation", "span", 0)
        token.content = raw
        token.meta = {
            "keys": [item.key for item in items],
            "items": [asdict(item) for item in items],
        }

    state.pos += match.end()
    return True


def _citation_core_rule(state: StateCore) -> None:
    """Resolve citations against `state.env.get('bibliography', {})`."""
    bibliography: dict[str, Any] = state.env.get("bibliography", {})
    cited_keys: list[str] = state.env.setdefault("cited_keys", [])
    missing_keys: list[str] = state.env.setdefault("missing_citations", [])

    for token in state.tokens:
        if token.type != "inline" or not token.children:
            continue

        for child in token.children:
            if child.type != "citation":
                continue

            items = child.meta.get("items", [])
            resolved = []
            for item in items:
                key = item["key"]
                if key not in cited_keys:
                    cited_keys.append(key)
                exists = key in bibliography
                if bibliography and not exists and key not in missing_keys:
                    missing_keys.append(key)

                entry = bibliography.get(key)
                entry_dict = (
                    asdict(entry)
                    if hasattr(entry, "__dataclass_fields__")
                    else entry
                    if isinstance(entry, dict)
                    else None
                )
                resolved.append(
                    {
                        **item,
                        "exists": exists,
                        "entry": entry_dict,
                    }
                )
            child.meta["resolved_items"] = resolved


def _extract_author_year(entry: Any, fallback_key: str) -> str:
    """Format `Author, Year` label from a `BibEntry` or dictionary."""
    if hasattr(entry, "author_last") and hasattr(entry, "year"):
        author = entry.author_last() or fallback_key
        year = entry.year()
        return f"{author}, {year}" if year else author
    if isinstance(entry, dict):
        fields = entry.get("fields", entry)
        raw_author = fields.get("author", fallback_key).split(" and ")[0].strip()
        author = (
            raw_author.split(",")[0].strip()
            if "," in raw_author
            else raw_author.split()[-1]
            if raw_author
            else fallback_key
        )
        year = fields.get("year", "")
        return f"{author}, {year}" if year else author
    return f"@{fallback_key}"


def citation_text(token: Token, bibliography: Any) -> str:
    """Plain citation labels, retaining each item's prefix and locator."""
    pieces = []
    for item in token.meta.get("items", [{"key": k} for k in token.meta.get("keys", [])]):
        key = item["key"]
        label = _extract_author_year(bibliography[key], key) if key in bibliography else f"@{key}"
        prefix, suffix = item.get("prefix", ""), item.get("suffix", "")
        separator = ", " if suffix[:1].isalnum() else ""
        pieces.append(f"{prefix + ' ' if prefix else ''}{label}{separator}{suffix}")
    return "(" + "; ".join(pieces) + ")"


def _render_citation(
    self: RendererProtocol,
    tokens: Sequence[Token],
    idx: int,
    options: OptionsDict,
    env: MutableMapping[str, Any],
) -> str:
    """Render a `citation` token as HTML links."""
    token = tokens[idx]
    bibliography: dict[str, Any] = env.get("bibliography", {})
    keys: list[str] = token.meta.get("keys", [])

    items = token.meta.get("items") or [{"key": k} for k in keys]
    pieces: list[str] = []
    for item in items:
        key = item["key"]
        safe_key = html.escape(key, quote=True)
        if key in bibliography:
            label = html.escape(_extract_author_year(bibliography[key], key))
            link = (
                f'<a href="#ref-{safe_key}" class="citation-item" data-key="{safe_key}">{label}</a>'
            )
        else:
            missing_cls = " missing" if bibliography else ""
            suffix = "?" if bibliography else ""
            link = (
                f'<a href="#ref-{safe_key}" class="citation-item{missing_cls}" '
                f'data-key="{safe_key}">@{safe_key}{suffix}</a>'
            )
        before = html.escape(item.get("prefix", ""))
        after = html.escape(item.get("suffix", ""))
        sep = ", " if after[:1].isalnum() else ""
        pieces.append(f"{before + ' ' if before else ''}{link}{sep}{after}")

    return f'<span class="citation">({"; ".join(pieces)})</span>'


def citation_plugin(md: MarkdownIt) -> None:
    """Register Pandoc-style citation parsing and resolution on *md*."""
    md.inline.ruler.after("emphasis", "citation", _citation_inline_rule)
    md.core.ruler.after("inline", "citation_resolve", _citation_core_rule)
    md.add_render_rule("citation", _render_citation)
