---
title: "MathMark: Complete Multi-Plugin Scientific & Musical Document"
subtitle: "Example 11: Full Pipeline Across All 10 Plugins and 5 Output Formats"
authors:
  - name: "Ada Lovelace"
    affiliation: "Analytical Engine Lab"
  - name: "Hermann von Helmholtz"
    affiliation: "University of Berlin"
date: "2026-11-14"
bibliography: data/references.bib
abstract: "This document combines every MathMark plugin—file includes, YAML front matter, attributes, multi-dialect math translation, BibTeX & citations, academic containers, CSV tables, section wrapping, cross-references, and fretboard diagrams."
---

# Introduction {#sec-intro}

In [[#sec-intro]], we combine mathematical typography [@knuth1984; @lamport1994] with musical acoustics and harmonic analysis [@einstein1905].

!include data/snippet.md

## Harmonic Series and Equations {#sec-math}

The fundamental frequency of a vibrating string of length $L$, tension $T$, and linear density $\mu$ is given by [[#eq-string]]:

$$
f_1 = 1/(2 L) sqrt(T / mu)
$$ {#eq-string}

::: theorem #thm-overtones .highlight title="Equal Temperament Ratio"
In 12-tone equal temperament, the frequency ratio of $k$ semitones above reference pitch $f_0$ is $f(k) = f_0 \cdot 2^{k/12}$.
:::

## Fretboard Voicing & Benchmark Table {#sec-fretboard}

Figure [[#fig-am-barre]] illustrates an A minor barre chord at the 5th fret with root and chord intervals highlighted:

```fretboard {#fig-am-barre}
title: A Minor Barre (5th Fret)
root: A
frets: 5..8
chord: Am
shape: 577555
```

Table [[#tbl-perf]] summarizes the isolated plugin benchmarks loaded directly from `data/benchmarks.csv`:

![Plugin Benchmark Summary](data/benchmarks.csv){as=table #tbl-perf}
