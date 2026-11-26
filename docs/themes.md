# HTML themes: choosing, changing and creating styles

A theme is one or more CSS files that the HTML output embeds or links. Every theme except `pubcss`, `demo`
and `none` is a small sheet **layered on `default.css`**: it overrides the `--mm-*` colour and font variables
and a few rules, so it stays short.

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

**2. Start from a bundled sheet.** Copy the theme's files into a folder, edit them and use them alone:

```powershell
uv run mathmark --theme tufte --export-theme mystyle          # writes mystyle/default.css and mystyle/tufte.css
uv run mathmark doc.md --theme none --css mystyle/default.css --css mystyle/tufte.css -o out.html
```

`--theme none` loads no bundled CSS, so only the files you list are used, in that order. Relative `--css`
paths are read **next to the input document**, not from the current folder, so keep `mystyle/` beside
`doc.md` (or give absolute paths). `--export-theme` writes relative to the current folder.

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

`default.css` starts with a numbered table of contents: palette and fonts, colour roles, dark mode, page layout,
article header, headings and section numbers, text/code/tables, math, theorems, figures, citations, footnotes,
small screens and print. Each section is marked `== N. Title ==` and each rule has a one-line comment, so you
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

## Create a new theme

### As a stylesheet you keep in your project

Write `brand.css` (start from `--export-theme` above, or from the template below) and use it with
`--theme default --css brand.css`. Nothing else is needed.

### As a named theme from Python

```python
from mathmark import render_mathmark
from mathmark.renderers import register_theme

register_theme("brand", "default.css", "brand.css", description="our house style")
html = render_mathmark(source, theme="brand", base_dir="path/to/css")
```

`"default.css"` is the bundled base; other names are read from `base_dir`. Names are letters, digits, `-` and
`_`. The theme is available for that Python process only.

### As a bundled theme (part of MathMark)

1. Put `mytheme.css` in `src/mathmark/renderers/css/`. Begin it with the variables and keep it layered on the
   default: do not repeat what `default.css` already does.
2. Register it in `src/mathmark/renderers/formats.py`, in the `_STYLE_THEMES` table: the sheets after
   `default.css`, a one-line description and the MathJax font that suits the text (`mathjax-fira`,
   `mathjax-pagella`, `mathjax-stix2`, `mathjax-modern`, `mathjax-termes`, ...; see `MATHJAX_FONTS`).
3. Test and look at it:

```powershell
uv run mathmark --list-themes
uv run mathmark examples/11_full_pipeline.md --theme mytheme -o output/mytheme.html
uv run pytest tests/test_themes.py -q
```

The theme then appears in `--list-themes` and `--theme` automatically. Add its row to the table above.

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

Equations are drawn by MathJax; its font follows the theme (`MATHJAX_THEME_FONTS`) or the front-matter key
`mathjax_font: stix2` (an unknown name falls back to the theme's font and `mathmark check` reports it). Its
size is set in [Math size](#math-size). Videos and maps use `figure.mm-video` and `figure.mm-map`
(see [video](plugins/video.md) and [map](plugins/map.md)); their styles are in `js/mm-visuals.css`.
