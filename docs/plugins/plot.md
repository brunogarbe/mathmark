# The `plot` fence

A `plot` block draws a function, a data series, a chart or a surface from a few `name: value` lines. It is
provisional: the language covers the common cases, and the library-specific fences in
[visuals.md](visuals.md) cover everything else.

````markdown
```plot {#fig-parabola}
type: function
expression: x^2
domain: [-3, 3]
caption: A quadratic function
```

```plot {#fig-pie}
type: pie
data: {Apples: 30, Pears: 20, Plums: 10}
caption: A pie chart
```
````

The body is YAML, read with PyYAML's safe loader. `{#id .class}` after the fence name sets the figure's id and
class; `[[#fig-parabola]]` refers to it ("Figure 1 (A quadratic function)"). Formula text that starts with a
symbol must be quoted: `expression: "|x|"`.

## Common properties

| Property | Meaning |
| --- | --- |
| `type` | One of the types below. Omitted with `expression:` it means `function`. |
| `caption`, `title`, `alt` | Caption under the figure, title inside it, text for screen readers. |
| `xlabel`, `ylabel`, `zlabel` | Axis labels. |
| `width`, `height` | Size in pixels (200-1600, 150-1200; default 640 x 400). |
| `grid`, `legend`, `markers` | `true` or `false`. |
| `colors` | List of colours (`red`, `#2563eb`) for the curves, series or slices. |
| `xscale`, `yscale` | `linear` (default) or `log`. |
| `samples` | Points per curve (default 300). |
| `engine` | Which library draws it (see [Engines](#engines)). |

## Curves from formulas

| `type` | Properties |
| --- | --- |
| `function` | `expression` (one formula or a list), `domain: [a, b]` (default `[-10, 10]`), `range: [c, d]` |
| `parametric` | `x:` and `y:` formulas in `t` (or `expression: [x(t), y(t)]`), `domain` is the range of `t` (default `[0, 2pi]`) |
| `polar` | `expression:` r in `theta`, `domain` is the angle range (default `[0, 2pi]`) |
| `implicit` | `expression: x^2 + y^2 = 1` (or `f(x, y)`, drawn where it is 0), `domain` for x, `range` for y |

A list may mix formulas and details:

```yaml
type: function
expressions:
  - {expression: "e^(-x/4) sin(2x)", label: damped, color: "#2563eb"}
  - {expression: "e^(-x/4)", label: envelope, style: dashed}   # solid, dashed or dotted
domain: [-2pi, 4pi]
```

**Formulas** are read by MathMark and never run as code. You can write `2x`, `2(x+1)`, `x sin(x)`, `x^2` or
`x**2` or `x²`, `|x|`, `pi`, `e`, `tau` and numbers like `1.5e3`. Implicit multiplication has the precedence
of `*` (`1/2x` is `x/2`). Functions: `sin cos tan asin acos atan sinh cosh tanh exp ln log` (base 10) `log2
sqrt cbrt abs floor ceil sign sec csc cot min max atan2 mod`. A leading `y =` or `f(x) =` is ignored.
Domains accept constants: `[-2pi, 2pi]`. Poles (`tan`, `1/x`) are not joined across the asymptote.

## Data series and charts

| `type` | Data |
| --- | --- |
| `line`, `scatter`, `area` | numbers or points |
| `bar` | categories and values; several series are grouped (`stacked: true` stacks, `horizontal: true` turns it) |
| `pie` | label to value; `donut: true` for a ring |
| `surface` | `expression:` in `x` and `y`, `domain: [[x0, x1], [y0, y1]]` (default `[[-3, 3], [-3, 3]]`), `zrange` |

The data can be given in any of these forms:

```yaml
data: [1, 3, 2]                          # y values; x is 1, 2, 3
data: [[0, 1.5], [1, 2.5]]               # points
data: [{x: 0, y: 1.5}, {x: 1, y: 2.5}]   # records (bar and pie: label and value)
data: {x: [0, 1], y: [1.5, 2.5]}         # columns
data: {Q1: 12, Q2: 15}                   # label to value (categories)
x: [0, 1]
y: [1.5, 2.5]                            # shorthand for columns
series:                                  # several series
  - {name: north, data: {Q1: 12, Q2: 15}, color: "#2563eb"}
  - {name: south, data: {Q1: 9, Q2: 10}}
file: data/sales.csv                     # a CSV or TSV next to the document
x: quarter                               # the category or x column
y: [north, south]                        # one or more value columns
```

Files are read from the document's folder only (`base_dir`), at most 5 MB, and never from outside it.

## Engines

The same block can be drawn by different libraries. `engine:` (in the block, in the front matter as
`engines: {plot: ...}`, or `--engine plot=...`) picks one; the default `auto` takes the first that can draw it:

| `type` | `auto` order | Also possible |
| --- | --- | --- |
| `function`, `parametric`, `polar` | function-plot, JSXGraph, Plotly, Vega-Lite, svg | |
| `implicit` | function-plot, svg | |
| `line`, `scatter`, `area`, `bar`, `pie` | Vega-Lite, Plotly, svg | |
| `surface` | Plotly (3D build), svg | |

`engine: svg` (or `static`) keeps the picture static. A block always contains the static SVG, which is the
fallback if the library cannot start and what is printed. If an engine cannot draw a type, the block falls
back and `mathmark check` says why. Precedence: block, command line or Python call, front matter, `auto`.

## Other output formats

| Format | Result |
| --- | --- |
| HTML | the engine drawing, with the static SVG as fallback; the SVG follows the page colours |
| LaTeX | PGFPlots (`\begin{axis}`, `\addplot`) inside `figure` with `\caption` and `\label`; pies are plain TikZ; needs `pgfplots` |
| Typst | the SVG as an image file (`#figure(image(...))`), saved next to the output by the CLI |
| Markdown | the block itself |
| Plain text | `[plot: caption]` with the formula or the values |

## Python API

`parse_plot(text, options=None, base_dir=None)` returns a `PlotSpec` (or raises `PlotError`);
`mathmark.plugins.plot.render_svg(spec)` draws it; `engines.py` has the translations
(`function_plot_options`, `vega_lite_spec`, `plotly_figure`, `jsxgraph_config`, `pgfplots_code`) and
`expr.compile_expr("2x sin(x)", ("x",))` compiles a formula to a function.

Source: `src/mathmark/plugins/plot/`, example [`examples/15_plots.md`](../../examples/15_plots.md).
