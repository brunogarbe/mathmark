# `section_wrapper_plugin`

Heading ids, numbering and `<section>` nesting. Module: `mathmark.plugins.sections`.
Example: [Hierarchical sections in `examples/02_extensions.md`](../../examples/02_extensions.md#sec-sections).

## Behaviour

- Each heading gets a slug id (`## Hello World` becomes `id="hello-world"`; see `slugify`) unless it has an
  explicit `{#id}`. Generated ids get numeric suffixes when they collide; duplicate explicit ids raise
  `ValueError`.
- Headings are numbered hierarchically (`1`, `1.1`, `1.2`, `2`) and written to `data-number`.
- With `wrap_sections=True` each heading and its content is wrapped in a nested `<section>`.

## Options

`section_wrapper_plugin(md, *, wrap_sections=True, auto_slug=True)`. The CLI wraps sections only for HTML
output.

## `env`

Section targets are stored in `env["mathmark_references"]` (`kind`, `id`, `label`, `number`, `href`) for
[xref](xref.md). The rule runs last in the core chain, after attributes have set explicit ids.

## Formats

HTML uses `<section>` and `data-number`; the LaTeX and Typst renderers use their own sectioning commands.

## How the number looks in HTML

The plugin only writes the number (`<h2 data-number="1.2">`); the theme draws it with a CSS `::before` rule
(`content: attr(data-number)`). In the `default` theme and the themes layered on it, the numbers **hang in the
left margin**: they are right-aligned and end just before the heading text, which stays left-aligned at the
text edge. On screens under 600 px and in print they sit inline before the heading. The article's wide left
padding is what leaves room for them. The title in the header is never numbered.

Change the colour with `--mm-section-number-color`, the gap with `margin-right` on the `::before` rule, or
put the numbers back inline with `position: static`; see [themes](../themes.md#colour-roles).
