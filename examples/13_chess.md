# Chess diagrams

Boards are drawn from fenced blocks, in the style of the *Chess Viewer* VS Code extension. A `chess`
block shows a position; arrows and highlighted squares mark ideas.

```chess
fen: r1bqkbnr/pppp1ppp/2n5/1B2p3/4P3/5N2/PPPP1PPP/RNBQK2R w KQkq - 0 1
arrows: f3->e5 b5->c6
squares: g5 f7
```

## Playing moves

`moves` plays a line from the starting position (or from `fen`) and shows the result, with the last move
shaded and the move list underneath. `initialMove` picks another point in the line.

```chess
moves: e4 e5 Nf3 Nc6 Bb5 a6 Ba4 Nf6 O-O Be7
theme: green
```

```chess
fen: r1bqkbnr/1ppp1ppp/p1n5/1B2p3/4P3/5N2/PPPP1PPP/RNBQK2R w KQkq - 0 4
moves: Ba4 Nf6 O-O b5 Bb3 Be7 Re1 d6
initialMove: 3
size: 240
orientation: black
```

## Games from PGN

A `pgn` block takes standard tags and movetext. The board shows the final position and the caption is
built from the tags.

```pgn
[Event "Casual game"]
[Site "Paris"]
[Date "1858.??.??"]
[White "Paul Morphy"]
[Black "Duke of Brunswick"]
[Result "1-0"]

1. e4 e5 2. Nf3 d6 3. d4 Bg4 $6 {This is a weak move already.} 4. dxe5 Bxf3
5. Qxf3 dxe5 6. Bc4 Nf6 7. Qb3 Qe7 8. Nc3 c6 9. Bg5 b5 10. Nxb5 cxb5
11. Bxb5+ Nbd7 12. O-O-O Rd8 13. Rxd7 Rxd7 14. Rd1 Qe6 15. Bxd7+ Nxd7
16. Qb8+ Nxb8 17. Rd8# 1-0
```

## Annotated games

In a standalone HTML page, a game with moves becomes an interactive board that works offline: step through
the moves with the buttons or the arrow keys, click a move to jump to it, or press play. Comments, variations
and NAGs in the PGN show up in the move list, and `[%cal]` / `[%csl]` comments in a comment draw arrows and
highlighted squares on that position. Open this page in a browser to try it; the static board and move list
above are what other formats show (the main line only).

```pgn {#fig-opera}
[Event "Opera Game"]
[Site "Paris"]
[Date "1858.??.??"]
[White "Paul Morphy"]
[Black "Duke of Brunswick and Count Isouard"]
[Result "1-0"]

1. e4 e5 2. Nf3 d6 3. d4 Bg4 $6 {Pins the knight but leaves the centre to White.
Better is 3...exd4.} (3... exd4 4. Nxd4 Nf6 5. Nc3 {Normal development.})
4. dxe5 Bxf3 5. Qxf3 dxe5 6. Bc4 {[%cal Gc4f7][%csl Rf7] Aims at the weak f7 square.}
6... Nf6 7. Qb3 {Attacks f7 and b7 at once.} Qe7 8. Nc3 c6 9. Bg5 {Pinning the knight
to the queen.} b5 $2 10. Nxb5 $1 {A sacrifice that opens the b-file and the e-file.}
cxb5 11. Bxb5+ Nbd7 12. O-O-O Rd8 13. Rxd7 Rxd7 14. Rd1 Qe6 15. Bxd7+ Nxd7
16. Qb8+ {[%csl Gd8] A queen sacrifice that clears d8 for the rook.} Nxb8 17. Rd8# {Checkmate.} 1-0
```

The same viewer steps through `chess` blocks that use `moves`, with `initialMove` choosing where it opens.

Invalid blocks render an error message instead of a board:

```chess
fen: not a fen
```
