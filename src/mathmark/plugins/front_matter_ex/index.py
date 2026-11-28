"""YAML front-matter plugin with metadata extraction and inline parsing."""

from __future__ import annotations

import html
import warnings
from collections.abc import MutableMapping, Sequence
from typing import Any

import yaml
from markdown_it import MarkdownIt
from markdown_it.renderer import RendererProtocol
from markdown_it.rules_core import StateCore
from markdown_it.token import Token
from markdown_it.utils import OptionsDict
from mdit_py_plugins.front_matter import front_matter_plugin


def _parse_yaml_safe(raw_yaml: str) -> dict[str, Any]:
    """Parse YAML front matter into a dictionary."""
    try:
        data = yaml.safe_load(raw_yaml)
        return data if isinstance(data, dict) else {}
    except yaml.YAMLError as exc:
        raise ValueError(f"Invalid YAML front matter: {exc}") from exc


#: Metadata fields that may contain inline Markdown and math (`$E = mc^2$`).
INLINE_FIELDS = ("title", "subtitle", "abstract")


def _parse_inline_fields(state: StateCore, data: dict[str, Any]) -> None:
    """Parse inline Markdown and math in the metadata fields of *data*.

    Fills `env["front_matter_tokens"]` (field -> inline child tokens, used by the non-HTML
    renderers) and `env["front_matter_rendered"]` (field -> HTML). A fresh `env` is used for
    the nested parse so equation counters and citation lists of the document are untouched.
    """
    tokens: dict[str, list[Token]] = {}
    rendered: dict[str, str] = {}
    for key in INLINE_FIELDS:
        value = data.get(key)
        if not isinstance(value, str) or not value.strip():
            continue
        # Share lookup data, not mutable counters or citation tracking. Forward
        # cross-references are resolved again after the document's targets exist.
        sub_env: dict[str, Any] = {
            name: dict(state.env[name])
            for name in ("front_matter", "bibliography", "references", "mathmark_references")
            if isinstance(state.env.get(name), dict)
        }
        parsed = state.md.parseInline(value.strip(), sub_env)
        children = parsed[0].children if parsed and parsed[0].children else []
        tokens[key] = children
        rendered[key] = state.md.renderer.renderInline(children, state.md.options, sub_env)
    state.env["front_matter_tokens"] = tokens
    state.env["front_matter_rendered"] = rendered


def _front_matter_core_rule(state: StateCore, *, strict: bool = False) -> None:
    """Extract YAML front matter into `state.env['front_matter']`."""
    for token in state.tokens:
        if token.type != "front_matter":
            continue

        try:
            data = _parse_yaml_safe(token.content)
        except ValueError as exc:
            if strict:
                raise
            warnings.warn(str(exc), stacklevel=2)
            state.env["front_matter_error"] = str(exc)
            data = {}
        state.env["front_matter"] = data
        token.meta["data"] = data
        _parse_inline_fields(state, data)

        if "resource-path" in data and "resource_paths" not in state.env:
            res = data["resource-path"]
            state.env["resource_paths"] = [res] if isinstance(res, str) else list(res)


def _render_front_matter(
    self: RendererProtocol,
    tokens: Sequence[Token],
    idx: int,
    options: OptionsDict,
    env: MutableMapping[str, Any],
) -> str:
    """Render front matter as an HTML header if requested, or empty string by default."""
    if not env.get("render_front_matter", False):
        return ""

    data: dict[str, Any] = tokens[idx].meta.get("data") or env.get("front_matter", {})
    if not data:
        return ""

    parts: list[str] = ['<header class="article-header">']
    title = data.get("title")
    if title:
        parts.append(f"<h1>{html.escape(str(title))}</h1>")
    subtitle = data.get("subtitle")
    if subtitle:
        parts.append(f'<p class="article-subtitle">{html.escape(str(subtitle))}</p>')
    parts.append("</header>\n")
    return "\n".join(parts)


def yaml_front_matter_plugin(
    md: MarkdownIt, *, render_header: bool = False, strict: bool = False
) -> None:
    """Register YAML front-matter parsing and metadata extraction on *md*.

    Populates `state.env["front_matter"]` with the parsed YAML mapping. Invalid YAML emits a
    warning, stores the message in `env["front_matter_error"]` and renders the body anyway;
    pass ``strict=True`` to raise `ValueError` instead.
    """
    front_matter_plugin(md)

    def _core_rule(state: StateCore) -> None:
        if render_header and "render_front_matter" not in state.env:
            state.env["render_front_matter"] = True
        _front_matter_core_rule(state, strict=strict)

    md.core.ruler.after("block", "yaml_front_matter_parse", _core_rule)
    md.add_render_rule("front_matter", _render_front_matter)
