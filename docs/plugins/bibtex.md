# `bibtex_plugin`

Embedded and external bibliographies. Module: `mathmark.plugins.bibtex`.
Example: [BibTeX bibliography in `examples/02_extensions.md`](../../examples/02_extensions.md#sec-bibtex).

## Syntax

```markdown
::: bibtex
@article{doe99,
  author  = {Doe, Jane},
  title   = {A Study on Parsers},
  journal = {Journal of Parsing},
  year    = {1999}
}
:::
```

External files go in the front matter: `bibliography: refs.bib` (or a list), resolved against `base_dir`.
Field values may be `{braced}`, `"quoted"` or bare. BibTeX markup (`{\"o}`, `\'e`, `--`, `{Title}`,
`\textit{..}`) is converted to Unicode by `clean_bibtex_text`.

## Options

`bibtex_plugin(md, *, render_in_place=False, base_dir=None)`

- `render_in_place=True` renders the `<section id="bibliography">` where the block sits. Otherwise the
  block is hidden and entries stay in `env["bibliography"]` for [citations](citations.md).
- `env["render_bibtex_in_place"]` has the same effect per document.

## `env` and tokens

- Token `bibtex_block`; entries are parsed into `env["bibliography"]`: a dict
  `key -> BibEntry(entry_type, key, fields)`.
- Public helpers: `parse_bibtex_entries`, `parse_bibtex_fields`, `render_bibliography_html`.
- Entry types are stored lower-case.

## Formats

HTML renders `<ol>` items with `id="ref-<key>"`. LaTeX emits a `thebibliography`
environment, Typst lists labelled reference entries, and plain text lists the
entries. Markdown retains `::: bibtex` declarations under a References heading,
so citations can resolve when the exported Markdown is parsed again.

[Poetry](poetry.md) shares this bibliography: `cite="[@key, ll. 1–4]"` references
the source edition, while `author="..."` sets a displayed poet credit. When the
author is omitted and exactly one entry is cited, its author supplies that credit.
Use a separate explicit poet credit when the cited collection has a different author.
