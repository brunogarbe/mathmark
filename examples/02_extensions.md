---
title: "MathMark Core Extensions with *Markdown* and $E = m c^2$"
subtitle: "Example 02: Includes, metadata, attributes, bibliography, citations, containers, sections and cross-references"
authors:
  - name: "Ada Lovelace"
    affiliation: "Analytical Engine Institute"
  - name: "Alan Turing"
    affiliation: "Bletchley Park"
date: "2026-11-14"
bibliography: data/references.bib
abstract: "This document combines the core MathMark extensions. Front matter is parsed into `env['front_matter']`, and inline Markdown and math in metadata are rendered into `env['front_matter_rendered']`."
---

# Example 02: Core Extensions

This document combines eight extension demonstrations in one working example.
For standard Markdown syntax, see [Example 01: CommonMark](../examples/01_commonmark.md).
The missing citation and unresolved cross-reference below intentionally
demonstrate fallback output.

## 1. File includes {#sec-include}

The `include_plugin` expands `!include` and `!insert` recursively before block
tokenization. Paths resolve relative to the file containing the directive.

The following directive includes `data/snippet.md`, which itself inserts
`data/nested_note.md`:

!include data/snippet.md

The included heading and nested note above come from those two files.

## 2. YAML front matter {#sec-front-matter}

The YAML block at the beginning of this file supplies its title, subtitle,
authors, date, abstract and external bibliography. A document has one front
matter block at its start.

The `front_matter_plugin` strips that block from the rendered body and stores its
values in `env["front_matter"]`. Metadata strings can contain inline Markdown,
code and math: the title demonstrates *emphasis* and an equation, while the
abstract demonstrates inline code. Their rendered forms are available in
`env["front_matter_rendered"]`.

## 3. Custom attributes {#sec-attrs .hero data-role="title"}

This heading has an explicit ID, a class and a data attribute. This paragraph
also has custom attributes attached at its end. {#p-intro .lead data-track="true"}

Inline elements support attributes:

- A styled [external link](https://executablebooks.org){#lnk-eb .external target="_blank"}
- Highlighted `inline_code()`{#code-1 .snippet}
- Emphasised *important term*{.term #em-1} and **bold alert**{.alert #str-1}

> Blockquotes, lists and tables can be annotated with an attributes-only
> paragraph directly below them.

{#quote-1 .callout}

| Feature | Status |
| :--- | :--- |
| Headings | Supported |
| Tables | Supported |

{#tbl-features .striped}

~~~python {#code-demo .highlight data-lang="py"}
def greet(name: str) -> str:
    return f"Hello, {name}!"
~~~

## 4. BibTeX bibliography {#sec-bibtex}

The `bibtex_plugin` loads external entries from `data/references.bib`, selected
by the `bibliography` field in this document's front matter. It also parses
embedded `::: bibtex` blocks:

::: bibtex
@article{shannon1948,
  author  = {Claude E. Shannon},
  title   = {A Mathematical Theory of Communication},
  journal = {Bell System Technical Journal},
  year    = {1948},
  volume  = {27},
  pages   = {379--423},
  doi     = {10.1002/j.1538-7305.1948.tb01338.x}
}
:::

The citation examples below use both the external entries and this embedded
entry. Each key is defined once in the combined bibliography.

## 5. Inline citations {#sec-citations}

The `citation_plugin` supports Pandoc-style prefixes, locators and multiple keys:

- Foundational literate programming work [see @knuth1984, pp. 99-101].
- Document preparation systems and relativity [@lamport1994; @einstein1905, sec. 2].
- An entry from the embedded bibliography [@shannon1948].
- Intentional missing-entry fallback [@unknown2026].

## 6. Academic containers {#sec-containers}

### Theorems, lemmas and proofs

::: theorem #thm-cauchy .important title="Cauchy-Schwarz Inequality"
For all vectors $u$ and $v$ of an inner product space, $|\langle u, v \rangle|^2 \le \langle u, u \rangle \cdot \langle v, v \rangle$.
:::

::: lemma #lem-pos title="Positivity"
An inner product is positive-definite on any non-zero vector.
:::

::: proof
The inequality follows immediately by expanding $\langle u - \lambda v, u - \lambda v \rangle \ge 0$.
:::

### Examples

::: example #ex-dot-product title="Checking Cauchy-Schwarz"
For $u = (1, 2)$ and $v = (3, 4)$, the dot product is
$u \cdot v = 1 \cdot 3 + 2 \cdot 4 = 11$.

The inequality holds because $|u \cdot v|^2 = 121 \le 125 = (u \cdot u)(v \cdot v)$.
:::

### Figures

::: figure #fig-arch caption="Modular Markdown-it-py Plugin Pipeline"
~~~text
[Source Markdown] --> [Core/Block/Inline Rules] --> [Token Stream] --> [Renderers]
~~~
:::

### CSV tables

The `csv_table_plugin` reads a CSV file using image syntax with `as=table`:

![Plugin Benchmark Results](data/benchmarks.csv){as=table #tbl-benchmarks}

## 7. Hierarchical sections {#sec-sections}

The `sections_plugin` wraps headings and their content in nested HTML
`<section>` elements. The `data-section-number` attributes reflect the heading
hierarchy.

### Background

Subsections are nested inside their parent section. Heading levels determine
the hierarchy throughout this combined document.

#### Historical context

Deeply nested sections close automatically when a heading at a higher level
appears.

### Architecture overview {#sec-arch}

Explicit IDs such as `sec-arch` are preserved. Headings without explicit IDs
receive automatically generated slugs.

## 8. Cross-references {#sec-main}

The `xref_plugin` resolves references to labelled elements throughout the
document:

- A section: [[#sec-main]] or custom text [[#sec-main|Cross-references]].
- An earlier section: [[#sec-attrs|Custom attributes]].
- An equation: [[#eq-euler]].
- A theorem: [[#thm-fundamental]].
- A figure: [[#fig-arch]].
- A CSV table: [[#tbl-benchmarks]].
- A fretboard figure: [[#fig-chord-c]].
- An intentional unresolved-ID fallback: [[#missing-target]].

$$
e^(i pi) + 1 = 0
$$ {#eq-euler}

::: theorem #thm-fundamental title="Fundamental Theorem"
Every non-constant single-variable polynomial with complex coefficients has at least one complex root.
:::

~~~fretboard {#fig-chord-c}
title: C Major
chord: C
shape: x32010
~~~
