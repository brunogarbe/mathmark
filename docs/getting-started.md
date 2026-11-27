# Your first document

MathMark needs Python 3.10 or newer. From a checkout, install its dependencies:

```powershell
uv sync
```

See [installation](install.md) for the standalone command, wheel installation
and the Windows, Linux and macOS installer scripts.

Save the following as `hello.md`:

````markdown
---
title: My first MathMark document
---

# A small calculation

The sum of the first $n$ positive integers is $n(n+1)/2$.

```fretboard {#am-chord}
chord: Am
shape: x02210
orientation: vertical
```

See [[#am-chord]] for the A minor chord shape.
````

Validate it, then render an HTML page:

```powershell
uv run mathmark check hello.md
uv run mathmark hello.md -o output/hello.html
```

Create the `output` directory first if it does not exist. Keep exported CSS,
JavaScript and assets beside the HTML when moving it. Local media and score
examples can open directly; serve the folder for enhanced video controls:

```powershell
uv run mathmark serve output --port 8000
```

Open `http://127.0.0.1:8000/hello.html`. Mathematical typesetting in HTML uses
MathJax; the default MathJax URL needs internet unless you configure a local copy.

The same source can produce other formats:

```powershell
uv run mathmark hello.md -f latex -o output/hello.tex
uv run mathmark hello.md -f typst -o output/hello.typ
uv run mathmark hello.md -f plain -o output/hello.txt
```

LaTeX and Typst commands write source for their respective typesetting systems.
Interactive features use the documented static or textual fallbacks in formats
that cannot play them.

Continue with the [authoring guide](guides/authoring.md),
[command-line reference](guides/cli.md), or [examples gallery](examples/index.md).
