"""Immutable, renderer-independent Fretboard Markdown data model."""

from __future__ import annotations

from dataclasses import dataclass, field


class FretboardError(ValueError):
    """Invalid Fretboard Markdown syntax or geometry."""


@dataclass(frozen=True)
class Dot:
    """A note at an absolute (string, fret); string 1 is the highest string."""

    string: int
    fret: int
    label: str | None = None
    is_root: bool = False


@dataclass(frozen=True)
class Barre:
    fret: int
    from_string: int
    to_string: int


@dataclass(frozen=True)
class Background:
    """A closed polygon in boundary order, in absolute fret coordinates."""

    points: tuple[tuple[int, int], ...]
    color: str = "#294b72"
    opacity: float = 0.35
    stroke: str | None = None
    width: float = 1.0
    dash: bool = False


@dataclass(frozen=True)
class Arrow:
    start: tuple[int, int]
    end: tuple[int, int]
    color: str = "#111827"
    width: float = 1.0
    dash: bool = False


@dataclass(frozen=True)
class Layer:
    name: str
    root: str | None = None
    harmony: str | None = None
    color: str | None = None
    visible: bool = True
    dots: tuple[Dot, ...] = ()
    barres: tuple[Barre, ...] = ()
    backgrounds: tuple[Background, ...] = ()
    arrows: tuple[Arrow, ...] = ()
    colors: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True)
class Fretboard:
    """Parsed diagram. Orientation never changes the meaning of coordinates."""

    title: str | None = None
    strings: int = 6
    frets: tuple[int, int] = (1, 4)
    root: str | None = None
    dots: tuple[Dot, ...] = field(default_factory=tuple)
    barres: tuple[Barre, ...] = field(default_factory=tuple)
    open_strings: frozenset[int] = field(default_factory=frozenset)
    mute_strings: frozenset[int] = field(default_factory=frozenset)
    chord: str | None = None
    harmony: str | None = None
    orientation: str = "horizontal"
    fret_mode: str = "absolute"
    colors: tuple[tuple[str, str], ...] = ()
    backgrounds: tuple[Background, ...] = ()
    arrows: tuple[Arrow, ...] = ()
    layers: tuple[Layer, ...] = ()
    # (scope index, background index), preserving source order across layer boundaries.
    background_order: tuple[tuple[int, int], ...] = ()
