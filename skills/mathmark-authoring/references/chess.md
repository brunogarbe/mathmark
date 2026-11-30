# Chess boards

A `chess` fence draws a position; a `pgn` fence draws a whole game with its move list. The board is
a static SVG in every format; in standalone HTML a block with moves also becomes an interactive
viewer (step through moves, comments and variations from the PGN) that works offline. The viewer is
GPL-3.0-or-later; `viewer: false` keeps a block static and free of it.

## A position from a FEN

<!-- check -->
````markdown
---
title: The Ruy Lopez
---

```chess {#fig-ruy}
caption: Ruy Lopez after 3. Bb5
fen: r1bqkbnr/pppp1ppp/2n5/1B2p3/4P3/5N2/PPPP1PPP/RNBQK2R b KQkq - 3 3
arrows: b5->c6
squares: e5
```

In [[#fig-ruy]] White pins the knight that defends the e5 pawn.
````

FEN = pieces rank 8 to rank 1, side to move, castling rights, en passant square, half-move clock,
move number. A wrong FEN is an error; copy the FEN of a known position or build it from `moves`.

## A position from moves

`moves:` plays SAN moves from the start position (or from `fen`):

<!-- check -->
````markdown
---
title: Italian Game
theme: tufte
---

```chess
caption: Italian Game, 3. Bc4
layout: side
moves: e4 e5 Nf3 Nc6 Bc4
```
````

Moves must be legal and unambiguous; `Nbd7` style disambiguation is required when two knights can
move to the same square. An illegal move is an error that names the move.

## A full game from PGN

<!-- check -->
````markdown
---
title: A Short Game
---

```pgn
[White "Paul Morphy"]
[Black "Duke of Brunswick and Count Isouard"]
[Event "Paris"]
[Result "1-0"]

1. e4 e5 2. Nf3 d6 3. d4 Bg4 4. dxe5 Bxf3 5. Qxf3 dxe5 6. Bc4 Nf6 7. Qb3 Qe7 8. Nc3 c6
9. Bg5 b5 10. Nxb5 cxb5 11. Bxb5+ Nbd7 12. O-O-O Rd8 13. Rxd7 Rxd7 14. Rd1 Qe6
15. Bxd7+ Nxd7 16. Qb8+ Nxb8 17. Rd8# 1-0
```
````

## Properties

| Property | Meaning |
| --- | --- |
| `fen` | position (`start` for the initial one) |
| `moves` | SAN moves played from `fen` or the start |
| `arrows` | `e2->e4 d2->d4` |
| `squares` | highlighted squares `e5 d5` |
| `orientation` | `white` (default) or `black` |
| `caption` | caption text; PGN games get one from the tags |
| `size` | board size in pixels, 150 to 600 |
| `theme` | board colours: `brown`, `blue`, `green`, `purple`, `ic`; the default theme uses `blue` |
| `coordinates` | `false` hides the file/rank labels inside the edge squares |
| `layout` | `bottom` puts moves under the board; `side` puts them in a column beside it |
| `movelist` | `false` hides the move list |
| `viewer` | `false` keeps a block a static SVG (default: interactive in HTML when it has moves) |

The board shows the final position unless `initialMove:` is given (`0` is the start). Use one fence
per diagram and do not invent games or positions: use known games, or `moves:` you have checked.

The page theme supplies the board's default size (360 px), colours, layout, coordinates, move list
and viewer setting. Select it with a front-matter name such as `theme: tufte`; a caller's
`--theme` / `theme=` takes precedence. This differs from `theme: green` inside a chess block,
which changes only that board's colours. Block properties override the theme and explicit plugin
defaults. A custom TOML path belongs in the CLI/Python call, never in front matter.

Shared presentation settings belong in the theme's `[chess]` table. Use `board` for colours;
`size`, `layout`, `coordinates`, `movelist` and `viewer` set block defaults. Theme-only options
include `moves_width` and the interactive viewer's `piece_style`, `notation`, `notation_layout`,
`figurine`, `show_result` and `autoplay`. Do not invent block properties for those options.
