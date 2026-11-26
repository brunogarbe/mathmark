---
title: "Plots in plain text"
subtitle: "Example 15: the `plot` fence"
abstract: "Function curves, data series, charts and surfaces written as a few lines of YAML-like text."
---

# Function curves

A `plot` block is a list of `name: value` lines. `type: function` draws one or more formulas; the
domain is the range of `x`. Formulas are read by MathMark (they are never run as code), so `2x`,
`sin(2x)`, `e^(-x/4)` and `pi` work as written. See [[#fig-parabola]] and [[#fig-damped]].

```plot {#fig-parabola}
type: function
expression: x^2
domain: [-3, 3]
caption: A quadratic function
```

Several curves in one plot, with labels and a dashed style for the envelope:

```plot {#fig-damped}
type: function
expressions:
  - {expression: "e^(-x/4) sin(2x)", label: damped, color: "#2563eb"}
  - {expression: "e^(-x/4)", label: envelope, style: dashed, color: "#dc2626"}
domain: [-2pi, 4pi]
xlabel: x
caption: A damped oscillation and its envelope
```

Parametric, polar and implicit curves:

```plot {#fig-lissajous}
type: parametric
x: sin(3t)
y: sin(2t)
domain: [0, 2pi]
caption: A Lissajous curve
```

```plot
type: polar
expression: 1 + 2 cos(theta)
domain: [0, 2pi]
caption: A limacon, r = 1 + 2 cos(theta)
```

```plot
type: implicit
expression: x^2 + y^2 = 1
domain: [-1.5, 1.5]
range: [-1.5, 1.5]
caption: The unit circle as an implicit curve
```

# Data series and charts

Inline data, or a CSV file next to the document with `file:`:

```plot {#fig-voltage}
type: line
data: {0: 0.0, 1: 1.9, 2: 3.1, 3: 4.2, 4: 4.8, 5: 5.1, 6: 5.0}
xlabel: time (s)
ylabel: voltage (V)
caption: A charging curve
```

```plot
type: scatter
file: data/measurements.csv
x: time
y: voltage
caption: Measurements read from a CSV file
```

```plot {#fig-sales}
type: bar
file: data/sales.csv
x: quarter
y: [north, south, west]
ylabel: sales (thousands)
caption: Sales by region
```

```plot
type: area
data: [[0, 1], [1, 3], [2, 2], [3, 5], [4, 4]]
caption: An area chart
```

```plot {#fig-pie}
type: pie
data: {Apples: 30, Pears: 20, Plums: 10, Figs: 5}
caption: A pie chart
```

# Surfaces

```plot {#fig-surface}
type: surface
expression: sin(sqrt(x^2 + y^2))
domain: [[-6, 6], [-6, 6]]
caption: A ripple, z = sin(sqrt(x^2 + y^2))
```

# Choosing the engine

The same block can be drawn by different engines; add `engine:` to the block, or set
`engines: {plot: vega-lite}` in the front matter, or pass `--engine plot=plotly` on the command
line. The default is `auto`: function-plot for formulas, Vega-Lite for charts and Plotly for
surfaces. `engine: svg` keeps the picture static.

```plot
type: function
expression: [sin(x), cos(x)]
domain: [-2pi, 2pi]
engine: plotly
caption: The same kind of plot, drawn by Plotly
```
