"""Math plugin package: delimiters, labels, numbering and AsciiMath / Typst / LaTeX translation."""

from __future__ import annotations

from .ast import MathParser, guess_math_dialect, looks_like_latex, normalize_math
from .hybrid import (
    hybrid_to_latex,
    hybrid_to_typst,
    interpret_hybrid,
    parse_hybrid,
)
from .index import DIALECTS, math_plugin, math_translate_plugin
from .styles import SymbolStyles

__all__ = [
    "DIALECTS",
    "MathParser",
    "SymbolStyles",
    "guess_math_dialect",
    "hybrid_to_latex",
    "hybrid_to_typst",
    "interpret_hybrid",
    "looks_like_latex",
    "math_plugin",
    "math_translate_plugin",
    "normalize_math",
    "parse_hybrid",
]
