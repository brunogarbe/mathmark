---
name: mathmark-authoring
description: Write or revise MathMark Markdown documents, including summaries, study notes, lessons, reports and poems, using the appropriate extensions and validating with mathmark check. Use when the user requests MathMark output or the project requires it.
---

# Writing MathMark documents

MathMark is Markdown with extensions that render as real diagrams and typeset math. When the
topic fits an extension, **use the extension instead of describing the content in prose or ASCII
art**: a guitar summary contains `fretboard` diagrams, a chess summary contains `chess` boards, a
physics summary contains equations and `plot` graphs, a programming summary contains language-tagged
code blocks. Poems use `::: poem` so line breaks, stanzas and indentation survive rendering.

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
   check establishes parser acceptance and reference resolution, not factual correctness or layout.
6. Render when layout or interaction matters: `mathmark summary.md -o summary.html`.
   Inspect poem indentation and wrapping, and try media playback in the exported HTML.
   Preserve a requested page theme; see `references/structure.md` for named themes,
   custom TOML files and the CSS/assets that travel with an HTML preview.

If you cannot run commands, follow the checklist at the end instead.

## Choosing extensions

| The text contains | Use | Reference |
| --- | --- | --- |
| formulas, derivations, units, statistics, physics, chemistry-like notation | math (`$...$`, `$$...$$`) | `references/math.md` |
| guitar, bass or ukulele: chords, scales, arpeggios, CAGED, fingerings, positions | `fretboard` fences | `references/fretboard.md` |
| chess games, openings, positions, tactics | `chess` / `pgn` fences | `references/chess.md` |
| poems, quoted verse, stanza structure or analysis of a poem | `::: poem`, optional `author` and `cite` | `references/poetry.md` |
| source code, commands, configuration, JSON/YAML | fenced code with a language | `references/code.md` |
| graph of a function, a curve, data series, bar/line/pie chart, a surface | `plot` fence | `references/plot.md` |
| geographic locations, markers, GeoJSON overlays, Google Maps | `map` fence | `references/diagrams.md` |
| a YouTube video to watch beside the text | `video` fence | `references/diagrams.md` |
| supplied local audio/video or guitar scores | `audio` / `video`, `tab` or inline `alphatex` fences | `references/diagrams.md` |
| flowchart, sequence/class/state diagram, geometry construction, TikZ/LaTeX figure, 3D model file | `mermaid`, `jsxgraph`, `tikz`, `model`, ... fences | `references/diagrams.md` |
| circuits, logic gates, timing diagrams, control/DSP/communication block diagrams, mass-spring-damper systems, free-body diagrams, beams and frames (shear/moment), Bode/step/root-locus/eye/BER plots, ray and lens optics | `eng-circuit`, `eng-logic`, `eng-timing`, `eng-block`, `eng-mech`, `eng-fbd`, `eng-beam`, `eng-plot`, `eng-optics` fences | `references/diagrams.md` |
| papers, books, sources to cite | BibTeX block + `[@key]` | `references/structure.md` |
| definitions, theorems, lemmas, proofs, examples | `::: theorem` style containers | `references/structure.md` |
| figures, tables, "see Figure 2", "as in Equation 3" | figure containers, tables, `[[#id]]` | `references/structure.md` |
| a long text split into parts | headings, `!include` | `references/structure.md` |
| navigation for a long HTML document | `toc` front matter and stable heading ids | `references/structure.md` |
| page styling, MathJax fonts or reusable extension defaults | a named theme or caller-supplied TOML file | `references/structure.md` |

## Rules

1. **Front matter first**: `title`, and for a summary also `subtitle` or `abstract` (two or three
   sentences) and `lang`. `check` warns when the title is missing.
2. **Do not invent content.** Chord shapes, scale patterns, chess moves and FENs, equations and
   citations must be correct. Use the verified shapes and tables in the references, set `root:` on
   fretboards so the interval labels (`R`, `3`, `5`, `b7` ...) expose a wrong fret, and never cite
   a source you are not sure exists. If you are unsure, say so in the text or ask the user.
3. **Give an id to everything you refer to** (`{#fig-am}`, `{#eq-energy}`, `::: theorem #thm-x`) and
   refer to it with `[[#fig-am]]`. Ids are lower-case, hyphenated, unique in the document and start
   with a kind prefix: `sec-`, `eq-`, `fig-`, `thm-`, `tbl-`, `poem-`.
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
   local files named in `file:`, `src:`, `url:` or `spice:` must exist under the document's folder.
9. **Output only the Markdown document** (no surrounding code fence, no commentary) unless the user
   asks for more.
10. **Use real media and locations**: a YouTube `video` needs a verified address (never guess an id).
    Local audio, video and score `src` paths must name supplied files; `!include` inserts Markdown,
    not binary media. A `map` needs source-supported coordinates. Describe recordings only from
    known contents and do not invent media assets or synchronization anchors.
11. **Preserve quoted verse**: retain its wording, line breaks, stanza breaks and indentation.
    Use `author="..."` for a credit and `cite="[@key, locator]"` for a verified source edition.
    Mark original illustrative verse as such; do not attribute generated lines to a real poet.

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
- Every poem uses `::: poem`, with a matching colon delimiter. `poem` is not a code-fence language.
  Every `cite` value is a bracketed citation group with a matching bibliography entry.
- Every fence is closed. Use documented extension names such as `fretboard`, `chess`, `pgn`,
  `plot`, `mermaid`, `vega-lite`, `plotly`, `function-plot`, `jsxgraph`, `tikz`, `asy`, `model`,
  `map`, `video`, `audio`, `tab`, `alphatex` and the documented `eng-*` dialects. Ordinary code
  fences use their programming language.
- A YouTube `video` has a verified `url` or `id`; local media and score files exist. If a playback
  interval is specified, `end` exceeds `start`. A synchronized score's `media` names a real player id.
- Every `plot` block has a `type` (or an `expression`), formulas use parentheses on functions
  (`sin(x)`), pies have positive values, and every referenced data or model file exists.
- A SPICE circuit uses `netlist: spice` for an inline netlist or `spice:` for a supplied file.
  Preserve its node names; use the original name in `output:` and distinguish milli `m` / `M`
  from mega `meg`. See the diagrams reference for solver limits.
