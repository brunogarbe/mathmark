# `yaml_front_matter_plugin`

YAML metadata at the top of the document. Module: `mathmark.plugins.front_matter_ex`.
Example: [YAML front matter in `examples/02_extensions.md`](../../examples/02_extensions.md#sec-front-matter).

## Syntax

```markdown
---
title: "My *Paper* with $E = mc^2$"
authors:
  - name: Ada Lovelace
    affiliation: Analytical Engine Institute
abstract: >
  Short summary.
---
```

Built on `mdit_py_plugins.front_matter`; the block is removed from the rendered body.

## Keys used by MathMark

| Key | Used by | Effect |
| --- | --- | --- |
| `title`, `subtitle`, `authors[].name/affiliation`, `abstract` | HTML, LaTeX, plain, Markdown renderers | Document header. |
| `date` | renderers | Shown in the header where supported. |
| `lang` | HTML | `<html lang>` (default `en`). |
| `theme`, `css`, `pubcss_path` | HTML | Theme (`default`, `pubcss`, `demo`, `functionplot`, `tufte`, `stix`, `latex`, `longform`, `medium`, `none`, or one of the `mathjax-<font>` themes), extra linked stylesheets, replacement base sheet. See [themes](../themes.md). |
| `toc` | HTML | Table of contents sidebar: `left`, `right`, `none`, `true`/`false`, or a mapping (`position`, `depth`, `collapsed`, `numbers`, `min`, `title`). Overrides the theme's `[toc]`; `--toc` overrides this. See [themes](../themes.md#table-of-contents). |
| `mathjax_font` | HTML | MathJax 4 font for math: `mathjax-stix2`, short form `stix2`, a font URL, or `default` (New Computer Modern, MathJax's own font). Defaults to the font matching the theme: the `default` theme uses New Computer Modern, `pubcss` uses Termes (Times), `demo` uses Pagella (Palatino). An unknown name (a typo such as `dafault`) falls back to the theme's font so equations still draw, and `mathmark check` reports it. |
| `mathjax_url` | HTML | Override the MathJax script URL (then no font is forced). |
| `highlighter`, `highlight_theme` | HTML | Code highlighting: `prism` (default) or `none`, and the Prism colours. See [code](code.md). |
| `engines` | HTML | Engine per kind of block, e.g. `engines: {plot: vega-lite, map: static, video: link}`. See [visuals](visuals.md), [map](map.md) and [video](video.md). |
| `bibliography` | [bibtex](bibtex.md) | Path or list of `.bib` files to load. |
| `resource-path` | [include](include.md) | Extra directories searched for includes. |
| `math` | [math](math.md) | Document math dialect: `auto`, `hybrid`, `latex` or `typst` (`asciimath` means `hybrid`). |
| `number-equations` | [math](math.md) | Number every display equation. |
| `math-bb`, `math-bbb`, `math-rm`, `math-vec`, `math-vec-style` | [math](math-hybrid.md#symbol-styles-from-the-front-matter) | Symbols drawn bold, blackboard bold, upright or as vectors in every formula of the document: `math-rm: [d, e, i]`. |

## Math and Markdown in `title`, `subtitle` and `abstract`

These three fields are parsed as inline Markdown with all inline plugins, so `$...$` math (any dialect),
`*emphasis*`, code spans, citations and cross-references work:

```yaml
title: "Energy $E = m c^2$ and *more*"
subtitle: "On $x/y$"
abstract: "We show that $a_1 + b_2 = c$."
```

Quote such values in YAML because `$` and `*` are otherwise easy to misread. Raw HTML is escaped unless
`--allow-html` is given.

| Output | Result |
| --- | --- |
| HTML | `<h1>`, subtitle and abstract contain the rendered math for MathJax. The `<title>` element is plain text with the math shown as its source. |
| LaTeX | `\title{... \\ \large subtitle}` and an `abstract` environment, with math converted to LaTeX. |
| Plain text | Title as plain text, math as its source. |

The nested parse uses its own counters and citation tracking, with copies of the document's lookup
data, so math in the header does not consume equation numbers or add citations. Forward
cross-references are resolved after the body targets have been collected. Results are stored in
`env["front_matter_rendered"]` (field to HTML) and
`env["front_matter_tokens"]` (field to inline tokens). Fields the plugin handles are listed in
`INLINE_FIELDS`. Author names and affiliations are still plain text.

## Options

`yaml_front_matter_plugin(md, *, render_header=False, strict=False)`

- `render_header`: render a minimal `<header class="article-header">` (title and subtitle) where the block
  appeared.
- `strict`: raise `ValueError` on invalid YAML. By default a warning is issued, the message is stored in
  `env["front_matter_error"]` and the body still renders.

## `env`

Writes `env["front_matter"]` (a dict; non-mapping YAML becomes `{}`), `env["resource_paths"]` and
`env["front_matter_error"]`. The `css` key is only ever *linked*, never read from disk, so untrusted
documents cannot pull in local files.
