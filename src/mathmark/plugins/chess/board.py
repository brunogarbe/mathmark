"""Static SVG and ASCII rendering of chess positions."""

from __future__ import annotations

import html
import math
from collections.abc import Iterable, Sequence

from .engine import Position, square_name

#: Board themes (light square, dark square), matching the lichess colour schemes.
BOARD_THEMES: dict[str, tuple[str, str]] = {
    "brown": ("#f0d9b5", "#b58863"),
    "blue": ("#dee3e6", "#8ca2ad"),
    "green": ("#ffffdd", "#86a666"),
    "purple": ("#9f90b0", "#7d4a8d"),
    "ic": ("#ececec", "#c1c18e"),
}
DEFAULT_THEME = "brown"

# The solid glyphs are used for both colours and filled white or black; U+FE0E forces text
# presentation so the pawn is not drawn as an emoji.
_GLYPHS = {"K": "♚", "Q": "♛", "R": "♜", "B": "♝", "N": "♞", "P": "♟︎"}
_FONT = (
    "'Segoe UI Symbol','DejaVu Sans','Noto Sans Symbols 2','Apple Symbols','Arial Unicode MS',serif"
)

_SQUARE = 45  # SVG units per square
_ARROW_COLOR = "#15781b"


def _corner(index: int, flipped: bool, x0: float, y0: float) -> tuple[float, float]:
    """Top-left corner of square *index* in SVG units."""
    file, rank = index % 8, index // 8
    col = 7 - file if flipped else file
    row = rank if flipped else 7 - rank
    return x0 + col * _SQUARE, y0 + row * _SQUARE


def _center(index: int, flipped: bool, x0: float, y0: float) -> tuple[float, float]:
    x, y = _corner(index, flipped, x0, y0)
    return x + _SQUARE / 2, y + _SQUARE / 2


def render_svg(
    position: Position,
    *,
    orientation: str = "white",
    size: int = 280,
    theme: str = DEFAULT_THEME,
    coordinates: bool = True,
    arrows: Sequence[tuple[int, int]] = (),
    squares: Iterable[int] = (),
    last_move: tuple[int, int] | None = None,
    label: str = "Chess position",
) -> str:
    """Return an `<svg>` string showing *position*.

    *arrows* are `(from, to)` square indexes, *squares* are highlighted squares, *last_move*
    shades the two squares of the previous move, and a king in check is tinted red.
    """
    light, dark = BOARD_THEMES.get(theme, BOARD_THEMES[DEFAULT_THEME])
    flipped = orientation == "black"
    total = 8 * _SQUARE
    x0, y0 = 0.0, 0.0
    parts: list[str] = []

    for index in range(64):
        x, y = _corner(index, flipped, x0, y0)
        fill = dark if (index % 8 + index // 8) % 2 == 0 else light
        parts.append(
            f'<rect x="{x:g}" y="{y:g}" width="{_SQUARE}" height="{_SQUARE}" fill="{fill}"/>'
        )

    def overlay(index: int, fill: str, opacity: float) -> None:
        x, y = _corner(index, flipped, x0, y0)
        parts.append(
            f'<rect x="{x:g}" y="{y:g}" width="{_SQUARE}" height="{_SQUARE}" '
            f'fill="{fill}" fill-opacity="{opacity}"/>'
        )

    if last_move:
        for index in last_move:
            overlay(index, "#9bc700", 0.41)
    for color in ("w", "b"):
        king = position.king_square(color)
        if king is not None and position.in_check(color):
            overlay(king, "#e00000", 0.45)
    for index in squares:
        overlay(index, _ARROW_COLOR, 0.5)

    if coordinates:
        # Labels sit inside the edge squares, in the colour of the other square, as on lichess:
        # ranks in the top-left corner of the left column, files in the bottom-right corner of
        # the bottom row.
        bottom_rank = 7 if flipped else 0  # 0-based rank of the bottom row
        left_file = 7 if flipped else 0  # 0-based file of the left column
        for i in range(8):
            file = 7 - i if flipped else i
            rank = i if flipped else 7 - i
            # a square is dark when file + rank is even (a1 is dark); the label takes the other one
            file_ink = light if (file + bottom_rank) % 2 == 0 else dark
            rank_ink = light if (left_file + rank) % 2 == 0 else dark
            parts.append(
                f'<text x="{(i + 1) * _SQUARE - 3:g}" y="{8 * _SQUARE - 4}" text-anchor="end" '
                f'font-size="10.5" font-weight="700" font-family="sans-serif" '
                f'fill="{file_ink}" class="coord">{"abcdefgh"[file]}</text>'
            )
            parts.append(
                f'<text x="3" y="{i * _SQUARE + 12:g}" font-size="10.5" font-weight="700" '
                f'font-family="sans-serif" fill="{rank_ink}" class="coord">{rank + 1}</text>'
            )

    font_size = _SQUARE * 0.82
    for index, piece in enumerate(position.board):
        if not piece:
            continue
        cx, cy = _center(index, flipped, x0, y0)
        white = piece.isupper()
        fill, stroke = ("#ffffff", "#222222") if white else ("#1c1c1c", "#000000")
        parts.append(
            f'<text x="{cx:g}" y="{cy + font_size * 0.34:g}" text-anchor="middle" '
            f'font-size="{font_size:g}" font-family="{_FONT}" fill="{fill}" stroke="{stroke}" '
            f'stroke-width="{0.9 if white else 0.4}" class="piece">{_GLYPHS[piece.upper()]}</text>'
        )

    for frm, to in arrows:
        if frm == to:
            continue
        sx, sy = _center(frm, flipped, x0, y0)
        ex, ey = _center(to, flipped, x0, y0)
        angle = math.atan2(ey - sy, ex - sx)
        head, half = _SQUARE * 0.38, _SQUARE * 0.2
        bx, by = ex - head * math.cos(angle), ey - head * math.sin(angle)
        px, py = -math.sin(angle) * half, math.cos(angle) * half
        parts.append(
            f'<line x1="{sx:g}" y1="{sy:g}" x2="{bx:g}" y2="{by:g}" stroke="{_ARROW_COLOR}" '
            f'stroke-width="{_SQUARE * 0.17:g}" stroke-opacity="0.8" class="arrow"/>'
            f'<polygon points="{ex:g},{ey:g} {bx + px:g},{by + py:g} {bx - px:g},{by - py:g}" '
            f'fill="{_ARROW_COLOR}" fill-opacity="0.8" class="arrow"/>'
        )

    aria = html.escape(label, quote=True)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" class="chess-svg" role="img" '
        f'aria-label="{aria}" viewBox="0 0 {total} {total}" width="{size}" height="{size}" '
        f'style="max-width:100%;height:auto">'
        f"<title>{html.escape(label)}</title>" + "".join(parts) + "</svg>"
    )


def render_ascii(position: Position, orientation: str = "white") -> str:
    """Return a plain-text diagram of *position* (upper case = White, `.` = empty)."""
    flipped = orientation == "black"
    ranks = range(8) if flipped else range(7, -1, -1)
    files = range(7, -1, -1) if flipped else range(8)
    border = "  +" + "-" * 17 + "+"
    lines = [border]
    for rank in ranks:
        cells = " ".join(position.board[rank * 8 + f] or "." for f in files)
        lines.append(f"{rank + 1} | {cells} |")
    lines.append(border)
    lines.append("    " + " ".join("abcdefgh"[f] for f in files))
    return "\n".join(lines)


__all__ = ["BOARD_THEMES", "DEFAULT_THEME", "render_ascii", "render_svg", "square_name"]
