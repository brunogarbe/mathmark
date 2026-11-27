# Authoring documents

Start each document with YAML front matter and a `title`. Write ordinary
Markdown for prose, headings, lists, links and tables. Add the extensions that
help explain the subject:

| Task | Reference |
| --- | --- |
| Equations and mathematical notation | [Math](../plugins/math.md) and [hybrid notation](../plugins/math-hybrid.md) |
| Citations and a bibliography | [Citations](../plugins/citations.md) and [BibTeX](../plugins/bibtex.md) |
| Poems, verse layout and author credits | [Poetry](../plugins/poetry.md) |
| Theorems, proofs, figures and CSV tables | [Containers](../plugins/containers.md) |
| Function plots and data charts | [Plots](../plugins/plot.md) |
| Engineering schematics and analysis | [Engineering diagrams](../plugins/engdiag.md) |
| Native diagram languages and 3D models | [Visuals](../plugins/visuals.md) |
| Guitar chord shapes and scales | [Fretboards](../plugins/fretboard.md) |
| Musical scores and synchronized lessons | [Tablature](../plugins/tablature.md) and [local media](../plugins/media.md) |
| Chess positions and annotated games | [Chess](../plugins/chess.md) |
| Geographic maps | [Maps](../plugins/map.md) |

Keep source files, included chapters and their assets together. Local paths
resolve beside the authoring document; media paths inside included chapters
resolve beside that chapter. See the [include reference](../plugins/include.md)
for path confinement and resource-path settings.

Use `{#id}` for explicit labels and `[[#id]]` to refer to them. Labels survive
the supported output formats; the [cross-reference reference](../plugins/xref.md)
explains numbering and custom link text.

Run the checker as part of authoring:

```powershell
uv run mathmark check document.md
uv run mathmark check --strict document.md
```

The renderer keeps a broken figure visible as an error or fallback so the rest
of a document can still be read. The checker reports mistakes with line numbers;
`--strict` treats warnings as failures too. Features implemented by browser
libraries also need a visual and playback check in the exported HTML.

For quoted verse, use `::: poem`, preserve source whitespace, and keep attribution
in `author="..."` and `cite="[@key, locator]"` header attributes. Reuse the existing
bibliography and `!include` commands. The [poetry reference](../plugins/poetry.md)
explains stanza boundaries, wrapping and author inference, and
[example 42](../../examples/42_poetry.md) shows a complete working example.

When using an AI, the [portable skills](../ai-authoring.md) supply the same syntax
and citation rules. Save the authored Markdown directly; a Markdown export may
convert other extensions, including fretboards, into asset links.

The [examples gallery](../examples/index.md) offers source downloads and pages
rendered by the same MathMark pipeline used by the command line.
