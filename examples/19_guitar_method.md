---
title: "One Chord, Five Notes, a Musical Conversation"
subtitle: "A twenty-minute guitar method in A minor"
lang: en
abstract: >
  Build a short practice session around an open chord, a pentatonic pattern,
  rhythm, phrasing and listening. Each exercise has a concrete success criterion,
  so a diagram becomes something to hear rather than a shape to memorize.
---

# Prepare the instrument and the pulse

Use standard tuning: strings 6 to 1 are E, A, D, G, B, E. On these diagrams string
1 is the highest-pitched string. Chord shapes run in the opposite reading order:
the first character describes string 6; `x` means mute and `0` means open.

The minor pentatonic scale is a useful starting vocabulary; JustinGuitar provides
a [structured module](https://www.justinguitar.com/modules/minor-pentatonic-scale)
for studying it [@justin]. The session below is an original practice plan, not a
transcription of that course. Stop and reset if your hand becomes tense.

Tap four even beats before touching a string. At a suggested starting tempo of
60 beats per minute, each beat lasts one second. Tempo is adjustable; clean,
relaxed repetitions are the goal.

# Minutes 0–5: make a chord ring

```fretboard {#fig-am}
title: Open A minor - listen for A, C and E
root: A
chord: Am
shape: x02210
orientation: vertical
```

In [[#fig-am]], place the fingers close behind the frets without touching
neighbouring strings. Strum from string 5. Pluck each intended string individually:
can you hear five clear notes? A muted low E is intentional; a muted high E is
something to investigate.

Now alternate with C major:

```fretboard {#fig-c}
title: Open C major - keep the first finger near the B string
root: C
chord: C
shape: x32010
orientation: vertical
```

| Round | Task | Success criterion |
| --- | --- | --- |
| 1 | Four beats of Am, four of C | No pause in the tapping foot |
| 2 | Two beats per chord | Both changes happen on the beat |
| 3 | One strum, then listen | Notes sustain without excess pressure |

Changing chord sooner is less useful than arriving together with the pulse.
If two beats is too fast, return to four.

# Minutes 5–10: learn a route, then find a home

The following original fingering specifies the notes A, C, D, E and G across a
familiar four-fret region. The interval labels are R, b3, 4, 5 and b7.

```fretboard {#fig-pent}
title: A minor pentatonic - first position
root: A
frets: 5..8
notes: 6@5 6@8 5@5 5@7 4@5 4@7 3@5 3@7 2@5 2@8 1@5 1@8
background: 1..6 @5..8 color=y opacity=0.12
```

Play from the lowest A upwards, then return. Use one note per beat and alternate
down/up picking if comfortable. Next, play only the A roots in [[#fig-pent]].
Being able to stop on a root is more useful than being able to race through a box.

::: example title="A four-note question"
Play A–C–D–E on strings 6 and 5: 6@5, 6@8, 5@5, 5@7. Rest for four beats.
Answer E–D–C–A, then rest again. These are original exercises, not a song excerpt.
:::

# Minutes 10–15: give the notes a rhythm

Keep the same four notes but change their durations. Count `1 & 2 & 3 & 4 &`.
Play A on 1, C on the & after 2, D on 3 and E on 4. Do not fill every silence.
Record one pass and listen for whether the pauses remain in time.

```mermaid {#fig-practice caption="A small feedback loop for deliberate practice"}
flowchart LR
  A[Play one phrase] --> B[Listen to the recording]
  B --> C[Choose one change]
  C --> D[Repeat at a manageable tempo]
  D --> A
```

[[#fig-practice]] keeps the session focused: fix either timing, tone or the chord
change in a pass, instead of trying to repair everything at once.

# Minutes 15–20: connect sound to a number

For an ideal equal-tempered fretted instrument, moving up $n$ semitones multiplies
frequency by $2^{n/12}$. For our mathematical illustration, take an A at 440 Hz:

$$
f(n)=440\,2^{n/12}.
$$ {#eq-frequency}

```plot {#fig-frequency}
type: function
expression: 440*2^(x/12)
domain: [0, 12]
xlabel: Semitones above A
ylabel: Frequency (Hz)
caption: An ideal octave doubles frequency from 440 to 880 Hz
```

Fractional semitones in [[#fig-frequency]] interpolate the mathematical curve;
the guitar's ordinary frets select integer positions. This calculation explains
an octave relationship, not a requirement that every guitar note be tuned to
440 Hz. Different A notes occupy different octaves.

**Checkpoint:** play an A, find an A one octave higher, and sing the interval.
Finish with a two-bar question and a two-bar answer over Am. Save the recording;
tomorrow compare steadiness before comparing speed.

::: bibtex
@misc{justin,
  author = {JustinGuitar},
  title = {Minor Pentatonic Scale},
  year = {n.d.},
  url = {https://www.justinguitar.com/modules/minor-pentatonic-scale}
}
:::
