"""BibTeX plugin package."""

from __future__ import annotations

from .index import (
    BibEntry,
    bibtex_plugin,
    clean_bibtex_text,
    parse_bibtex_entries,
    parse_bibtex_fields,
    render_bibliography_html,
)

__all__ = [
    "BibEntry",
    "bibtex_plugin",
    "clean_bibtex_text",
    "parse_bibtex_entries",
    "parse_bibtex_fields",
    "render_bibliography_html",
]
