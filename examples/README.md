---
title: "Ten MathMark Learning Journeys"
subtitle: "Examples 18–27: explanations, citations and working visual extensions"
lang: en
abstract: >
  Explore ten substantial lessons and reports built from MathMark's current
  math, code, plot, diagram, chess, fretboard and model extensions.
---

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
