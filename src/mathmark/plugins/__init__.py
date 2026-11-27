"""Modular markdown-it-py plugins for MathMark."""

from __future__ import annotations

from .attrs import ParsedAttrs, advanced_attrs_plugin, extract_trailing_attr_block, parse_attrs
from .bibtex import (
    BibEntry,
    bibtex_plugin,
    parse_bibtex_entries,
    parse_bibtex_fields,
    render_bibliography_html,
)
from .chess import ChessDiagram, ChessError, chess_plugin, parse_chess, parse_pgn
from .citations import CitationItem, citation_plugin, parse_citation_group
from .code import code_plugin
from .containers import (
    STATEMENT_KINDS,
    academic_containers_plugin,
    csv_table_plugin,
    figure_plugin,
    theorem_plugin,
)
from .engdiag import EngDiagError, engdiag_plugin, parse_engdiag
from .fretboard import (
    Arrow,
    Background,
    Barre,
    Dot,
    Fretboard,
    FretboardError,
    Layer,
    fretboard_plugin,
    parse_fretboard,
    svg_filename,
    to_svg,
    to_tikz,
)
from .front_matter_ex import yaml_front_matter_plugin
from .include import include_plugin
from .math import (
    DIALECTS,
    MathParser,
    guess_math_dialect,
    looks_like_latex,
    math_plugin,
    math_translate_plugin,
    normalize_math,
)
from .plot import parse_plot
from .poetry import poetry_plugin
from .sections import section_wrapper_plugin, slugify
from .visual import visual_plugin
from .xref import xref_plugin

__all__ = [
    "Arrow",
    "Background",
    "Layer",
    "DIALECTS",
    "math_plugin",
    "Barre",
    "BibEntry",
    "ChessDiagram",
    "ChessError",
    "CitationItem",
    "Dot",
    "EngDiagError",
    "Fretboard",
    "FretboardError",
    "MathParser",
    "ParsedAttrs",
    "STATEMENT_KINDS",
    "academic_containers_plugin",
    "advanced_attrs_plugin",
    "bibtex_plugin",
    "chess_plugin",
    "citation_plugin",
    "code_plugin",
    "csv_table_plugin",
    "engdiag_plugin",
    "extract_trailing_attr_block",
    "figure_plugin",
    "fretboard_plugin",
    "guess_math_dialect",
    "include_plugin",
    "looks_like_latex",
    "math_translate_plugin",
    "normalize_math",
    "parse_attrs",
    "parse_bibtex_entries",
    "parse_bibtex_fields",
    "parse_chess",
    "parse_citation_group",
    "parse_engdiag",
    "parse_pgn",
    "parse_fretboard",
    "parse_plot",
    "poetry_plugin",
    "render_bibliography_html",
    "section_wrapper_plugin",
    "slugify",
    "svg_filename",
    "theorem_plugin",
    "to_svg",
    "to_tikz",
    "visual_plugin",
    "xref_plugin",
    "yaml_front_matter_plugin",
]
