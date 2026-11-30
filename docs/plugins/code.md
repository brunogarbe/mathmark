# `code_plugin`

`code_plugin` (`mathmark.plugins.code`) renders fenced code in HTML with [Prism.js](https://prismjs.com/)
colours and two buttons, **Copy** and **Download**. The Prism core, its 298 language files, 8 themes and the
line-number and line-highlight plugins are bundled, so the page needs no internet connection. LaTeX, Typst,
Markdown and plain output keep their ordinary code blocks.

````markdown
```python {.numberLines startFrom=10 hl=2 title="solver.py"}
def solve(x):
    return x * 2   # line 2 is highlighted
```
````

The fence language is the first word. Authors may write `js`, `py`, `sh`, `html`, `tex`, `ts`, `yml`, `c++`,
`rs`, `md` and similar; they are mapped to Prism's names. A language Prism does not have (or `text`) is shown
without colours. Fences that belong to another extension (`math`, `plot`, `mermaid`, `chess`, ...) are not
code and are never touched.

## Block options

Written in braces after the language, with the [attribute syntax](attrs.md):

| Option | Meaning |
| --- | --- |
| `.numberLines` | Show line numbers. `numbers=true` is the same; `numbers=false` hides them in a document or theme that numbers every block. |
| `startFrom=50` | First line number (for example after an excerpt). |
| `hl=3,5-7` | Highlight lines, counted from 1 inside the block. |
| `title="solver.py"` | Shown in the bar; also the download file name when it looks like a file name. |
| `highlighter=none` | No colours for this block. |
| `{#id .class}` | Applied to the block's wrapper `<div>`. |

Invalid values (`startFrom=x`) are ignored in the page and reported by `mathmark check`.

## Copy and Download

The bar above each block holds the language and two buttons. **Copy** puts the block's source on the
clipboard (it falls back to a hidden text area where the clipboard API is unavailable) and **Download** saves
it as a file, named from `title`, or `code.<ext>` from the language (`code.py`, `code.sh`, ...). The buttons
are added by a small script (`mm-code.js`) and stay hidden without JavaScript; they are hidden when printing.
The text copied or saved is the plain source, never the coloured markup or the line numbers.

## Settings

| Setting | Where | Values |
| --- | --- | --- |
| Highlighter | front matter `highlighter:`, `--highlighter`, `render_mathmark(highlighter=...)`, block `highlighter=` | `prism` (default), `none` |
| Colours | front matter `highlight_theme:`, `--highlight-theme`, `render_mathmark(highlight_theme=...)`; when none is given, `prism` in the `[code]` section of the [theme file](../themes.md#a-theme-file) | `github` (default: light and dark, following the page; recolour a token with `--mm-tok-keyword`, `--mm-tok-string`, ... in your CSS), or the fixed `default`, `dark`, `funky`, `okaidia`, `twilight`, `coy`, `solarizedlight`, `tomorrow` |
| Bar layout | `css` in the `[code]` section of the theme file (`code.css`, loaded only on pages with code blocks) | |
| Line numbers everywhere | front matter `code_line_numbers: true` (or `false`); when it is not set, `line_numbers` in the `[code]` section of the [theme file](../themes.md#a-theme-file) | `false` (default), `true` |

Precedence: the block, then the command line or Python call, then the front matter, then the default. `none`
keeps the buttons and the language label and only removes the colours (and the Prism script).

Highlight.js is not bundled. The setting is written so that another highlighter can be added next to `prism`
without changing documents.

## What the page contains

Only what the page uses: the Prism core plus the languages that appear (and the languages they depend on:
`cpp` pulls in `c`), the line-number and line-highlight plugins when a block asks for them, the theme CSS and
the two small scripts. Self-contained pages inline all of it. With linked output (`-o FILE`, the default) the
CLI writes `js/mm-prism-<hash>.js` and `js/mm-code.js` next to the page.

Each block is `<div class="mm-code-block" data-lang="python">` holding a bar and
`<pre class="language-python"><code class="language-python">`. The language class is on both elements so the
theme colours apply even before (or without) the script.

Source: `src/mathmark/plugins/code/`, resources in `src/mathmark/resources.py`, example
[`examples/14_code.md`](../../examples/14_code.md). Prism 1.30.0 is MIT licensed, see
[THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md).
