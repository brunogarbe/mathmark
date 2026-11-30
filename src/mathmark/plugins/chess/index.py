"""Chess diagram plugin for markdown-it-py, modelled on the *Chess Viewer* VS Code extension.

Two fenced block kinds are recognised:

``chess``
    A position. Properties are written one per line as ``name: value``: ``fen``, ``arrows``,
    ``squares``, ``lastMove``, ``moves``, ``initialMove``, ``orientation``, ``size``,
    ``variant``, ``movable`` and ``drawable`` (the last three are accepted for compatibility
    and ignored because the output is static). Extensions: ``theme``, ``coordinates``,
    ``caption`` and ``movelist``. An empty block shows an empty board.

``pgn``
    A game. Optional properties (``orientation``, ``size``, ``initialMove``, ``theme``, ...)
    come first, then standard PGN tags and movetext.

Unlike the VS Code extension (which draws an interactive Chessground board in the browser),
the board is rendered at parse time to a static SVG, so the output works in every format.
"""

from __future__ import annotations

import html
import json
import re
import shlex
from collections.abc import MutableMapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from markdown_it import MarkdownIt
from markdown_it.rules_core import StateCore
from markdown_it.token import Token

from ... import settings, themes
from .board import BOARD_THEMES, DEFAULT_THEME, render_ascii, render_svg
from .engine import (
    EMPTY_FEN,
    START_FEN,
    ChessError,
    Position,
    move_list,
    parse_pgn,
    play_moves,
    square_index,
    square_name,
)

PROPERTIES = frozenset(
    {
        "orientation",
        "size",
        "fen",
        "arrows",
        "squares",
        "movable",
        "drawable",
        "lastmove",
        "moves",
        "initialmove",
        "variant",
        "theme",
        "coordinates",
        "caption",
        "movelist",
        "viewer",
        "layout",
    }
)
LAYOUTS = ("bottom", "side")
_TRUE = {"true", "yes", "1", "on"}
_FALSE = {"false", "no", "0", "off"}
_PROP_RE = re.compile(r"^\s*([A-Za-z]+)\s*:\s*(.*?)\s*$")
_ARROW_RE = re.compile(r"^([a-h][1-8])\s*(?:->|-|>)?\s*([a-h][1-8])$")
_SQUARE_RE = re.compile(r"[a-h][1-8]")
_TRAILING_ATTR_RE = re.compile(r"\{([^{}]*)\}\s*$")


@dataclass
class ChessDiagram:
    """A resolved chess block: the displayed position plus everything needed to render it."""

    kind: str
    fen: str
    start_fen: str
    orientation: str
    size: int
    theme: str
    coordinates: bool
    svg: str
    ascii: str
    caption: str = ""
    headers: dict[str, str] = field(default_factory=dict)
    result: str = ""
    sans: list[str] = field(default_factory=list)
    moves: list[tuple[str, str, int]] = field(default_factory=list)
    ply: int = 0
    show_moves: bool = True
    pgn: str = ""  # full PGN for the interactive viewer (comments and variations kept)
    viewer: bool = False
    layout: str = "bottom"  # the moves under the board, or beside it
    options: dict[str, Any] = field(default_factory=dict)  # extra settings of the viewer


def _bool(value: str, name: str) -> bool:
    low = value.strip().lower()
    if low in _TRUE:
        return True
    if low in _FALSE:
        return False
    raise ChessError(f"Property {name!r} must be true or false, got {value!r}")


def split_properties(text: str, kind: str) -> tuple[dict[str, str], str]:
    """Split leading `name: value` property lines from the rest of a block."""
    lines = text.splitlines()
    props: dict[str, str] = {}
    i = 0
    while i < len(lines):
        if not lines[i].strip():
            i += 1
            continue
        m = _PROP_RE.match(lines[i])
        if m and m.group(1).lower() in PROPERTIES:
            props[m.group(1).lower()] = m.group(2)
            i += 1
        else:
            break
    return props, "\n".join(lines[i:]).strip()


def _squares(text: str, name: str) -> list[int]:
    out = []
    for word in text.replace(",", " ").split():
        if not _SQUARE_RE.fullmatch(word):
            raise ChessError(f"Property {name!r}: {word!r} is not a square like 'e4'")
        out.append(square_index(word))
    return out


def _arrows(text: str) -> list[tuple[int, int]]:
    out = []
    for word in text.replace(",", " ").split():
        m = _ARROW_RE.match(word)
        if not m:
            raise ChessError(f"Property 'arrows': {word!r} is not an arrow like 'e2->e4'")
        out.append((square_index(m.group(1)), square_index(m.group(2))))
    return out


def _move_texts(text: str) -> list[str]:
    out = []
    for word in text.split():
        word = re.sub(r"^\d+\.+", "", word)
        if word and word not in ("1-0", "0-1", "1/2-1/2", "*"):
            out.append(word)
    return out


def _viewer_pgn(
    kind: str,
    headers: dict[str, str],
    movetext: str,
    start_fen: str,
    labelled: list[tuple[str, str, int]],
    ply: int,
    arrows: Sequence[tuple[int, int]],
    squares: Sequence[int],
) -> str:
    """Build the PGN handed to the browser viewer (arrows and squares become `[%cal]`/`[%csl]`)."""
    tags = dict(headers)
    if kind != "pgn" and start_fen != START_FEN:
        tags["SetUp"], tags["FEN"] = "1", start_fen
    head = "\n".join(f'[{k} "{v.replace(chr(34), chr(39))}"]' for k, v in tags.items())
    if kind != "pgn":
        parts = []
        for label, san, _ in labelled:
            parts.append(f"{label} {san}" if label else san)
        movetext = " ".join(parts)
    marks = []
    if arrows:
        cells = ",".join("G" + square_name(a) + square_name(b) for a, b in arrows)
        marks.append(f"[%cal {cells}]")
    if squares:
        marks.append("[%csl " + ",".join("G" + square_name(s) for s in squares) + "]")
    if marks and kind != "pgn":
        comment = "{" + "".join(marks) + "}"
        tokens = movetext.split(" ")
        # Insert after the shown ply (a label such as "1." is not a move of its own).
        seen, at = 0, 0
        for index, token in enumerate(tokens):
            if token and not re.fullmatch(r"\d+\.+", token):
                seen += 1
            if seen == ply:
                at = index + 1
                break
        tokens.insert(at, comment)
        movetext = " ".join(tokens)
    return f"{head}\n\n{movetext}".strip()


def game_caption(headers: dict[str, str], result: str = "") -> str:
    """Build a one-line caption such as `Fischer – Spassky, World Championship, 1972 (1-0)`."""

    def known(key: str) -> str:
        value = re.sub(r"(\.\?+)+$", "", headers.get(key, "").strip())  # 1858.??.?? -> 1858
        return "" if value.strip("?") == "" else value

    white, black = known("White"), known("Black")
    players = f"{white} – {black}" if white and black else white or black
    details = ", ".join(v for v in (known("Event"), known("Site"), known("Date")) if v)
    text = ", ".join(v for v in (players, details) if v)
    if result:
        text = f"{text} ({result})" if text else result
    return text


def parse_chess(
    text: str,
    kind: str = "chess",
    *,
    options: dict[str, str] | None = None,
    theme: str = DEFAULT_THEME,
    size: int = 280,
    coordinates: bool = True,
    show_moves: bool = True,
    main_player: str | None = None,
    viewer: bool = True,
    layout: str = "bottom",
    viewer_options: dict[str, Any] | None = None,
) -> ChessDiagram:
    """Parse a `chess` or `pgn` block body into a `ChessDiagram` (raises `ChessError`).

    *options* (for example from the fence info string) are overridden by properties inside
    the block; the keyword arguments are the defaults.
    """
    body_props, body = split_properties(text, kind)
    props = {**{k.lower(): v for k, v in (options or {}).items()}, **body_props}
    unknown = set(props) - PROPERTIES
    if unknown:
        raise ChessError(f"Unknown property {sorted(unknown)[0]!r}")
    if kind == "chess" and body:
        first = body.splitlines()[0]
        raise ChessError(
            f"Unrecognised line {first!r}: write chess properties as 'name: value', e.g. 'fen: ...'"
        )

    orientation = props.get("orientation", "").lower()
    if orientation not in ("", "white", "black"):
        raise ChessError(f"orientation must be 'white' or 'black', got {orientation!r}")
    chosen_theme = props.get("theme", theme).lower()
    if chosen_theme not in BOARD_THEMES:
        raise ChessError(f"Unknown theme {chosen_theme!r}; choose from {', '.join(BOARD_THEMES)}")
    try:
        chosen_size = int(props["size"].lower().removesuffix("px")) if "size" in props else size
    except ValueError:
        raise ChessError(f"size must be a number, got {props['size']!r}") from None
    chosen_size = max(150, min(600, chosen_size))
    coords = _bool(props["coordinates"], "coordinates") if "coordinates" in props else coordinates
    with_moves = _bool(props["movelist"], "movelist") if "movelist" in props else show_moves
    chosen_layout = props.get("layout", layout).lower()
    if chosen_layout not in LAYOUTS:
        raise ChessError(f"layout must be one of {', '.join(LAYOUTS)}, got {props['layout']!r}")
    variant = props.get("variant", "").lower()
    if variant not in ("", "chess960", "standard"):
        raise ChessError(f"Unsupported variant {props['variant']!r}")

    use_viewer = _bool(props["viewer"], "viewer") if "viewer" in props else viewer
    headers: dict[str, str] = {}
    result = ""
    movetext = ""
    if kind == "pgn":
        game = parse_pgn(body)
        positions, moves, sans = game.positions, game.moves, game.sans
        headers, result = game.headers, game.result
        movetext = game.movetext
    else:
        fen = props.get("fen", "").strip()
        texts = _move_texts(props.get("moves", ""))
        if fen.lower() == "start":
            fen = START_FEN
        elif not fen:
            fen = START_FEN if texts else EMPTY_FEN
        start = Position.from_fen(fen)
        positions, moves, sans = play_moves(start, texts)

    initial = props.get("initialmove", "-1").strip().lower()
    try:
        ply = len(moves) if initial in ("last", "end") else int(initial)
    except ValueError:
        raise ChessError(f"initialMove must be a number, got {props['initialmove']!r}") from None
    ply = len(moves) if ply < 0 else min(ply, len(moves))
    shown = positions[ply]

    if not orientation:
        orientation = "white"
        if main_player and headers.get("Black", "").strip().lower() == main_player.lower():
            orientation = "black"

    last: tuple[int, int] | None = None
    if "lastmove" in props:
        squares = _squares(props["lastmove"], "lastMove")
        if len(squares) != 2:
            m = re.fullmatch(r"([a-h][1-8])([a-h][1-8])", props["lastmove"].strip())
            squares = [square_index(m.group(1)), square_index(m.group(2))] if m else squares
        if len(squares) != 2:
            raise ChessError("Property 'lastMove' needs two squares, e.g. 'e2 e4'")
        last = (squares[0], squares[1])
    elif ply > 0:
        last = (moves[ply - 1].frm, moves[ply - 1].to)

    caption = props.get("caption") or (game_caption(headers, result) if kind == "pgn" else "")
    label = caption or ("Chess game" if kind == "pgn" else "Chess position")
    svg = render_svg(
        shown,
        orientation=orientation,
        size=chosen_size,
        theme=chosen_theme,
        coordinates=coords,
        arrows=_arrows(props["arrows"]) if "arrows" in props else (),
        squares=_squares(props["squares"], "squares") if "squares" in props else (),
        last_move=last,
        label=label,
    )
    for flag in ("movable", "drawable"):
        if flag in props:
            _bool(props[flag], flag)  # validate only; the output is static

    labelled = move_list(positions[0], sans)
    pgn = ""
    if use_viewer and moves:
        pgn = _viewer_pgn(
            kind,
            headers,
            movetext,
            positions[0].fen(),
            labelled,
            ply,
            _arrows(props["arrows"]) if "arrows" in props else (),
            _squares(props["squares"], "squares") if "squares" in props else (),
        )

    return ChessDiagram(
        kind=kind,
        fen=shown.fen(),
        start_fen=positions[0].fen(),
        orientation=orientation,
        size=chosen_size,
        theme=chosen_theme,
        coordinates=coords,
        svg=svg,
        ascii=render_ascii(shown, orientation),
        caption=caption,
        headers=headers,
        result=result,
        sans=sans,
        moves=labelled,
        ply=ply,
        show_moves=with_moves,
        pgn=pgn,
        viewer=bool(pgn),
        layout=chosen_layout,
        options=dict(viewer_options or {}),
    )


def _parse_info(info: str, names: Sequence[str]) -> tuple[str, dict[str, str], str | None]:
    """Split a fence info string into `(name, key=value options, '{#id .class}' block)`."""
    stripped = info.strip()
    attr_block: str | None = None
    m = _TRAILING_ATTR_RE.search(stripped)
    if m:
        attr_block = m.group(1)
        stripped = stripped[: m.start()].strip()
    try:
        parts = shlex.split(stripped)
    except ValueError:
        parts = stripped.split()
    if not parts or parts[0] not in names:
        return "", {}, None
    options = {}
    for part in parts[1:]:
        if "=" in part:
            key, value = part.split("=", 1)
            options[key.strip()] = value.strip()
    if attr_block:  # `{#id caption="x"}` takes the same key=value options as the bare form
        try:
            braced = shlex.split(attr_block)
        except ValueError:
            braced = attr_block.split()
        for part in braced:
            if "=" in part and not part.startswith(("#", ".")):
                key, value = part.split("=", 1)
                options.setdefault(key.strip(), value.strip())
    return parts[0], options, attr_block


def _theme_board(env: MutableMapping[str, Any]) -> str:
    """The board colours the document's theme asks for (``board`` in its ``[chess]`` section)."""
    board = themes.active(env).chess_board
    if board in BOARD_THEMES:
        return board
    options = ", ".join(BOARD_THEMES)
    message = f"unknown board {board!r} in the theme; choose from {options}"
    settings.warn(env, "chess-board", message)
    return DEFAULT_THEME


def chess_plugin(
    md: MarkdownIt,
    *,
    names: Sequence[str] = ("chess", "pgn"),
    board_theme: str | None = None,
    size: int | None = None,
    coordinates: bool | None = None,
    move_list_default: bool | None = None,
    main_player_name: str | None = None,
    strict: bool = False,
    viewer: bool | None = None,
    layout: str | None = None,
) -> None:
    """Register the chess plugin on a `MarkdownIt` instance.

    Parameters
    ----------
    names:
        Fence languages to recognise; ``pgn`` is treated as a game, anything else as a position.
    board_theme:
        Default board colours: ``brown``, ``blue``, ``green``, ``purple`` or ``ic``. When left out
        the document's theme decides (``board`` in the ``[chess]`` section of its theme file).
    size:
        Default board size in pixels (clamped to 150-600).
    coordinates:
        Draw file and rank labels on the board.
    move_list_default:
        Show the move list of boards that have moves (``movelist: false`` hides it per block).
    layout:
        Where the moves go: ``bottom`` (under the board) or ``side`` (to its right).
    main_player_name:
        View games from Black's side when the ``Black`` tag equals this name.
    strict:
        Raise `ChessError` for invalid blocks instead of rendering an error box.
    viewer:
        Attach the game as PGN (``data-pgn``) so the HTML page can show the interactive
        pgn-viewer instead of the static board; ``viewer: false`` turns it off per block.

    Notes
    -----
    Every option left out (``None``) comes from the ``[chess]`` section of the document's theme
    file: ``size``, ``coordinates``, ``movelist``, ``layout``, ``viewer`` and the viewer options
    ``piece_style``, ``notation``, ``notation_layout``, ``figurine``, ``show_result``,
    ``autoplay`` and ``moves_width``. A value given here wins over the theme.
    """
    if board_theme is not None and board_theme not in BOARD_THEMES:
        raise ValueError(
            f"Unknown board theme {board_theme!r}; choose from {', '.join(BOARD_THEMES)}"
        )
    if layout is not None and layout not in LAYOUTS:
        raise ValueError(f"Unknown layout {layout!r}; choose from {', '.join(LAYOUTS)}")
    fence_names = tuple(names)

    def _promote(state: StateCore) -> None:
        fences = [
            (token, *_parse_info(token.info, fence_names))
            for token in state.tokens
            if token.type == "fence"
        ]
        if not any(name for _token, name, _options, _attrs in fences):
            return
        cfg = themes.active(state.env).chess
        default_board = board_theme or _theme_board(state.env)

        def pick(given: Any, key: str) -> Any:
            return cfg[key] if given is None else given

        viewer_options = {
            key: cfg[key]
            for key in (
                "piece_style", "notation", "notation_layout", "figurine", "show_result",
                "autoplay", "moves_width",
            )
        }  # fmt: skip
        for token, name, options, attr_block in fences:
            if not name:
                continue
            token.type = "chess_board"
            token.tag = "figure"
            try:
                if attr_block:
                    try:
                        marks = shlex.split(attr_block)
                    except ValueError as exc:
                        raise ChessError(f"Invalid fence option quoting: {attr_block!r}") from exc
                    for part in marks:
                        if part.startswith("#") and len(part) > 1:
                            token.attrSet("id", part[1:])
                        elif part.startswith(".") and len(part) > 1:
                            token.attrJoin("class", part[1:])
                diagram = parse_chess(
                    token.content,
                    "pgn" if name == "pgn" else "chess",
                    options=options,
                    theme=default_board,
                    size=pick(size, "size"),
                    coordinates=pick(coordinates, "coordinates"),
                    show_moves=pick(move_list_default, "movelist"),
                    main_player=main_player_name,
                    viewer=pick(viewer, "viewer"),
                    layout=pick(layout, "layout"),
                    viewer_options=viewer_options,
                )
            except ChessError as exc:
                if strict:
                    raise
                token.meta["chess_error"] = str(exc)
                continue
            token.meta["chess"] = diagram
            token.meta["chess_fen"] = diagram.fen
            token.meta["chess_svg"] = diagram.svg
            token.meta["chess_ascii"] = diagram.ascii
            token.meta["chess_caption"] = diagram.caption
            token.meta["chess_orientation"] = diagram.orientation
            token.meta["chess_moves"] = " ".join(
                (f"{label} " if label else "") + san for label, san, _ in diagram.moves
            )

    after = (
        "yaml_front_matter_parse"
        if "yaml_front_matter_parse" in md.core.ruler.get_all_rules()
        else "block"
    )
    md.core.ruler.after(after, "chess", _promote)

    def _render_html(
        self: Any,
        tokens: Sequence[Token],
        idx: int,
        options: Any,
        env: MutableMapping[str, Any],
    ) -> str:
        tok = tokens[idx]
        settings.use_extension(env, "chess")
        if "chess_error" in tok.meta:
            return f'<pre class="chess-error">{html.escape(str(tok.meta["chess_error"]))}</pre>\n'
        diagram: ChessDiagram = tok.meta["chess"]
        tok.attrJoin("class", "chess")
        tok.attrJoin("class", f"chess-{diagram.kind}")
        tok.attrSet("data-fen", diagram.fen)
        tok.attrSet("data-layout", diagram.layout)
        has_moves = bool(diagram.moves and diagram.show_moves)
        if has_moves:
            tok.attrJoin("class", "chess-with-moves")
        if "style" not in tok.attrs:  # sizes the board and the move column in CSS
            moves_width = diagram.options.get("moves_width", 220)
            tok.attrSet("style", f"--chess-size:{diagram.size}px;--chess-side:{moves_width}px")
        if diagram.viewer:
            tok.attrSet("data-pgn", diagram.pgn)
            tok.attrSet("data-ply", str(diagram.ply))
            tok.attrSet("data-theme", diagram.theme)
            tok.attrSet("data-orientation", diagram.orientation)
            tok.attrSet("data-size", str(diagram.size))
            tok.attrSet("data-coordinates", "true" if diagram.coordinates else "false")
            tok.attrSet("data-movelist", "true" if diagram.show_moves else "false")
            tok.attrSet("data-options", json.dumps(diagram.options, separators=(",", ":")))
        out = [f"<figure{self.renderAttrs(tok)}>", diagram.svg]
        if diagram.caption:
            out.append(f"<figcaption>{html.escape(diagram.caption)}</figcaption>")
        if has_moves:
            turns: list[list[str]] = []
            for label, san, ply in diagram.moves:
                if label or not turns:
                    turns.append([f'<span class="chess-move-number">{label}</span>'])
                    if label.endswith("..."):  # a game that starts with Black's move
                        turns[-1].append('<span class="chess-move chess-gap"></span>')
                current = " chess-current" if ply == diagram.ply else ""
                turns[-1].append(f'<span class="chess-move{current}">{html.escape(san)}</span>')
            rows = "".join(f'<span class="chess-turn">{" ".join(t)}</span>' for t in turns)
            out.append(f'<div class="chess-moves">{rows}</div>')
        out.append("</figure>\n")
        return "\n".join(out)

    md.add_render_rule("chess_board", _render_html, fmt="html")
