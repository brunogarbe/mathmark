"""Chess plugin: rules engine, SAN/PGN handling, block properties, rendering and security."""

from __future__ import annotations

import re

import pytest
from markdown_it import MarkdownIt

from mathmark import render_mathmark
from mathmark.plugins.chess import (
    START_FEN,
    ChessError,
    Position,
    chess_plugin,
    game_caption,
    parse_chess,
    parse_pgn,
    play_moves,
    render_ascii,
    render_svg,
)


def perft(pos: Position, depth: int) -> int:
    if depth == 0:
        return 1
    return sum(perft(pos.make(m), depth - 1) for m in pos.legal_moves())


# ---------------------------------------------------------------- engine
@pytest.mark.parametrize(
    ("fen", "counts"),
    [
        (START_FEN, [20, 400, 8902]),
        # Kiwipete: castling, pins, en passant and promotion all in one position.
        ("r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1", [48, 2039]),
        ("8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - - 0 1", [14, 191, 2812]),
        ("r3k2r/Pppp1ppp/1b3nbN/nP6/BBP1P3/q4N2/Pp1P2PP/R2Q1RK1 w kq - 0 1", [6, 264]),
        ("rnbq1k1r/pp1Pbppp/2p5/8/2B5/8/PPP1NnPP/RNBQK2R w KQ - 1 8", [44, 1486]),
    ],
)
def test_move_generation_matches_perft(fen, counts):
    pos = Position.from_fen(fen)
    assert [perft(pos, i + 1) for i in range(len(counts))] == counts


def test_fen_round_trip():
    fen = "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 3 17"
    assert Position.from_fen(fen).fen() == fen


@pytest.mark.parametrize(
    "fen",
    [
        "",
        "8/8/8 w - - 0 1",
        "9/8/8/8/8/8/8/8 w - - 0 1",
        "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNX w KQkq - 0 1",
        "8/8/8/8/8/8/8/8 x - - 0 1",
        "8/8/8/8/8/8/8/8 w KX - 0 1",
        "8/8/8/8/8/8/8/8 w - z9 0 1",
        "K6K/8/8/8/8/8/8/8 w - - 0 1",
    ],
)
def test_invalid_fen_raises(fen):
    with pytest.raises(ChessError):
        Position.from_fen(fen)


def test_short_fen_gets_defaults():
    pos = Position.from_fen("8/8/8/8/8/8/8/K6k w - -")
    assert (pos.halfmove, pos.fullmove) == (0, 1)


def test_san_generation_and_suffixes():
    pos = Position.from_fen(START_FEN)
    positions, _, sans = play_moves(pos, ["f3", "e5", "g4", "Qh4"])
    assert sans == ["f3", "e5", "g4", "Qh4#"]  # fool's mate
    assert positions[-1].in_check()
    assert positions[-1].legal_moves() == []


def test_castling_en_passant_and_promotion():
    # castling both ways
    _, moves, sans = play_moves(
        Position.from_fen("r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1"), ["O-O", "O-O-O"]
    )
    assert sans == ["O-O", "O-O-O"]
    # en passant removes the captured pawn
    pos = Position.from_fen("4k3/8/8/8/3p4/8/4P3/4K3 w - - 0 1")
    positions, _, sans = play_moves(pos, ["e4", "dxe3"])
    assert sans == ["e4", "dxe3"]
    assert positions[-1].board[28] == ""  # the white pawn on e4 was captured
    assert positions[-1].board[20] == "p"  # and the black pawn now stands on e3
    # promotion, with and without capture
    pos = Position.from_fen("1n2k3/P7/8/8/8/8/8/4K3 w - - 0 1")
    _, _, sans = play_moves(pos, ["axb8=Q+"])
    assert sans == ["axb8=Q+"]
    _, _, sans = play_moves(pos, ["a8=N"])
    assert sans == ["a8=N"]


def test_castling_rights_are_lost():
    pos = Position.from_fen("r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1")
    after = pos.make(pos.parse_move("Rg1"))
    assert "K" not in after.castling and "Q" in after.castling
    after = pos.make(pos.parse_move("Ke2"))
    assert after.castling == "kq"


def test_disambiguation():
    pos = Position.from_fen("4k3/8/8/8/8/8/4K3/R6R w - - 0 1")
    assert pos.san(pos.parse_move("Rad1")) == "Rad1"
    assert pos.san(pos.parse_move("Rhd1")) == "Rhd1"
    with pytest.raises(ChessError, match="Ambiguous"):
        pos.parse_move("Rd1")
    # rank disambiguation
    pos = Position.from_fen("4k3/R7/8/8/8/8/R7/4K3 w - - 0 1")
    assert pos.san(pos.parse_move("R7a4")) == "R7a4"


def test_uci_and_decorated_moves_are_accepted():
    pos = Position.from_fen(START_FEN)
    assert pos.parse_move("e2e4") == pos.parse_move("e4")
    assert pos.parse_move("Nf3!?") == pos.parse_move("Nf3")
    assert Position.from_fen("r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1").parse_move("0-0")


@pytest.mark.parametrize("text", ["Ke3", "e5", "Nf6", "O-O", "zz", "e8=Q", ""])
def test_illegal_moves_raise(text):
    with pytest.raises(ChessError):
        Position.from_fen(START_FEN).parse_move(text)


def test_pinned_piece_cannot_move():
    pos = Position.from_fen("4r1k1/8/8/8/8/8/4N3/4K3 w - - 0 1")
    assert not [m for m in pos.legal_moves() if pos.board[m.frm] == "N"]


def test_play_moves_reports_ply_and_side():
    with pytest.raises(ChessError, match=r"ply 2, Black to move"):
        play_moves(Position.from_fen(START_FEN), ["e4", "e4"])


# ------------------------------------------------------------------- PGN
PGN = """[Event "Test"]
[White "Alice"]
[Black "Bob"]
[Result "1-0"]

1. e4 {best by test} e5 2. Nf3 (2. f4 exf4) Nc6 $1 3. Bb5 a6 ; comment to end of line
4. Ba4 1-0
"""


def test_pgn_parsing_skips_comments_variations_and_nags():
    game = parse_pgn(PGN)
    assert game.headers["White"] == "Alice"
    assert game.sans == ["e4", "e5", "Nf3", "Nc6", "Bb5", "a6", "Ba4"]
    assert game.result == "1-0"
    assert len(game.positions) == 8


def test_pgn_with_custom_start_position():
    game = parse_pgn('[FEN "4k3/8/8/8/8/8/4P3/4K3 b - - 0 1"]\n\n1... Kd7 2. e4')
    assert game.sans == ["Kd7", "e4"]


def test_pgn_illegal_move_raises():
    with pytest.raises(ChessError):
        parse_pgn("1. e4 e5 2. Qh8")


def test_game_caption_hides_unknown_values():
    caption = game_caption(
        {"White": "A", "Black": "B", "Event": "Open", "Site": "?", "Date": "1858.??.??"}, "1-0"
    )
    assert caption == "A – B, Open, 1858 (1-0)"
    assert game_caption({}) == ""


# ------------------------------------------------------------ properties
def test_empty_block_is_an_empty_board():
    diagram = parse_chess("")
    assert diagram.fen.split()[0] == "8/8/8/8/8/8/8/8"


def test_moves_without_fen_start_from_the_initial_position():
    diagram = parse_chess("moves: e4 e5")
    assert diagram.sans == ["e4", "e5"]
    assert diagram.start_fen == START_FEN


def test_initial_move_selects_a_ply():
    assert parse_chess("moves: e4 e5 Nf3\ninitialMove: 0").fen == START_FEN
    assert parse_chess("moves: e4 e5 Nf3\ninitialMove: 1").fen.split()[1] == "b"
    assert parse_chess("moves: e4 e5 Nf3\ninitialMove: 99").ply == 3
    assert parse_chess("moves: e4 e5 Nf3\ninitialMove: -1").ply == 3


def test_property_names_are_case_insensitive_and_options_apply():
    diagram = parse_chess(
        "FEN: start\nLastMove: e2 e4\nORIENTATION: black\nsize: 9999\ntheme: blue\ncoordinates: no"
    )
    assert diagram.orientation == "black"
    assert diagram.size == 600
    assert diagram.theme == "blue"
    assert diagram.coordinates is False


def test_size_has_a_lower_bound():
    assert parse_chess("size: 10px").size == 150


@pytest.mark.parametrize(
    "text",
    [
        "fen: nonsense",
        "orientation: sideways",
        "arrows: e2",
        "arrows: z9->e4",
        "squares: e9",
        "lastMove: e2",
        "theme: neon",
        "size: big",
        "initialMove: soon",
        "movable: maybe",
        "variant: crazyhouse",
        "moves: e5",
        "just some text",
    ],
)
def test_invalid_properties_raise(text):
    with pytest.raises(ChessError):
        parse_chess(text)


def test_info_string_options_are_overridden_by_block_properties():
    md = MarkdownIt("commonmark").use(chess_plugin)
    html = md.render("```chess size=200 theme=blue\nsize: 300\n```\n")
    assert 'width="300"' in html
    assert "#8ca2ad" in html  # blue dark square from the info string


def test_main_player_flips_black_games():
    md = MarkdownIt("commonmark").use(chess_plugin, main_player_name="Bob")
    html = md.render('```pgn\n[White "A"]\n[Black "Bob"]\n\n1. e4\n```\n')
    # with black at the bottom the a-file label is on the right, h first
    assert html.index(">h</text>") < html.index(">a</text>")


# ----------------------------------------------------------------- render
def test_svg_has_pieces_overlays_and_arrows():
    pos = Position.from_fen(START_FEN)
    svg = render_svg(pos, arrows=[(12, 28)], squares=[27], last_move=(12, 28))
    assert svg.count('class="piece"') == 32
    assert svg.count('class="arrow"') == 2  # line + head
    assert svg.startswith("<svg") and svg.endswith("</svg>")


def test_check_is_highlighted_and_orientation_flips():
    pos = Position.from_fen("4k3/8/8/8/8/8/4R3/4K3 b - - 0 1")
    assert "#e00000" in render_svg(pos)
    ascii_black = render_ascii(Position.from_fen(START_FEN), "black")
    assert ascii_black.splitlines()[1].startswith("1 | R N B K Q B N R")


def test_html_figure_structure():
    html = render_mathmark("```chess\nmoves: e4 e5\n```\n", standalone=False)
    assert '<figure class="chess chess-chess chess-with-moves"' in html
    assert 'data-layout="bottom"' in html and "--chess-size:" in html
    assert 'data-fen="rnbqkbnr/pppp1ppp/8/4p3/4P3/8/PPPP1PPP/RNBQKBNR w KQkq e6 0 2"' in html
    assert '<span class="chess-move chess-current">e5</span>' in html
    assert "<svg" in html


def test_movelist_can_be_hidden():
    html = render_mathmark("```chess\nmoves: e4 e5\nmovelist: false\n```\n", standalone=False)
    assert "chess-moves" not in html


def test_pgn_keeps_comments_and_variations_for_the_viewer():
    src = "```pgn\n1. e4 e5 {Open game} 2. Nf3 (2. f4 exf4) 2... Nc6 *\n```\n"
    html = render_mathmark(src, standalone=False)
    assert "data-pgn=" in html
    assert "{Open game}" in html and "(2. f4 exf4)" in html
    assert "<svg" in html  # the static board stays as the fallback


def test_chess_block_pgn_carries_arrows_squares_and_fen():
    html = render_mathmark(
        "```chess\nmoves: e4 e5\narrows: e2->e4\nsquares: e5\n```\n", standalone=False
    )
    assert "{[%cal Ge2e4][%csl Ge5]}" in html
    assert 'data-ply="2"' in html
    start = "4k3/8/8/8/8/8/4R3/4K3 w - - 0 1"
    html = render_mathmark(f"```chess\nfen: {start}\nmoves: Rb2\n```\n", standalone=False)
    assert "FEN &quot;" + start in html and "SetUp" in html


def test_viewer_can_be_disabled_and_needs_moves():
    off = render_mathmark("```chess\nmoves: e4\nviewer: false\n```\n", standalone=False)
    assert "data-pgn" not in off
    assert "data-pgn" not in render_mathmark("```chess\nfen: start\n```\n", standalone=False)


def test_standalone_page_embeds_viewer_scripts_only_when_needed():
    with_game = render_mathmark("```chess\nmoves: e4 e5\n```\n")
    assert "PGNV" in with_game and "figure.chess[data-pgn]" in with_game
    assert "PGNV" not in render_mathmark("```chess\nfen: start\n```\n")
    linked = render_mathmark("```chess\nmoves: e4 e5\n```\n", inline_css=False)
    assert 'src="js/pgn-viewer.js"' in linked and "PGNV.pgnView" not in linked
    for page in (with_game, linked):  # GPL attribution travels with the library
        assert "mliebelt" in page and "GPL-3.0-or-later" in page and 'class="chess-credit"' in page
    assert "chess-credit" not in render_mathmark("```chess\nfen: start\n```\n")


def test_id_and_class_from_the_info_string():
    html = render_mathmark("```chess {#board1 .wide}\nfen: start\n```\n", standalone=False)
    assert 'id="board1"' in html and "wide" in html


def test_black_to_start_move_list_uses_ellipsis():
    html = render_mathmark(
        "```chess\nfen: 4k3/8/8/8/8/8/4P3/4K3 b - - 0 1\nmoves: Kd7 e4\n```\n", standalone=False
    )
    assert "1..." in html and "2." in html


# ---------------------------------------------------- other output formats
SOURCE = (
    '```pgn\n[White "A"]\n[Black "B"]\n\n1. e4 e5\n```\n\n'
    "```chess\nfen: start\n```\n\n```chess\nfen: oops\n```\n"
)


def test_plain_output_has_ascii_boards_and_errors():
    out = render_mathmark(SOURCE, output_format="plain")
    assert "A – B" in out and "+-----------------+" in out
    assert "1. e4 e5" in out
    assert "[Chess error:" in out


def test_markdown_output_keeps_the_fences():
    out = render_mathmark(SOURCE, output_format="markdown")
    assert "```pgn" in out and "fen: start" in out and "fen: oops" in out


def test_latex_output_uses_the_chessboard_package():
    out = render_mathmark(SOURCE, output_format="latex")
    assert r"\usepackage{chessboard}" in out
    assert r"\chessboard[setfen={rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1}]" in out
    assert "% chess error:" in out


def test_latex_without_chess_has_no_chess_package():
    assert "chessboard" not in render_mathmark("hello", output_format="latex")


def test_typst_output_has_raw_board_and_caption():
    out = render_mathmark(SOURCE, output_format="typst")
    assert "```\n  +-----------------+" in out
    assert "caption: [A – B]" in out
    assert "// chess error:" in out


# ---------------------------------------------------------------- errors
def test_errors_render_a_message_not_an_exception():
    html = render_mathmark("```chess\nfen: oops\n```\n", standalone=False)
    assert '<pre class="chess-error">' in html and "Invalid FEN" in html


def test_strict_mode_raises():
    md = MarkdownIt("commonmark").use(chess_plugin, strict=True)
    with pytest.raises(ChessError):
        md.render("```chess\nfen: oops\n```\n")


def test_unknown_board_theme_option_is_rejected():
    with pytest.raises(ValueError):
        MarkdownIt("commonmark").use(chess_plugin, board_theme="neon")


def test_other_fences_are_untouched():
    html = render_mathmark("```python\nprint(1)\n```\n", standalone=False)
    assert "<pre" in html and "<code" in html and "chess" not in html


# -------------------------------------------------------------- security
def test_pgn_headers_and_comments_are_escaped():
    src = '```pgn\n[White "<img src=x onerror=alert(1)>"]\n[Black "B"]\n\n1. e4\n```\n'
    html = render_mathmark(src, standalone=False)
    assert "<img" not in html
    assert "&lt;img" in html


def test_property_values_cannot_inject_markup():
    html = render_mathmark(
        '```chess\ncaption: "><script>alert(1)</script>\nfen: start\n```\n', standalone=False
    )
    assert "<script" not in html
    assert re.search(r"&lt;script", html)


def test_error_messages_are_escaped():
    html = render_mathmark("```chess\nfen: <b>x</b>\n```\n", standalone=False)
    assert "<b>" not in html


def test_large_pgn_is_handled():
    moves = " ".join(["Nf3 Nf6 Ng1 Ng8"] * 25)
    diagram = parse_chess(f"moves: {moves}")
    assert diagram.fen.split()[0] == START_FEN.split()[0]


# --- layout, theme options and the card markup -------------------------------------------------

GAME = "```pgn\n1. e4 e5 2. Nf3 Nc6 3. Bb5 a6\n```\n"


def _theme(tmp_path, body: str) -> str:
    path = tmp_path / "t.toml"
    path.write_text('extends = "default"\n[chess]\n' + body, encoding="utf-8")
    return str(path)


def test_moves_go_under_the_board_by_default_and_beside_it_on_request():
    bottom = render_mathmark(GAME, standalone=False)
    assert 'data-layout="bottom"' in bottom
    side = render_mathmark("```pgn\nlayout: side\n1. e4 e5 2. Nf3\n```\n", standalone=False)
    assert 'data-layout="side"' in side and "chess-with-moves" in side
    info = render_mathmark("```pgn layout=side\n1. e4 e5\n```\n", standalone=False)
    assert 'data-layout="side"' in info
    bad = render_mathmark("```chess\nlayout: left\nmoves: e4\n```\n", standalone=False)
    assert "chess-error" in bad and "layout must be one of bottom, side" in bad


def test_the_move_list_is_one_row_per_turn_and_a_black_start_keeps_its_column():
    html = render_mathmark(GAME, standalone=False)
    assert html.count('class="chess-turn"') == 3
    assert '<span class="chess-move-number">1.</span> <span class="chess-move">e4</span>' in html
    start = "rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq e3 0 1"
    black_first = render_mathmark(f"```chess\nfen: {start}\nmoves: e5\n```\n", standalone=False)
    assert "chess-gap" in black_first and "1...</span>" in black_first
    assert "chess-gap" not in html


def test_coordinates_are_drawn_inside_the_board_in_the_other_square_colour():
    svg = render_svg(Position.from_fen(START_FEN), theme="brown")
    assert 'viewBox="0 0 360 360"' in svg  # no margin around the squares any more
    assert svg.count('class="coord"') == 16
    assert 'fill="#f0d9b5" class="coord">a</text>' in svg  # a1 is dark, so its file label is light
    assert 'class="coord"' not in render_svg(Position.from_fen(START_FEN), coordinates=False)


def test_theme_chess_options_set_the_defaults_and_a_block_wins(tmp_path):
    theme = _theme(tmp_path, 'size = 300\nlayout = "side"\ncoordinates = false\nmovelist = false\n')
    html = render_mathmark(GAME, standalone=False, theme=theme)
    assert 'data-layout="side"' in html and "--chess-size:300px" in html
    assert 'class="coord"' not in html and 'class="chess-moves"' not in html
    block = render_mathmark(
        "```pgn\nsize: 200\nlayout: bottom\ncoordinates: true\nmovelist: true\n1. e4 e5\n```\n",
        standalone=False, theme=theme,
    )  # fmt: skip
    assert 'data-layout="bottom"' in block and "--chess-size:200px" in block
    assert 'class="coord"' in block and 'class="chess-moves"' in block
    # an explicit Python option wins over the theme
    from markdown_it import MarkdownIt

    md = MarkdownIt().use(chess_plugin, layout="bottom", size=250)
    out = md.render(GAME, {"mm_settings": {"theme": theme}})
    assert 'data-layout="bottom"' in out and "--chess-size:250px" in out


@pytest.mark.parametrize("standalone", [False, True])
def test_front_matter_theme_sets_chess_defaults(tmp_path, monkeypatch, standalone):
    from mathmark import themes

    path = _theme(
        tmp_path,
        'board = "purple"\nsize = 200\nviewer = false\nlayout = "side"\ncoordinates = false\n',
    )
    monkeypatch.setitem(themes.THEMES, "front-chess", themes.load_theme_file(path))
    source = "---\ntitle: A game\ntheme: front-chess\n---\n" + GAME
    page = render_mathmark(source, standalone=standalone)
    assert "--chess-size:200px" in page and 'data-layout="side"' in page
    assert 'class="coord"' not in page and "data-pgn=" not in page
    assert "#7d4a8d" in page  # the purple board's dark squares
    explicit = render_mathmark(source, standalone=standalone, theme="default")
    assert "--chess-size:360px" in explicit and 'data-layout="bottom"' in explicit
    assert 'class="coord"' in explicit and "data-pgn=" in explicit


def test_viewer_options_of_the_theme_reach_the_figure(tmp_path):
    theme = _theme(
        tmp_path,
        'piece_style = "alpha"\nnotation = "long"\nnotation_layout = "list"\nfigurine = "noto"\n'
        "show_result = true\nautoplay = 1500\nmoves_width = 260\n",
    )
    html = render_mathmark(GAME, standalone=False, theme=theme)
    for fragment in (  # data-options is a JSON object, HTML-escaped
        "&quot;piece_style&quot;:&quot;alpha&quot;", "&quot;notation&quot;:&quot;long&quot;",
        "&quot;notation_layout&quot;:&quot;list&quot;", "&quot;figurine&quot;:&quot;noto&quot;",
        "&quot;show_result&quot;:true", "&quot;autoplay&quot;:1500", "&quot;moves_width&quot;:260",
    ):  # fmt: skip
        assert fragment in html, fragment
    assert "--chess-side:260px" in html
    assert 'data-coordinates="true"' in html and 'data-movelist="true"' in html


@pytest.mark.parametrize(
    ("body", "message"),
    [
        ('layout = "left"', "layout 'left' is not one of bottom, side"),
        ("size = 50", "size must be a whole number from 150 to 600"),
        ('size = "big"', "size must be a whole number"),
        ('coordinates = "yes"', "coordinates must be true or false"),
        ('notation = "verbose"', "notation 'verbose' is not one of short, long"),
        ("autoplay = 10", "autoplay must be a whole number from 100 to 5000"),
        ('figurine = "gothic"', "figurine 'gothic' is not one of"),
        ('piece_style = "neon"', "piece_style 'neon' is not one of"),
        ("colour = 1", "has no key 'colour'"),
    ],
)
def test_bad_theme_chess_options_name_the_key(tmp_path, body, message):
    from mathmark import themes

    path = tmp_path / "bad.toml"
    path.write_text('extends = "default"\n[chess]\n' + body + "\n", encoding="utf-8")
    with pytest.raises(themes.ThemeError, match="bad.toml") as info:
        themes.load_theme_file(path)
    assert message in str(info.value)


def test_unknown_board_in_the_theme_is_reported_not_fatal(tmp_path):
    theme = _theme(tmp_path, 'board = "neon"')
    env: dict = {}
    html = render_mathmark(GAME, standalone=False, env=env, theme=theme)
    assert "chess-error" not in html  # falls back to the standard colours
    assert any(code == "chess-board" for code, _msg, _line in env.get("mm_warnings", []))
