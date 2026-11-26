"""Advanced attributes plugin package."""

from __future__ import annotations

from .index import ParsedAttrs, advanced_attrs_plugin, extract_trailing_attr_block, parse_attrs

__all__ = [
    "ParsedAttrs",
    "advanced_attrs_plugin",
    "extract_trailing_attr_block",
    "parse_attrs",
]
