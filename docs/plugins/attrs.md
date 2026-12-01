# `advanced_attrs_plugin`

Attribute blocks `{#id .class key=value}`. Module: `mathmark.plugins.attrs`.
Example: [Custom attributes in `examples/02_extensions.md`](../../examples/02_extensions.md#sec-attrs).

## Syntax

| Attribute | Form |
| --- | --- |
| id | `#intro` |
| class | `.hero` (repeatable) |
| key/value | `key=bare`, `key="quoted"`, `key='single'` |
| boolean | `key` alone |

Where the block goes:

- **Headings and paragraphs:** at the end of the text: `# Title {#sec .hero}`.
- **Inline elements:** touching the element: `[link](url){.button}`, `*em*{.x}`, `` `code`{.snippet} ``,
  `![alt](img.png){width=10}`. With a space in between, the block applies to the enclosing paragraph.
- **Fences:** in the info string: ```` ```python {#demo .highlight} ````.
- **Tables, blockquotes, lists, rules:** an attributes-only paragraph right after the element.

## Safety

`on*` handlers and `javascript:`, `vbscript:` and `data:` URLs in `href`/`src`-like attributes are dropped
unless `advanced_attrs_plugin(md, allow_unsafe=True)` (CLI: `--allow-html`).

## Notes

Explicit ids must be unique (duplicates raise `ValueError` in the sections plugin). Attributes become
plain HTML attributes, so other output formats ignore them.
