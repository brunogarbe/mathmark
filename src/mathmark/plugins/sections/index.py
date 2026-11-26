"""Hierarchical `<section>` wrapper and heading slug/numbering plugin for markdown-it-py."""

from __future__ import annotations

import html
import re
from collections.abc import MutableMapping, Sequence
from typing import Any

from markdown_it import MarkdownIt
from markdown_it.renderer import RendererProtocol
from markdown_it.rules_core import StateCore
from markdown_it.token import Token
from markdown_it.utils import OptionsDict


def slugify(text: str) -> str:
    """Convert heading text into a URL-friendly slug ID."""
    text = text.strip().lower()
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"[^a-z0-9\s\-_]+", "", text)
    text = re.sub(r"[\s_]+", "-", text)
    text = re.sub(r"-+", "-", text).strip("-")
    return text or "section"


def _section_core_rule(state: StateCore, *, wrap_sections: bool, auto_slug: bool) -> None:
    """Assign heading IDs/numbers and optionally wrap headings in `<section>` tokens."""
    tokens = state.tokens
    new_tokens: list[Token] = []
    open_levels: list[int] = []
    section_numbers: list[int] = []

    # Reserve explicit IDs before allocating generated slugs.
    used_ids: set[str] = set()
    for token in tokens:
        explicit_id = token.attrGet("id")
        if explicit_id:
            if explicit_id in used_ids:
                raise ValueError(f"Duplicate explicit ID: {explicit_id!r}")
            used_ids.add(explicit_id)

    section_stacks: list[list[int]] = []

    def close_sections() -> None:
        while open_levels:
            closed = open_levels.pop()
            closing = Token("section_close", "section", -1)
            closing.block = True
            closing.meta = {"level": closed}
            new_tokens.append(closing)

    for idx, token in enumerate(tokens):
        # Each structural container owns its section stack. Headings themselves
        # are handled below rather than treated as structural containers.
        if wrap_sections and token.nesting == -1 and token.type != "heading_close":
            close_sections()
            open_levels = section_stacks.pop() if section_stacks else []
        if token.type == "heading_open":
            level = int(token.tag[1])
            inline_tok = tokens[idx + 1] if idx + 1 < len(tokens) else None
            raw_title = inline_tok.content if inline_tok and inline_tok.type == "inline" else ""

            while len(section_numbers) < level:
                section_numbers.append(0)
            section_numbers = section_numbers[:level]
            section_numbers[level - 1] += 1
            sec_num = ".".join(str(n) for n in section_numbers)
            token.meta["section_number"] = sec_num
            token.attrSet("data-number", sec_num)

            existing_id = token.attrGet("id")
            if not existing_id and auto_slug and raw_title:
                base_slug = slugify(raw_title)
                existing_id = base_slug
                suffix = 1
                while existing_id in used_ids:
                    existing_id = f"{base_slug}-{suffix}"
                    suffix += 1
                used_ids.add(existing_id)
                token.attrSet("id", existing_id)

            if existing_id:
                refs = state.env.setdefault("mathmark_references", {})
                refs[existing_id] = {
                    "kind": "section",
                    "id": existing_id,
                    "label": raw_title,
                    "number": sec_num,
                    "href": f"#{existing_id}",
                }

            if wrap_sections:
                while open_levels and open_levels[-1] >= level:
                    closed_lvl = open_levels.pop()
                    sec_close = Token("section_close", "section", -1)
                    sec_close.block = True
                    sec_close.meta = {"level": closed_lvl}
                    new_tokens.append(sec_close)

                sec_open = Token("section_open", "section", 1)
                sec_open.block = True
                sec_open.meta = {"level": level, "number": sec_num}
                open_levels.append(level)
                new_tokens.append(sec_open)

        new_tokens.append(token)
        if wrap_sections and token.nesting == 1 and token.type != "heading_open":
            section_stacks.append(open_levels)
            open_levels = []

    if wrap_sections:
        while open_levels:
            closed_lvl = open_levels.pop()
            sec_close = Token("section_close", "section", -1)
            sec_close.block = True
            sec_close.meta = {"level": closed_lvl}
            new_tokens.append(sec_close)

    state.tokens = new_tokens


def _render_section_open(
    self: RendererProtocol,
    tokens: Sequence[Token],
    idx: int,
    options: OptionsDict,
    env: MutableMapping[str, Any],
) -> str:
    attrs = tokens[idx].attrs or {}
    attrs_str = "".join(
        f' {name}="{html.escape(str(val), quote=True)}"' for name, val in attrs.items()
    )
    return f"<section{attrs_str}>\n"


def _render_section_close(
    self: RendererProtocol,
    tokens: Sequence[Token],
    idx: int,
    options: OptionsDict,
    env: MutableMapping[str, Any],
) -> str:
    return "</section>\n"


def section_wrapper_plugin(
    md: MarkdownIt,
    *,
    wrap_sections: bool = True,
    auto_slug: bool = True,
) -> None:
    """Register hierarchical `<section>` wrapping and heading numbering on *md*."""

    def _rule(state: StateCore) -> None:
        _section_core_rule(state, wrap_sections=wrap_sections, auto_slug=auto_slug)

    md.core.ruler.push("section_wrapper", _rule)
    md.add_render_rule("section_open", _render_section_open)
    md.add_render_rule("section_close", _render_section_close)
