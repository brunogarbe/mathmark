# Poetry

Use `::: poem` for original or quoted verse. A source newline ends a verse line;
one or more blank lines separate stanzas. Leading spaces indent individual lines,
and repeated internal spaces remain significant. Tabs display at four-column stops.
Only inline Markdown is parsed: emphasis, links, math, citations and footnotes work;
`#`, `-` and four-space indentation do not create block structures.

Preserve the source's words and layout when quoting a poem. Distinguish quoted
material from original illustrative verse; do not invent an author or publication.
The following lines are original examples credited to this project.

<!-- check -->
````markdown
---
title: A small poem
---

::: poem #poem-evening title="Evening" author="MathMark contributors"
A lamp keeps watch.
  The window holds the rain.

We turn the page
  and leave a little light.
:::

In [[#poem-evening]], a blank line separates the two stanzas.
````

The title and author are literal text, not inline Markdown. An id belongs on the
opening line. `[[#poem-evening]]` displays the poem title; `[[#poem-evening|the poem]]`
overrides that text. Do not put Markdown line-break backslashes or trailing spaces
on each line. Long lines wrap with hanging continuations in HTML.

## Author credit and source citation

`author="..."` controls the displayed credit. `cite="..."` accepts MathMark's existing
citation groups, including locators such as `p. 12`, `ll. 1–4` and `stanza 2`.
Supply entries in `::: bibtex` or an existing `bibliography:` file. When no author
is explicit and exactly one entry is cited, its author supplies the full credit.
With multiple cited entries, supply an author if a single poet should be credited.
An explicit author also accommodates an anthology with a different bibliographic author.

This checked example cites its own original illustrative verse, rather than
claiming an external publication. Use source-supported edition metadata for real poems.

<!-- check -->
````markdown
---
title: Citing an original poem
---

::: poem #poem-page title="A Page" cite="[@original-verse, ll. 1–2]"
One page receives the morning.
  Another keeps the night.
:::

::: bibtex
@misc{original-verse,
  author = {MathMark contributors},
  title = {A Page},
  year = {2026},
  note = {Original illustrative verse in this document}
}
:::
````

Keep attributions outside the verse body using these header fields. A bare `@key`
is not a citation. `cite="@key"` is invalid; use `cite="[@key]"`.

## Composition and output

Use longer delimiters for outer containers, such as `:::: figure` around a
`::: poem`. A closing poem delimiter must have at least as many colons as its
opening delimiter. A fenced `poem` code block remains code.

Store a complete poem block in a Markdown file and use the existing
`!include poems/evening.md` when splitting a document; the file must exist.
No separate poetry include command is needed.

HTML has poem/stanza/line elements and a small embedded layout stylesheet in
standalone pages except `theme=none`. LaTeX uses `verse`; Typst uses paragraphs
with hanging indentation. Plain text keeps line/stanza breaks, while Markdown
retains the poem block and bibliography definitions. Citation locators survive
all output formats. Save the authored source directly rather than using a
Markdown export as a source-saving step for a mixed-feature document.

Run `mathmark check --strict poem.md`, then inspect HTML wrapping and indentation.
The checker reports invalid attributes, malformed citations, unclosed poems and
missing bibliography keys; it does not verify authorship or the fidelity of a quotation.
