"""Fretboard diagram plugin package."""

from __future__ import annotations

from .index import fretboard_plugin
from .model import (
    Arrow,
    Background,
    Barre,
    Dot,
    Fretboard,
    FretboardError,
    Layer,
)
from .parser import fretboard_warnings, parse_fretboard
from .render import describe, svg_filename, to_svg, to_tikz

__all__ = [
    "Arrow",
    "Background",
    "Barre",
    "Dot",
    "Fretboard",
    "FretboardError",
    "Layer",
    "describe",
    "fretboard_plugin",
    "fretboard_warnings",
    "parse_fretboard",
    "svg_filename",
    "to_svg",
    "to_tikz",
]
