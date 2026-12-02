# Document structure

## Front matter

YAML between `---` lines at the very top.

<!-- check -->
````markdown
---
title: Compound Interest in One Page
subtitle: A short summary
lang: en
abstract: >
  Compound interest grows a balance by applying the rate to interest already earned.
  This note states the formula and one example.
number-equations: true
---

# Idea {#sec-idea}

The balance after $n$ years is $A = P(1+r)^n$.
````

| Key | Meaning |
| --- | --- |
| `title`, `subtitle` | header; they may contain `$math$` and `*emphasis*` (quote the value in YAML) |
| `abstract` | summary paragraph under the header |
| `authors` | list of `name:` and optional `affiliation:` |
| `lang` | language code (`en`, `pt`) |
| `date` | shown in the header |
| `bibliography` | path or list of `.bib` files |
| `number-equations` | number every display equation |
| `theme` | `default`, `pubcss`, `demo`, `functionplot`, `tufte`, `stix`, `latex`, `longform`, `medium`, `none`, or one of the `mathjax-<font>` themes |
| `mathjax_font` | math font: `default`, or a short name such as `stix2`, `pagella`, `termes`; a misspelt name is reported by `check` |
| `engines` | engine per block kind, e.g. `{plot: vega-lite, map: static, video: link}` |
| `highlighter`, `highlight_theme` | `prism` (default) or `none`; Prism colours |
| `toc` | HTML table of contents sidebar: `left`, `right`, `none` (the theme decides when unset); `## Heading {.no-toc}` leaves a heading out |

## Themes and HTML previews

Use a theme name in front matter, for example `theme: tufte`. The caller's `--theme` / `theme=`
overrides that name. The chosen theme sets page styles, the MathJax font and extension defaults
such as chess board size, colours and viewer settings. Properties inside a chess block override
its theme defaults; the block's `theme:` means board colours, not the page theme.

For a custom theme, export a starting point and pass the TOML path when rendering:

```text
mathmark --theme tufte --export-theme style
mathmark summary.md --theme style/tufte.toml -o style/preview.html
```

Relative theme paths resolve beside the input document. Edit the exported `style/css/` sheets;
rendering a preview beside the theme reuses them in place. In TOML, `extends = "default"` adds
CSS after the parent's sheets and replaces other values. Theme file paths are not accepted in
front matter. Its `css:` entries are linked URLs/paths; trusted caller `--css` files can be read
and copied or embedded.

A theme can also set `template = "site.html"` under `[base]`: the HTML page around the document, a file
of `templates/` beside the theme file (the export copies `templates/page.html`). It uses `{{name}}`
placeholders only: `{{content}}`, `{{head}}` and `{{scripts}}` are required, `{{lang}}`, `{{title}}`,
`{{css}}`, `{{header}}`, `{{toc}}`, `{{bibliography}}` and `{{fm.key}}` are optional, and any other name is an error.
A template is chosen by the theme file, never by front matter.

CLI HTML output links a `css/` folder beside the page by default. Keep it, `js/` and any media
assets with the page. `--embed-css` embeds styles and small scripts; large engine packs and
local media can still require accompanying files.

## Headings, ids, attributes

For long HTML documents, configure the contents sidebar with front matter. The caller's
`--toc left|right|none` overrides its position. Named themes provide defaults; custom page
templates need `{{toc}}` in the body. Fragments and non-HTML formats have no sidebar.

<!-- check -->
````markdown
---
title: Navigable notes
toc:
  position: left
  depth: 3
  collapsed: true
  numbers: true
  min: 2
  title: Contents
---

# Model {#sec-model}

## Assumptions {#sec-assumptions}

State the assumptions before deriving a result.

# Results {#sec-results}

Refer back to [[#sec-model]].
````

`depth` counts nesting levels (1–6), not the absolute heading number. `min` counts the
entries retained at that depth. `toc: false` disables the sidebar; `toc: true` uses the
theme's side, or right when the theme disables it. Mark an individual heading with
`{.no-toc}` to omit it. Unknown option names and invalid values are checker warnings.
Inspect the exported page at wide and narrow widths when navigation matters.

Headings are numbered automatically (the theme shows the number in the left margin) and get an id from their text. Give a stable id with
`# Title {#sec-name}`. Attributes `{#id .class}` also work on paragraphs and fences. Ids must be
unique; reusing one is an error.

## Statements: theorem, lemma, definition, proof

Kinds: `theorem lemma proposition corollary definition example remark proof`. Other names (such as
`note`) are not containers and show up as text, which `mathmark check` reports.

<!-- check -->
````markdown
---
title: Squares
---

::: definition #def-square title="Square number"
A number of the form $n^2$ with $n \in \mathbb{N}$.
:::

::: theorem #thm-odd title="Odd sum"
The sum of the first $n$ odd numbers is $n^2$.
:::

::: proof
By induction: $1 = 1^2$, and $n^2 + (2n+1) = (n+1)^2$.
:::

Using [[#def-square]], [[#thm-odd]] follows from induction.
````

Statements with an `#id` are numbered per kind and referenced with `[[#id]]` ("Theorem 1").

## Figures, images and tables

<!-- check -->
````markdown
---
title: Figures and Tables
---

::: figure #fig-flow caption="Request flow"
![Request flow](https://example.com/flow.png)
:::

| Chord | Tones |
| --- | --- |
| Am | A C E |
| C | C E G |

See [[#fig-flow]]. A local image file that does not exist is reported as a warning.
````

Ordinary Markdown tables, lists, footnotes (`[^1]`), emphasis and links all work. A CSV file becomes
a table with `![Caption](data/file.csv){as=table #tbl-data}`.

## Citations and bibliography

Put the entries in a `::: bibtex` block (or in a `.bib` file listed under `bibliography:`) and cite
with `[@key]`. Citations to keys that are not in the bibliography are errors; cite only real works.

<!-- check -->
````markdown
---
title: Notes on Parsing
---

Parsers are well studied [@aho86], and generators extend them [@aho86; @knuth65, pp. 12-14].

::: bibtex
@book{aho86,
  author = {Aho, Alfred V. and Sethi, Ravi and Ullman, Jeffrey D.},
  title = {Compilers: Principles, Techniques, and Tools},
  year = {1986},
  publisher = {Addison-Wesley}
}

@article{knuth65,
  author = {Knuth, Donald E.},
  title = {On the Translation of Languages from Left to Right},
  journal = {Information and Control},
  year = {1965}
}
:::
````

Citation forms: `[@key]`, `[@a; @b]`, `[see @key, pp. 10-12]`. A bare `@key` in running text is not
a citation.

Prefixes and locators survive HTML, LaTeX, Typst, Markdown and plain-text exports.
Markdown retains citation syntax and bibliography declarations for parsing again.
For verse, a poem header can use `author="..."` for a credit and
`cite="[@key, ll. 1–4]"` for its source; the poetry reference covers that environment.

## Cross-references

`[[#id]]` links to any id: a section (shows its heading), an equation (`Equation N`), a figure or
fretboard or chess board (`Figure N`), a table (`Table N`), a statement (`Theorem N`)
or a poem (its title, or `Poem` when untitled).
`[[#id|custom text]]` overrides the text. An id that does not exist is an error.

## Splitting a document

`!include part.md` on its own line inserts another file; a missing or circular include is an error.
Includes stay inside the document's folder.
