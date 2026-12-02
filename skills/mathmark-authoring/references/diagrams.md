# Diagrams, native plots and 3D models

Geographic maps use `map` fences. Prefer a local Leaflet map with named latitude/longitude
coordinates, markers or `geojson: data/area.geojson`. Basemap tiles are optional and separate;
no basemap is fetched by default. Google Embed uses `engine: google-embed` with `query:`
and an externally configured browser key. See [the map reference](../../../docs/plugins/map.md).

A YouTube video uses a `video` fence (never invent a video id, ask the user for the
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

## Local recordings and tablature

The same `video` fence also accepts a local `src`; `audio` uses the same YAML options.
Use actual supplied files for `src`, posters and WebVTT tracks. For example, this
syntax requires the named assets to exist beside the document:

<!-- check-media -->
````markdown
---
title: A supplied recording and score
---

```audio {#lesson-audio}
src: media/lesson.wav
caption: Supplied lesson recording
start: 4
end: "0:08"
loop: true
```

```tab {#lesson-score}
src: media/lesson.gp
playback: media
media: "#lesson-audio"
sync:
  src: media/lesson.sync.yaml
notation: score-tab
caption: Supplied score synchronized to the recording
```
````

`tab` loads Guitar Pro (`.gp`, `.gp3`–`.gp5`, `.gpx`) or alphaTex (`.atex`, `.alphatex`)
sources with bundled alphaTab. `alphatex` writes notation directly; options
belong in the fence header. This original open-low-E exercise needs no input file:

<!-- check -->
````markdown
---
title: A short tablature exercise
---

```alphatex {#fig-riff caption="Original low E exercise" notation=tab playback=off}
\title "Low E exercise"
\tempo 120
.
:4 0.6 3.6 5.6 3.6 | 0.6 3.6 6.6 5.6
```
````

Media `start`/`end` accept seconds or quoted clock times. Synchronization anchors
map score positions to absolute recording time; do not invent or automatically
infer them. Keep supplied timing files with the source. `!include` composes Markdown
chapters; `src` loads score/media assets. Render first, then use
`mathmark serve output --port 8000` for enhanced controls and seeking. Direct-file
pages use native media controls and embedded score resources. Keep exported
`css`, `js` and asset folders together. Noninteractive exports use posters/source links.

## Native visual languages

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


## Engineering diagrams (`eng-*`)

Schematics, gate diagrams, waveforms, block diagrams, mechanics, free-body diagrams and optics have their
own fences, `eng-<dialect>`, drawn natively (SVG, TikZ in LaTeX) and solved with `solve: true`. A block is an
optional YAML header closed by a line of `---`, then the dialect's body. Quantities carry units (`4.7uF`,
`10kN`, `2.4GHz`) that are checked; labels may use `$v_{out}$`. Give the figure an id and a caption in the
braces: `{#fig-rc caption="..."}`. Never invent component values, masses or loads: use what the user gave,
or leave a symbol (`R_f`) or `?` (an unknown force). Full reference: [engdiag](../../../docs/plugins/engdiag.md).

| Fence | Body | `solve: true` gives |
| --- | --- | --- |
| `eng-circuit` | netlist `name node node value; right\|left\|up\|down, l=, v=`; `0_2` redraws node 0. A SPICE file: `spice: file.cir` (inline: `netlist: spice`), laid out automatically. Rails (`vcc`, `+5v`), grounds (`earth`, `chassis`), `net <node> <name>` flags, `J` `TF` `FUSE` `LAMP` `XTAL` `VMETER` `AMETER`, hint `variable` | `H(s)` (label the output `v=`, or `output: node`); `show: netlist` writes a SPICE listing |
| `eng-logic` | `y = (a and b) or not c` | truth table |
| `eng-timing` | WaveDrom WaveJSON, or `{"reg": [...]}` bit fields | |
| `eng-block` | `r: input`, `G: tf "Plant" = 1/(s+1)`, then `r -> e -> G -> y`, `y -> e [-]` | closed-loop `T(s)`, step, Bode |
| `eng-mech` | `ground`, `mass`, `spring a--b k=`, `damper`, `force F -> m up` | equations, natural frequencies |
| `eng-fbd` | `body`, `force`, `weight`, `support A pin`, `cable`, `on ground rough mu_s=` | reactions, tensions, friction |
| `eng-optics` | `mode: paraxial` (object, lens, mirror), `sequential` (surface table), `bench` (parts at `@(x,y)`) | image position, EFL |
| `eng-beam` | `beam AB L=6m E= I=`, `support pin @0`, `load point -10kN @2m` (+ up), `load udl -5kN/m @2m..6m`; or `node`/`member` lines for frames and trusses | reactions, V, M, N, deflection (`show: [diagram, shear, moment, deflection]`) |
| `eng-plot` | `sys G = 10/(s (s+2))`, then `bode G margins`, `step feedback(G, 1)`, `rlocus G`, `nyquist G`; or `constellation qam16 snr=18dB`, `eye rrc`, `ber [bpsk, qpsk]` | margins, overshoot, stability limit |

<!-- check -->
````markdown
---
title: Circuits and mechanics
---

```eng-circuit {#fig-rc caption="RC low-pass"}
solve: true
show: [diagram, transfer]
---
V1 1 0 ac 1; down, l=v_{in}
R1 1 2 10k; right
C1 2 0_2 100n; down, v=v_{out}
W 0 0_2; right
```

```eng-fbd {#fig-boom caption="Boom held by a pin and a cable"}
analysis: static
solve: true
---
body    AB rigid bar L=4m m=50kg
support A pin
cable   BC from B toward (0, 3m)
force   P 2kN gravity at B
weight
```

See [[#fig-rc]] and [[#fig-boom]].
````

<!-- check -->
````markdown
---
title: Control and optics
---

```eng-block {#fig-loop caption="Unity feedback"}
solve: true
show: [diagram, transfer, step]
---
r: input "$r$"
e: sum
G: tf "Plant" = 2/(s + 3)
y: output "$y$"
r -> e -> G -> y
y -> e [-]
```

```eng-optics {#fig-lens caption="A lens at 2f"}
show: [diagram, image]
---
object h=5mm @0
lens L1 f=50mm D=25mm @100mm
rays principal
```
````

<!-- check -->
````markdown
---
title: Structures and responses
---

```eng-beam {#fig-beam caption="A simply supported beam"}
solve: true
show: [diagram, shear, moment]
---
beam AB L=6m E=200GPa I=8e-6m^4
support pin @0
support roller @6m
load point -10kN @2m
load udl -5kN/m @2m..6m
```

```eng-plot {#fig-margins caption="Margins and step response"}
sys G = 10/(s (s + 2)(s + 5))
bode G margins
step feedback(G, 1) t=0..10s
```
````

In `eng-beam` a positive load is up and a negative one down; the moment diagram is plotted sagging positive.
In `eng-plot` the plots are computed from the system, so quote only transfer functions the user gave.

`mathmark check` names the line of a block that cannot be drawn (an unknown key, a wrong unit, a node that was
never defined) and warns when a solver could not run (for example because a value is symbolic).

### SPICE circuit sources

Use `spice: circuits/filter.cir` only for a supplied netlist under the document's folder; it takes
the place of the body below `---`. Use `netlist: spice` when writing the netlist inline. `.include`
and `.lib` are not followed. Choose the source with `input: V1` and the output node with `output:`
when a transfer function is needed. Keep source values; mark an added teaching example as illustrative.

SPICE node names ignore case but preserve punctuation: `mid_1` and `mid-1` are distinct. Use the
original name in `output:`. The lcapy-style `0_2` drawing-alias convention does not apply to SPICE
names. Ground aliases include `0`, `gnd`, `gnd!` and `ground`; other names ending in `!` remain
distinct. A lone `m` or `M` means milli; use `meg` for mega.

<!-- check -->
````markdown
---
title: Illustrative resistor divider
---

```eng-circuit {#fig-divider caption="Illustrative three-resistor divider"}
netlist: spice
solve: true
input: V1
output: mid-1
---
V1 in 0 AC 1
R1 in mid_1 1k
R2 mid_1 mid-1 1k
R3 mid-1 0 1k
```

The three equal resistors in [[#fig-divider]] give $v_{out}/v_{in} = 1/3$.
````

Automatic placement may need `; right`, `; up` or a length hint such as `; right=2` to avoid
overlaps. Numeric values are required for solving; unsupported devices or analyses produce
notes, not proof that the requested result was computed. Inspect those notes and the rendered
schematic before reporting a transfer function.

Use `show: [diagram, netlist]` to display a SPICE listing under the schematic;
Python callers can read `diagram.results["netlist"]`. Wires, closed switches and
same-name `net` labels join nodes. Exported label names may receive suffixes to
avoid collisions. A `* note:` comment can report an omitted part or undefined
model: inspect it before claiming that the listing can simulate the full circuit.
An imported listing retains supported component cards, `.model` and `.param`,
but not unsupported devices, analyses or subcircuit definitions. Keep supplied
SPICE files as the source of record; this export is not a lossless converter.
