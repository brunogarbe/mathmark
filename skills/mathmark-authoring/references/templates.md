# Document skeletons

Start from the skeleton closest to the request, keep what the topic needs and delete the rest. Each
one passes `mathmark check --strict`.

## Guitar lesson or summary

<!-- check -->
````markdown
---
title: Chords of the Key of C
subtitle: A one-page guitar summary
lang: en
abstract: >
  The three main chords of C major (C, F and G7) and how to move between them.
---

# Overview {#sec-overview}

In the key of C major the three most useful chords are C, F and G7. Together they cover most
beginner songs.

# The chords {#sec-chords}

```fretboard {#fig-c}
chord: C
root: C
shape: x32010
```

```fretboard {#fig-g7}
chord: G7
root: G
shape: 320001
```

```fretboard {#fig-f}
chord: F
root: F
shape: 133211
barre: 6..1 @1
```

[[#fig-c]] is the home chord, [[#fig-g7]] creates tension and [[#fig-f]] is the barre chord that
resolves it.

# Key points

- C, F and G7 contain only the notes of the C major scale.
- Move from [[#fig-c]] to [[#fig-g7]] by keeping the index finger on the first fret of string 1.
- Practise changing chords slowly, four beats each.
````

## Math note

<!-- check -->
````markdown
---
title: The Derivative in Five Minutes
subtitle: Definition, one rule and one example
lang: en
number-equations: true
---

# Definition {#sec-definition}

::: definition #def-derivative title="Derivative"
The derivative of $f$ at $x$ is the limit of the slope of secants:

$$
f'(x) = \lim_{h \to 0} \frac{f(x+h) - f(x)}{h}
$$ {#eq-derivative}
:::

# A rule {#sec-rule}

For $f(x) = x^n$, Equation [[#eq-derivative]] gives

$$
\frac{d}{dx} x^n = n x^{n-1}
$$ {#eq-power}

# Key points

- The derivative measures instantaneous rate of change ([[#def-derivative]]).
- [[#eq-power]] covers every polynomial term by term.
````

## Chess game review

<!-- check -->
````markdown
---
title: Reviewing a Miniature
lang: en
---

# The game {#sec-game}

```pgn {#fig-game}
[White "Paul Morphy"]
[Black "Duke of Brunswick and Count Isouard"]
[Result "1-0"]

1. e4 e5 2. Nf3 d6 3. d4 Bg4 4. dxe5 Bxf3 5. Qxf3 dxe5 6. Bc4 Nf6 7. Qb3 Qe7 1-0
```

# The critical position {#sec-critical}

After 7...Qe7 White has a forcing line. The position is shown in [[#fig-pos]].

```chess {#fig-pos}
caption: After 7...Qe7
moves: e4 e5 Nf3 d6 d4 Bg4 dxe5 Bxf3 Qxf3 dxe5 Bc4 Nf6 Qb3 Qe7
arrows: b3->b7 c4->f7
```

# Key points

- Develop pieces before attacking.
- Threats on b7 and f7 overloaded Black's defence in [[#fig-game]].
````

## Paper or book summary

<!-- check -->
````markdown
---
title: Summary of "On the Translation of Languages"
subtitle: Reading notes
lang: en
abstract: >
  A short summary of the main idea of the paper and why it matters for parser generators.
---

# Context {#sec-context}

The paper [@knuth65] studies which languages can be parsed from left to right with limited lookahead.

# Main result {#sec-result}

::: theorem #thm-lr title="LR(k) languages"
A language is LR(k) exactly when a deterministic pushdown automaton can parse it left to right with
$k$ symbols of lookahead.
:::

# Why it matters

[[#thm-lr]] is the basis of table-driven parser generators.

::: bibtex
@article{knuth65,
  author = {Knuth, Donald E.},
  title = {On the Translation of Languages from Left to Right},
  journal = {Information and Control},
  year = {1965}
}
:::
````

## Portuguese or other languages

Set `lang: pt` and write the text in that language. Extension syntax (`fretboard`, `chess`, `$...$`,
`::: theorem`) stays the same; only the prose, titles and captions change.
