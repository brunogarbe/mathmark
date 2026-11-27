---
title: Guitar tablature with alphaTab
---

# Include a Guitar Pro file

This is an original four-measure score included with MathMark. Select a track,
press Play to hear synthesized guitar, or change the playback speed. Drag a
selection on the notation and enable Loop selection to practice that range.

```tab {#gp-score}
src: data/media/practice.gp
poster: data/media/score.png
tracks: [1]
notation: score-tab
playback: synth
caption: Guitar Pro file, standard notation and tablature
```

The supplied score poster is also available in LaTeX/Typst output and before
the interactive renderer starts.

# Write notation in a fence

The body is alphaTex. `0.6` means fret zero on string six; `:4` sets quarter
notes and `|` separates measures. MathMark options stay in the fence header.

```alphatex {#inline-riff caption="Two measures of tablature" notation=tab layout=horizontal}
\title "Low E exercise"
\tempo 120
.
:4 0.6 3.6 5.6 3.6 |
   0.6 3.6 6.6 5.6
```

# Include an alphaTex file

```tab {#text-score}
src: data/media/practice.atex
notation: tab
playback: off
caption: Notation loaded from a plain-text alphaTex file
```

# Use the compact form

![The same Guitar Pro score](data/media/practice.gp){as=tab notation=tab playback=off #compact-score}

[[#gp-score]], [[#inline-riff]], [[#text-score]] and [[#compact-score]] all use
alphaTab. Ordinary `!include` continues to insert Markdown chapters.
