# Fretboard diagrams (guitar, bass, ukulele)

A `fretboard` fence draws a chord, scale, arpeggio or pattern as an SVG diagram. Chord and scale
**names are only captions**: the diagram shows exactly the positions you write, so they must be right.

## Strings and frets

Standard six-string guitar. **String 1 is the highest (thin e), string 6 the lowest (thick E).**

| String | 6 | 5 | 4 | 3 | 2 | 1 |
| --- | --- | --- | --- | --- | --- | --- |
| Open note | E | A | D | G | B | e |

The note at fret *f* is the open note raised by *f* semitones. Frets start at 1; the open string is `0`
and exists only inside `shape`.

## Chord with `shape`

`chord:` is the caption (and title). `shape:` lists the fret for each string **from string 6 to
string 1**: a number is a fret, `0` an open string, `x` a muted string. Use spaces when a fret has two
digits: `shape: x 12 14 14 13 12`.

<!-- check -->
````markdown
---
title: Two open chords
---

```fretboard {#fig-am}
chord: Am
root: A
shape: x02210
```

```fretboard {#fig-c}
chord: C
root: C
shape: x32010
```

Compare [[#fig-am]] and [[#fig-c]].
````

With `root:` set, every note is labelled with its interval from the root (`R`, `b3`, `3`, `5`, `b7`...)
and the root is drawn in red. **Always set `root:`**: if a label looks wrong for the chord, a fret is wrong.

## Verified chord shapes

Shapes below (string 6 to string 1) are checked by the test suite; use them as they are. "Tones" are
the intervals the diagram must show.

| Chord | Root | Shape | Tones |
| --- | --- | --- | --- |
| Am | A | x02210 | R b3 5 |
| C | C | x32010 | R 3 5 |
| G | G | 320003 | R 3 5 |
| Em | E | 022000 | R b3 5 |
| E | E | 022100 | R 3 5 |
| A | A | x02220 | R 3 5 |
| D | D | xx0232 | R 3 5 |
| Dm | D | xx0231 | R b3 5 |
| F | F | 133211 | R 3 5 |
| Bm | B | x24432 | R b3 5 |
| G7 | G | 320001 | R 3 5 b7 |
| C7 | C | x32310 | R 3 b7 |
| D7 | D | xx0212 | R 3 5 b7 |
| E7 | E | 020100 | R 3 5 b7 |
| A7 | A | x02020 | R 3 5 b7 |
| B7 | B | x21202 | R 3 5 b7 |
| Cmaj7 | C | x32000 | R 3 5 7 |
| Am7 | A | x02010 | R b3 5 b7 |
| Em7 | E | 022030 | R b3 5 b7 |

Barre chords: add `barre: 6..1 @1` (strings 6 to 1 at fret 1) and keep the fingered notes in `shape`
(`133211` already includes the barre notes).

## Scales, arpeggios and patterns with `notes`

`notes:` takes positions `string@fret` with an optional `:label`; labels are calculated from `root`
when omitted. Give a `frets:` range that contains every note (5 to 8 means four columns).

<!-- check -->
````markdown
---
title: A minor pentatonic, position 1
---

```fretboard {#fig-pent}
title: A minor pentatonic
root: A
frets: 5..8
notes: 6@5 6@8 5@5 5@7 4@5 4@7 3@5 3@7 2@5 2@8 1@5 1@8
background: 1..6 @5..8 color=y opacity=0.15
```

The pattern in [[#fig-pent]] contains the root, minor third, fourth, fifth and minor seventh.
````

Interval formulas (semitones above the root) to derive a scale yourself, then check the labels:

| Scale | Intervals |
| --- | --- |
| Major | R 2 3 4 5 6 7 |
| Natural minor | R 2 b3 4 5 b6 b7 |
| Major pentatonic | R 2 3 5 6 |
| Minor pentatonic | R b3 4 5 b7 |
| Blues | R b3 4 b5 5 b7 |
| Major triad / arpeggio | R 3 5 |
| Minor triad / arpeggio | R b3 5 |
| Dominant 7th | R 3 5 b7 |

Labels are only calculated for standard six-string tuning. Other instruments need explicit labels
(`4@3:R`). A shape with four positions, such as `shape: 0212`, makes a four-string diagram
(ukulele); the number of strings follows the shape.

## Other useful properties

| Property | Meaning |
| --- | --- |
| `title:` | caption; defaults to the chord name |
| `frets: 5..8` | visible frets (inclusive); highest allowed fret is 48; automatic when omitted |
| `orientation: vertical` | chord-chart look; default is horizontal |
| `barre: 6..1 @5` | barre from string 6 to 1 at fret 5 |
| `background: 1..6 @5..8 color=y opacity=0.2` | highlight region (also polygon `1@5 1@8 2@8 2@5`) |
| `arrows: 6@5 > 6@8 color=r` | movement between two positions |
| `colors:` | indented `R: r`, `b3: y`; colors `r y g b m c k w` or `#RRGGBB` |
| `layers:` | several overlays (for example the I and IV chords) with their own `root` and `color` |

Notes outside the `frets:` range are not drawn and `mathmark check` warns about them.

## Common mistakes

- Strings counted from the bottom: string 1 is the **high** e, so a low-E note is `6@...`.
- Using fret `0` in `notes` (error): open strings belong in `shape`, or use `open: 1 5`.
- A `shape` with the wrong number of positions for the strings (six for guitar).
- Two-digit frets in `shape` without spaces (`x 10 12 12 11 10`).
- A `frets:` range that does not contain the notes (empty or cropped diagram).
- Putting several diagrams in one fence: use one fence per diagram.
- Writing the chord as ASCII art in the text instead of a diagram.
