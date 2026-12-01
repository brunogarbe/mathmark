# `academic_containers_plugin`

Figures, theorem-like statements and CSV tables. Module: `mathmark.plugins.containers`.
It registers three plugins that can also be used separately: `figure_plugin`, `theorem_plugin` and
`csv_table_plugin`. Example: [Academic containers in `examples/02_extensions.md`](../../examples/02_extensions.md#sec-containers).

## Statements

```markdown
::: theorem #thm-cauchy .important title="Cauchy-Schwarz Inequality"
Body in normal Markdown, including $math$.
:::
```

Recognised kinds (a fixed set, `STATEMENT_KINDS`): `theorem lemma proposition corollary definition example
remark proof`. Other names (`::: note`) are **not** containers and render as plain text.

- `#id` and `.class` are attached to `<div class="statement theorem">`.
- `title="..."` is rendered, escaped, in `<div class="statement-title">`; the div is empty without a title.
- Statements with an `#id` are numbered per kind and usable with `[[#id]]` ("Theorem 1").

## Figures

```markdown
::: figure #fig-arch caption="Plugin pipeline"
![alt](diagram.png)
:::
```

Renders `<figure>`. The parameters work like those of statements: `#id` (or `{#id}`) and `.class` become
attributes, and `caption="..."` is shown as a `<figcaption>`. Figures with an id (and fretboard and chess
diagrams) are numbered for cross-references: `[[#fig-arch]]` reads "Figure 1 (Plugin pipeline)".

## CSV / TSV tables

```markdown
![Benchmark results](data/benchmarks.csv){as=table #tbl-bench}
```

The first row is the header. The image text becomes the table caption.

## Options

`academic_containers_plugin(md, *, base_dir=None, allow_outside_base=False)`. The path options apply to CSV
files, which are ignored when outside `base_dir` unless `allow_outside_base=True`.

## Formats

HTML as above; LaTeX maps statements to theorem-style environments and figures to `figure`; Markdown
round-trips the `:::` blocks; Typst and plain text print labelled blocks.

LaTeX and Typst preserve statement titles, figure captions and reference targets. Local figure images
are copied beside the exported document through `visual_assets`; the Python API exposes these in
`env`, and the CLI writes them automatically. Remote images and formats the native renderer cannot
embed retain their alt text as a link. Plain text retains titles, captions and image descriptions.
