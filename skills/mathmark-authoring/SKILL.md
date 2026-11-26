---
name: mathmark-authoring
description: Write or revise Markdown documents (summaries, study notes, lessons, reports; "resumos") that use the MathMark extensions - hybrid math ($...$), fretboard diagrams for guitar/bass/ukulele, chess boards, highlighted code blocks, plots and charts (`plot` fences), Mermaid and other diagrams, 3D models, maps, YouTube videos, BibTeX citations, theorem/figure containers and cross-references - and validate them with `mathmark check`. Use it whenever the user wants a Markdown summary, note or lesson for MathMark, or any text whose topic fits those extensions (formulas, chords, scales, chess games, source code, function graphs, charts, flowcharts, papers), even if the user does not name the extensions.
---

# Writing MathMark documents

MathMark is Markdown with extensions that render as real diagrams and typeset math. When the
topic fits an extension, **use the extension instead of describing the content in prose or ASCII
art**: a guitar summary contains `fretboard` diagrams, a chess summary contains `chess` boards, a
physics summary contains equations and `plot` graphs, a programming summary contains language-tagged
code blocks.

## Workflow

1. **Choose the extensions** for the topic (table below). Use one only where it adds value.
2. **Read its reference** in `references/` before writing a block of that kind. The syntax is
   strict; guessing it is the most common source of errors.
3. **Draft the document**: front matter with a `title`, short sections, ids on everything you will
   point to, then the content blocks (see `references/templates.md` for skeletons).
4. **Validate**: save the document and run

   ```bash
   mathmark check --strict summary.md
   ```

   (`uv run mathmark check ...` inside the repository; if `mathmark` is not installed, install the
   MathMark project first: `uv tool install <path-to-mathmark>`.) It prints
   `file:line: error|warning: message [code]` and exits non-zero on problems.
5. **Fix and repeat** until it reports `0 error(s), 0 warning(s)`. Every message names the line to
   change. A fretboard that fails to parse is only a small red box in the rendered page, so a clean
   check is the only proof that diagrams, math and references work.
6. Optionally render to look at the result: `mathmark summary.md -o summary.html`.

If you cannot run commands, follow the checklist at the end instead.

## Choosing extensions

| The text contains | Use | Reference |
| --- | --- | --- |
| formulas, derivations, units, statistics, physics, chemistry-like notation | math (`$...$`, `$$...$$`) | `references/math.md` |
| guitar, bass or ukulele: chords, scales, arpeggios, CAGED, fingerings, positions | `fretboard` fences | `references/fretboard.md` |
| chess games, openings, positions, tactics | `chess` / `pgn` fences | `references/chess.md` |
| source code, commands, configuration, JSON/YAML | fenced code with a language | `references/code.md` |
| graph of a function, a curve, data series, bar/line/pie chart, a surface | `plot` fence | `references/plot.md` |
| geographic locations, markers, GeoJSON overlays, Google Maps | `map` fence | `references/diagrams.md` |
| a YouTube video to watch beside the text | `video` fence | `references/diagrams.md` |
| flowchart, sequence/class/state diagram, geometry construction, TikZ/LaTeX figure, 3D model file | `mermaid`, `jsxgraph`, `tikz`, `model`, ... fences | `references/diagrams.md` |
| papers, books, sources to cite | BibTeX block + `[@key]` | `references/structure.md` |
| definitions, theorems, lemmas, proofs, examples | `::: theorem` style containers | `references/structure.md` |
| figures, tables, "see Figure 2", "as in Equation 3" | figure containers, tables, `[[#id]]` | `references/structure.md` |
| a long text split into parts | headings, `!include` | `references/structure.md` |

## Rules

1. **Front matter first**: `title`, and for a summary also `subtitle` or `abstract` (two or three
   sentences) and `lang`. `check` warns when the title is missing.
2. **Do not invent content.** Chord shapes, scale patterns, chess moves and FENs, equations and
   citations must be correct. Use the verified shapes and tables in the references, set `root:` on
   fretboards so the interval labels (`R`, `3`, `5`, `b7` ...) expose a wrong fret, and never cite
   a source you are not sure exists. If you are unsure, say so in the text or ask the user.
3. **Give an id to everything you refer to** (`{#fig-am}`, `{#eq-energy}`, `::: theorem #thm-x`) and
   refer to it with `[[#fig-am]]`. Ids are lower-case, hyphenated, unique in the document and start
   with a kind prefix: `sec-`, `eq-`, `fig-`, `thm-`, `tbl-`.
4. **Caption diagrams**: a fretboard `title:`, chess, plot, map or video `caption:` (for `mermaid`,
   `jsxgraph` and the other native fences `caption="..."` in the braces); it also becomes the label when referenced
   (`Figure 2 (A minor)`).
5. **Keep blocks small**: one idea per diagram, one equation per `$$` block.
6. **Math in text**: write `$x^2$`, never `x^2` or `x²` as plain text, and use `\text{...}` or
   `"..."` for words inside formulas (see the math reference).
7. **Unsafe constructs are blocked** in untrusted rendering: `\href`, `\url`, `\class`, `\style`,
   `\input`, raw HTML. Do not use them.
8. **Code blocks always name their language** (```` ```python ````); never put an extension name
   (`plot`, `mermaid`, `math`, ...) on ordinary code. Plot data must come from the source or the user;
   files named in `file:`, `src:` or `url:` must exist next to the document.
9. **Output only the Markdown document** (no surrounding code fence, no commentary) unless the user
   asks for more.
10. **Never invent addresses**: a `video` needs a real YouTube address from the user or a verified
    source (never guess a video id), and a `map` needs real coordinates. When unsure, ask or leave the
    block out. Say in the text what a video shows only if you know it.

## Summary shape

A good summary of a topic has: title and abstract, 3 to 6 short sections each ending in what to
remember, the specialised blocks that make the content concrete (diagrams, equations, boards),
a "Key points" list and, when useful, "Practice" or "Next steps". `references/templates.md` has a
skeleton for guitar lessons, math notes, chess game reviews and paper summaries.

## Checklist when you cannot run `mathmark check`

- Front matter closes with `---` and has a `title`.
- Every `$` pair encloses math with no space after the opening or before the closing `$`; display
  math is on its own lines between `$$` lines; a label goes right after the closing `$$`.
- Every fretboard has `shape` or `notes`; string numbers are 1 to 6 (1 = highest string), frets are
  at least 1 (open strings are `0` only inside `shape`), and a `frets:` range contains all notes.
- Every `[[#id]]` and `[@key]` has a target; ids are unique.
- Every fence is closed and uses exactly the language names `fretboard`, `chess`, `pgn`, `plot`,
  `mermaid`, `vega-lite`, `plotly`, `function-plot`, `jsxgraph`, `tikz`, `asy`, `model`, `map`, `video`.
- Every `video` block has a `url` (or `id`) of youtube.com or youtu.be, and `end` is later than `start`.
- Every `plot` block has a `type` (or an `expression`), formulas use parentheses on functions
  (`sin(x)`), pies have positive values, and every referenced data or model file exists.
