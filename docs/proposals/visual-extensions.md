# Proposal: code, plot, diagram and 3D-model extensions

**Status:** the proposal below was implemented in part on 2026-11-26 (see the
[plugin pages](../plugins/README.md): [code](../plugins/code.md), [plot](../plugins/plot.md),
[visuals](../plugins/visuals.md)). Decisions taken: Prism is the default highlighter (Highlight.js is not
bundled); the engines are bundled with MathMark rather than installed as on-demand packs; the `plot` language
covers function curves, data series, bar/line/pie charts and surfaces; the native fences are `mermaid`,
`vega-lite`, `plotly`, `function-plot`, `jsxgraph`, `tikz` and `asy`; 3D uses Online3DViewer only. Not done: a
registry shared with `chess` and `fretboard`, Typst/Lilaq output, generated posters for 3D models, and static
(non-browser) renderings of the JavaScript engines. Added later, outside this proposal: the
[`map`](../plugins/map.md) fence (Leaflet, Google Embed) and the [`video`](../plugins/video.md) fence (YouTube).
**Written:** 2026-11-26.
**Scope:** (1) a code-highlighting extension (Highlight.js or Prism.js, chosen by a setting);
(2) plots and diagrams in standard fences, with the eight candidate libraries compared;
(3) 3D-model viewing, with the six candidates compared; (4) whether to invent a MathMark language
for plots and diagrams or pass each library's own language through.

Evidence markers used below: **✔** read on a project page or package manifest during this
research; **○** from my own knowledge, not confirmed against a page (several vendor sites refused the
fetch proxy, see [What I could not verify](#what-i-could-not-verify)). Treat every ○ as a task for the
first spike, not as fact.

---

## 1. Recommendation in ten lines

1. **Code:** one `code` extension with interchangeable highlighters: `highlightjs` (default), `prism`,
   `none`, and optionally `pygments` (no JavaScript). MathMark owns line numbers, highlighted lines,
   title and copy button, so changing the highlighter changes colours only.
2. **Plots and diagrams use two layers.** *Layer 1:* native fences (`vega-lite`, `plotly`,
   `function-plot`, `jsxgraph`, `tikz`, `asy`) carrying the library's own language. *Layer 2:* one small
   MathMark `plot` language for the common 80% (function curves, data series, simple 3D surfaces) that
   compiles to several engines and to every output format.
3. **No MathMark language for diagrams.** TikZ and Asymptote are programs, not data. Use them natively.
   (`fretboard` and `chess` are already domain languages of the kind that does pay off.)
4. **The user picks the engine** per block, per document, per command line, or per project, with
   `auto` as the default. `auto` negotiates capabilities and ends in a built-in static fallback.
5. **Ship order:** foundation (registry, one token type, asset packs, trust tiers) → code →
   native fences (Vega-Lite, Plotly, function-plot, then TikZ/Asymptote) → `plot` language → 3D.
6. **3D:** one `model` fence. Default engine **Online3DViewer** (widest formats, STEP via
   occt-import-js built in); **model-viewer** as the glTF-only alternative; a thin **three.js** viewer as
   the fallback if embedding Online3DViewer proves awkward. Babylon.js is not recommended.
   `occt-import-js` and `STLLoader` are consumed *inside* these engines, not offered as engines.
7. **Locality:** everything recommended runs offline once vendored. Heavy engines (Plotly, 3D) are
   *asset packs* installed on demand, not part of the wheel. CDN loading is opt-in with pinned versions
   and SRI hashes.
8. **Static fallback is the design centre.** MathMark has five output formats; every visual block
   carries a fallback (SVG, image, or text) so LaTeX, Typst, Markdown and plain text never end up empty.
9. **Untrusted input stays safe:** engines are grouped into trust tiers; anything that evaluates
   code needs an explicit `trusted` switch, like `--allow-html` today.
10. **Diagnostics:** every new fence gets line-numbered errors in `mathmark check`, driven by the same
    registry instead of the hard-coded fence list.

---

## 2. Constraints taken from the codebase

| Fact in the repo | Consequence for the proposal |
| --- | --- |
| Extension fences are promoted by a **core rule** (`chess_plugin` registers `_promote` after `yaml_front_matter_parse` (after `block` without front matter), [`plugins/chess/index.py:415-457`](../../src/mathmark/plugins/chess/index.py)); fretboard does the same and "adds no block rule". | New extensions follow this pattern: no new block rules, a core rule that rewrites `fence` tokens. |
| The five renderers in [`renderers/formats.py`](../../src/mathmark/renderers/formats.py) hard-code each token type (`fretboard`, `chess_board`) in every `if/elif` chain. | Adding N engines × 5 formats there does not scale. Needs one dispatch point (section 9.1). |
| [`check.py:40`](../../src/mathmark/check.py) has a hard-coded `_EXTENSION_FENCES` tuple for "did you mean" typo hints. | The list must come from the registry. |
| Chess is **static first, JavaScript second**: SVG in the page, `data-pgn`, `chess-viewer.js`; `_viewer_script_tags` adds the scripts only when the page needs them; `export_viewer_js` copies them for linked output. | Reuse this exact pattern for every engine. |
| Locality is **inconsistent today**: the chess viewer is bundled and "needs no internet connection", but MathJax loads from `cdn.jsdelivr.net` by default (`_MATHJAX_BASE`, [`formats.py:87`](../../src/mathmark/renderers/formats.py)) unless `mathjax_url` is set. | Define one resource policy for all engines (section 9.3) and consider applying it to MathJax later. |
| Security defaults for untrusted input: raw HTML escaped, unsafe attributes dropped, includes confined to `base_dir`, MathJax `\href` guard. | Any engine that evaluates expressions needs a trust gate. |
| `THIRD_PARTY_NOTICES.md` already documents a **GPL-3.0-or-later** viewer (pgn-viewer) and the `viewer: false` opt-out. | Same notice and opt-out mechanism for every bundled engine. Prefer permissive licences. |
| Settings today: front-matter keys (`theme`, `math`, `mathjax_font`, `css`) and CLI flags; CLI `--theme` overrides front matter. There is no config file. | The engine setting reuses front matter + CLI; a project config file is optional. |
| `plugins/math/ast.py` parses the hybrid AsciiMath/Typst/LaTeX grammar, but into a **typesetting** tree (`to_latex`, `to_typst`, `to_dict`). | The `plot` language can reuse the *parser* for formulas, but needs a lowering pass to a small numeric expression IR. It is not free. |

---

## 3. How the comparison is organised

**Locality levels** (a library can offer several):

| Level | Meaning |
| --- | --- |
| **L1** | Runs in the reader's browser from a vendored file. Works offline once the HTML and its `js/` folder are on disk. |
| **L2** | Runs at build time **inside Python** (pip-installable, no other program). |
| **L3** | Runs at build time through an **external program** (TeX Live, `asy`, Node, Chrome). |
| **L4** | Needs the network at build or view time. Rejected as a default for every candidate. |

**Trust tiers** (what the engine does with the document's text):

| Tier | Meaning | Policy |
| --- | --- | --- |
| **T0** | Data only: MathMark parses it, or the engine reads declarative JSON. | Always allowed. |
| **T1** | The engine evaluates expressions or programs (JessieCode, TikZ, Asymptote). | Only with `trusted` set, or with the sandbox flags listed per engine. |
| **T2** | Arbitrary JavaScript from the document (MathBox). | Only at `--allow-html` trust level. |

---

## 4. Code highlighting

### 4.1 Candidates

| | Highlight.js | Prism.js |
| --- | --- | --- |
| Version · licence | 11.12.0 · BSD-3-Clause ✔ | 1.30.0 · MIT ✔ |
| Dependencies | none ✔ | none ✔ |
| Languages | "over 180" in core; a `common` subset and a custom single-file bundle builder ✔ | many; one grammar file per language ○ |
| Server-side use | `hljs.highlight(code, {language}).value` returns HTML in Node ✔ | `Prism.highlight(...)` in Node ○ |
| Auto-detect language | yes (`highlightAuto`) ✔ | no ○ |
| Built-in line numbers / copy / line highlight | **no**: README names none, points to third-party ✔ | plugins: line-numbers, line-highlight, toolbar, copy-to-clipboard ○ |
| Themes | CSS files under `styles/` ✔ | CSS files; extra set in `prism-themes` ✔ |
| Offline | self-host the file or a custom bundle ✔ | self-host; the *autoloader* plugin fetches grammars by URL at runtime, so use a prebuilt bundle offline ○ |
| Maintenance | active; release gap mid-2025 to mid-2026 after a broken release pipeline, per project news ✔ (search result) | v2 in development on the default branch; maintainers "only accept security-relevant PRs"; 1.30.0 dates from 03/2025 ✔ |
| Security | emits escaped HTML; documents an unescaped-HTML warning ○ | same model ○ |

Both are L1 (browser). Neither runs at build time inside Python, which is why **Pygments** is worth a
third option: it is the only highlighter that is L2 and works with JavaScript disabled, in e-mail and in print.

### 4.2 Design

**Fence handling.** A `code_plugin` core rule handles every `fence` and `code_block` that no extension
claims (`math`, `asciimath`, `am`, `fretboard`, `chess`, `pgn` and every registered name are skipped).
It normalises the language, applies options and emits one stable HTML contract:

```html
<pre class="mm-code" data-lang="python"><code class="language-python">…escaped source…</code></pre>
```

Both libraries consume the `language-xxx` class convention, so the contract is engine-neutral.

**Options, Pandoc-compatible,** parsed by the existing attribute plugin (it already supports attribute
blocks on code fences):

````markdown
```python {.numberLines startFrom=10 hl=3,5-7 title="solver.py"}
```
```text {highlighter=none}
```
````

**MathMark owns the chrome.** Line numbers (CSS counters), highlighted lines, title bar and copy button are
a small shared script plus CSS (≈1–2 KB, to be measured). The engine only tokenises. Consequence: the
setting changes colours and language coverage, never features. This removes Prism's one real advantage
(its plugin set) and Highlight.js's one real gap (no plugins).

**Language names.** Authors write one canonical name; a small alias table maps it per engine (for
example HTML is `xml` in Highlight.js and `markup` in Prism ○). Unknown language → plain text. Auto-detect
only with `highlight_auto: true`, because mis-detection is worse than no colour.

**Themes.** `highlight_theme: github` (and so on). The `default` theme already follows the OS light/dark
setting, so the code theme must ship as a light/dark pair inside `@media (prefers-color-scheme: dark)`;
`pubcss` (print) forces light.

**Other formats.**

| Format | Behaviour |
| --- | --- |
| Typst | Already emits ```` ```lang ```` raw blocks, which Typst highlights itself ○. No change. |
| LaTeX | `verbatim` today. Opt-in `latex_code: verbatim \| listings \| minted` (`minted` needs `-shell-escape` and Pygments). |
| Markdown | Fence kept verbatim. |
| Plain | Source as is. |

### 4.3 The setting

| Where | Syntax |
| --- | --- |
| Front matter | `highlighter: prism` and `highlight_theme: github` |
| CLI | `--highlighter prism` (also accepted as `--engine code=prism`) |
| Block | `{highlighter=prism}` |
| Python | `render_mathmark(..., engines={"code": "prism"})` |

Values: `highlightjs` (default), `prism`, `pygments` (optional extra), `none`. Resolution order is in
[section 6](#6-letting-the-user-choose-the-engine).

**Why Highlight.js is the default:** larger language coverage, auto-detect available when wanted,
simplest licence, and a Node API for a possible build-time path. If you prefer Prism, only the default
value changes.

---

## 5. Plots and diagrams

### 5.1 Candidates, side by side

| Candidate | Version · licence | Author writes | L1 browser | L2 Python | L3 external | Static output for print formats | Trust |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **function-plot** | 1.26.0 on npm (master is 2.0.0-0) · MIT ✔ | JS options object: `{data:[{fn:'x^2'}]}` ✔ | ✔ (D3 modules + `built-in-math-eval` + `interval-arithmetic-eval`) | – | jsdom? ○ | none known | T0 if `fn` strings go through those evaluators (not `eval`) ○ |
| **JSXGraph** | 1.14.3 · `MIT OR LGPL-3.0-or-later` ✔ | JS API `board.create(type, args, attrs)`; JessieCode strings ✔ | ✔ no dependencies, SVG or canvas, self-hostable `jsxgraphcore.js` + css ✔ | – | not stated | none known | JSON-only subset T0; JessieCode "prevents access to the DOM" but is not described as a sandbox ✔ → T1 |
| **plotly.js** | 4.3.0 · MIT ✔ | JSON figure `{data, layout, config}` ✔ | ✔ **1.2 MB min / 403 kB gz** (`basic`) to 5.19 MB min / 1.59 MB gz (`strict`, all traces) ✔ | – | **Kaleido ≥ 1.0 needs Chrome installed** ✔ | PNG/SVG/PDF via Kaleido | JSON → T0 ○ |
| **MathBox** | 2.3.2-rc1 · MIT ✔ | JS API; data via callbacks ✔ | ✔ WebGL; `three >= 0.118` peer, README example pins three 0.137 ✔ | – | – | none | needs JS functions → **T2** |
| **Vega / Vega-Lite** | 6.4.0 / 6.5.0 · BSD-3-Clause ✔ | declarative JSON ✔ | ✔ `vega-embed` 7.4.0 depends on `vega-interpreter` (CSP-safe expressions) ✔ | **`vl-convert-python`: embedded V8, no browser or Node; SVG, PNG, JPEG, PDF** ✔ | `vega-cli`: `vg2svg`, `vg2png`, `vg2pdf` ✔ | **SVG/PDF in-process** ✔ | JSON → T0 once `data.url` is policed (vl-convert blocks local files by default, `allowed_base_urls`) ✔ |
| **Plotly JSON Schema** | the schema of plotly.js's figure JSON; `plot-schema.json` ○ | (same JSON as plotly.js) | via plotly.js | validation with the Python `plotly` package ○ | Kaleido | – | **not an engine**: a validator |
| **PGF / TikZ / PGFPlots** | TeX Live; pgfplots 1.18.x ○ | LaTeX | **TikZJax**: WASM TeX, `<script type="text/tikz">`; pgfplots, tikz-3dplot, tikz-cd; self-host `dist` ✔; kisonecat original LPPL-1.3c ✔ | `node-tikzjax` (WASM TeX; last push Feb 2026 per search) ○ | TeX → `dvisvgm`/PDF ○ | **LaTeX output: verbatim, native** | TeX is Turing-complete → T1; run with shell escape off and file access restricted ○. TikZJax's WASM TeX has no filesystem ○ |
| **Asymptote** | 3.16 (CTAN 2026-11-15) ✔ · LGPL-3.0 source; the Windows binary is GPL ✔ | its own language | – (interactive 3D can be exported as WebGL HTML, since 2.54 ✔) | – | `asy` binary + TeX for labels ○ | SVG/PDF/PNG ○ | program → T1; safe mode ("on by default") ○ verify |

### 5.2 What each is actually best at

| Candidate | Best at | Weak at |
| --- | --- | --- |
| function-plot | Explicit/implicit curves with zoom, pan and derivatives; smallest interactive option | Data charts, 3D, any static output |
| JSXGraph | **Dynamic geometry** (points, constructions, sliders), functions, charts; experimental 3D (`view3d`, since 1.4.3) ✔ | No Node/headless path stated; JS-shaped API |
| plotly.js | Scientific and statistical charts, heatmaps, contours, **3D surfaces and scatter** | Weight; static export needs Chrome |
| MathBox | Animated, presentation-grade 3D math scenes | Needs JS functions; version coupling to three.js; "rc" release |
| Vega-Lite | Statistical graphics, facets, **best static pipeline of the group** | Continuous function plots only via `sequence` + `calculate` ○ |
| Plotly JSON Schema | Catching mistakes early with line numbers | It validates; it does not draw |
| TikZ / PGFPlots | Publication figures that match the document fonts; native for LaTeX | HTML needs a pre-render or TikZJax; slow to compile |
| Asymptote | Precise 3D vector diagrams | External binary; no browser path; its own language |

### 5.3 Locality verdict

| | Offline in browser (L1) | In-process at build time (L2) | Needs a program installed (L3) |
| --- | --- | --- | --- |
| function-plot | yes | no | no |
| JSXGraph | yes | no | no |
| plotly.js | yes (heavy) | no | Chrome (for static images) |
| MathBox | yes (WebGL) | no | no |
| Vega-Lite | yes | **yes (`vl-convert`)** | optional (`vega-cli`) |
| TikZ / PGFPlots | via TikZJax (self-hosted WASM) | node-tikzjax ○ | TeX Live |
| Asymptote | no | no | `asy` |

Only Vega-Lite offers a static path with nothing but `pip install`. For function-plot and JSXGraph,
a static image must come from **MathMark's own renderer** (which the `plot` language supplies) or from a
headless browser. This is a point in favour of Layer 2.

### 5.4 Rollout waves for the native fences

| Wave | Fences | Reason |
| --- | --- | --- |
| **1** | `vega-lite`, `plotly`, `function-plot` | Declarative (T0), permissive licences, vl-convert gives a clean static path |
| **2** | `tikz`, `asy` | Natively useful for LaTeX output; need the external-renderer plumbing and caching |
| **3** | `jsxgraph`, `mathbox` | JSXGraph is T1 and only valuable for dynamic geometry; MathBox is T2 and its three.js compatibility is unverified |

Not covered by your list: none of the eight is a flowchart, sequence or graph-layout tool. If you want
those later (Mermaid, Graphviz), they plug into the same registry as native fences.

---

## 6. Letting the user choose the engine

### 6.1 Settings

```yaml
# front matter
engines:
  code: prism
  plot: plotly
  model: model-viewer
```

| Level | Syntax |
| --- | --- |
| Block (property wins over info string, as in chess) | `engine: plotly` inside the block, or `{engine=plotly}` |
| Command line | `--engine plot=plotly --engine code=prism` (and `--highlighter` as an alias) |
| Front matter | `engines:` map as above |
| Project config (new, optional) | `[tool.mathmark.engines]` in `pyproject.toml`, or `mathmark.toml` |
| Python | `render_mathmark(..., engines={"plot": "plotly"})` |

**Proposed precedence:** block › CLI › front matter › config file › `auto`. A block that names an engine
is the author's explicit intent, so it wins. This differs from `--theme`, where the CLI beats front matter;
that is deliberate, because a theme is a deployment choice and an engine can be a content requirement.
(Decision 3 in [section 11](#11-decisions-i-need-from-you).)

### 6.2 What `auto` does

Each engine declares `kinds`, `features`, `formats`, `assets_needed`, `trust_tier`. For a block, the
resolver (1) takes the preference list for the kind and the **output format**, (2) drops engines that cannot
express the features the block uses, are not installed, or violate the trust policy, (3) picks the first one,
(4) always ends with the built-in static fallback. An *explicit* choice that cannot work is not silently
replaced: `mathmark check` reports it and the render falls back with a visible note.

`mathmark engines` lists every engine, version, licence, trust tier and whether its assets are installed
(like `--list-themes` does for themes).

---

## 7. Native language or MathMark language?

### 7.1 The two options

| Criterion | **A. Native passthrough** (fence body = the library's language) | **B. MathMark language** compiled to engines |
| --- | --- | --- |
| Languages to learn | one per engine (JSON, JSON, TeX, asy, JS) | one |
| Switch engine for the same figure | no | **yes** |
| Same source in LaTeX / Typst / Markdown | no: Vega-Lite or Plotly cannot become PGFPlots in general; needs a pre-rendered asset | **yes**: pgfplots, Typst, SVG |
| Feature coverage | 100% of the engine | the common subset only |
| Maintenance | library upgrades are free | a translator per engine, kept in step with each |
| Results look identical across engines | n/a | **no**: sampling, tick formats and defaults differ; "approximately the same" is the realistic goal |
| Security model | per engine, uneven | **one**: formulas are parsed by MathMark and never evaluated as code |
| Static fallback | needs a pipeline per engine | one built-in SVG renderer serves all |
| Diagnostics | per-engine validators | one error format with line numbers |
| AI authoring | models already know Vega-Lite, Plotly and TikZ well | needs the authoring skill updated |

The cost of B is **not** quadratic if the language stays narrow. The value is concentrated in a small
subset used constantly: function curves (explicit, parametric, implicit), data series (line, scatter,
bar) with axes, labels and legend, and `z = f(x, y)` surfaces. Geometry constructions, statistical
grammars, CAD and free-form drawing do not compress into a shared language and should stay native.

### 7.2 Decision: both, in layers

* **Layer 1: native fences.** Fence name = engine (`vega-lite`, `plotly`, `function-plot`, `jsxgraph`,
  `tikz`, `asy`). Body = the library's language. MathMark adds only a thin envelope: caption, `{#id}`,
  size, `static:` fallback options, trust gate, asset handling, validation hook (JSON Schema for Vega-Lite
  and Plotly gives line-numbered errors). Cheap, immediate, de-risks the infrastructure.
* **Layer 2: the `plot` language.** Small, in the existing `name: value` property style, compiled to an IR
  (a dataclass like `Fretboard` and `ChessDiagram`), then to backends. It is where engine choice and
  multi-format output pay off. Add an *eject* command (`mathmark eject`) that prints the compiled native
  spec, so an author who outgrows the language can move that figure to a native fence.
* **No language for diagrams.** TikZ and Asymptote stay native. Domain languages like `fretboard` and
  `chess` remain as they are.

Illustrative syntax (not final):

````markdown
```plot
title: Damped oscillation
x: -2pi..2pi
y: -1.5..1.5
f: e^(-x/4) sin(2x)     {label="damped" color=blue}
f: e^(-x/4)             {label="envelope" style=dashed}
```

```plot
kind: scatter
data: measurements.csv
x: time
y: voltage
engine: plotly
```
````

Formulas use the project's hybrid grammar, parsed by `MathParser`, then lowered to a small numeric
expression IR that every backend can print (JavaScript string for function-plot, `\addplot` expression for
PGFPlots, sampled points for the built-in SVG renderer). CSV data reuses the existing confined CSV loader.

### 7.3 Backends for the `plot` language

| Backend | Level | Covers | Role |
| --- | --- | --- | --- |
| **built-in SVG** (pure Python, no dependency) | L2 | explicit and parametric curves, scatter, line, bar | universal fallback; default for Markdown, plain text and Typst assets |
| function-plot | L1 | explicit and implicit curves, derivative | default HTML engine for function plots |
| plotly | L1 | data series, heatmaps, 3D surface | default HTML engine for data and 3D |
| vega-lite | L1 + L2 | data series | alternative HTML engine; static output via `vl-convert` |
| jsxgraph | L1 | functions with sliders | alternative |
| pgfplots | LaTeX | all of the above | native LaTeX output; HTML only through TikZJax or a TeX pre-render |
| Typst (`lilaq`, MIT ✔) | Typst | series and functions | native Typst output; `typst-py` (Apache-2.0 ✔) can also compile to SVG in-process |

---

## 8. 3D-model visualisation

### 8.1 Candidates

| Candidate | Version · licence | What it is | Formats | Offline notes | Fits a fence? |
| --- | --- | --- | --- | --- | --- |
| **model-viewer** | 4.4.0 · Apache-2.0 ✔ | Web component `<model-viewer>`; depends on `lit` and three.js ✔ | glTF/GLB (+ USDZ for iOS AR) ○; no STL ○ | one `model-viewer.min.js` ○ | **Best**: declarative attributes, no code |
| **Online3DViewer** (the engine behind 3dviewer.net) | 0.18.0 · MIT ✔ | Library + website; README says the repo is "the library behind" the site ✔ | import: 3dm 3ds 3mf amf bim brep dae fbx fcstd gltf ifc iges step stl obj off ply wrl ✔ | bundles three 0.176.0, fflate, pickr ✔; STEP/IGES/BREP via `occt-import-js`, plus draco, rhino3dm, web-ifc loaded as separate libraries ✔ (library path option ○) | Good: embedded API (`EmbeddedViewer`, `Init3DViewerFromUrlList`) exists in the docs index ✔, contents unread |
| **three.js** | 0.187.0 · MIT ✔ | Low-level engine; you write the viewer | any, through loaders; **STLLoader is an official add-on** (`three/addons/loaders/STLLoader.js`) ✔ | ES modules; no wasm | You must write and maintain ~150-300 lines of viewer code ○ |
| **Babylon.js** | 9.37.2 (`core`, `viewer`) · Apache-2.0 ✔ | Full engine; `@babylonjs/viewer` web component (built on `lit`) ✔, its README is still titled "Viewer Alpha" ✔ | glTF, OBJ, STL via `@babylonjs/loaders` ○ | large | Heavy for a document viewer |
| **occt-import-js** | 0.0.23 · **LGPL-2.1** ✔ | WASM wrapper of OpenCascade; **not a viewer** | STEP, IGES, BREP → triangulated JSON mesh "compatible with three.js" ✔ | `occt-import-js.js` loads `occt-import-js.wasm` at runtime ✔ | Consumed through Online3DViewer or three.js |
| **STLLoader** (`three-stl-loader`, 1.0.6, MIT ✔) | – | Format loader. The npm `three-stl-loader` is an unofficial repackage; the three.js forum advises using the official add-on instead ✔ | STL only | none | Not an engine; use the official add-on or the loader built into Online3DViewer |

### 8.2 Locality verdict

| | Browser offline (L1) | In-process Python (L2) | External (L3) |
| --- | --- | --- | --- |
| model-viewer | yes | no | no |
| Online3DViewer | yes, plus its wasm/lib folder | no | no |
| three.js | yes | no | no |
| Babylon.js | yes | no | no |
| occt-import-js | wasm in browser | no | Node |

All are local once vendored. None needs a server. The difference is **weight and format reach**, not
locality. The real locality problem is the **static poster** for print formats (section 9.5).

### 8.3 Recommendation

| Engine | Role | Why |
| --- | --- | --- |
| **Online3DViewer** | default (`auto` for everything except glTF) | One drop-in covers STL, OBJ, PLY, 3MF, STEP, IGES, BREP and glTF; MIT; STEP support already built in |
| **model-viewer** | alternative for `.glb/.gltf` | Best defaults and accessibility; declarative; AR irrelevant offline |
| **three.js (thin MathMark viewer)** | fallback and escape hatch | Only if Online3DViewer's embedding proves limiting (annotations, cut planes, per-face colour) |
| Babylon.js | not recommended | Same capability at higher weight; viewer package still labelled alpha |
| occt-import-js, STLLoader | not exposed | Consumed inside the engines above |

**Format → engine matrix** (what `auto` uses):

| Extension | `auto` picks | Alternatives |
| --- | --- | --- |
| `.glb` `.gltf` | model-viewer if installed, else Online3DViewer | three |
| `.stl` `.obj` `.ply` `.3mf` `.off` | Online3DViewer | three (STLLoader and the other official loaders) |
| `.step` `.stp` `.iges` `.brep` | Online3DViewer (includes occt-import-js) | three + occt-import-js |
| `.fbx` `.3ds` `.dae` `.ifc` `.3dm` | Online3DViewer | none |

Fence sketch:

````markdown
```model
src: parts/bracket.step
caption: Bracket, rev B
up: z
units: mm
camera: iso
poster: parts/bracket.png     # optional; otherwise generated where possible
engine: auto
```
````

`src` is confined to `base_dir`, like includes.

**Practical limits to design for:** many pages hold several models. Browsers cap simultaneous WebGL
contexts (around 16 ○), so viewers must start lazily (poster first, viewer on click or when scrolled into view).

---

## 9. Architecture

### 9.1 One registry, one token

```
FenceExtension(
  names, aliases, kind,                 # "code" | "plot" | "diagram" | "model"
  promote(token, options) -> VisualBlock,
  render(fmt, block, env) -> str,       # fmt in html|latex|typst|markdown|plain
  check(block) -> diagnostics,          # line-numbered, same shape as mathmark check
)
```

* A single `visual` token type carries `meta = {kind, engine, spec, options, fallback, assets, error}`.
  The five renderers get **one** new branch each that calls `registry.render(fmt, token, env)`.
  Existing `fretboard` and `chess_board` can migrate later; they are not required to.
* `check.py` builds its "did you mean" list and its per-fence validation from the registry.
* Errors keep the current convention: a small error box in the page, a line-numbered diagnostic in `check`.

### 9.2 Static first, enhanced second

HTML always contains a complete static fallback inside `<figure class="mm-visual" data-engine="…">`
(SVG, `<img>`, or `<pre>`), and the spec as an inert `<script type="application/json">` (with `</`
escaped, as `_read_css` does for `</style`). One small loader script upgrades blocks, per engine, only for
engines present on the page, and lazily when visible.

### 9.3 Asset packs and the resource policy

* The wheel stays small. It carries only small things (highlighter bundles, the loader, the built-in SVG
  renderer). Large engines are **packs**: a pinned npm tarball with a SHA-256 in a lock file, installed
  with `mathmark assets install plotly` into a user cache, or vendored into a project folder with
  `--vendor DIR` for reproducible builds.
* `resources: inline | linked | cdn`. `inline` for small bundles (as CSS is today), `linked` for big ones
  (the existing `export_viewer_js` model), `cdn` only on request, with pinned versions and SRI hashes.
* Licence notices per pack in `THIRD_PARTY_NOTICES.md`; a per-block `viewer: false` style opt-out keeps
  third-party code off a page. Notes: **JSXGraph** is dual-licensed, so take the MIT option; **occt-import-js**
  is LGPL-2.1, so ship its `.wasm` as a separate, unmodified, linked file with its notice; **CeTZ** is
  LGPL-3.0, so prefer Lilaq (MIT) for Typst. (This is an engineering note, not legal advice.)

### 9.4 External renderers (TeX, `asy`, Chrome)

Optional, never required. Content-hash cache in `.mathmark-cache/`, timeouts, no network, and for TeX
`-no-shell-escape` with `openin_any=p` and `openout_any=p` ○. A missing program is a `check` warning and
the block falls back, not a crash.

### 9.5 Output formats

| Block | HTML | LaTeX | Typst | Markdown | Plain |
| --- | --- | --- | --- | --- | --- |
| **code** | `<pre>` + highlighter (or Pygments spans) | `verbatim`; opt-in `listings`/`minted` | native raw block | fence | source |
| **plot (language)** | engine + SVG fallback | **pgfplots** | Lilaq, or SVG asset | `![alt](plot.svg)` + exported asset (like `fretboard_assets`) | `[Plot: title]` |
| **plot (native)** | engine + static fallback | `\includegraphics` of a pre-rendered PDF (Vega-Lite via `vl-convert`; Plotly via Kaleido+Chrome); TikZ is verbatim | SVG asset | SVG asset | placeholder |
| **diagram** (`tikz`, `asy`) | pre-rendered SVG, or TikZJax | TikZ verbatim; Asymptote as PDF | SVG asset | SVG asset | placeholder |
| **model** | viewer + poster | poster image + caption | poster image | poster + link to the file | `[3D model: name]` |

**Poster generation:** an author-supplied `poster:` always wins. For STL/OBJ/PLY, MathMark can render a flat-shaded
SVG projection in pure Python (the same approach as the fretboard SVG), with mesh decimation for large files. STEP
has no Python path without a CAD kernel, so it needs a supplied poster or a headless-browser screenshot (L3).

### 9.6 Security

* Model paths, CSV and any `data` files are confined to `base_dir`; remote URLs are blocked unless `allow_remote`.
* `trusted_code` (new flag, parallel to `allow_html`) gates T1; `--allow-html` level trust gates T2.
* Vega: use the CSP-safe interpreter, block `data.url` and image URLs by policy. Plotly: validate against the
  schema, restrict link targets. Both Vega-Lite and Plotly gain line-numbered errors from the JSON Schemas.

---

## 10. Phases

| Phase | Deliverable | Done when |
| --- | --- | --- |
| **0 Foundation** | registry, `visual` token, asset packs, resource policy, trust flag, `check` driven by registry, `mathmark engines` | existing chess/fretboard unchanged and tests green; a dummy engine renders in all five formats |
| **1 Code** | `code_plugin`, `highlightjs` / `prism` / `none`, chrome script, theme pair, settings plumbing, example + docs page + tests + `check` rules | same document renders with either highlighter via front matter and via CLI |
| **2 Native fences, wave 1** | `vega-lite`, `plotly`, `function-plot` with schema validation and static fallbacks | each works offline, in LaTeX/Typst/Markdown via asset or placeholder |
| **3 Native fences, wave 2-3** | `tikz`, `asy`, then `jsxgraph`, `mathbox` | external renderers cached and sandboxed |
| **4 `plot` language** | parser, IR, expression lowering, built-in SVG, pgfplots, function-plot, plotly backends; `eject` | one source gives SVG, HTML, pgfplots and Typst |
| **5 3D** | `model` fence, Online3DViewer, model-viewer, poster generation | STL and STEP views offline; poster in print formats |

Every phase also updates `docs/plugins/`, adds an `examples/` file that the test suite renders, and updates
`skills/mathmark-authoring` so AI authors learn the new fences.

---

## 11. Decisions I need from you

1. **Large JavaScript:** asset packs installed on demand (recommended), everything vendored in the wheel
   (simplest; wheel grows by several MB), or CDN-with-SRI as the default?
2. **External programs:** may TeX Live, `asy` and Chrome be *optional* engines (recommended), or must every
   feature work after `uv sync` alone? The second option removes TikZ-to-HTML, Asymptote and Plotly static images.
3. **Precedence** when a block names an engine and the CLI names another: the block wins (recommended)?
4. **Default highlighter:** Highlight.js (recommended) or Prism?
5. **`plot` language scope:** function curves, data series and `z = f(x,y)` only, with no diagram language. Agreed?

## Risks

| Risk | Mitigation |
| --- | --- |
| Plotly weight (1.2-5.2 MB min) | pack, `basic`/`cartesian` bundle by default, lazy start |
| MathBox against current three.js is unverified | wave 3, T2 only, spike first |
| TikZJax forks are fragmented | prefer build-time TeX; treat TikZJax as optional |
| Highlight.js release gap; Prism stagnation | pin and vendor both; the abstraction makes swapping cheap |
| The `plot` language grows into a second plotting library | the "common subset" rule plus `eject` |
| 3D posters for STEP | author-supplied poster; headless screenshot is optional |
| Existing GPL viewer already taints chess pages | unchanged; new engines are MIT/BSD/Apache (JSXGraph via its MIT option) |

## What I could not verify

The fetch proxy refused `highlightjs.org`, `prismjs.com`, `plotly.com`, `vega.github.io`, `mathbox.org`,
`npmjs.com`, `data.jsdelivr.com`, the function-plot and JSXGraph project sites, and the Asymptote site.
Therefore **not measured:** minified sizes of Highlight.js, Prism, function-plot, JSXGraph, MathBox,
model-viewer, Online3DViewer and `occt-import-js.wasm`. **Unconfirmed (○):** Prism autoloader behaviour offline;
function-plot's evaluators being parser-based and any Node path; Vega-Lite `sequence`; Plotly's `plot-schema.json`;
Asymptote safe-mode default and output formats; model-viewer formats; Online3DViewer's embed API and library-path
option; Babylon STL loader; MathBox with three 0.187; `node-tikzjax` maturity. The first spike of each phase should
close the ○ items it depends on before any design is frozen.

## Sources

- Highlight.js: [repo](https://github.com/highlightjs/highlight.js), [package.json](https://unpkg.com/highlight.js/package.json)
- Prism: [repo](https://github.com/PrismJS/prism), [package.json](https://unpkg.com/prismjs/package.json)
- function-plot: [repo](https://github.com/mauriciopoppe/function-plot), [package.json](https://unpkg.com/function-plot/package.json)
- JSXGraph: [repo](https://github.com/jsxgraph/jsxgraph), [changelog](https://github.com/jsxgraph/jsxgraph/blob/master/CHANGELOG.md), [JessieCode](https://github.com/jsxgraph/jessiecode)
- plotly.js: [repo](https://github.com/plotly/plotly.js), [4.3.0 dist README](https://unpkg.com/plotly.js@4.3.0/dist/README.md), [Kaleido](https://github.com/plotly/Kaleido)
- MathBox: [repo](https://github.com/unconed/mathbox), [package.json](https://unpkg.com/mathbox/package.json)
- Vega: [vega](https://github.com/vega/vega), [vega-lite](https://github.com/vega/vega-lite), [vega-interpreter](https://github.com/vega/vega/tree/main/packages/vega-interpreter), [vega-cli](https://github.com/vega/vega/tree/main/packages/vega-cli), [vl-convert](https://github.com/vega/vl-convert)
- TikZ in the browser: [kisonecat/tikzjax](https://github.com/kisonecat/tikzjax), [drgrice1/tikzjax](https://github.com/drgrice1/tikzjax)
- Asymptote: [repo](https://github.com/vectorgraphics/asymptote), [CTAN announcements](https://ctan.org/pkg/asymptote)
- 3D: [model-viewer](https://github.com/google/model-viewer), [Online3DViewer](https://github.com/kovacsv/Online3DViewer), [occt-import-js](https://github.com/kovacsv/occt-import-js), [three.js](https://github.com/mrdoob/three.js), [STLLoader docs](https://threejs.org/docs/pages/STLLoader.html), [Babylon.js](https://github.com/BabylonJS/Babylon.js), [@babylonjs/viewer](https://github.com/BabylonJS/Babylon.js/tree/master/packages/tools/viewer)
- Typst ecosystem: [typst](https://github.com/typst/typst), [CeTZ](https://github.com/cetz-package/cetz), [Lilaq](https://github.com/lilaq-project/lilaq), [typst-py](https://github.com/messense/typst-py)
