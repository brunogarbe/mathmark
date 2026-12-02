# HTML themes: choosing, changing and creating styles

A theme is a small **TOML file** in the `themes/` folder of the project, next to a `css/` folder with its
stylesheets. The file says which sheets the page loads, which font MathJax draws equations in and how each
extension (code, chess, plots, ...) looks. Every theme except `pubcss`, `demo` and `none` **extends
`default`**: its sheet only overrides the `--mm-*` colour and font variables and a few rules, so it stays short.

```
themes/
  default.toml  tufte.toml  latex.toml ...        one file per theme
  css/
    default.css  tufte.css ...                    the page sheets
    code.css  visual.css  chess.css ...           the layout of the extensions
  templates/
    page.html                                     the HTML page around the document
```

## A theme file

These are the main settings of `themes/default.toml` (some options and comments omitted):

```toml
title = "default"
description = "clean responsive screen/print style with automatic dark mode (default)"

[base]                      # the page: palette, layout, headings, text, math, theorems, print
css = "default.css"
mathjax_font = "default"    # MathJax's own font; or newcm, asana, bonum, dejavu, fira, modern,
                            # pagella, schola, stix2, termes, tex
template = "page.html"      # the HTML page around the document (themes/templates/page.html)

[code]
css = "code.css"            # the bar with the language and the Copy / Download buttons
prism = "github"            # colours of code. github follows the page (light and dark); the rest
                            # are fixed: default, dark, funky, okaidia, twilight, coy,
                            # solarizedlight, tomorrow
[visual]                    # plots, 3D models, maps, video, audio, music scores
css = "visual.css"
[chess]
css = "chess.css"
board = "blue"              # board colours: brown, blue, green, purple, ic
size = 360                  # board width in pixels
layout = "bottom"           # the moves under the board ("bottom") or beside it ("side")
# ... and coordinates, movelist, moves_width, viewer, piece_style, notation, notation_layout,
# figurine, show_result, autoplay: see plugins/chess.md
[fretboard]
css = "fretboard.css"
[engdiag]
css = "engdiag.css"
[poetry]
css = "poetry.css"
[toc]
css = "toc.css"
position = "left"           # "right", "left" or "none": see Table of contents
# ... and depth, collapsed, numbers, min, title
```

| Key | Meaning |
| --- | --- |
| `title`, `description` | Shown by `mathmark --list-themes`. The theme's *name* is the file name (`tufte.toml` is `tufte`). |
| `extends` | Start from another theme (by name, or a `.toml` file next to this one). Optional. |
| `[base] css` | The sheets of the page itself: a file name or a list, loaded in that order. |
| `[base] mathjax_font` | The MathJax 4 font for equations (`default` is MathJax's own). The front-matter key `mathjax_font` still overrides it for one document. |
| `[base] template` | The HTML page the document is put into: a file name of `templates/` (default `page.html`). See [Page template](#page-template). |
| `[code] css`, `[code] prism`, `[code] line_numbers` | Layout of the code block bar; the Prism colour scheme (front matter `highlight_theme:` and `--highlight-theme` override it); `true` numbers the lines of every code block (a block's `numbers=` and the front-matter key `code_line_numbers` override it). |
| `[visual]`, `[fretboard]`, `[engdiag]`, `[poetry]`: `css` | The layout sheet of that extension. |
| `[toc] css`, `position`, `depth`, `collapsed`, `numbers`, `min`, `title` | The table of contents sidebar: which side it is on (`right`, `left` or `none`, the default), how many levels it lists, whether it starts folded, and more. See [Table of contents](#table-of-contents). |
| `[chess] css`, `board`, `size`, `coordinates`, `movelist`, `layout`, `moves_width`, `viewer`, `piece_style`, `notation`, `notation_layout`, `figurine`, `show_result`, `autoplay` | Layout of chess boards and their defaults: colours, size, labels, whether the moves go under (`bottom`) or beside (`side`) the board, and the options of the interactive viewer. A property in a chess block overrides each one. All of them are in [chess](plugins/chess.md#presentation-options-of-the-theme). |

**The sheet of an extension is loaded only on pages that use the extension**, after the sheets of the page
and before your `--css` files. A page with no code blocks does not get `code.css`.

**Rules for `extends`.** The `css` lists are *added* after the parent's (parent first); every other value
replaces the parent's. `tufte.toml` is therefore just:

```toml
title = "tufte"
description = "after Tufte CSS: cream paper, 55% text column, italic headings"
extends = "default"
[base]
css = "tufte.css"          # loaded after default.css
mathjax_font = "pagella"
```

A theme that extends nothing (`pubcss`, `demo`, `none`) gets the standard layout of each extension it does
not mention, because plots, the code bar and the like need their sheets to work. In such a theme, write
`css = []` in a section to switch it off (`none` does this for every extension). With `extends`, CSS lists
are additive: an empty list adds no sheets and retains the parent's sheets.

Mistakes are reported with the file and the key, for example `my.toml: [code] prism 'neon' is not one of ...`.

## Bundled themes

List them and pick one:

```powershell
uv run mathmark --list-themes
uv run mathmark doc.md --theme tufte -o out.html
```

| Theme | Sheets | Look |
| --- | --- | --- |
| `functionplot` | `default.css`, `functionplot.css` | Inspired by function-plot: faint graph-paper background, white card, plain sans serif, thin grey grid, blue accent, monospace captions and styled `plot` figures. |
| `tufte` | `default.css`, `tufte.css` | After [Tufte CSS](https://edwardtufte.github.io/tufte-css/): cream paper `#fffff8`, ET Book / Palatino at 15px base, a 55% text column, light italic headings, no boxes, booktabs tables, dark mode. Margin notes are not reproduced (footnotes stay at the end). |
| `stix` | `default.css`, `mathjax-stix2.css`, `stix.css` | **STIX Two Text** for the text and the **Palatino family for headings** (Palatino Linotype, Palatino, Book Antiqua, then the free clones TeX Gyre Pagella and P052). Equations use the STIX2 math font. |
| `latex` | `default.css`, `latex.css` | After [LaTeX.css](https://github.com/vincentdoerig/latex-css): Latin Modern (or CMU Serif), 80ch column, 1.8 line height, hyphenation, centred title and abstract, booktabs tables, "Figure N." and "Table N." captions, dark red links. |
| `longform` | `default.css`, `longform.css` | For long reading: 68ch measure, body size that grows with the screen, 1.7 leading, sans headings, drop cap on the first paragraph, large pull-quote blockquotes, smooth anchor scrolling and a CSS-only reading-progress bar. |
| `medium` | `default.css`, `medium.css` | A Medium-style page: 680px column, Charter-style serif at about 21px / 1.58, bold sans titles, grey subtitle, underlined links, left-bar blockquotes, three-dot section break, `text-wrap: balance`, `::selection`, `accent-color`. |

All six follow the system light/dark setting and print cleanly. Fonts that are not installed fall back along
each stack to a system serif or sans; no font is downloaded except the STIX Two Text files that
`mathjax-stix2.css` already loads from a CDN (a locally installed copy is used first).

How they were made: `tufte` and `latex` follow the real stylesheets of those projects (font stacks, sizes,
measures, colours and rules read from `tufte.css` and `style.css`). `functionplot`, `longform` and `medium` are
interpretations written from the general design of those pages and articles, not copies; the sites were not
available when they were written, so compare them with the originals and adjust the variables to taste.

## Change a style

Three ways, from the lightest:

**1. Add a stylesheet on top of any theme** (your rules load last, so they win at equal specificity):

```powershell
uv run mathmark doc.md --theme tufte --css my.css -o out.html
```

`my.css` can be as short as this; the variables are the main knobs of every theme:

```css
:root {
  --mm-accent: #0d9488;                 /* links, borders, statement bars */
  --mm-bg: #fffdf5;                     /* article background */
  --mm-font: "Iowan Old Style", Georgia, serif;
  --mm-mono: "JetBrains Mono", monospace;
}
h2 { font-variant: small-caps; }
```

Variables available everywhere: `--mm-bg`, `--mm-page`, `--mm-text`, `--mm-muted`, `--mm-accent`, `--mm-border`,
`--mm-code-bg`, `--mm-note-bg`, `--mm-error`, `--mm-font`, `--mm-serif`, `--mm-mono`. Some themes add
`--mm-heading-font` (`stix`, `longform`, `medium`) or `--mm-grid` (`functionplot`). If a rule of the theme is
more specific than yours, match it (`article a` instead of `a`) or inspect the page in the browser tools.

Besides the palette, every kind of element has its own colour variable: see [Colour roles](#colour-roles).
`--css` may be repeated, and the same can be set per document in the front matter (`css: [my.css]`, linked,
never read from disk).

**2. Start from a bundled theme.** Copy a theme (its TOML file, the file it extends and all sheets) into a
folder, edit the copy and use it by path:

```powershell
uv run mathmark --theme tufte --export-theme mystyle     # mystyle/tufte.toml, default.toml and css/*.css
uv run mathmark doc.md --theme mystyle/tufte.toml -o out.html
uv run mathmark doc.md --theme mystyle/tufte.toml -o mystyle/preview.html
```

The folder has the layout of `themes/`: edit `mystyle/css/tufte.css`, or the TOML file to pick other sheets,
another MathJax font or other board colours. `extends` and the sheet names are looked up in the folder
first, then among the bundled themes, so you can delete the copies you did not change. A relative theme
path is read **next to the input document**, like `--css`. A theme *file* is only accepted on the command
line or in Python (`render_mathmark(..., theme="mystyle/tufte.toml")`), never in a document's front matter,
because a document must not make MathMark read files.

The preview can live beside the exported theme: stylesheets already in its `css/` folder are reused in
place, preserving your edits. Keep that folder with the HTML when distributing the preview.

The caller's `--theme` / `theme=` overrides the front-matter `theme:` name; otherwise `default` is used.
The selected theme also supplies chess board and viewer defaults, which individual chess blocks can override.

**3. Replace one theme's base sheet** from the front matter: `pubcss_path: my/base.css` swaps the first sheet
of the chosen theme.

Useful while editing: `uv run mathmark doc.md --theme none --css my.css --embed-css -o out.html` gives a
single self-contained file, and `uv run python -m http.server --directory output` serves a folder of results.

## Colour roles

Every kind of element has its own colour variable, so one thing can be recoloured without touching the rest
(the section numbers, for example, without the captions). Each role defaults to a palette colour (mostly
`--mm-muted`) in section 2 of `default.css`, so changing the palette still moves every role you have not set.
The themes set a few roles themselves (`tufte` and `latex` draw captions, quotes and subtitles in the text
colour; `medium` makes the abstract grey).

| Variable | Colours | Default |
| --- | --- | --- |
| `--mm-section-number-color` | section numbers beside headings (`1.2`) | `--mm-muted` |
| `--mm-equation-number-color` | equation numbers (`(3)`) | `--mm-muted` |
| `--mm-abstract-color` | abstract text | `--mm-text` |
| `--mm-abstract-title-color` | the "Abstract" label | `--mm-muted` |
| `--mm-caption-color` | figure, table and plot captions | `--mm-muted` |
| `--mm-subtitle-color` | subtitle under the title | `--mm-muted` |
| `--mm-author-color`, `--mm-affiliation-color` | author names, institutions | `--mm-text`, `--mm-muted` |
| `--mm-minor-heading-color` | h5 and h6 | `--mm-muted` |
| `--mm-quote-color` | blockquotes | `--mm-muted` |
| `--mm-footnote-color` | the footnotes list | `--mm-muted` |
| `--mm-proof-mark-color` | the end-of-proof square | `--mm-muted` |
| `--mm-chess-moves-color`, `--mm-chess-move-number-color` | chess move list and its numbers | `--mm-muted` |
| `--mm-code-bar-color`, `--mm-note-color` | code block label; 3D model notes | `--mm-muted` |

`longform` and `medium` also declare `--mm-ornament-color` for the ornament of a horizontal rule.

```css
:root {
  --mm-section-number-color: #b4411f;   /* only the section numbers change */
  --mm-caption-color: var(--mm-text);   /* captions as dark as the body */
}
```

### How the sheets are organised

The sheets live in `themes/css/`. `default.css` starts with a numbered table of contents: palette and fonts,
colour roles, dark mode, page layout, article header, headings and section numbers, text/code/tables, math,
theorems, figures, citations, footnotes, small screens and print. The extension sheets (`code.css`,
`visual.css`, `chess.css`, `fretboard.css`, `engdiag.css`, `poetry.css`) are small, use the `--mm-*` variables
with fallbacks, and are listed by the theme files. Each section is marked `== N. Title ==` and each rule has a one-line comment, so you
can search for a section number. Every bundled theme repeats the scheme with its own short contents list. A
role used on an element is always the variable, never `--mm-muted` directly (a test enforces it), so a theme
changes a role by setting the variable in `:root`.

### Section numbers in the margin

Section numbers hang in the left margin of the article: right-aligned, ending just before the heading text,
which stays left-aligned at the text edge. They use the wide left padding of `article` (10em in `default.css`);
on screens under 600 px and in print they sit inline before the heading. In a theme or sheet with no left
padding, add some (`article { padding-left: 10em; }`) or put them back inline:

```css
h1[data-number]::before, h2[data-number]::before, h3[data-number]::before, h4[data-number]::before {
  position: static;
  margin-right: .5em;
}
```

### Math size

MathJax sets the size of each formula inline, so a plain rule does not change it. Use `!important`:

```css
article mjx-container[jax="CHTML"] { font-size: 125% !important; }   /* 100% = surrounding text */
```

See [math](plugins/math.md#math-size).

## Table of contents

A page can have a **table of contents**: a sidebar built from its headings that stays in view while the
reader scrolls. The bundled `default` theme puts it on the `left`; a theme (`position = "none"` for no table of contents), a document or the command line can change that.

```toml
[toc]
css = "toc.css"        # the sidebar's layout, loaded only on pages that show one
position = "right"     # "right", "left" or "none" (no table of contents)
depth = 4              # levels of nesting listed, 1 to 6
collapsed = true       # fold the branches not being read (an accordion); false keeps everything open
numbers = true         # show section numbers, as the headings do
min = 2                # pages with fewer headings get no table of contents
title = "Contents"     # the heading of the sidebar
```

**Where it is set**, most specific first: `--toc left|right|none` (or `toc=` in Python), then the front-matter
key, then the theme's `[toc] position`:

```yaml
toc: left                  # or right, none; true = the theme's side (right if the theme has none); false = none
---
toc:                       # the options too (they override the theme's for this document)
  position: right
  depth: 3
  collapsed: false
  numbers: false
```

What the reader gets:

- **Nesting and folding.** Headings nest by level; an entry with sub-sections has a small chevron button at its
  right (`aria-expanded`, operable with Tab and Enter or Space; on devices with a pointer it shows while the list is
  hovered or focused) that folds or unfolds it. Skipped levels (an `h4`
  straight after an `h2`) still nest under the nearest earlier heading.
- **Next to the text.** On a wide window the sidebar sits right beside the article (a small gap away, no
  panel behind it, as on a wiki page) rather than at the edge of the window, and the page does not move. The
  script measures the article for this, so it works with any theme. When the window has less than about 12rem of
  room beside the article, the sidebar goes to the window edge instead and the page is moved over to make room.
- **Follows the page.** The sidebar stays in view while the page scrolls. The entry of the section being read is
  highlighted (`aria-current="location"`) together with its parents (accent colour, bold, a bar at the left),
  and, with `collapsed = true`, only that branch is unfolded, like an accordion: moving to another section folds the
  previous branch. A branch the reader opened or closed by hand stays so until the reading reaches another
  top-level section. The last entry is highlighted at the end of the page.
- **Narrow screens** (under 64rem, about 1024px): the sidebar becomes a drawer that slides in from its side over
  a dimmed page; a **Contents** button at the bottom corner opens it, and a link, the backdrop or Escape closes
  it. On wide screens the sidebar is always shown (there is no hide button); to have none, use `position = "none"`
  or `toc: none`.
- **Print:** no sidebar. **Dark mode:** follows the page (the sheet uses `--mm-*` variables, plus
  `--mm-toc-width`, `--mm-toc-bg`, `--mm-toc-text`, `--mm-toc-muted`, `--mm-toc-accent` and `--mm-toc-border`
  that you can set in your own `--css`).
- **Without scripts** the list stays visible and fully linked on wide screens; folding and the drawer need scripts.

The entries are the `<h1>`..`<h6>` elements of the page that have an `id` (every heading does, from the
sections plugin), so links match the anchors of the headings, `{#custom-id}` included, and the numbers match
the ones the page shows. The title in the header is not an entry; the bibliography is, as a top-level entry.
Give a heading the class `no-toc` (`## Notes {.no-toc}`) to leave it out. Inline code, emphasis and math
stay in the entry (MathJax typesets it). A page with no headings, or fewer than `min`, gets no sidebar and no
stylesheet. A custom page template needs `{{toc}}` in `<body>` to show it. Only HTML pages have a table of
contents; the other formats ignore the setting.

`mathmark check --strict` reports unknown TOC options as well as invalid values. For example,
`depht: 3` is a misspelling; use `depth: 3`. The renderer ignores unknown options and keeps the
theme default for invalid values.

## Page template

The HTML around the document (`<head>`, the title block, the `<article>`, the scripts) is not written in
code: it is a template, `themes/templates/page.html`, that every theme uses unless its `[base] template`
names another file. A theme can therefore change the markup of the page, not only its stylesheet: add a
site header or footer, change the wrapper element, put the title block in a sidebar, add `<meta>` tags.

```html
<!DOCTYPE html>
<html lang="{{lang}}">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{{title}}</title>
{{css}}
{{head}}
</head>
<body>
{{toc}}<article>
{{header}}
{{content}}
{{bibliography}}
</article>
{{scripts}}</body>
</html>
```

Placeholders are written `{{name}}` (spaces inside the braces are allowed). Nothing else is interpreted: no
conditions, loops or includes.

| Placeholder | Replaced with |
| --- | --- |
| `{{lang}}`, `{{title}}` | The front-matter `lang` (default `en`) and the title as plain text, both escaped. |
| `{{css}}` | The stylesheets: those of the theme and of the extensions the page uses, then front-matter `css` and `--css`, as `<style>` or `<link>` tags. |
| `{{head}}` | The resource tags and MathJax (configuration and script). **Required.** |
| `{{header}}` | The title block with subtitle, authors and abstract; empty when the document has no `title`. |
| `{{toc}}` | The table of contents sidebar (see [Table of contents](#table-of-contents)); empty when the page has none. Put it in `<body>`; a template without it never shows one. |
| `{{content}}` | The document. **Required.** |
| `{{bibliography}}` | The bibliography, when the document cites sources. |
| `{{scripts}}` | The scripts that run after the page: the code bar, the interactive chess viewer and so on. **Required.** |
| `{{fm.key}}` | Any text or number of the front matter, escaped; empty when the document does not have it. `{{fm.author}}` for `author: Ann`. |

A template that lacks `{{content}}`, `{{head}}` or `{{scripts}}` is refused, because the page would lose the
document, its equations or its viewers; so is a placeholder with an unknown name (a mistyped one would
otherwise show up in the page). The check runs when the theme is loaded and names the file and key:

```text
my.toml: [base] template 'site.html' needs {{head}} (the page does not work without it)
my.toml: [base] template 'site.html' uses unknown {{colour}} (use {{lang}}, {{title}}, ...)
```

Text that a document contains is never searched for placeholders, so a page that talks about `{{content}}`
shows it as written. There is no way to write a literal `{{` in a template.

To write your own, export a theme and edit the copy:

```powershell
uv run mathmark --theme tufte --export-theme mystyle     # also copies mystyle/templates/page.html
uv run mathmark doc.md --theme mystyle/tufte.toml -o out.html
```

or add a file to a theme folder and name it, `[base] template = "site.html"` (looked up in `templates/` beside
the theme file, then among the bundled ones; a plain file name, no folders). With `extends`, a theme inherits
its parent's template unless it sets one. Like a theme file, a template can only be chosen by the caller (CLI
or Python), never by a document's front matter. Fragments (`--fragment`, `standalone=False`) have no page
around them and ignore it.

## Create a new theme

### Only a stylesheet

Write `brand.css` (start from the template below) and use it with `--theme default --css brand.css`.
Nothing else is needed.

### A theme file of your own

Two files are enough: `mytheme.toml` and the sheet it names, for example in a `mytheme/` folder:

```toml
# mytheme/mytheme.toml
title = "mytheme"
description = "our house style"
extends = "default"          # keep everything of the default theme ...

[base]
css = "mytheme.css"          # ... and add this sheet after default.css (mytheme/css/mytheme.css)
mathjax_font = "pagella"

[code]
prism = "okaidia"            # dark code blocks
[chess]
board = "green"
```

```powershell
uv run mathmark doc.md --theme mytheme/mytheme.toml -o out.html
```

A sheet is looked up in `mytheme/css/`, then `mytheme/`, then among the bundled sheets, so you can also name
`tufte.css` or `chess.css` to reuse a bundled one. For a page of your own, add `template = "site.html"` to
`[base]` and put the file in `mytheme/templates/` (see [Page template](#page-template)). To restyle an extension, add a sheet to its section
(`[chess] css = "my-chess.css"`; it loads after the bundled `chess.css`).

### As a named theme from Python

```python
from mathmark import render_mathmark
from mathmark.renderers import register_theme

register_theme("brand", "brand.css", extends="default", description="our house style")
html = render_mathmark(source, theme="brand", base_dir="path/to/css")
```

Sheets after the first argument are read from `base_dir`. Without `extends` the theme gets only the standard
extension layout. Names are letters, digits, `-` and `_`. The theme is available for that Python process
only.

`register_theme` returns the loaded theme model:

```{eval-rst}
.. autoclass:: mathmark.themes.Theme
```

### As a bundled theme (part of MathMark)

1. Put `mytheme.toml` in `themes/` and its sheet `mytheme.css` in `themes/css/`. Keep the sheet layered on the
   default: begin it with the variables and do not repeat what `default.css` already does.
2. In the TOML file write `extends = "default"` and only what differs: the sheet, the MathJax font that suits
   the text (`fira`, `pagella`, `stix2`, `modern`, `termes`, ...), and any extension setting.
3. Test and look at it:

```powershell
uv run mathmark --list-themes
uv run mathmark examples/11_full_pipeline.md --theme mytheme -o output/mytheme.html
uv run pytest tests/test_themes.py -q
```

The theme then appears in `--list-themes` and `--theme` automatically (the test checks that every file loads
and that every sheet it names exists). Add its row to the table above. The wheel ships the whole `themes/` folder.

### Template

```css
/* MathMark theme "mytheme": what it looks like. Layered on default.css. */
:root {
  --mm-bg: #ffffff;  --mm-page: #f5f5f5;  --mm-text: #1f2328;  --mm-muted: #59636e;
  --mm-accent: #1f6feb;  --mm-border: #d8dee4;  --mm-code-bg: #f3f4f6;  --mm-note-bg: #f6f8fa;
  --mm-font: Georgia, serif;
  /* colour roles that differ from the default (see "Colour roles") */
  --mm-caption-color: var(--mm-text);
}
@media (prefers-color-scheme: dark) {
  :root { --mm-bg: #161b22; --mm-page: #0d1117; --mm-text: #e6edf3; --mm-muted: #9198a1;
          --mm-border: #30363d; --mm-code-bg: #1f2630; --mm-note-bg: #1b222c; }
}
article { max-width: 44rem; }          /* the page column */
h1, h2, h3 { font-family: var(--mm-heading-font, inherit); }
```

## What to style

The markup is the same for every theme. The selectors you will most often need:

| Part | Selectors |
| --- | --- |
| Page and column | `body`, `article`, `.article-header`, `.article-subtitle`, `.authors`, `.abstract` |
| Text | `h1`-`h6` (numbers: `h2[data-number]::before`), `p`, `a`, `blockquote`, `hr`, `ul`, `ol` |
| Code | `code`, `pre`, `.mm-code-block`, `.mm-code-bar`, `.mm-code-btn` (the Prism colours come from the code theme, see [code.md](plugins/code.md)) |
| Tables and figures | `table`, `th`, `td`, `caption`, `figure`, `figcaption`, `figure.mm-plot`, `.mm-host` |
| Math | `.math-inline`, `.math-block`, `.equation`, `.equation-number` |
| Theorems | `.statement`, `.statement.theorem`, `.statement.proof`, `.statement-title` |
| References | `.citation`, `.xref`, `#bibliography`, `.footnotes` |
| Printing | `@media print` (set the colours back to black on white) |

Equations are drawn by MathJax; its font follows the theme (`mathjax_font` in `[base]` of the theme file) or the
front-matter key `mathjax_font: stix2` (an unknown name falls back to the theme's font and `mathmark check`
reports it). Its size is set in [Math size](#math-size). Videos and maps use `figure.mm-video` and
`figure.mm-map` (see [video](plugins/video.md) and [map](plugins/map.md)); their styles are in
`themes/css/visual.css`, the code bar's in `code.css`, chess boards' in `chess.css`.
