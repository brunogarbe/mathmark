# `poetry_plugin`

Poems with preserved verse lines, stanzas, indentation and author attribution.
Module: `mathmark.plugins.poetry`. Example:
[`examples/42_poetry.md`](../../examples/42_poetry.md).

To validate and preview the complete example from a checkout:

```powershell
uv run mathmark check --strict examples/42_poetry.md
uv run mathmark examples/42_poetry.md --embed-css -o poetry.html
```

Open `poetry.html` directly. After building the Sphinx manual, the same example
is generated at `docs/_build/html/_examples/42_poetry.html`. See the
[build guide](../development/documentation.md) for output paths and commands.

## Syntax

```markdown
::: poem #window .lyric title="At the Window" cite="[@vale2026, p. 12]"
Rain  taps the window.
  The room *keeps* its reply.

Outside, the branches gather
  what the daylight leaves.
:::
```

| Element | Meaning |
| --- | --- |
| `::: poem` … `:::` | Explicit boundaries of the poem |
| One newline | One verse line; no trailing spaces or backslash needed |
| One or more blank lines | A stanza boundary; extra blank lines collapse to one boundary |
| Leading spaces | Intentional line indentation, after enclosing list/blockquote indentation is removed |
| Repeated internal spaces | Preserved |
| Tabs | Expanded to four-column tab stops for display |
| Inline Markdown | Emphasis, links, code, math, footnotes, citations and cross-references |
| Block markers | `#`, `-`, `>`, backticks and similar markers remain verse text |

Only inline Markdown is parsed within verse lines. In particular, four spaces
at the start of a verse line do not create a code block, and trailing `{#id}`
text does not annotate an earlier paragraph. Inline attributes on links and
emphasis keep their normal meaning.

The opening and closing delimiters may contain more than three colons. The
closing delimiter must be at least as long as the opening delimiter. Use a
longer outer delimiter when nesting poems inside other colon containers. A
code fence containing `::: poem` remains literal code; fenced `poem` code blocks
are not an alias.

## Attributes and attribution

| Attribute | Meaning |
| --- | --- |
| `#id` | Cross-reference target; `[[#window]]` displays the poem title |
| `.class` | Additional CSS class |
| `title="..."` | Optional literal title; does not create a numbered document heading |
| `author="..."` | Optional literal author credit |
| `cite="[@key, locator]"` | Source citation using the existing citation grammar |

For an original poem or an informal credit:

```markdown
::: poem title="Small Weather" author="Mara Vale"
The day folds slowly.
:::
```

For a published poem, `cite` accepts the same groups as [inline citations](citations.md):

```text
cite="[@vale2026]"
cite="[@vale2026, p. 12]"
cite="[@vale2026, ll. 1–6]"
cite="[@vale2026, stanza 2]"
cite="[from @vale2026, pp. 12–13; @anotherEdition]"
```

When `author` is absent and exactly one entry is cited, its bibliography author
supplies the full displayed name. An explicit author wins; this is useful when
citing an anthology with a different bibliographic author. Multiple cited entries
do not imply a single poet. Titles and credits are escaped literal text; citation
keys resolve against the document's bibliography and link to its references.

Use embedded `::: bibtex` blocks or front-matter `bibliography: refs.bib` as
described in [bibliographies](bibtex.md). The example's author and books are
fictional in the original demonstrations; the published selections have explicit
author credits and source links. Existing `!include poems/window.md` can include a complete poem; no
new include command is required.

## Layout and formats

HTML gives the poem, each stanza and each verse line distinct elements. Long
lines wrap with a hanging indent separate from the author's indentation. A small
stylesheet is embedded in standalone HTML, including linked exports, for every
theme except `none`. HTML fragments and `theme=none` can use custom styles for
`.poem`, `.poem-title`, `.poem-stanza`, `.poem-line` and `.poem-attribution`.

LaTeX uses its standard `verse` environment. Typst uses paragraphs with hanging
indentation. Both retain intentional indentation and repeated spaces. Plain text
retains source line and stanza breaks. Markdown preserves the original poem block
and bibliography declarations, so parsing the exported source resolves its
citations again. Citation prefixes and locators survive all output formats.

## Validation and API

`mathmark check` reports malformed header attributes, invalid `cite` values,
unclosed poems and missing bibliography keys with source lines. Citations, math
and references inside verse lines share the normal validators.

`poetry_plugin(md)` has no options. It can be used on its own for verse layout;
add the bibliography and citation plugins for reference resolution. The default
MathMark parser registers all three.

The token stream contains `poem_open`/`poem_close`, stanza and line boundaries,
an optional title and attribution, and ordinary `inline` tokens for each verse
line and source citation. Inline tokens carry `meta["poem_role"]`; line openings
carry `meta["indent"]`. The opening token retains the header and body for Markdown
export. No JavaScript or additional runtime dependency is required.
