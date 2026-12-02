---
title: "MathMark Example Gallery"
subtitle: "CommonMark, core extensions and learning journeys"
lang: en
abstract: >
  Start with standard Markdown and the core MathMark extensions, then explore
  lessons and reports using math, code, plots, diagrams, chess, fretboards and models.
---

# Start with Markdown

| Example | Markdown source | Rendered page | Features |
| --- | --- | --- | --- |
| 01. CommonMark | [Standard Markdown](../examples/01_commonmark.md) | [HTML](../output/01_commonmark.html) | Headings, paragraphs, emphasis, lists, quotes, code, links, images and escapes |
| 02. Extensions | [Core MathMark extensions](../examples/02_extensions.md) | [HTML](../output/02_extensions.html) | Includes, front matter, attributes, BibTeX, citations, containers, sections and cross-references |

# Choose a journey

Each document has source citations, worked explanations and a practice question
or replication challenge. The scientific paper uses explicitly synthetic records;
the investing lesson uses hypothetical scenarios. Teaching datasets and the robot
model are original project assets, rather than downloaded third-party media.

| Example | Markdown source | Rendered page | Features to explore |
| --- | --- | --- | --- |
| 18. Scientific paper | [Pendulum study](../examples/18_scientific_paper.md) | [HTML](../output/18_scientific_paper.html) | CSV table, fit and residual plots, equations, reproducible Python |
| 19. Guitar method | [Twenty-minute session](../examples/19_guitar_method.md) | [HTML](../output/19_guitar_method.html) | Chord and scale fretboards, practice loop, frequency plot |
| 20. Rust tutorial | [Sensor reader](../examples/20_rust_tutorial.md) | [HTML](../output/20_rust_tutorial.html) | Highlighted Rust, ownership diagram, errors and borrowing |
| 21. Chess openings | [Four opening plans](../examples/21_chess_openings.md) | [HTML](../output/21_chess_openings.html) | Annotated PGN and Italian, Queen's Gambit, Sicilian and Caro-Kann boards |
| 22. Calculus | [Visual calculus lab](../examples/22_calculus_lab.md) | [HTML](../output/22_calculus_lab.html) | Secants, tangents, accumulation and numerical-error plots |
| 23. Quantum mechanics | [Particle in a box](../examples/23_quantum_mechanics.md) | [HTML](../output/23_quantum_mechanics.html) | Wave functions, probability, energy and interference plots |
| 24. Investing | [Investor's laboratory](../examples/24_investing.md) | [HTML](../output/24_investing.html) | Compounding, real balances, fee drag and constructed portfolio paths |
| 25. Aerodynamics | [Airfoil budget](../examples/25_aerodynamics.md) | [HTML](../output/25_aerodynamics.html) | Force diagram, lift and drag curves, efficiency and Python |
| 26. Control simulation | [Close the loop](../examples/26_control_simulation.md) | [HTML](../output/26_control_simulation.html) | Feedback block diagram, analytic curves and Python simulation |
| 27. 3D engines | [Robot scene tree](../examples/27_3d_scene_graphs.md) | [HTML](../output/27_3d_scene_graphs.html) | Embedded original glTF, PNG poster, scene tree and Three.js source |

# Render and validate

Three media examples include original, ready-to-use score and recording assets:

| Example | Markdown source | Rendered page | Features |
| --- | --- | --- | --- |
| 29. Local media | [Audio and video](../examples/29_local_media.md) | [HTML](../output/29_local_media.html) | Video.js, native controls, captions and clip looping |
| 30. Tablature | [Guitar notation](../examples/30_tablature.md) | [HTML](../output/30_tablature.html) | Guitar Pro, alphaTex, synthesized playback and compact references |
| 31. Synchronized lesson | [Follow the performance](../examples/31_synchronized_guitar.md) | [HTML](../output/31_synchronized_guitar.html) | Video/audio sync, YAML timing map and an included chapter |

Ten examples cover the engineering-diagram fences. Example 32 is an overview with one small block of each dialect;
examples 33 to 41 each teach one dialect in depth, with the source of every block listed next to its drawing and the
hand calculation that checks the printed numbers:

| Example | Markdown source | Rendered page | Features |
| --- | --- | --- | --- |
| 32. Engineering diagrams | [All `eng-*` fences](../examples/32_engineering_diagrams.md) | [HTML](../output/32_engineering_diagrams.html) | The shared envelope (units, labels, options) and one block per dialect |
| 33. Circuits | [`eng-circuit`](../examples/33_eng_circuit.md) | [HTML](../output/33_eng_circuit.html) | Netlists, layout hints, op-amps and transistors, exact transfer function H(s), poles and Bode data |
| 34. Logic | [`eng-logic`](../examples/34_eng_logic.md) | [HTML](../output/34_eng_logic.html) | Boolean expressions to gates, ANSI and IEC symbols, truth tables, a full adder |
| 35. Timing | [`eng-timing`](../examples/35_eng_timing.md) | [HTML](../output/35_eng_timing.html) | WaveJSON waveforms, buses, edges and nodes, register bit fields |
| 36. Block diagrams | [`eng-block`](../examples/36_eng_block.md) | [HTML](../output/36_eng_block.html) | Feedback loops, PI control with a disturbance, closed-loop transfer function and step response, RF chains |
| 37. Mechanics | [`eng-mech`](../examples/37_eng_mech.md) | [HTML](../output/37_eng_mech.html) | Mass-spring-damper chains, rotational systems, equations of motion and natural frequencies |
| 38. Free-body diagrams | [`eng-fbd`](../examples/38_eng_fbd.md) | [HTML](../output/38_eng_fbd.html) | Particles and rigid bodies, friction laws, inclines, kinetic diagrams, cut beams, ropes and pulleys |
| 39. Optics | [`eng-optics`](../examples/39_eng_optics.md) | [HTML](../output/39_eng_optics.html) | Thin-lens ray diagrams, real-ray traces and spot diagrams, interferometer benches |
| 40. Beams and frames | [`eng-beam`](../examples/40_eng_beam.md) | [HTML](../output/40_eng_beam.html) | Shear, moment and deflection diagrams, indeterminate beams, portal frames and trusses |
| 41. Response plots | [`eng-plot`](../examples/41_eng_plot.md) | [HTML](../output/41_eng_plot.html) | Step, Bode with margins, root locus, Nyquist, constellations, eye diagrams and BER curves |
| 42. Poetry | [Lines, stanzas and attribution](../examples/42_poetry.md) | [HTML](../output/42_poetry.html) | Preserved whitespace, hanging continuations, author credits and bibliography citations |
| 43. Table of contents | [A sidebar beside the page](../examples/43_toc.md) | [HTML](../output/43_toc.html) | Left or right sidebar from the theme or `toc:`, folding by level, scroll-spy, drawer on narrow screens |

After rendering, run `uv run mathmark serve output --port 8000` and open
[the local media example](http://127.0.0.1:8000/29_local_media.html). This serves
everything locally, including byte ranges needed for media seeking.

For a YouTube video, see [example 12: video](../examples/12_video.md) and its
[rendered page](../output/12_video.html): a privacy-enhanced embed, start and end times
and a link-only mode. Playing it needs an internet connection.

For geographic visuals, also see [example 28: maps](../examples/28_maps.md)
and its [rendered page](../output/28_maps.html). It demonstrates Leaflet/GeoJSON over
OpenStreetMap, an offline schematic and a credential-free Google place-link fallback.

From the project root:

```bash
uv run python examples/run_all.py
uv run mathmark examples/README.md -o output/index.html
uv run mathmark check --strict examples/26_control_simulation.md
```

Open `output/index.html` for the catalogue. Keep its adjacent `css/` and `js/`
folders when copying the rendered pages: interactive engines are local files.
MathJax and some font themes still use their configured CDN resources.

To browse both the source links and rendered pages over HTTP, serve the **project
root** and open `http://127.0.0.1:8000/output/index.html`:

```bash
uv run python -m http.server 8000 --bind 127.0.0.1
```

The runner automatically discovers numbered Markdown examples. To try other
formats, use the existing output switches:

```bash
uv run mathmark examples/18_scientific_paper.md -f latex -o output/paper.tex
uv run mathmark examples/22_calculus_lab.md -f typst -o output/calculus.typ
uv run mathmark examples/26_control_simulation.md -f plain -o output/control.txt
```

Plots have static SVG fallbacks. Native Mermaid diagrams become source blocks in
non-HTML formats; the model uses its poster for LaTeX and Typst. These outputs do
not execute the tutorial code. Running a Rust program requires Rust; the optional
control-library cross-check requires `numpy` and `control`; the Three.js source
belongs in a separate browser demo project.

# Reproduce the original assets

```bash
uv run python examples/generate_learning_assets.py
```

The generator uses only the standard library. It writes:

- `data/pendulum-study.csv`: synthetic ten-period records, theoretical squared
  periods and regression residuals; the imposed timing errors are documented in
  the paper and generator.
- `data/control-response.csv`: exact analytic unit-step responses sampled every
  0.05 seconds.
- `data/portfolio-paths.csv`: six invented annual return periods, with no trading
  costs or taxes and annual rebalancing of the equal-weight mix.
- `data/teaching-robot.gltf` and `data/teaching-robot.png`: an original hierarchical
  model with an embedded buffer, plus a deterministic software-rendered poster.

No experiment, market history or externally sourced 3D asset is implied by these
files. Each lesson distinguishes its mathematical assumptions from observations.
