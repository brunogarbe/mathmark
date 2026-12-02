# MathMark authoring contract

This reference travels with the skill. It targets the MathMark implementation
that provides `parse_fretboard`, polygon backgrounds, harmonic layers and `::: poem`.
Use the same MathMark checkout in the generating and consuming projects.
When upgrading it, compare these examples with that checkout's `docs/plugins/`.

## Deliverable

Write readable Markdown source, normally a title, a concise synthesis, and the
topic-specific examples needed to explain it. Keep extensions inside the source.
Use the source material's language unless the user requests another language.
Do not create placeholder citations, file references, diagrams or claims.
Each summary must contain at least one meaningful extension: a diagram,
equation, nonempty poem or supported statement container. For prose topics, a `remark`
container can express the main takeaway without adding an unrelated diagram.

Front matter is optional:

```yaml
---
title: "Summary title"
lang: en
math: hybrid
---
```

There is no `format: mathmark` property needed to enable extensions; the
MathMark parser enables them. Standard Markdown viewers can display the source
but may show diagram fences and containers as text.

## Guitar: chords and scales

Use the standard fence language `fretboard`. Minimal example:

````markdown
```fretboard {#fig-am}
chord: Am
shape: x02210
orientation: vertical
```

The fingering in [[#fig-am]] contains A, C and E.
````

`shape` runs from low string to high string: `x` mutes and `0` opens a string.
For multi-digit frets, use spaces: `shape: x 12 14 14 13 12`.
`chord` and `harmony` are descriptive; they do not generate or validate notes.

For matrices, rows run in the opposite order: **string 1 to string 6, high E
to low E**. Columns are consecutive frets; the range is inclusive. `-` is empty,
and any other cell becomes a note label. This standard-tuning A minor
pentatonic position is a verified example; reuse only when relevant:

````markdown
```fretboard {#fig-pentatonic}
title: A minor pentatonic — position 1
root: A
harmony: minor-pentatonic
frets: 5..8
orientation: horizontal
notes:
    [ R  -  - b3 ]
    [ 5  -  - b7 ]
    [b3  -  4  - ]
    [b7  -  R  - ]
    [ 4  -  5  - ]
    [ R  -  - b3 ]
colors:
    R: r
    b3: y
    4: g
    5: b
    b7: m
background: 1..2 @5..8 color=y opacity=0.2
```
````

Important constraints:

- A matrix requires `frets` and one row per string (normally six), with exactly
  `end - start + 1` cells in each row.
- Orientation changes rendering only. Never transpose the source matrix.
- Explicit points use `notes: 6@5:R 6@8:b3`. `dots: 6:5:R 6:8:b3` is also accepted.
- `root` can infer intervals for standard six-string EADGBE tuning. Explicit
  labels are preserved; the parser does not check their musical truth.
- Absolute coordinates are the default. With `frets: 5..8` and
  `fret-mode: relative`, fret 1 maps to absolute fret 5. Matrix columns already
  map to the viewport and receive no extra offset.
- `barre: 6..1 @5` spans strings 6 through 1 at fret 5.
- Repeat `background` for highlights. A polygon is boundary-ordered note
  centers: `background: 1@5 1@8 2@8 2@5 color=y`. It closes automatically.
  Use at least three distinct non-collinear vertices and no crossing edges.
- The range shortcut `background: 1..2 @5..8 color=y` defines the same rectangle.
- Supported background options are `color`, `opacity` (0–1), `stroke`,
  `width` (nonnegative) and `dash=true|false`. The default opacity is 0.35.
- Colors include `r y g b m c k w`, their English names, and `#RGB`/`#RRGGBB`.
- Use one `arrows:` section with lines such as `6@5 > 6@8 color=r`.
- No `region`, `rectangle`, `stack`, `backgrounds` or `caged` command exists.
  Describe CAGED patterns with notes, labels and optional named layers.

Harmonic layers share the viewport and have independent roots and colors:

````markdown
```fretboard
title: A major — I and IV
frets: 5..8
layers:
    I:
        root: A
        harmony: major
        color: b
        notes: 4@7 3@6 2@5
        background: 4..2 @5..7 color=b
    IV:
        root: D
        harmony: major
        color: g
        notes: 4@7 3@7 2@7
```
````

`visible: false` inside a layer hides its notes and all its graphical
annotations. These are static diagrams with no generated visibility controls.
All backgrounds render below the grid and notes.

## Poetry and literary analysis

Use `::: poem` for supplied verse. Preserve its words, source line breaks, blank
lines between stanzas and leading indentation. Do not reflow a quoted poem into
prose. Ordinary inline Markdown remains available, while block markers and
four-space indentation remain verse text. The following is original illustrative
verse, not a quotation from an external work:

```markdown
::: poem #poem-evening title="Evening" author="MathMark contributors"
A lamp keeps watch.
  The window holds the rain.

We turn the page
  and leave a little light.
:::
```

`title` and `author` are literal text. Cite a verified edition with a header such
as `cite="[@known-key, ll. 1–4]"`; provide that key in the document's bibliography.
Page and stanza locators work too. With exactly one cited entry and no explicit
author, its full author credit is inferred. An explicit `author` wins, which
also supports anthology citations with a different bibliographic author.
Never put an unverified key or invented edition in a delivered summary.

`[[#poem-evening]]` displays the title. A poem closes with at least as many colons
as its opening delimiter. Use longer outer delimiters for nested containers.
Fenced `poem` code blocks are not a poetry environment. A complete poem in an
existing local Markdown file can use the normal `!include` command.

HTML preserves layout with hanging continuations for wrapped lines. LaTeX,
Typst and plain text retain verse structure; Markdown retains the poem block
and its bibliography. Citation locators survive all five formats. Inspect layout
separately from parser validation, especially when copying whitespace from a source.

## Other extensions

Use equations for relevant quantitative relationships:

````markdown
The frequency doubles with each octave:

$$f(n) = f_0 2^(n/12)$$ {#eq-temperament}

Equation [[#eq-temperament]] assumes twelve-tone equal temperament.
````

Inline math uses `$...$`; display math uses `$$...$$` or a `math` fence.
An explicit `math: hybrid` front-matter setting selects hybrid/AsciiMath syntax. There, `/` fractions the run of
symbols written against it (`dy/dx`, `1/2π`, `sinx/x`), and a space or an operator ends the run (`a+c/d` is
`a + c/d`); function names need no space (`sinx`, `logx`, `tgx`) and take one operand (`sin2π/x` is `sin 2`, then
`π/x`; write `sin(2π)/x`). Use `\frac{}{}` or brackets when the grouping matters.
With `math: hybrid`, front-matter keys style letters for the whole document: `math-bb: [F]` (bold), `math-bbb: [N]`
(blackboard), `math-rm: [d, e, i]` (upright, so `dx/dy` is `\frac{\mathrm{d} x}{\mathrm{d} y}`) and `math-vec: [a, v]`
(vectors); formulas then stay plain.
For LaTeX input use `math: latex`; `latex` fences themselves are ordinary code.

Supported statement containers are `theorem`, `lemma`, `proposition`,
`corollary`, `definition`, `example`, `remark` and `proof`:

```markdown
::: definition #def-pentatonic title="Pentatonic scale"
A pentatonic scale has five pitch classes per octave.
:::

See [[#def-pentatonic]].
```

`::: note`, `::: warning` and `::: summary` are not supported containers.
Use headings or blockquotes for those purposes. For containers nested inside
one another, make the outer colon fence longer than the inner one.

Use `[@key]` citations only with supplied bibliography entries, either an
existing `bibliography:` file or a `::: bibtex` block. Never invent source
metadata. Ordinary source links are sufficient when BibTeX data is unavailable.

Use `chess` fences with known FEN/played moves, or `pgn` fences for supplied
games. Do not derive an unknown board position from a vague description.
`layout: side` puts moves beside the board; `viewer: false` keeps it static.
The selected page theme supplies the other defaults, including board size and colours.

`!include path.md` needs a real local file; avoid it for a self-contained
summary. `{#id .class}` attaches attributes; `[[#id]]` references a real target.

## Circuits and engineering systems

Use `eng-circuit` for supplied circuit models; other `eng-*` dialects cover logic,
timing, block diagrams, mechanics, free-body diagrams, optics, beams and response plots.
Do not infer missing component values or loads. The following is an illustrative
three-resistor divider, not a claim about an unspecified source circuit:

````markdown
```eng-circuit {#fig-divider caption="Illustrative three-resistor divider"}
netlist: spice
solve: true
input: V1
output: mid-1
---
V1 in 0 AC 1
R1 in mid_1 1k
R2 mid_1 mid-1 1k
R3 mid-1 0 1k
```
````

It gives $v_{out}/v_{in} = 1/3$. SPICE node names ignore case but preserve punctuation:
`mid_1` and `mid-1` stay distinct. Use the original name in `output:`. Ground aliases
include `0`, `gnd`, `gnd!` and `ground`; other names ending in `!` remain distinct.
SPICE `m` and `M` mean milli; `meg` means mega. In the lcapy-style dialect, an
underscore instead denotes another drawn spot of a node; keep the dialects separate.

For a supplied file, put `spice: circuits/filter.cir` in the header and leave the
body below `---` empty. Files must exist under the document folder; `.include`
and `.lib` cards are not followed. Numeric values are required for solving.
Report solver limitations rather than presenting an unevaluated model as a result.

## Presentation

Front matter may select a named theme such as `theme: tufte`. A caller's `--theme`
or `theme=` overrides it; a custom TOML path is accepted only from the caller.
The theme also sets chess defaults. Inside a chess block, `theme: green` changes
only board colours; its other presentation properties override theme defaults.

Export a custom starting point with `mathmark --theme tufte --export-theme style`,
then render with `mathmark summary.md --theme style/tufte.toml -o style/preview.html`.
Paths resolve beside the input document. Stylesheets already in `style/css/` are
reused in place, and so is `style/templates/page.html`, the HTML page around the document
(`{{content}}`, `{{head}}` and `{{scripts}}` must stay in it). Keep `css/`, `js/` and media assets
with linked HTML previews.
`--embed-css` embeds styles, but large engines and local media may still need files.

## Verification and rendering

For long HTML summaries, front matter can set `toc: left`, `right` or `none`, or
a mapping with `position`, `depth` (1–6), `collapsed`, `numbers`, `min` and `title`.
Use stable heading ids; `{.no-toc}` excludes an individual heading. The caller's
`--toc` overrides the side. A custom HTML template must include `{{toc}}` to show
the sidebar. It is absent from fragments and other output formats.

For circuit summaries, `show: [diagram, netlist]` adds a SPICE listing. Read its
`* note:` comments before describing it as complete: unsupported parts may be
omitted, and an imported netlist is not exported losslessly. Preserve the original
supplied SPICE file alongside the authored summary.

Run `scripts/validate_summary.py` using Python with this MathMark checkout
installed. `--require fretboard`, `--require math`, `--require chess` and
`--require poetry` and `--require engdiag` may be
repeated to enforce required feature presence. This validates parser acceptance,
reported parser errors/warnings and feature presence. Poetry requires at least
one actual verse line; an empty container or a code example does not count.
The validator rejects malformed poem headers, unclosed poems and missing sources.
Engineering diagram errors and solver notes also fail validation; a code listing
of an engineering fence does not satisfy `--require engdiag`.
It does not prove fidelity
to the source, musical correctness or successful TeX/PDF compilation.

Keep the model's original Markdown as the deliverable. Generate a preview with:

```text
mathmark summary.md -f html -o summary.html
```

Do not use `mathmark ... -f markdown` to save the authored source: valid
fretboard fences become image links in that export. Markdown/Typst exports
need accompanying SVG assets; inline HTML is convenient for previews.
