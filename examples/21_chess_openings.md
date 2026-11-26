---
title: "Four Doors into the Middlegame"
subtitle: "Learn opening plans by asking what each move accomplishes"
lang: en
abstract: >
  Compare an open game, a queen-pawn structure, an asymmetric reply and a
  solid central challenge. Annotated teaching lines connect development,
  central influence and king safety to concrete board positions.
---

# Ask a question before choosing a move

An opening is a negotiation over central squares, piece activity and king
safety. The beginner principles discussed by NM Dane Mattson emphasize those
goals [@principles]; see [the lesson series](https://www.chess.com/article/view/learn-chess-opening-principles).
They are decision aids, not a promise that a move is tactically safe.

The lines below are **constructed teaching variations**, not historical games
or engine-verified recommendations. They illustrate legal moves and plans.
Pause after each move and identify what changed before stepping forward.

# Door one: the Italian Game

```pgn {#fig-italian}
caption: Italian Game - develop while preparing a central decision
[Event "Original teaching line"]
[White "Development"]
[Black "Development"]
[Result "*"]

1. e4 {Occupy the centre and release a bishop.} e5
2. Nf3 {Develop and attack e5.} Nc6
3. Bc4 {The bishop looks toward f7.} Bc5
4. c3 {Prepare d4; spend a tempo on a useful pawn move.} Nf6
5. d3 {Choose a quieter centre for this lesson.} d6
6. O-O {King safety before expanding.} O-O *
```

[[#fig-italian]] ends with both kings castled. White's `c3` can support a later
`d4`, but it also occupies the c3 square that a knight might otherwise use.
That small tradeoff is a useful reminder: a plan has a cost.

**Pause:** which undeveloped white pieces remain? The b1 knight and c1 bishop.
Try describing a useful square for each before calculating a sequence.

# Door two: the Queen's Gambit

```chess {#fig-queens}
caption: Queen's Gambit Declined - White challenges d5 with c4
moves: d4 d5 c4 e6 Nc3 Nf6
squares: d4 d5 c4
size: 330
```

White's c-pawn challenges Black's central d-pawn in [[#fig-queens]]. Black's
`e6` supports d5 and opens the dark-squared bishop's diagonal, while the
light-squared bishop must find a route around its own central pawns.

The word "gambit" is not an instruction to sacrifice material without analysis.
If Black captures on c4, White must consider development and recovery of the pawn
in the resulting position. Our chosen line declines that immediate capture.

# Door three: the Sicilian Defence

```chess {#fig-sicilian}
caption: Open Sicilian structure - different central pawn files
moves: e4 c5 Nf3 d6 d4 cxd4 Nxd4 Nf6 Nc3
orientation: black
squares: c5 d4 e4
size: 330
```

After the exchanges in [[#fig-sicilian]], Black's c-pawn and White's d-pawn
have disappeared. The asymmetry gives both players different files and central
resources. Black's e-pawn remains available for a later central decision.
The highlighted c5 square marks the origin of Black's pawn advance; it is now empty.

Do not infer that an asymmetric position is automatically a licence to attack.
First check development, king safety and the opponent's forcing moves.

# Door four: the Caro-Kann

```chess {#fig-caro}
caption: Advance Caro-Kann - a pawn chain and a bishop outside it
moves: e4 c6 d4 d5 e5 Bf5 Nf3 e6
squares: d4 e5 d5 e6
size: 330
```

White gains space with `e5`. Black develops the light-squared bishop before
playing `e6`, avoiding locking that bishop behind the new pawn chain.
The fixed centre in [[#fig-caro]] invites questions about pawn breaks and
piece routes rather than an immediate assumption of open tactical lines.

# Compare the questions

| Structure | Useful question |
| --- | --- |
| Italian | Is the centre ready to open while my pieces develop? |
| Queen's Gambit | What happens to d5 if the c-pawns exchange? |
| Sicilian | Which open or half-open file can each side use? |
| Caro-Kann | Where can I challenge the pawn chain? |

**A fifteen-minute study session:** choose one door, replay its line without
looking, explain every pawn move, then play a practice game from the final
position. Afterwards, review the first move where you could no longer explain
your plan. That is a useful place to study, even if the move was technically sound.

**Tactical checkpoint:** before any developing move, ask whether a piece is
attacked, whether the king is in check, and what checks, captures and threats
the opponent has. Opening principles never override a concrete threat.

::: bibtex
@misc{principles,
  author = {Chess.com},
  title = {Learn Chess Opening Principles},
  year = {2020},
  url = {https://www.chess.com/article/view/learn-chess-opening-principles}
}
:::
