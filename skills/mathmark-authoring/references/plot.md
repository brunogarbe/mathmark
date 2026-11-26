# Plots and charts (`plot`)

A `plot` fence draws a function, data series, chart or surface from `name: value` lines (YAML). It becomes
an interactive figure in HTML (zoom and tooltips), a static SVG fallback, PGFPlots in LaTeX and an image in
Typst. Prefer it over ASCII art, tables of numbers meant to be graphed, or describing a curve in prose.

<!-- check -->
````markdown
---
title: Quadratics
---

```plot {#fig-parabola}
type: function
expression: x^2
domain: [-3, 3]
caption: A quadratic function
```

[[#fig-parabola]] opens upwards.
````

## Functions

| `type` | Properties |
| --- | --- |
| `function` | `expression` (one formula or a list), `domain: [a, b]` (default `[-10, 10]`), `range: [c, d]` |
| `parametric` | `x:` and `y:` in `t`, `domain` is the range of `t` (default `[0, 2pi]`) |
| `polar` | `expression:` r in `theta`, `domain` is the angle range |
| `implicit` | `expression: x^2 + y^2 = 1`, `domain` for x, `range` for y |

Formulas: `2x`, `x^2` (or `x²`), `sin(2x)`, `e^(-x/4)`, `|x|`, `pi`, `e`; functions `sin cos tan asin acos
atan sinh cosh tanh exp ln log sqrt abs floor ceil sign min max`. `log` is base 10, `ln` natural. Multiply
with `*` or by writing terms together, and always put parentheses on function arguments (`sin(x)`, never
`sin x`). Domains may use constants: `[-2pi, 2pi]`. Quote a formula that starts with a symbol:
`expression: "|x|"`.

<!-- check -->
````markdown
---
title: Curves
---

```plot {#fig-damped}
type: function
expressions:
  - {expression: "e^(-x/4) sin(2x)", label: damped, color: "#2563eb"}
  - {expression: "e^(-x/4)", label: envelope, style: dashed}
domain: [-2pi, 4pi]
caption: A damped oscillation
```

```plot
type: parametric
x: sin(3t)
y: sin(2t)
caption: A Lissajous curve
```
````

## Charts and surfaces

| `type` | Data |
| --- | --- |
| `line`, `scatter`, `area` | numbers, `[[x, y], ...]` pairs, or `{x: [...], y: [...]}` |
| `bar` | label to value, or `series:` for several (`stacked: true`, `horizontal: true`) |
| `pie` | label to value (`donut: true` for a ring) |
| `surface` | `expression:` in `x` and `y`, `domain: [[-3, 3], [-3, 3]]` |

<!-- check -->
````markdown
---
title: Charts
---

```plot {#fig-sales}
type: bar
series:
  - {name: north, data: {Q1: 12, Q2: 15, Q3: 14}}
  - {name: south, data: {Q1: 9, Q2: 10, Q3: 13}}
ylabel: sales
caption: Sales by quarter
```

```plot {#fig-share}
type: pie
data: {Apples: 30, Pears: 20, Plums: 10}
caption: Fruit share
```

```plot
type: surface
expression: sin(sqrt(x^2 + y^2))
domain: [[-6, 6], [-6, 6]]
caption: A ripple
```
````

A CSV next to the document works too: `file: data/sales.csv`, `x: quarter`, `y: [north, south]`. Only use files
that exist (check reports missing ones).

## Common properties

`caption` (under the figure), `title` (inside), `xlabel`, `ylabel`, `width`, `height`, `grid`, `legend`,
`colors: [red, "#2563eb"]`. `engine:` chooses the library (`function-plot`, `jsxgraph`, `plotly`,
`vega-lite`, `svg`); leave it out unless asked. Give the figure an id (`{#fig-...}`) when the text refers to
it. Do not invent data: use numbers from the source or the user, or say they are illustrative.
