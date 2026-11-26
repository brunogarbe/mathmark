# Native diagram fences and 3D models

Geographic maps have their own [`map` reference](map.md): bundled Leaflet with
local overlays and optional tiles, or online Google Maps Embed.

These fences carry each library's **own language**; MathMark adds the figure around them (`{#id .class}`,
`caption=`, cross-references, a static fallback, safety checks). For the MathMark plot language see
[plot.md](plot.md).

| Fence | Body | Drawn by |
| --- | --- | --- |
| `mermaid` | a Mermaid diagram | [Mermaid](https://mermaid.js.org/) 12.3.0 |
| `vega-lite` | a Vega-Lite specification (JSON or YAML) | Vega-Lite 6.5.0 with Vega 6.4.0 |
| `plotly` | `data:` / `layout:` / `config:` of a Plotly figure | plotly.js 4.3.0 (2D build, 3D build for 3D traces) |
| `function-plot` | function-plot options (`data: [{fn: x^2}]`) | function-plot 1.26.0 |
| `jsxgraph` | a JSXGraph construction as a list of elements | JSXGraph 1.14.3 |
| `tikz` | a `tikzpicture` or PGFPlots `axis` | LaTeX (see below) |
| `asy` (or `asymptote`) | an Asymptote program | `asy` (see below) |
| `model` | a 3D model file | Online3DViewer 0.18.0 |

````markdown
```mermaid {#fig-flow caption="A build pipeline"}
flowchart LR
  A[Markdown] --> B(Parse) --> C{Format?}
```
````

The caption goes in the braces (`caption="..."`) because the body belongs to the library. Everything in the
braces other than `#id` and `.class` is an option: `key=value`, quoted when it has spaces.

The engines run in the browser from files bundled with MathMark (nothing is fetched from the internet) and
start when the figure scrolls into view. Until then, and if one cannot start, the figure shows a static
fallback: the diagram source for the native fences, a picture for the `plot` fence. In LaTeX, Typst, Markdown
and plain output these blocks never come out empty (see each section).

## `mermaid`

The diagram text is passed to Mermaid in its strictest security mode (`securityLevel: "strict"`, which
sanitises the output). The light or dark theme follows the page.

## `vega-lite`

Any Vega-Lite specification. `data: {url: data/sales.csv}` with a path next to the document is read by
MathMark and put into the page as `values` (CSV, TSV or a JSON list, at most 5 MB, confined to the document
folder), so the HTML works from a file. **Remote `url`s are blocked** unless the input is trusted
(`--allow-html`). `javascript:` and `data:` links are refused. A spec with `mark` or `layer` and no size fills
the figure's width.

## `plotly`

`data:` is a list of traces. 2D traces (`scatter`, `bar`, `pie`, `box`, `violin`, `histogram`, `heatmap`,
`contour`, ...) use the cartesian build; `scatter3d`, `surface`, `mesh3d`, `cone`, `streamtube`, `volume` and
`isosurface` use the 3D build, and the two cannot be mixed in one figure. Maps, financial and other trace types
are not bundled; the block shows an error naming the type.

## `function-plot`

Options as in the function-plot documentation (`width`, `height`, `title`, `grid`, `xAxis`, `yAxis`, `data`).
Each formula in `fn`, `x`, `y`, `r` and `derivative.fn` is read by MathMark's formula parser and written back in
normalised form, so `2x sin(x)` works and anything that is not a formula is an error. `fnType` may be `linear`
(default), `parametric`, `polar`, `implicit`, `points`, `vector` or `text`. `target` cannot be set.

## `jsxgraph`

```jsxgraph
boundingbox: [-6, 5, 6, -4]
elements:
  - {type: point, id: A, args: [-3, -1], attrs: {name: A}}
  - {type: point, id: B, args: [3, -1]}
  - {type: segment, args: ["@A", "@B"]}
  - {type: functiongraph, args: ["sin(x)"]}
```

`elements` are created in order with `board.create(type, args, attrs)`. `id` names an element and `"@A"` uses
it later. Only a whitelist of element types is allowed (points, lines, circles, polygons, angles, sliders,
text, `functiongraph`, `curve`, ...), arguments are numbers, text and `[x, y]` pairs, attributes are plain
values, and formulas in `functiongraph` and `curve` go through the formula parser. JavaScript functions are
not accepted.

## `tikz` and `asy`

These are programs. In **LaTeX output** the code is placed in a `figure` as it is, with the packages added to
the preamble (`tikz`, plus `pgfplots` when it uses an `axis`; `asymptote` for `asy`). Options in the braces:
`libraries=arrows.meta,calc` and `packages=name1,name2`. In **HTML** the source is shown; to draw it instead,
run the CLI with `--render-external` (or `render_mathmark(..., render_external=True)`): TikZ is compiled with
`latex` and `dvisvgm` and `asy` with `asy -safe`, if those tools are installed, and the SVG replaces the source
(results are cached in the system temp folder; a failure leaves the source and `mathmark check`/the page
warnings say why). Typst gets the SVG when it was rendered, otherwise the source.

Because they are programs, blocks that read files or start programs (`\write`, `\openout`, `\input`,
`\immediate`, `\catcode`, `\directlua`, ... for TikZ; `system`, `input`, `output`, `eval`, `import "..."` for
Asymptote) are refused unless the input is trusted (`--allow-html`).

## `model`

````markdown
```model {#fig-torus}
src: data/torus.stl
caption: A torus
color: "#2563eb"
background: "#f3f4f6"
height: 380
poster: data/torus.png
```
````

| Property | Meaning |
| --- | --- |
| `src` | The model file, or a list: the model first, then `.mtl`, `.bin` or texture files it needs. Relative to the document, never outside it, 40 MB in total. |
| `caption`, `alt` | Caption and text for screen readers. |
| `color` | Colour for models that have none (`#rrggbb`). |
| `background` | Viewer background; the default follows light or dark. |
| `height` | Viewer height in pixels (default 420). |
| `poster` | An image (`.png`, `.jpg`, `.gif`, `.webp`) shown without JavaScript and used as the picture in LaTeX and Typst. |

Formats: `stl obj ply 3mf off glb gltf 3ds fbx dae wrl amf bim ifc fcstd 3dm step stp iges igs brep`. The model
files are stored **inside the HTML page** (base64), so the page works from a file and a copy of the page is the
whole document. Drag to turn, scroll to zoom.

* STEP, IGES and BREP use occt-import-js (WebAssembly, bundled as `js/vendor/occt-import-js/`). Browsers do not
  let a `file:` page load WebAssembly, so these three need the page served over HTTP
  (`python -m http.server`). Online3DViewer was patched to load it from the bundled folder instead of a CDN.
* `.3dm`, `.ifc` and Draco-compressed glTF files make Online3DViewer fetch rhino3dm, web-ifc or the Draco
  decoder from jsDelivr, which is **not bundled**; those formats need internet access.
* Other formats print as the poster (LaTeX, Typst) or as `[3D model: caption]` with the file name (plain text).
  Posters are not generated; add `poster:` if print output matters.

## Other output formats

| Fence | LaTeX | Typst | Markdown | Plain text |
| --- | --- | --- | --- | --- |
| `mermaid`, `vega-lite`, `plotly`, `function-plot`, `jsxgraph` | the source in a `verbatim` figure | the source as a raw block | the block itself | `[name: caption]` |
| `tikz` | the code | SVG if rendered, else the source | the block | `[tikz: caption]` and the source |
| `asy` | an `asy` environment | SVG if rendered, else the source | the block | `[asy: caption]` and the source |
| `model` | the poster, or a verbatim note | the poster or a note | the block | `[3D model: caption]` |

`mathmark input.md -f latex -o out.tex` writes assets such as posters next to the output.

## Engines and files

HTML needs these files next to the page, in `js/`: the CLI writes them for `-o FILE`, or call
`mathmark.resources.export_resources(env, folder)` after `render_mathmark(..., env=env)`. Only the engines the
page uses are copied. Self-contained pages (`--embed-css`) inline the small scripts and still link the engines
(function-plot 0.2 MB, JSXGraph 1 MB, plotly 1.5 MB or 1.8 MB, Vega 0.8 MB, Mermaid 5.5 MB, Online3DViewer
1 MB plus 7.6 MB of WebAssembly). Licences are listed in [THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md).

Sources: `src/mathmark/plugins/visual/`, examples [`examples/16_diagrams.md`](../../examples/16_diagrams.md)
and [`examples/17_models.md`](../../examples/17_models.md).
