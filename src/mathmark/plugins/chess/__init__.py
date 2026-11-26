"""Chess diagram plugin (positions from FEN, games from PGN) for markdown-it-py."""

from .board import BOARD_THEMES, render_ascii, render_svg
from .engine import (
    START_FEN,
    ChessError,
    Game,
    Move,
    Position,
    parse_pgn,
    play_moves,
)
from .index import ChessDiagram, chess_plugin, game_caption, parse_chess

__all__ = [
    "BOARD_THEMES",
    "START_FEN",
    "ChessDiagram",
    "ChessError",
    "Game",
    "Move",
    "Position",
    "chess_plugin",
    "game_caption",
    "parse_chess",
    "parse_pgn",
    "play_moves",
    "render_ascii",
    "render_svg",
]
