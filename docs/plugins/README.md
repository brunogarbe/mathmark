# MathMark plugin reference

MathMark is a pipeline of isolated `markdown-it-py` plugins. All of them are enabled by the `mathmark`
CLI (see `create_mathmark_parser` in `src/mathmark/__init__.py` for the order). Each page below documents
**syntax**, **options**, **tokens and `env` keys**, **output formats** and known **limitations**.

| # | Plugin | Page | Syntax in one line |
| --- | --- | --- | --- |
| 1 | `include_plugin` | [include](include.md) | `!include path.md` |
| 2 | `yaml_front_matter_plugin` | [front-matter](front-matter.md) | `---` YAML `---` |
| 3 | `math_plugin` | [math](math.md) | `$x$`, `$$ ... $$ {eq1}`, ```` ```math ````, ```` ```asciimath ```` (dialect: [math-hybrid](math-hybrid.md)) |
| 4 | `bibtex_plugin` | [bibtex](bibtex.md) | `::: bibtex ... :::`, `bibliography:` |
| 5 | `citation_plugin` | [citations](citations.md) | `[@key; @other]` |
| 6 | `academic_containers_plugin` | [containers](containers.md) | `::: theorem`, `::: figure`, CSV tables |
| 7 | `poetry_plugin` | [poetry](poetry.md) | `::: poem title="..." author="..." cite="[@key]"`: verse lines, stanzas and attribution |
| 8 | `fretboard_plugin` | [Fretboard Markdown](fretboard.md) | ```` ```fretboard ````: `chord` + `shape`, ASCII `notes`, repeatable `background`, `layers` |
| 9 | `chess_plugin` | [chess](chess.md) | ```` ```chess ````, ```` ```pgn ```` |
| 10 | `engdiag_plugin` | [engdiag](engdiag.md) | ```` ```eng-circuit ````, ```` ```eng-logic ````, ```` ```eng-timing ````, ```` ```eng-block ````, ```` ```eng-mech ````, ```` ```eng-fbd ````, ```` ```eng-optics ````, ```` ```eng-beam ````, ```` ```eng-plot ````: engineering diagrams that can be solved |
| 11 | `visual_plugin` (plot) | [plot](plot.md) | ```` ```plot ````: `type: function`, `expression: x^2`, `domain: [-3, 3]`; also `pie`, `bar`, `line`, `surface`, ... |
| 12 | `visual_plugin` (native) | [visuals](visuals.md) | ```` ```mermaid ````, ```` ```vega-lite ````, ```` ```plotly ````, ```` ```function-plot ````, ```` ```jsxgraph ````, ```` ```tikz ````, ```` ```asy ````, ```` ```model ```` |
| 13 | `code_plugin` | [code](code.md) | ```` ```python {.numberLines hl=2} ````: Prism colours, Copy and Download buttons |
| 14 | `advanced_attrs_plugin` | [attrs](attrs.md) | `{#id .class key=val}` |
| 15 | `section_wrapper_plugin` | [sections](sections.md) | automatic `<section>`, numbering |
| 16 | `xref_plugin` | [xref](xref.md) | `[[#id]]`, `[[#id\|label]]` |

Footnotes come from `mdit_py_plugins.footnote` (registered after the citations) and are not documented here.
The `map`, `video`, `media` and `tab`/`alphatex` fences are handled by `visual_plugin`; see the pages listed below.

```{toctree}
:hidden:
:maxdepth: 1

include
front-matter
attrs
math
math-hybrid
bibtex
citations
containers
poetry
sections
xref
fretboard
chess
code
plot
visuals
engdiag
map
video
media
tablature
```

The [local audio/video extension](media.md) adds `audio` and local `video` fences
with bundled Video.js, captions, clip looping and asset export. The
[tablature extension](tablature.md) adds `tab` score-file fences and native
`alphatex` notation, with alphaTab playback and synchronized local media.
Run `mathmark serve output` to view exports locally with reliable media seeking.

The [`eng-*` fences](engdiag.md) draw circuits, gate diagrams, waveforms, control and communication block
diagrams, mass-spring-damper systems, free-body diagrams, beams and frames, response plots and optical
layouts in pure Python (SVG, or TikZ for LaTeX) and solve what they draw: transfer functions, reactions,
internal forces, equations of motion, stability margins, image positions.
Examples: [`32_engineering_diagrams.md`](../../examples/32_engineering_diagrams.md) is the overview, and examples
33 to 41 teach one dialect each.

The [`map` fence](map.md) adds local Leaflet maps and Google Maps Embed, with
coordinates, markers, local GeoJSON, provider settings and static/print fallbacks.

The [`video` fence](video.md) embeds a YouTube video (privacy-enhanced iframe, start and end times) with a
link fallback for print, LaTeX, Typst and plain text. Example: [`12_video.md`](../../examples/12_video.md).

## Fretboard Markdown guide

The [fretboard reference](fretboard.md) covers the notation and its integration:

- [ASCII matrices and string order](fretboard.md#ascii-matrix).
- [Absolute and relative frets](fretboard.md#absolute-and-relative-frets).
- [Polygon backgrounds and rectangle shortcuts](fretboard.md#backgrounds).
- [Harmonic layers and visibility](fretboard.md#harmonic-layers).
- [Migration from existing shorthand](fretboard.md#migrating-existing-diagrams).
- [Python API](fretboard.md#python-api) and [SVG asset export](fretboard.md#saving-svg-assets).

Fretboards use standard fences, recognized by a core rule; they add no block rule.
See the [complete examples](../../examples/10_fretboard.md) for both the current
notation and compatible older forms.

## Shared conventions

- **Labels:** `{#id}` is the portable label form; `(id)` is accepted after `$$` and in AsciiMath fences.
- **Shared `env` keys:** `base_dir`, `front_matter`, `bibliography`, `cited_keys`, `missing_citations`,
  `equation_counter` and `mathmark_references` (cross-reference targets, including fretboard figures).
  `references` is reserved for markdown-it's Markdown link definitions.
- **Fretboard assets:** `fretboard_assets` maps generated SVG filenames to their contents;
  `fretboard_output_dir` selects an export directory when no plugin `output_dir` is configured.
- **Visual and code `env` keys:** `mm_settings` (highlighter, theme, engines and `render_external` from the
  command line or the Python call), `mm_page` (what the page needs: Prism languages, engine packs),
  `mm_warnings` (problems found while rendering, reported by `mathmark check`) and `visual_assets` (files such
  as SVGs and posters that LaTeX and Typst output refer to; the CLI saves them next to the output).
- **Engine settings:** the highlighter and the plot/model engines are chosen by the block, then the command
  line or Python call, then the front matter (`highlighter:`, `highlight_theme:`, `engines: {plot: ...}`),
  then the default.
- **Video settings:** `engines: {video: link}` or `--engine video=link` drops the embed and keeps only a link.
- **Local media and tab settings:** `--engine audio=native` selects browser controls;
  `--engine tab=static` keeps score posters/source without loading alphaTab.
- **Map settings:** `engines: {map: leaflet}` or `--engine map=static` selects maps without a block
  override. Google Embed keys come from `MATHMARK_GOOGLE_MAPS_API_KEY` or the Python API, never front matter.
- **Safety:** includes and CSV files are confined to `base_dir`; raw HTML and unsafe attributes are
  dropped unless `--allow-html` is passed. Plot formulas are parsed, never run. Data and model files of the
  visual fences are confined to `base_dir`; remote Vega-Lite data and TikZ/Asymptote commands that read files
  or start programs need `--allow-html`.
- **Examples:** every page links to a runnable document in [`examples/`](../../examples); run them all
  with `uv run python examples/run_all.py`.
