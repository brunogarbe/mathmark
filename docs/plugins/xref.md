# `xref_plugin`

Cross-references to sections, equations, figures, tables, statements and poems.
Module: `mathmark.plugins.xref`.
Example: [Cross-references in `examples/02_extensions.md`](../../examples/02_extensions.md#sec-main).

## Syntax

```markdown
See [[#eq-euler]], [[#sec-intro]] and [[#thm-main|the main theorem]].
```

`[[#id]]` and `[[id]]` are equivalent; `|label` overrides the displayed text.

## Resolution

The target is looked up in the references collected during the core phase:

| Kind | Default text |
| --- | --- |
| section | the heading text |
| equation | `Equation N` |
| figure (including fretboards and chess boards) | `Figure N` (or `Figure N (title or caption)`) |
| table | `Table N` |
| theorem, lemma, ... | `Theorem N` |
| poem | its title, or `Poem` when untitled |

Output is `<a class="xref" href="#id" data-ref="id">`; unknown targets become
`<span class="missing-ref" data-ref="id">`. Labels are HTML-escaped.

## Options and `env`

`xref_plugin(md)` has no options. It collects targets in `env["mathmark_references"]`
and resolves references from that mapping, so it must be registered after the
plugins that create targets (the CLI registers it last). `env["references"]` is
reserved for markdown-it's Markdown link definitions. Counters are per kind,
in document order.

[Fretboard Markdown](fretboard.md) diagrams participate as figures. Add an ID to
the fence, such as ```` ```fretboard {#fig-am} ````, then reference it with
`[[#fig-am]]`. A titled diagram resolves to `Figure N (title)`.

[Poems](poetry.md) use an id on their opening line, such as
`::: poem #poem-evening title="Evening"`. `[[#poem-evening]]` displays `Evening`;
poems do not receive figure or theorem numbers.

## Formats

HTML links as above; plain text prints the resolved label and Markdown emits a
local link. LaTeX and Typst use native reference syntax for numbered targets and
named hyperlinks for poems.

Exported equations and diagrams retain their target IDs. In Markdown, fretboards and engineering
diagrams become SVG images with `{#id}` attributes, so the generated local links still reach them.
