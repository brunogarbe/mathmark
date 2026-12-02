# MathMark

Modular academic and scientific Markdown parser and multi-format publisher built on [`markdown-it-py`](https://github.com/executablebooks/markdown-it-py).

## Features & Isolated Plugins

Each feature in MathMark is implemented as an isolated, stateless `markdown-it-py` plugin that communicates via `state.tokens` and `state.env`:

1. **`include_plugin`** (`mathmark.plugins.include`): Recursive file inclusion via `!insert <path>` or `!include <path>` with circular reference protection.
2. **`yaml_front_matter_plugin`** (`mathmark.plugins.front_matter_ex`): YAML front-matter extraction into `state.env["front_matter"]` with inline Markdown/math parsing for metadata fields.
3. **`advanced_attrs_plugin`** (`mathmark.plugins.attrs`): Attribute blocks `{#id .class key=val}` for inline elements, headings, paragraphs, code fences, tables, blockquotes, and lists.
4. **`math_plugin`** (`mathmark.plugins.math`): One plugin for all math: inline `$...$` and `` $`...`$ ``, display `$$...$$` with labels (`$$a=1$$ {eq1}`), ```` ```math ````/```` ```asciimath ```` fences, a single equation numbering, and hybrid (AsciiMath grammar plus Unicode and LaTeX) / Typst / LaTeX dialect handling with translation to LaTeX and Typst.
5. **`bibtex_plugin`** (`mathmark.plugins.bibtex`): Embedded `::: bibtex ... :::` blocks and external `.bib` loading into `state.env["bibliography"]`.
6. **`citation_plugin`** (`mathmark.plugins.citations`): Pandoc-style inline citations (`[@doe99; @smith2000]`) resolved against `state.env["bibliography"]`.
7. **`academic_containers_plugin`** (`mathmark.plugins.containers`): `::: figure` containers, theorem-like statements (`::: theorem #id`, `::: lemma`, `::: proof`, etc.), and CSV/TSV table embedding (`![Caption](data.csv){as=table}`).
8. **`section_wrapper_plugin`** (`mathmark.plugins.sections`): Hierarchical `<section>` wrapping and automatic section numbering.
9. **`xref_plugin`** (`mathmark.plugins.xref`): Cross-references (`[[#id]]` or `[[#id|Custom Label]]`) for sections, equations, figures, tables, theorems and poems.
10. **`fretboard_plugin`** (`mathmark.plugins.fretboard`): [Fretboard Markdown](docs/plugins/fretboard.md) for chords, scales, arpeggios, CAGED patterns and harmonic overlays. Standard ```` ```fretboard ```` fences combine configuration with ASCII note matrices, named chord shapes, polygon backgrounds, layers, barres and arrows. Supports horizontal/vertical SVG and native LaTeX TikZ output, with the original shorthand preserved.

11. **`chess_plugin`** (`mathmark.plugins.chess`): Chess boards from ```` ```chess ```` (FEN positions, arrows,
    highlighted squares, played moves) and ```` ```pgn ```` (full games) blocks, rendered as static SVG; standalone
    HTML adds an interactive board (move stepping, comments, variations) using the bundled
    [PGN Viewer](https://github.com/mliebelt/pgn-viewer) by mliebelt, **GPL-3.0-or-later**; see
    [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). `viewer: false` keeps a block static and library-free.

12. **`code_plugin`** (`mathmark.plugins.code`): [Prism.js](docs/plugins/code.md) colours for fenced code in HTML,
    with **Copy** and **Download** buttons, line numbers (`{.numberLines startFrom=10}`) and highlighted lines
    (`hl=2,4-6`). Prism is the default highlighter and ships with MathMark; `highlighter: none` or `--highlighter
    none` turns the colours off.
13. **`visual_plugin`** (`mathmark.plugins.visual`): plots, diagrams, maps and 3D models in standard fences.
    [`plot`](docs/plugins/plot.md) is a small language for function curves, data series, bar/line/pie charts and
    surfaces (`type: function`, `expression: x^2`, `domain: [-3, 3]`) that is drawn by function-plot, Vega-Lite,
    Plotly, JSXGraph or a built-in SVG renderer (your choice with `engine:`) and written as PGFPlots in LaTeX.
    The [native fences](docs/plugins/visuals.md) `mermaid`, `vega-lite`, `plotly`, `function-plot`, `jsxgraph`,
    `tikz` and `asy` carry each library's own language, and `model` shows STL, OBJ, STEP, glTF and more with
    Online3DViewer, `map` draws Leaflet maps, and [`video`](docs/plugins/video.md) embeds a YouTube video
    (privacy-enhanced iframe, start/end times, a link in print, LaTeX, Typst and plain text). The rendering
    libraries are bundled with MathMark. Google map embeds, configured online map tiles and YouTube videos need
    internet access, as do decoder downloads for `.3dm`, `.ifc` and Draco-compressed glTF models; see
    [maps](docs/plugins/map.md), [video](docs/plugins/video.md) and [model notes](docs/plugins/visuals.md#model).
14. **`engdiag_plugin`** (`mathmark.plugins.engdiag`): [engineering diagrams](docs/plugins/engdiag.md) in
    `eng-<dialect>` fences with a shared header and units-checked quantities: `eng-circuit` (lcapy-style
    netlists, and SPICE files drawn with an automatic layout), `eng-logic`, `eng-timing` (WaveDrom WaveJSON), `eng-block` (control, DSP and communication
    blocks), `eng-mech` (lumped mass-spring-damper and rotational systems), `eng-fbd` (free-body and kinetic
    diagrams), `eng-optics` (paraxial, sequential and laser-bench layouts), `eng-beam` (beams, frames and
    trusses with shear, moment and deflection diagrams) and `eng-plot` (Bode, step, root-locus, Nyquist,
    constellation, eye and BER plots). They are drawn natively as SVG (HTML, Typst, Markdown) or TikZ
    (LaTeX), need no extra packages, and `solve: true` computes transfer functions, reactions, equations of
    motion, internal forces, stability margins or image positions. Try the
    [overview](examples/32_engineering_diagrams.md), then one tutorial per dialect:
    [circuits](examples/33_eng_circuit.md), [logic](examples/34_eng_logic.md),
    [timing](examples/35_eng_timing.md), [block diagrams](examples/36_eng_block.md),
    [mechanics](examples/37_eng_mech.md), [free bodies](examples/38_eng_fbd.md),
    [optics](examples/39_eng_optics.md), [beams and frames](examples/40_eng_beam.md) and
    [response plots](examples/41_eng_plot.md).

15. **`poetry_plugin`** (`mathmark.plugins.poetry`): [`::: poem`](docs/plugins/poetry.md) preserves
    verse lines, stanzas and indentation, supports inline Markdown, and provides author credits
    and bibliography citations. Long lines wrap with hanging continuations in HTML. HTML, LaTeX,
    Typst, Markdown and plain text retain verse structure and citation locators. Try the
    [poetry example](examples/42_poetry.md).

## Documentation

The Sphinx manual combines the Markdown language reference, generated Python API
documentation and a gallery rendered by MathMark. Build and serve it from a checkout:

```powershell
uv sync --group docs
uv run --group docs sphinx-build -n -W --keep-going -b html docs docs/_build/html
uv run python docs/check_site.py docs/_build/html
uv run mathmark serve docs/_build/html --port 8000
```

Open `http://127.0.0.1:8000/`. With Just installed, use `just docs` or
`just docs-serve`. See [the documentation build guide](docs/development/documentation.md).

| Content | Location from the repository root |
| --- | --- |
| Documentation source | `docs/` |
| Generated HTML manual | `docs/_build/html/index.html` |
| Rendered examples in the manual | `docs/_build/html/_examples/` |
| Generated LaTeX manual source (`just docs-latex`) | `docs/_build/latex/mathmark.tex` |

You can open the generated HTML manual directly. Generated folders are ignored by
Git; edit the source under `docs/` and rebuild. The docs command builds the manual,
API/CLI reference and numbered example gallery, then checks local links and anchors.

The [tablature extension](docs/plugins/tablature.md) reads Guitar Pro files with
`tab` fences and handwritten notation with `alphatex` fences. Bundled alphaTab
provides playback, looping and a score cursor synchronized to local media.
The [local media extension](docs/plugins/media.md) adds audio/video players with
bundled Video.js, native controls, WebVTT captions and playback intervals.
Try [tablature](examples/30_tablature.md), [local media](examples/29_local_media.md)
and [a synchronized guitar lesson](examples/31_synchronized_guitar.md); original
Guitar Pro, audio and video assets are included. Serve exports with
`uv run mathmark serve output --port 8000` for local playback and seeking.

The [`map` extension](docs/plugins/map.md) supports bundled Leaflet maps with local
GeoJSON/markers and optional tiles, or Google Maps Embed configured through
`MATHMARK_GOOGLE_MAPS_API_KEY`. Try the [maps example](examples/28_maps.md).
The [`video` fence](docs/plugins/video.md) embeds a YouTube video with a link fallback for print and
other formats; see the [video example](examples/12_video.md).

Each plugin has its own specification in [`docs/plugins/`](docs/plugins/README.md): syntax, options,
emitted tokens, `env` keys and output formats.

## Poetry

Use a poem environment for verse, with ordinary source newlines and blank lines
between stanzas. These lines are original illustrative verse:

```markdown
::: poem #poem-evening title="Evening" author="MathMark contributors"
A lamp keeps watch.
  The window holds the rain.

We turn the page
  and leave a little light.
:::
```

Leading and repeated spaces remain significant; inline emphasis, links, math and
footnotes work. `[[#poem-evening]]` displays the poem's title. For published verse,
add `cite="[@key, ll. 1–4]"` with a matching BibTeX entry for the source edition.
Omit `author` to infer the full credit from one cited entry, or set it explicitly
when citing a collection with a different author. A fenced `poem` code block
remains code. See the [poetry reference](docs/plugins/poetry.md) and
[complete example](examples/42_poetry.md).

## Fretboard Markdown

Write a chord name and its fingering, or use an ASCII matrix for a scale or pattern:

````markdown
```fretboard
chord: Am
shape: x02210
orientation: vertical
```

```fretboard
title: A minor pentatonic
root: A
frets: 5..8
notes:
    [ R  -  - b3 ]
    [ 5  -  - b7 ]
    [b3  -  4  - ]
    [b7  -  R  - ]
    [ 4  -  5  - ]
    [ R  -  - b3 ]
background: 1..2 @5..8 color=y opacity=0.2
```
````

Matrix rows always run from string 1 (high E) to string 6 (low E); columns are
consecutive frets. `-` is empty and interval tokens become note labels.
Changing orientation changes the rendering while preserving these coordinates.
In `shape`, positions run from the lowest string to the highest: `x` mutes and
`0` opens a string.

Use `notes: 6@5:R 6@8:b3` for explicit positions. Repeat `background` for polygon
highlights, or group notes and annotations under `layers` for harmonic overlays.
Chord and harmony names describe the supplied positions; they do not generate them.

Read the [language specification and Python API](docs/plugins/fretboard.md), or
render the [complete examples](examples/10_fretboard.md):

```bash
uv run mathmark examples/10_fretboard.md -o output/10_fretboard.html
```

HTML embeds the diagrams. Markdown and Typst reference SVG files; see
[asset export](docs/plugins/fretboard.md#saving-svg-assets) when using those formats.

To make AI projects write summaries using these extensions, use the portable
[MathMark summaries skill](skills/mathmark-summaries/SKILL.md) and its
[setup guide](docs/ai-authoring.md). The guide covers project instructions,
other assistants, and parser checks for required features such as fretboards.

## Installing

```powershell
uv tool install mathmark                               # or: pipx install mathmark
powershell -ExecutionPolicy Bypass -File installer\install.ps1   # Windows: installs uv first if needed
sh installer/install.sh                                # Linux and macOS
mathmark --version
```

Per-user, no administrator rights, isolated environment; `installer/uninstall.*` removes it. Details,
options and how to build a release: [docs/install.md](docs/install.md).

## Usage with `uv`

```bash
# Install dependencies and sync virtual environment
uv sync

# Run test suite
uv run pytest

# Run linter
uv run ruff check .

# Run CLI demo
uv run mathmark --demo -f html -o output.html

# Regenerate all example outputs into output/
uv run python examples/run_all.py   # runs the CLI over every examples/*.md
```

Start with [standard Markdown](examples/01_commonmark.md) and
[core MathMark extensions](examples/02_extensions.md). The extensions example
combines includes, front matter, attributes, BibTeX, citations, containers,
sections and cross-references.

For code fences in 15 languages, see [`examples/14_code.md`](examples/14_code.md).
It includes programming, web, structured-data and shell snippets. Render it with
`uv run mathmark examples/14_code.md -o output/14_code.html`.

Ten longer [learning examples](examples/README.md) cover a scientific paper, guitar,
Rust, chess openings, calculus, quantum mechanics, investing, aerodynamics, control
simulation and 3D scene graphs. They combine citations with the current code,
plot, diagram and model extensions. Render the catalogue with
`uv run mathmark examples/README.md -o output/index.html` after running the examples.
Smaller feature examples: [`12_video.md`](examples/12_video.md) (a YouTube video with start/end times and a
link-only mode), [`15_plots.md`](examples/15_plots.md), [`16_diagrams.md`](examples/16_diagrams.md),
[`17_models.md`](examples/17_models.md) and [`28_maps.md`](examples/28_maps.md).

## Command line

```bash
uv run mathmark input.md -f html -o out.html            # HTML page + css/default.css next to it
uv run mathmark input.md -f html --theme demo -o out.html
uv run mathmark input.md -f latex -o out.tex            # also: typst, markdown, plain
cat input.md | uv run mathmark --fragment               # HTML body only, from stdin
```

| Option | Description |
| --- | --- |
| `input` | Markdown file. Relative includes, CSV and `.bib` files resolve next to it. Without it the CLI reads stdin, or renders the demo document on a terminal. |
| `-f`, `--format` | `html` (default), `latex`, `typst`, `markdown` or `plain`. |
| `-o`, `--output` | Output file; defaults to stdout. |
| `--fragment` | HTML only: emit the body without `<html>`/`<head>` (no CSS). |
| `--theme` | HTML theme: a name (`default`, `pubcss`, `demo`, `functionplot`, `tufte`, `stix`, `latex`, `longform`, `medium`, `none` or one of the `mathjax-<font>` themes; `--list-themes` shows them all) or the path of your own theme file (`my/mytheme.toml`). Overrides the `theme` front-matter key. |
| `--css FILE` | Extra stylesheet loaded after the theme (repeatable). Relative paths resolve next to the input document. |
| `--list-themes`, `--export-theme DIR` | List the themes; or copy the theme file(s) and stylesheets of `--theme` into `DIR` as a starting point for your own (`--theme DIR/NAME.toml` uses the copy). |
| `--version` | Print the installed version. |
| `--link-css` / `--embed-css` | With `-o FILE` the page links `css/<sheet>.css` and the CLI copies the stylesheets the page uses, and any `--css` files, into a `css/` folder next to the output (default). `--embed-css` puts them in `<style>` blocks instead; stdout and `--fragment` always embed. |
| `--highlighter` | Code highlighter for HTML: `prism` (default) or `none`. Overrides the `highlighter` front-matter key. |
| `--toc` | Table of contents of HTML pages: a sidebar `left` or `right`, or `none`. Overrides the `toc` front-matter key and the theme's `[toc] position` (`left` in the default theme). See [docs/themes.md](docs/themes.md#table-of-contents). |
| `--highlight-theme` | Prism colours: `github` (default: light and dark, following the page), or the fixed `default`, `dark`, `funky`, `okaidia`, `twilight`, `coy`, `solarizedlight`, `tomorrow`. |
| `--engine KIND=NAME` | Engine for a kind of block (repeatable), e.g. `--engine plot=plotly`, `map=static`, `video=link`, `audio=native` or `tab=static`. Plot: `function-plot`, `jsxgraph`, `plotly`, `vega-lite`, `svg`; map: `leaflet`, `google-embed`, `static`; local audio/video: `videojs`, `native`, `link`; YouTube: `iframe`, `link`; tab: `alphatab`, `static`; or `auto`. |
| `--render-external` | Let `tikz` and `asy` blocks run LaTeX/`dvisvgm` or `asy` to draw an SVG for HTML and Typst (needs those tools). |
| `--allow-html` | Let raw HTML and unsafe attributes through. Trusted input only. |
| `--demo` | Render the built-in demo document. |

### Validating a document: `mathmark check`

```bash
uv run mathmark check summary.md            # prints file:line: error|warning: message [code]
uv run mathmark check --strict summary.md   # warnings fail too (exit status 1)
uv run mathmark check --json summary.md     # machine-readable diagnostics
```

The renderers are forgiving (a broken fretboard becomes a small error box, an unknown reference plain
text), which hides mistakes from authors. `check` reports them with line numbers: invalid front matter or a
missing title, failed `fretboard` and `chess` blocks and notes cropped by the viewport, math problems and
blocked unsafe commands, failed `plot`, `mermaid`, `vega-lite`, `model`, `map`, `video`, ... blocks, unknown engine, highlighter, theme or `mathjax_font` names (a misspelt font would otherwise leave equations undrawn), unresolved `[[#id]]` and duplicate ids, citations without a bibliography or key,
missing or circular includes, malformed or unclosed poems and their source citations,
unknown `:::` containers, missing local images and misspelled fence names.
Exit status: 0 clean, 1 problems, 2 unreadable input. Module: `mathmark.check` (`check_source`).

### Writing MathMark documents with an AI

[`skills/mathmark-authoring/`](skills/mathmark-authoring/SKILL.md) is a portable skill that teaches an AI to
choose the right extension for a topic (a guitar summary gets `fretboard` diagrams, a chess summary `chess`
boards, formulas become math), write it correctly from verified references, and loop on `mathmark check`
until it is clean. Copy the folder into a project's skills directory. For AI tools without skills,
`just skill-guide` builds the same content as one file (`mathmark-authoring-guide.md`) to paste into a
system prompt or `AGENTS.md`. Marked standalone examples in the references, including
poetry and citation examples, are checked by the test suite.

The [MathMark summaries skill](skills/mathmark-summaries/SKILL.md) adds source-fidelity
guidance and a validator for required extensions: `fretboard`, `math`, `chess`, `poetry` and `engdiag`.
Use `--require engdiag` for engineering diagrams, including inline or supplied-file SPICE circuits;
drawing errors and solver notes fail validation. Empty poems and code listings of extension syntax
do not satisfy feature requirements. See
[the AI authoring guide](docs/ai-authoring.md) for portable use and validation.

## HTML themes

Each theme is a small TOML file in [`themes/`](themes/) (sheets in `themes/css/`) that names the page sheets, the MathJax
font, the HTML page template (`themes/templates/page.html`, with `{{content}}`-style placeholders) and, per extension,
its layout sheet and defaults (Prism colours, chess board colours, the table of contents):

```toml
# themes/tufte.toml
title = "tufte"
description = "after Tufte CSS: cream paper, 55% text column, italic headings"
extends = "default"          # start from default.toml; css lists add up, other values replace
[base]
css = "tufte.css"
mathjax_font = "pagella"
```

| Theme | Files | Look |
| --- | --- | --- |
| `pubcss` | `pub.css`, `screen.css` | Print-oriented ACM-style article: serif, uppercase headings, 2-column when printed, one column on screen. |
| `default` (default) | `default.css` | Clean, responsive sans-serif article: light/dark via the OS setting, numbered headings, styled theorems, equations, figures, citations and bibliography, print-friendly. Restyle it by overriding the `--mm-*` CSS variables. |
| `demo` | `demo.css` | Screen "paper card": cream background, white article card, red accents, styled theorem, equation and bibliography blocks. |
| `mathjax-<font>` | `default.css` + `mathjax-<font>.css` | One theme per MathJax 4 font (below): the `default` look with page text set in the family the math font is derived from. |
| `functionplot` | `default.css`, `functionplot.css` | Graph-paper look inspired by function-plot, with styled plots. |
| `tufte` | `default.css`, `tufte.css` | After Tufte CSS: cream paper, 55% text column, light italic headings. |
| `stix` | `default.css`, `mathjax-stix2.css`, `stix.css` | STIX Two Text body, Palatino-family headings, STIX2 math. |
| `latex` | `default.css`, `latex.css` | After LaTeX.css: Latin Modern, 80ch column, booktabs tables, numbered captions. |
| `longform` | `default.css`, `longform.css` | Long-form reading: 68ch measure, 1.7 leading, drop cap, progress bar. |
| `medium` | `default.css`, `medium.css` | Medium-style page: 680px column, serif body, bold sans titles. |
| `none` | (nothing) | No bundled stylesheet; combine with your own CSS. |

Every theme can show a **table of contents** beside the page: a sidebar built from the headings that follows the
scroll, highlights the section being read, folds by level and can be hidden (it becomes a drawer on narrow screens
and is left out of print). It is set by `[toc] position = "right" | "left" | "none"` in the theme file (the default
is `left`), and a document or the command line can override it: `toc: left` in the front matter, `--toc left`. See
[docs/themes.md](docs/themes.md#table-of-contents) and the example [43_toc.md](examples/43_toc.md).

How to change and create themes: [docs/themes.md](docs/themes.md) (theme files, page templates, `--css`, `--export-theme DIR`, `register_theme`).

### Font themes

Each of the 11 fonts of [MathJax Font Support](https://docs.mathjax.org/en/v4.1/output/fonts.html) has a theme and a
stylesheet `css/mathjax-<font>.css`, so the text and the regular math symbols share one design. The theme also
selects that MathJax font. The sheet only overrides `--mm-font` of `default.css`; it is copied to the output
`css/` folder together with `default.css`.

| Theme / stylesheet | MathJax font source | Text font stack (first installed wins) |
| --- | --- | --- |
| `mathjax-newcm` | New Computer Modern (MathJax default) | New Computer Modern, Latin Modern Roman, CMU Serif |
| `mathjax-asana` | Asana-Math | Asana Math, Palatino Linotype, Book Antiqua |
| `mathjax-bonum` | Gyre Bonum | TeX Gyre Bonum, URW Bookman, Bookman Old Style |
| `mathjax-dejavu` | Gyre DejaVu | DejaVu Sans (loaded from jsDelivr when not installed) |
| `mathjax-fira` | Fira and Fira-Math | Fira Sans (loaded from jsDelivr when not installed) |
| `mathjax-modern` | Latin Modern | Latin Modern Roman, CMU Serif |
| `mathjax-pagella` | Gyre Pagella | TeX Gyre Pagella, P052, Palatino Linotype |
| `mathjax-schola` | Gyre Schola | TeX Gyre Schola, C059, Century Schoolbook |
| `mathjax-stix2` | STIX2 | STIX Two Text (loaded from jsDelivr when not installed) |
| `mathjax-termes` | Gyre Termes | TeX Gyre Termes, Nimbus Roman, Times New Roman |
| `mathjax-tex` | original MathJax TeX font | Computer Modern Serif, CMU Serif, Latin Modern Roman |

Only Fira, DejaVu and STIX are available as web fonts on a CDN, so for the others the matching family must be
installed on the reader's machine; otherwise the generic serif at the end of the stack is used and the match is
approximate. `uv run mathmark doc.md --theme mathjax-pagella -o out.html` writes `out.html`, `css/default.css` and
`css/mathjax-pagella.css`.

Theme files live in `themes/` and stylesheets in `themes/css/`; the sheets a page uses are copied to a `css/` folder next to the output file, which the page links (`css/default.css`). The layout sheet of an extension (`code.css`, `visual.css`, `chess.css`, ...) is only linked on pages that use it. Use `--embed-css` for a single self-contained file.
Heading numbers come from the `data-number` attribute written by the section plugin. In `default.css` and the
themes built on it they hang in the left margin, right-aligned to the heading text (inline on small screens and
in print).

Each kind of element has its own colour variable (`--mm-section-number-color`, `--mm-equation-number-color`,
`--mm-caption-color`, `--mm-abstract-color`, `--mm-quote-color`, ... all defaulting to the palette), so one
thing can be recoloured alone; the full list, the layout of the stylesheets and recipes (math size, numbers in
the margin) are in [docs/themes.md](docs/themes.md#colour-roles).

Choosing and extending styles:

```bash
uv run mathmark --list-themes                                  # every theme with a one-line description
uv run mathmark doc.md --theme demo -o out.html                # bundled theme
uv run mathmark doc.md --css brand.css -o out.html             # theme + your overrides (repeatable)
uv run mathmark doc.md --theme none --css brand.css -o out.html  # only your stylesheet
uv run mathmark doc.md --theme my/mytheme.toml -o out.html     # a theme file of your own
```


- `--css` files are read from disk and copied next to the output (or embedded with `--embed-css`); relative paths
  resolve against `base_dir` . Only pass trusted paths.
- Front matter may set `theme: demo`, `css: [a.css, https://...]` (always *linked*, never read from disk, so
  untrusted documents cannot pull in local files; a front matter `theme:` is a name, never a file) and `pubcss_path: my/base.css` (replaces the theme's first sheet).
- The caller's `--theme` / `theme=` overrides the front-matter theme. The selected theme also supplies chess
  defaults; a chess block's `theme: green` changes only board colours. Exported theme sheets can be reused
  in place when rendering a preview beside the theme.
- Precedence: theme sheets, then front-matter `css`, then `--css` / `css=`, so later rules win.

### Custom CSS example

[`examples/custom.css`](examples/custom.css) turns either bundled theme into a teal-on-navy "card" page. It
overrides colours and the page background, and keeps the title block inside the card:

```css
body { background: #0f172a; }

article, main {                      /* the white card */
  background: #f8fafc;
  border-top: 6px solid #0d9488;
  border-radius: 10px;
  padding: 2rem 2.5rem;
  box-sizing: border-box;
}

.article-header { column-span: none; margin-bottom: 2em; }   /* see note below */

h1, h2, h3 { color: #0f766e; }
a { color: #0d9488; }
table th { background: #ccfbf1; }
```

Render it on top of either theme (the stylesheet is copied to `css/` next to the output):

```bash
uv run mathmark examples/11_full_pipeline.md --theme demo   --css examples/custom.css -o out-demo.html
uv run mathmark examples/11_full_pipeline.md --theme pubcss --css examples/custom.css -o out-pubcss.html
```

Tips for writing your own overrides:

- Your sheet loads *after* the theme, but a theme rule with a more specific selector still wins. Match its
  specificity (for example `article a` instead of `a`) or inspect the page to find the winning rule.
- `pubcss` sets `column-span: all` on `.article-header`, which makes browsers paint the article background
  around the header and leaves it outside any card. Reset it with `column-span: none` as above.
- `pubcss` has no padding on `article`; add some when you give it a background, or text touches the card edge.
- For a fully custom look start from `--theme none --css your.css`, or register a reusable theme with
  `register_theme()`.

## Security defaults

MathMark is safe for untrusted input out of the box:

- **Includes are confined.** `!include` and CSV embedding only read inside `base_dir` (and `resource-path`
  directories). Absolute paths and `..` escapes produce `<!-- Error: ... -->` (or `PermissionError` with
  `strict=True`). Opt out with `include_plugin(md, allow_outside_base=True)` /
  `csv_table_plugin(md, allow_outside_base=True)`.
- **Raw HTML is escaped.** Enable with `allow_html=True` / `--allow-html`.
- **Unsafe attributes are dropped.** `{onclick=...}` and `javascript:`/`vbscript:`/`data:` URLs are removed by
  `advanced_attrs_plugin`; pass `allow_unsafe=True` to keep them.
- **Typst output escapes** markup characters (`# $ * _ @ < >` ...) in text and references.

## Syntax notes

- **Display math** takes a label as `$$ ... $$ (eq-id)`, `{#eq-id}` or `{eq-id}`, on one line or several; fences use ```` ```math {#eq-id} ````. All math shares one numbering. Choose a dialect with `math: hybrid|latex|typst|auto` in the front matter; `hybrid` (AsciiMath plus Unicode and LaTeX) is described in `docs/plugins/math-hybrid.md`. With `math: hybrid`, the front-matter keys `math-bb`, `math-bbb`, `math-rm` and `math-vec` draw listed letters bold, blackboard bold, upright or as vectors in every formula (`math-rm: [d, e, i]` makes `dx/dy` use an upright d).
  Inline `$...$` follows Pandoc rules, so `costs $5 and $10` stays text.
- **Theorems** accept a title: `::: theorem #thm-id title="Equal Temperament Ratio"`; it renders in the heading
  (plain text only).
- **Bibliography** entries come from `::: bibtex` blocks or `bibliography: refs.bib` in the front matter.
  BibTeX markup such as `{\"o}`, `\'e`, `--` and `{Title}` is converted to Unicode (`clean_bibtex_text`).
- **Front matter errors** (invalid YAML) emit a warning, store the message in `env["front_matter_error"]` and
  render the body; use `yaml_front_matter_plugin(md, strict=True)` to raise `ValueError` instead.
- **Include status comments** (`<!-- Error: ... -->`, `emit_comments=True` markers) are real HTML comments.

## Extension compatibility

MathMark cross-reference metadata is stored in `env["mathmark_references"]`.
`env["references"]` is reserved for markdown-it's Markdown link definitions.
Generated heading IDs receive numeric suffixes when needed; duplicate explicit
IDs raise `ValueError`. Inline attributes must touch their element, as in
`[link](url){.button} more text`; a separating space applies trailing attributes
to the enclosing block instead. Include directives inside fenced or indented
code are literal. Nest statement containers with longer outer fences:

`````markdown
:::: theorem #outer
Outer statement.

::: proof
Inner proof.
:::
::::
`````
