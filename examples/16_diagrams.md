---
title: "Native diagram and plot fences"
subtitle: "Example 16: each library's own language"
abstract: "Mermaid, Vega-Lite, Plotly, function-plot, JSXGraph, TikZ and Asymptote blocks written in the library's own syntax."
---

# Mermaid

````markdown
```mermaid {#fig-flow caption="A build pipeline"}
````

```mermaid {#fig-flow caption="A build pipeline"}
flowchart LR
  A[Markdown] --> B(Parse)
  B --> C{Format?}
  C -->|html| D[HTML page]
  C -->|latex| E[LaTeX file]
  C -->|typst| F[Typst file]
```

# Vega-Lite

The body is a Vega-Lite specification, in JSON or YAML. Data may be inline or a file next to the
document (`url: data/sales.csv`); remote URLs are blocked unless the input is trusted.

```vega-lite {#fig-vl caption="Sales by quarter (Vega-Lite)"}
data: {url: data/sales.csv}
mark: bar
encoding:
  x: {field: quarter, type: nominal, axis: {labelAngle: 0}}
  y: {field: north, type: quantitative, title: "north (thousands)"}
```

# Plotly

```plotly {#fig-plotly caption="Two traces (Plotly)"}
data:
  - {type: bar, x: [A, B, C], y: [3, 5, 2], name: first}
  - {type: scatter, mode: lines+markers, x: [A, B, C], y: [2, 4, 4], name: second}
layout: {title: Plotly figure, barmode: group}
```

A 3D trace selects the bundled 3D build automatically:

```plotly
data:
  - type: surface
    z: [[1, 2, 1], [2, 4, 2], [1, 2, 1]]
layout: {title: A small surface}
```

# function-plot

```function-plot {caption="Options of function-plot"}
width: 640
height: 360
xAxis: {domain: [-4, 4]}
yAxis: {domain: [-2, 10]}
data:
  - {fn: "x^2", derivative: {fn: "2x", updateOnMouseMove: true}}
  - {fn: "x + 2", color: "#16a34a"}
```

# JSXGraph

Elements are listed in order; `id` names an element so later ones can use it as `"@A"`.

```jsxgraph {caption="A triangle and a function (JSXGraph)"}
boundingbox: [-6, 5, 6, -4]
elements:
  - {type: point, id: A, args: [-3, -1], attrs: {name: A}}
  - {type: point, id: B, args: [3, -1], attrs: {name: B}}
  - {type: point, id: C, args: [0, 3], attrs: {name: C}}
  - {type: polygon, args: ["@A", "@B", "@C"]}
  - {type: functiongraph, args: ["sin(x)"], attrs: {strokeColor: "#dc2626"}}
```

# TikZ and Asymptote

HTML shows the source (or an SVG when `mathmark --render-external` can run LaTeX or `asy`); the
LaTeX output contains the code itself.

```tikz {caption="A TikZ figure" libraries=arrows.meta}
\begin{tikzpicture}
  \draw[-{Stealth}] (0,0) -- (3,0) node[right] {$x$};
  \draw[-{Stealth}] (0,0) -- (0,2) node[above] {$y$};
  \draw[thick, blue] (0,0) circle (1);
\end{tikzpicture}
```

```asy {caption="An Asymptote figure"}
size(120);
draw(unitcircle, blue);
draw((-1.2,0)--(1.2,0), arrow=Arrow);
label("$x$", (1.2,0), E);
```
