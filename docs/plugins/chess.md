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
| `size` | both | Board size in pixels, 150-600 (default 360, from the theme). |
| `movable`, `drawable`, `variant: Chess960` | chess | Accepted for compatibility and ignored. |
| `theme` | both | `brown`, `blue`, `green`, `purple`, `ic`. *Extension.* The default comes from `board` in the `[chess]` section of the [theme file](../themes.md#a-theme-file) (`blue` in the bundled default theme); the layout sheet is its `css` (`chess.css`). |
| `coordinates` | both | Show file/rank labels (default `true`). *Extension.* |
| `caption` | both | Caption text; PGN games default to `White – Black, Event, Site, Date (Result)`. *Extension.* |
| `movelist` | both | Show the move list (default `true`). *Extension.* |
| `layout` | both | Where the moves go: `bottom` (under the board, default) or `side` (to its right, in a column that scrolls when the game is longer than the board). *Extension.* |
| `viewer` | both | `false` keeps the block a static SVG with no JavaScript (default `true`). *Extension.* |

PGN blocks take standard tags and movetext, and a `[FEN "..."]` tag sets the start position. Comments, variations and
NAGs are kept for the interactive viewer; the static SVG and move list show only the main line. Invalid FEN, illegal
or ambiguous moves and bad properties render a `chess-error` message (or raise `ChessError` with
`chess_plugin(md, strict=True)`). Only the main line is checked for legality; the viewer reads variations itself.

Plugin options: `chess_plugin(md, names=("chess", "pgn"), board_theme=None, size=None, coordinates=None,
move_list_default=None, main_player_name=None, strict=False, viewer=None, layout=None)`. `main_player_name` views
games from Black's side when the `Black` tag matches. `viewer=False` turns the interactive viewer off for the whole
document. An option left as `None` comes from the theme (next section); one you pass wins over the theme.

## Presentation: options of the theme

A board is a small card: the caption on top, the board, and the moves under it or beside it. The file and rank labels
sit inside the edge squares, in the colour of the other square. The defaults for every board of a document live in
the `[chess]` section of its [theme file](../themes.md#a-theme-file), so a theme can give all boards one look. A
property in a block (`size: 300`, `layout: side`, `theme: green`, ...) always wins over the theme.

The page theme is selected by `--theme` / `render_mathmark(..., theme=...)`, then by the document's
front-matter `theme:`, then by `default`. Front-matter selection also supplies chess defaults such as
`board`, `size`, `layout` and `viewer`. A front-matter `theme: tufte` selects the page theme; a
`theme: green` property inside a chess block selects only that board's colours. A theme file path is
accepted from the caller, not from front matter. Explicit `chess_plugin` options override the selected
theme's defaults; block properties take precedence over both. The plugin's core rule runs right after
`yaml_front_matter_plugin` (or after `block` when that plugin is not installed), so the front-matter theme is
known when the boards are built; a document with no `chess` or `pgn` fence is not touched.

```toml
[chess]
css = "chess.css"
board = "blue"              # board colours: brown, blue, green, purple, ic
size = 360                  # board width in pixels, 150 to 600
coordinates = true          # file and rank labels on the board
movelist = true             # show the moves of a game
layout = "bottom"           # "bottom" (moves under the board) or "side" (to its right)
moves_width = 220           # width of the move column in the "side" layout, in pixels
viewer = true               # boards with moves become interactive in HTML pages
# the next options only affect the interactive viewer
piece_style = "merida"      # merida, wikipedia, alpha, uscf, case, condal, maya, leipzig, beyer
notation = "short"          # "short" (Nf3) or "long" (Ng1-f3)
notation_layout = "auto"    # "inline", "list" (one pair per row) or "auto" (list at the side)
figurine = "none"           # piece symbols in the moves: none, alpha, merida, berlin, noto, cachess
show_result = false         # show the result (1-0, ...) after the last move
autoplay = 700              # milliseconds between moves when playing, 100 to 5000
```

| Option | Static board | Interactive viewer | Block property |
| --- | --- | --- | --- |
| `board` | yes | yes | `theme` |
| `size`, `coordinates`, `movelist`, `layout`, `viewer` | yes | yes | `size`, `coordinates`, `movelist`, `layout`, `viewer` |
| `moves_width` | yes | yes | |
| `piece_style`, `notation`, `notation_layout`, `figurine`, `show_result`, `autoplay` | | yes | |

The static board (also the fallback when scripts are off) uses the same card and layout, with one row per turn
(number, White, Black); the current move is highlighted. On screens narrower than 600 px the `side` layout puts the
moves under the board. Mistakes in the theme file are reported with the file and the key
(`my.toml: [chess] layout 'left' is not one of bottom, side`). Any option can be changed from your own theme file;
see [themes](../themes.md#create-a-new-theme).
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
  blocked or fails, the static board stays visible. The figure also carries `data-layout`, `data-coordinates`,
  `data-movelist` and a `data-options` JSON object with the viewer options of the theme.
- **`chess` blocks.** The PGN is built from `fen` and `moves`. `arrows` and `squares` become `[%cal]` and `[%csl]`
  comments on the position shown (`initialMove`), so they appear when the viewer is on that ply.
- **Blocks with no moves** (a single position) stay static; there is nothing to step through.
- **Themes.** `brown`, `blue` and `green` map to the viewer's themes of the same name, `purple` to `zeit` and `ic`
  to `falken`. The piece style is `piece_style` in the theme (default `merida`).
- **Files.** With the default inline CSS the two scripts (about 1 MB) are embedded in the page, only when it has a
  viewer board. With linked CSS (`-o file.html`, `--link-css`) the page links `js/pgn-viewer.js` and
  `js/chess-viewer.js`, and the CLI copies them, with the licence files, to a `js/` folder beside the output next to
  `css/`; keep that folder when you move the page. Fragments (`--fragment`) include no script: add both scripts
  yourself.
- **Licence.** PGN Viewer is **GPL-3.0-or-later**. A page that embeds it shows a credit line and carries a comment
  naming the library, and distributing such a page means distributing the library under the GPL. See
  [THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md). To publish with no third-party code, set `viewer: false`
  per block or `viewer=False` on the plugin.
- **`chess.css`.** The layout sheet of the extension (listed in the `[chess]` section of every theme) styles the
  card, the static board and the viewer's board, buttons and move list with the page colours, so it follows light
  and dark mode (the viewer's own stylesheet sets black text). Its board rules apply only to the static board
  (`figure.chess > svg.chess-svg`), because the viewer draws its own SVG layers inside the figure. Custom
  stylesheets that style `figure.chess svg` will also hit those layers, so use `svg.chess-svg`.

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
