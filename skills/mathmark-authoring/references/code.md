# Code blocks

Fenced code is coloured with Prism in HTML and has **Copy** and **Download** buttons. Always write the
language after the opening backticks (`python`, `javascript`, `bash`, `json`, `yaml`, `html`, `latex`,
`sql`, `c`, `cpp`, `rust`, ...); without it the block is plain text. Code is only displayed, never run.

<!-- check -->
````markdown
---
title: Sum of squares
---

```python {.numberLines title="squares.py"}
numbers = [1, 2, 3, 4]
print(sum(n * n for n in numbers))
```

```bash
uv run mathmark check --strict summary.md
```
````

## Options

Written in braces after the language, with `#id` and `.class` if needed:

| Option | Meaning |
| --- | --- |
| `.numberLines` | show line numbers |
| `startFrom=10` | first line number (for an excerpt) |
| `hl=2,4-6` | highlight lines, counted from 1 inside the block |
| `title="solver.py"` | title in the bar, and the download file name when it looks like a file |
| `highlighter=none` | no colours for this block |

Use `startFrom` and `hl` only when the text points at lines ("line 12 does ..."). The front matter may set
`highlighter: none` (no colours) or `highlight_theme:` (`tomorrow` default, `default`, `dark`, `funky`,
`okaidia`, `twilight`, `coy`, `solarizedlight`). Other formats keep a plain code block.

Do not put a language name that belongs to an extension (`plot`, `mermaid`, `math`, `chess`, `model`, ...)
on ordinary code; to show the source of such a block, put it in a longer fence of another language
(a ```` ````markdown ```` fence around it).
