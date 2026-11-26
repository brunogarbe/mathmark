# `citation_plugin`

Pandoc-style inline citations. Module: `mathmark.plugins.citations`.
Example: [`examples/06_citations.md`](../../examples/06_citations.md).

## Syntax

```markdown
[@doe99]                          single
[@doe99; @smith2000]              group
[see @knuth1984, pp. 99-101]      prefix and locator
[@einstein1905, sec. 2; @lamport1994]
```

Each `;`-separated item is `[prefix] @key [, suffix]`. Prefix and suffix are free text without `@`, `;` or
brackets and are HTML-escaped. Keys may contain letters, digits and `_ : - .`; trailing punctuation is
treated as text. A bracket followed by `(`, `[` or `:` is a link or reference definition, not a citation, and
`a@b.com` is not matched. Bare `@key` in running text is **not** parsed (unlike Pandoc).

Prefix and suffix are rendered in HTML only; LaTeX, plain, Typst and Markdown output use the keys.

## Resolution

Citations are resolved against `env["bibliography"]` (from [bibtex](bibtex.md)):

- Found: `<span class="citation">(<a class="citation-item" data-key=...>Author, Year</a>)</span>`
  linking to `#ref-<key>`.
- Missing: the item gets class `missing` and the text `@key?`.
- `env["cited_keys"]` and `env["missing_citations"]` record what was used.

## API

`citation_plugin(md)` has no options. Helpers: `CitationItem(key, prefix, suffix)` and
`parse_citation_group(raw)`.
