# `chess_plugin`

`chess_plugin` (`mathmark.plugins.chess`) draws chess boards from fenced blocks, following the syntax of the
[Chess Viewer](https://github.com/eronnen/vscode-markdown-chess) VS Code extension. Every board is rendered at parse
time to a static SVG by a small built-in rules engine, so the plugin itself has no dependencies and works in every
output format. In standalone HTML, a block that has moves is also upgraded in the browser to an interactive board
(see [Interactive viewer](#interactive-viewer)); the SVG stays in the page as the fallback.

````markdown
```chess
fen: r1bqkbnr/pppp1ppp/2n5/1B2p3/4P3/5N2/PPPP1PPP/RNBQK2R w KQkq - 0 1
arrows: f3->e5 b5->c6
squares: g5 f7
```

```chess
moves: e4 e5 Nf3 Nc6 Bb5 a6
orientation: black
```

```pgn
[White "Paul Morphy"]
[Black "Duke of Brunswick"]
[Result "1-0"]

1. e4 e5 2. Nf3 d6 3. d4 Bg4 {a weak move} 4. dxe5 Bxf3 5. Qxf3 dxe5 1-0
```
````

Properties go one per line as `name: value` at the top of the block (names are case-insensitive; they can also be
given in the info string: ```` ```chess size=300 theme=blue {#id .class} ````). Properties in the block win.
Options also work inside braces without an ID or class, such as
```` ```chess {caption="Position #1"} ````. `#` and `.` inside quoted captions are literal text.

| Property | Blocks | Meaning |
| --- | --- | --- |
| `fen` | chess | Position (`start` is the initial position). An empty block shows an empty board. |
| `moves` | chess | SAN (or UCI) moves played from `fen`, or from the initial position when `fen` is omitted. |
| `arrows` | chess | `e2->e4 d2->d4` |
| `squares` | chess | Highlighted squares: `e5 d5` |
| `lastMove` | chess | Shade two squares as the last move (`e2 e4`); automatic when `moves` is used. |
| `initialMove` | both | Ply to show: `0` = start, `-1` = last (**default `-1`**). Also where the interactive viewer opens. |
| `orientation` | both | `white` (default) or `black`. |
| `size` | both | Board size in pixels, 150-600 (default 280). |
| `movable`, `drawable`, `variant: Chess960` | chess | Accepted for compatibility and ignored. |
| `theme` | both | `brown` (default), `blue`, `green`, `purple`, `ic`. *Extension.* The default comes from `board` in the `[chess]` section of the [theme file](../themes.md#a-theme-file); the layout sheet is its `css` (`chess.css`). |
| `coordinates` | both | Show file/rank labels (default `true`). *Extension.* |
| `caption` | both | Caption text; PGN games default to `White – Black, Event, Site, Date (Result)`. *Extension.* |
| `movelist` | both | Show the static move list under the board (default `true`). *Extension.* |
| `viewer` | both | `false` keeps the block a static SVG with no JavaScript (default `true`). *Extension.* |

PGN blocks take standard tags and movetext, and a `[FEN "..."]` tag sets the start position. Comments, variations and
NAGs are kept for the interactive viewer; the static SVG and move list show only the main line. Invalid FEN, illegal
or ambiguous moves and bad properties render a `chess-error` message (or raise `ChessError` with
`chess_plugin(md, strict=True)`). Only the main line is checked for legality; the viewer reads variations itself.

Plugin options: `chess_plugin(md, names=("chess", "pgn"), board_theme=None, size=280, coordinates=True,
move_list_default=True, main_player_name=None, strict=False, viewer=True)`. `main_player_name` views games from
Black's side when the `Black` tag matches. `viewer=False` turns the interactive viewer off for the whole document.
The Python API exposes `parse_chess`, `parse_pgn`, `Position` (FEN, legal moves, SAN), `render_svg` and
`render_ascii`.

## Interactive viewer

In standalone HTML, a `chess` or `pgn` block with at least one move becomes an interactive board: buttons and
keyboard to step through the moves, click a move to jump to it, autoplay, and the comments and variations of a
PGN. It uses the bundled [PGN Viewer](https://github.com/mliebelt/pgn-viewer) by mliebelt (`@mliebelt/pgn-viewer`
1.6.11) and **needs no internet connection**: the script, the pieces and the board images are all in the bundle.

````markdown
```pgn
1. e4 e5 2. Nf3 {Develops with a threat} Nc6 (2... d6 3. d4) 3. Bb5 *
```

```chess
moves: e4 e5 Nf3 Nc6 Bb5
arrows: b5->c6
squares: e5
initialMove: 3
```
````

- **How it is wired.** Each figure carries the game as `data-pgn` (plus `data-ply`, `data-theme`, `data-orientation`
  and `data-size`). A small script, `chess-viewer.js`, runs after `pgn-viewer.js`, creates a board for every
  `figure.chess[data-pgn]` and hides the static SVG and move list only once it has started. If the script is
  blocked or fails, the static board stays visible.
- **`chess` blocks.** The PGN is built from `fen` and `moves`. `arrows` and `squares` become `[%cal]` and `[%csl]`
  comments on the position shown (`initialMove`), so they appear when the viewer is on that ply.
- **Blocks with no moves** (a single position) stay static; there is nothing to step through.
- **Themes.** `brown`, `blue` and `green` map to the viewer's themes of the same name, `purple` to `zeit` and `ic`
  to `falken`. The piece style is fixed (`merida`).
- **Files.** With the default inline CSS the two scripts (about 1 MB) are embedded in the page, only when it has a
  viewer board. With linked CSS (`-o file.html`, `--link-css`) the page links `js/pgn-viewer.js` and
  `js/chess-viewer.js`, and the CLI copies them, with the licence files, to a `js/` folder beside the output next to
  `css/`; keep that folder when you move the page. Fragments (`--fragment`) include no script: add both scripts
  yourself.
- **Licence.** PGN Viewer is **GPL-3.0-or-later**. A page that embeds it shows a credit line and carries a comment
  naming the library, and distributing such a page means distributing the library under the GPL. See
  [THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md). To publish with no third-party code, set `viewer: false`
  per block or `viewer=False` on the plugin.
- **`default.css`.** The white background rule now applies only to the static board (`figure.chess > svg.chess-svg`),
  because the viewer draws its own SVG layers inside the figure. Custom stylesheets that style `figure.chess svg`
  will also hit those layers, so use `svg.chess-svg`.

| Output | Rendering |
| --- | --- |
| HTML | `<figure class="chess">` with the SVG, caption and move list (current ply in bold); in standalone pages the interactive viewer replaces the SVG and list. |
| LaTeX | `\chessboard[setfen={...}]` from the `chessboard` package (added to the preamble), plus the move list. |
| Typst / plain text | ASCII diagram plus the move list. |
| Markdown | The original fenced block, unchanged. |

Differences from the VS Code extension: pieces cannot be dragged or moved (the viewer only plays the recorded game),
the static fallback and the LaTeX, Typst and plain-text boards draw Unicode glyphs or ASCII rather than lichess piece
sets, static arrows are always straight, and Chess960 castling is not supported.

Example: [`examples/13_chess.md`](../../examples/13_chess.md). Module: `mathmark.plugins.chess`.
