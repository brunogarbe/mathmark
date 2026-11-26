# Diagrams, native plots and 3D models

Geographic maps use `map` fences. Prefer a local Leaflet map with named latitude/longitude
coordinates, markers or `geojson: data/area.geojson`. Basemap tiles are optional and separate;
no basemap is fetched by default. Google Embed uses `engine: google-embed` with `query:`
and an externally configured browser key. See [the map reference](../../../docs/plugins/map.md).

A YouTube video uses a `video` fence (YouTube only; never invent a video id, ask the user for the
address). `start` and `end` take seconds, `1m30s` or `1:30`; `engine: link` keeps only a link. See
[the video reference](../../../docs/plugins/video.md).

<!-- check -->
````markdown
---
title: Lesson
---

```video {#fig-lesson}
url: https://www.youtube.com/watch?v=WUvTyaaNkzM
start: 1:30
caption: "The essence of calculus, chapter 1"
```
````

Use these when the `plot` fence is not enough. The body is the library's **own language**; give the figure an
id with `{#fig-...}` and a caption in the braces: `caption="..."`. In HTML they are interactive with a static
fallback; in LaTeX, Typst, Markdown and plain text they appear as source or a placeholder, never empty.

| Fence | Use for |
| --- | --- |
| `mermaid` | flowcharts, sequence, class, state, ER diagrams, Gantt charts, mind maps |
| `vega-lite` | statistical charts in Vega-Lite JSON/YAML |
| `plotly` | Plotly figures (`data:` list of traces, `layout:`), 3D scatter and surfaces |
| `function-plot` | function-plot options (`data: [{fn: x^2}]`) |
| `jsxgraph` | dynamic geometry: points, lines, circles, polygons, function graphs |
| `tikz` | exact figures for LaTeX output (`tikzpicture` or PGFPlots `axis`) |
| `asy` | Asymptote drawings for LaTeX output |
| `model` | a 3D model file (STL, OBJ, glTF, STEP, ...) |

## Mermaid

<!-- check -->
````markdown
---
title: Pipeline
---

```mermaid {#fig-flow caption="From Markdown to output"}
flowchart LR
  A[Markdown] --> B(Parse) --> C{Format?}
  C -->|html| D[HTML page]
  C -->|latex| E[LaTeX file]
```
````

## Vega-Lite, Plotly, function-plot

<!-- check -->
````markdown
---
title: Native charts
---

```vega-lite {#fig-vl caption="Values by label"}
data: {values: [{a: A, b: 3}, {a: B, b: 7}, {a: C, b: 5}]}
mark: bar
encoding:
  x: {field: a, type: nominal}
  y: {field: b, type: quantitative}
```

```plotly {caption="Two traces"}
data:
  - {type: bar, x: [A, B, C], y: [3, 5, 2], name: first}
  - {type: scatter, mode: lines+markers, x: [A, B, C], y: [2, 4, 4], name: second}
layout: {title: Plotly figure}
```

```function-plot {caption="A parabola and its derivative"}
xAxis: {domain: [-4, 4]}
yAxis: {domain: [-2, 10]}
data:
  - {fn: "x^2", derivative: {fn: "2x"}}
```
````

Data for `vega-lite` is inline (`values`) or a file next to the document (`url: data/x.csv`); web addresses
are blocked. Plotly 2D and 3D traces cannot be mixed in one figure.

## JSXGraph

Elements are created in order; `id` names one, and `"@A"` uses it later. Types: `point`, `line`, `segment`,
`circle`, `polygon`, `angle`, `intersection`, `midpoint`, `slider`, `text`, `functiongraph`, `curve`, ...
No JavaScript functions.

<!-- check -->
````markdown
---
title: Geometry
---

```jsxgraph {caption="A triangle"}
boundingbox: [-6, 5, 6, -4]
elements:
  - {type: point, id: A, args: [-3, -1], attrs: {name: A}}
  - {type: point, id: B, args: [3, -1], attrs: {name: B}}
  - {type: point, id: C, args: [0, 3], attrs: {name: C}}
  - {type: polygon, args: ["@A", "@B", "@C"]}
```
````

## TikZ and Asymptote

<!-- check -->
````markdown
---
title: LaTeX figures
---

```tikz {caption="A circle with axes" libraries=arrows.meta}
\begin{tikzpicture}
  \draw[-{Stealth}] (0,0) -- (3,0) node[right] {$x$};
  \draw[-{Stealth}] (0,0) -- (0,2) node[above] {$y$};
  \draw[thick, blue] (0,0) circle (1);
\end{tikzpicture}
```
````

The code goes into the LaTeX output as written; HTML shows the source unless rendered with
`--render-external`. File and program commands (`\write`, `\input`, `\openout`, `system(...)`) are refused.

## 3D models

`src` is a file next to the document (never outside it); only reference files that exist. `check` reports a
missing file. Options: `caption`, `color: "#2563eb"`, `background`, `height`, `poster` (an image used in print
output). Formats: stl, obj, ply, 3mf, glb, gltf, step, iges, brep and more.

```` ```model {#fig-part} ````, then `src: parts/bracket.stl` and `caption: Bracket`, then the closing fence.
