# Example 10: Fretboard Markdown (`fretboard_plugin`)

See the [language reference](../docs/plugins/fretboard.md) for the complete
syntax, parser options and Python API. This document includes legacy shorthand
alongside matrices, polygon backgrounds, named shapes and harmonic layers.

Render the complete document with:

```bash
uv run mathmark examples/10_fretboard.md -o output/10_fretboard.html
```

## 1. Scale with Compatible Per-String Fret Lists

```fretboard
title: A Minor Pentatonic (5th Position)
e: 5 8
B: 5 8
G: 5 7
D: 5 7
A: 5 7
E: 5 8
```

## 2. Root Intervals and Multi-Digit Frets

Numeric `chord` declarations remain supported. New diagrams may use a symbolic
`chord` name together with `shape`, as shown below.

```fretboard
title: A Minor Barre (5th Fret)
root: A
frets: 5..8
chord: 577555
```

```fretboard
title: High A Minor (12th Position)
root: A
frets: 12..15
chord: x 12 14 14 13 12
```

## 3. Compatible Barres, Explicit Dots and Fence Options

```fretboard
title: F Major Barre
barre: 1 6-1
dots: 5:3:5 4:3:R 3:2:3
```

```fretboard title="Ukulele G7 (4-String)"
chord: 0212
```

## 4. Fretboard Markdown Matrix and Polygon Backgrounds

Rows always run from string 1 (high E) to string 6 (low E). The inclusive
range `3..10` gives eight columns. Repeated `background` commands retain
their declaration order, beneath the grid and notes.

```fretboard
title: A Minor Pentatonic across Frets 3-10
root: A
harmony: minor-pentatonic
frets: 3..10
orientation: horizontal

notes:
    [ -  -  R  -  - b3  -  4 ]
    [ -  -  5  -  - b7  -  R ]
    [ -  - b3  -  4  -  5  - ]
    [ -  - b7  -  R  -  -  - ]
    [b3  -  4  -  5  -  -  - ]
    [b7  -  R  -  -  -  -  - ]

colors:
    R: r
    b3: y
    4: g
    5: b
    b7: m
    background: b

background-opacity: 0.35
background: 1..2 @5..8 color=y opacity=0.2
background: 5..6 @3..5
background: 3..5 @5..7
background: 3@7 2@8 1@8 1@10 2@10 3@9
```

## 5. A Named Chord and Vertical Rendering

`shape` runs from the lowest string to the highest; `x` mutes and `0` opens a
string. The chord name supplies the caption. Orientation changes the drawing
while preserving all source coordinates.

```fretboard
chord: Am
shape: x02210
orientation: vertical
```

## 6. Harmonic Overlays and Arrows

Each layer has its own root and default color. Set `visible: false` to hide
all annotations belonging to a layer, including its backgrounds.

```fretboard
title: A major — I and IV
root: A
frets: 5..8

layers:
    I:
        root: A
        harmony: major
        color: b
        notes: 4@7 3@6 2@5
        background: 4@7 3@6 2@5 2@7 color=b
    IV:
        root: D
        harmony: major
        color: g
        notes: 4@7 3@7 2@7
        background: 4..2 @6..7 color=g

arrows:
    6@5 > 6@8 color=r width=4
```

Arrows stop at the edge of the note circles they connect, so the head stays
visible when notes sit at both ends:

```fretboard
title: Slide from the root to the b3
root: A
frets: 5..8
notes: 6@5:R 6@8:b3
arrows: 6@5 > 6@8 color=r width=4
```

## 7. Relative Coordinates and a Pentatonic Position

Relative fret 1 maps to the start of the absolute viewport (fret 5 here).
Matrix columns continue to map directly to that viewport in either mode.

```fretboard
title: A minor pentatonic — relative coordinates
root: A
harmony: minor-pentatonic
frets: 5..8
fret-mode: relative
notes: 6@1:R 6@4:b3 5@1:4 5@3:5 4@1:b7 4@3:R
background: 4..6 @1..3 color=b
```

## 8. Fretboards Side by Side

Use an attributes-only paragraph after each fence to place diagrams beside each other
in HTML. `display:inline-block` keeps each figure together and allows the pair
to wrap on narrower screens. No special fretboard layout command is needed.
Other output formats retain the diagrams in source order.

```fretboard {#fig-c-side}
title: C major
chord: C
root: C
shape: x32010
frets: 1..4
orientation: vertical
```

{style="display:inline-block;vertical-align:top;margin:1rem"}

```fretboard {#fig-g-side}
title: G major
chord: G
root: G
shape: 320003
frets: 1..4
orientation: vertical
```

{style="display:inline-block;vertical-align:top;margin:1rem"}

Compare the open-position voicings in [[#fig-c-side]] and [[#fig-g-side]].
Both use standard tuning and the same visible fret range.

## 9. From a Major Chord to a Seventh Chord

Here, “seventh chord” means a **dominant seventh**: A major contains A, C# and
E (R, 3, 5), while A7 adds G (b7). A major seventh chord, Amaj7, would instead
add G# (7).

In this single diagram, the thick purple arrow shows the note on string 4 moving from
fret 7 (A, R) to fret 5 (G, b7). Keep the other notes unchanged. The green
label marks the destination. Both positions are shown to explain the movement;
they are alternatives, not notes to play together.

```fretboard {#fig-a-to-a7}
title: A major to A7 — R to b7
chord: A
root: A
shape: 577655
frets: 5..8
orientation: horizontal
barre: 6..1 @5
notes: 4@5:b7
colors:
    b7: g
arrows:
    4@7 > 4@5 color=purple width=4
```

The movement in [[#fig-a-to-a7]] changes the shape from `577655` (A) to
`575655` (A7), replacing one doubled root with the minor seventh. A remains on
strings 6 and 1, so the chord retains its root while gaining the seventh.
Shapes are written from low string to high string; the fourth-string digit
is the third digit in these shapes.

## 10. Horizontal Fretboards Side by Side

These are the same C major and G major voicings as in section 8, rendered
horizontally. Each figure uses 45% of the available width so the wider diagrams
fit beside each other in HTML. The SVGs scale to fit their figures.

```fretboard {#fig-c-horizontal-side}
title: C major — horizontal
chord: C
root: C
shape: x32010
frets: 1..4
orientation: horizontal
```

{style="display:inline-block;vertical-align:top;width:45%;margin:1%"}

```fretboard {#fig-g-horizontal-side}
title: G major — horizontal
chord: G
root: G
shape: 320003
frets: 1..4
orientation: horizontal
```

{style="display:inline-block;vertical-align:top;width:45%;margin:1%"}

Compare [[#fig-c-horizontal-side]] and [[#fig-g-horizontal-side]]: string 1
remains at the top, and fret numbers increase from left to right. Only the
rendering orientation changes; the fingerings and interval labels stay the same.
