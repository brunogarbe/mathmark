# Fretboard Markdown

Fretboard Markdown combines YAML-like configuration with an ASCII fretboard.
Use it for chords, scales, arpeggios, CAGED patterns, pentatonic positions and
harmonic overlays. Module: `mathmark.plugins.fretboard`.
See [the runnable examples](../../examples/10_fretboard.md).

Start with [chord shapes](#fences-and-minimal-examples) or an
[ASCII matrix](#ascii-matrix), then add [backgrounds](#backgrounds) and
[harmonic layers](#harmonic-layers). For integration, see the
[Python API](#python-api), [SVG asset export](#saving-svg-assets) and
[token metadata](#tokens-and-environment).

## Fences and minimal examples

````markdown
```fretboard
chord: Am
shape: x02210
```

```fretboard frets=5-8 title="A minor pentatonic"
root: A
notes: 6@5 6@8 5@5 5@7 4@5 4@7 3@5 3@7 2@5 2@8 1@5 1@8
```

```fretboard
title: F major
barre: 1 6-1
dots: 5:3 4:3 3:2
```
````

`chord` names the chord; `shape` supplies frets, lowest string first. `x` mutes
and `0` opens a string. Separate multi-digit frets with spaces, e.g.
`shape: x 12 14 14 13 12`. The chord name supplies the title if absent.
Chord and harmony names are descriptive: they do not generate or validate
positions. Authors supply the notes for scales, arpeggios and CAGED patterns.

These are **standard Markdown fences**. A core rule after block parsing
promotes matching fence tokens to the existing `fretboard` figure type while
retaining content, source maps, nesting and fence markers. No block rule is
added and the ordinary fence renderer remains available to other plugins.
Scalar fence options override body properties. Quote option values containing
spaces, as in `title="A minor pentatonic"`. Malformed quoting, duplicate options
and arguments without `key=value` are errors. Collections and drawing commands
belong in the body.

Give a diagram an ID to reference it as a numbered figure:

````markdown
See [[#fig-am]].

```fretboard {#fig-am .highlight}
chord: Am
shape: x02210
```
````

The full MathMark pipeline includes attribute and reference handling. When
registering plugins individually, register `xref_plugin` after
`fretboard_plugin`; see [cross-references](xref.md).

## ASCII matrix

````markdown
```fretboard
title: A Minor Pentatonic
root: A
frets: 5..8
orientation: horizontal

notes:
    [ R  -  - b3 ]
    [ 5  -  - b7 ]
    [b3  -  4  - ]
    [b7  -  R  - ]
    [ 4  -  5  - ]
    [ R  -  - b3 ]
```
````

- The six rows always represent strings **1 through 6**, high E to low E, as in tablature.
- Columns are consecutive frets increasing left to right. `5..8` is inclusive:
  exactly four columns.
- `-` is empty. Every other cell occupies a position and becomes its label.
  `R`, `b3`, `4`, `5` and `b7` need no separate label declaration.
- `.` means a note without an explicit label. On a six-string guitar, `root`
  calculates missing interval labels from standard EADGBE tuning.
- A matrix requires an explicit `frets` range and exactly one row per string.
  Cells are separated by whitespace; cell labels cannot contain whitespace.
- Explicit labels are preserved, even if they differ from calculated intervals.
  `R` explicitly marks a root.
- `orientation: vertical` changes only the rendering: low strings appear on the
  left and frets increase downward. Matrix order and coordinates never change.

The existing `strings` option extends the notation to 1–12 strings; matrices
then have exactly that many rows. Automatic interval labels are limited to
standard six-string tuning. Supply explicit labels for other instruments.

## Properties and explicit positions

| Property | Meaning / default |
| --- | --- |
| `title` | Optional caption; defaults to a symbolic chord name. In the fence line `caption=` is accepted as an alias, and `key=value` options also work inside `{...}`. |
| `strings` | 6, or inferred from `shape` / legacy numeric `chord`; 1–12. |
| `frets` | Inclusive absolute range: `5..8` or `5-8`; a single `5` means `5..8`. No fret may exceed 48. |
| `root` | Pitch class such as `A`, `Bb`, `F#`; optional. |
| `harmony` | Descriptive name, e.g. `minor-pentatonic`, `major`, `minor-arpeggio`. |
| `chord` | Descriptive chord name; legacy numeric fingerings also work. |
| `shape` | Frets, `0` and `x`, lowest string first. |
| `orientation` | `horizontal` (default) or `vertical`. |
| `fret-mode` | `absolute` (default) or `relative`. |
| `background-opacity` | Default polygon opacity, 0–1; default `0.35`. |

`notes: 6@5:R 5@7:5` is the concise alternative to a matrix. A position is
`string@fret[:label]`. `dots` and `dot` also accept these positions and the
legacy `string:fret[:label]` spelling. Missing labels are inferred from `root`
for standard six-string tuning. Repeated note declarations add notes without
deduplicating positions, allowing harmonic overlays.

Without `frets`, the viewport includes supplied notes and annotations, including
hidden layers (so the viewport does not move when a layer is toggled), with at
least four frets. Low-position diagrams default to `1..4`. Explicit viewports
crop the diagram: out-of-range notes/barres are omitted, polygons are clipped
at the grid, and arrows are omitted unless both endpoints are visible. Cropping
is reported: the plugin issues a Python warning such as `fretboard: nothing is
visible: all 3 element(s) lie outside frets 5..8`, stores it in
`token.meta["fretboard_warnings"]` and appends it to `env["fretboard_warnings"]`;
`fretboard_warnings(fb)` returns the same messages for a parsed model.

Frets are limited to 48 (`frets: 1..49`, `6@99999` and relative positions that
land beyond 48 are errors), because the output grows with the number of frets.

### Open and muted strings

`shape` digits `0` and `x`, per-string lines (`E: 0`) and the `open:` / `mute:`
lists all feed the same two sets. Precedence, from weakest to strongest: the
`shape`; a per-string `0` (opens a string the shape muted); explicit `open:` and
`mute:` lists; and finally `mute` over `open` when a list names a string in both.
A string is never both open and muted. An open string may still carry fretted
notes, as in a scale written `e: 0 3 5`.

### Absolute and relative frets

`frets` always describes the absolute viewport. In `absolute` mode, `6@5`
means string 6, absolute fret 5. In `relative` mode, position 1 is the first
visible fret:

```text
frets: 5..8
fret-mode: relative
notes: 6@1:R 6@4:b3
background: 1..2 @1..4
```

These notes normalize to absolute frets 5 and 8. Relative mode requires an
explicit viewport. It applies to notes, shapes, per-string fret lists, barres,
backgrounds and arrows, including layers. `0` in shapes/lists always means an
open string. Matrix columns already map to the viewport; they receive no
second offset.

## Graphical annotations

The graphical commands are **`barre`, `background` and `arrows`**. `region`,
`rectangle`, `stack` and their plural forms are not supported. Use `background`
for both rectangular and irregular highlights.

### Barres

`barre: 6..1 @5` covers strings 6 through 1 at fret 5. String ranges accept
either direction. Legacy `barre: 5 6-1` (fret first, then the string range)
remains supported. Repeat `barre` for
multiple barres.

### Backgrounds

```text
background: 1@5 1@8 2@8 2@5 color=y opacity=0.2
```

Positions define polygon vertices in boundary order, referring to **note
centers**, including empty cells. The polygon closes automatically. At least
three distinct, non-collinear vertices are required. Crossing edges are an
error; do not repeat the first vertex at the end.

The rectangle shortcut is part of the same command:

```text
background: 1..2 @5..8 color=y
```

This is equivalent to `background: 1@5 1@8 2@8 2@5 color=y`. Both ranges accept
either direction. Degenerate ranges with zero area are errors. Repeat the
command for multiple polygons; every occurrence is retained.

| Parameter | Example | Default |
| --- | --- | --- |
| `color` | `color=b` | `colors.background`, otherwise `b` |
| `opacity` | `opacity=0.35` | `background-opacity`, otherwise `0.35` |
| `stroke` | `stroke=k` | none |
| `width` | `width=2` | 1; nonnegative |
| `dash` | `dash=true` | `false` |

Options follow geometry and cannot repeat. Numeric values must be finite.
All visible backgrounds paint in declaration order, including those inside
layers, beneath the grid, barres, arrows, notes and labels.

### Arrows

```text
arrows:
    6@5 > 6@8 color=r
    5@5 > 4@7 color=b width=2 dash=true
```

Arrows point from the first position to the second; endpoints must differ.
Options are `color` (default `k`), `width` (default 1) and `dash` (default false).
A single arrow may follow the header: `arrows: 6@5 > 6@8 color=r`. Every line
inside an `arrows:` section is read as an arrow, so a malformed line (such as the
old `6:5 > 6:8` spelling) reports an arrow error.

Both ends are pulled out of the note circles they connect (by the dot radius plus
one unit) so the head is visible when a note sits at the end. Arrows too short to
trim keep their endpoints.

## Colors

```text
colors:
    R: r
    b3: y
    4: g
    5: b
    b7: m
    notes: b
    background: b

background-opacity: 0.35
```

Label keys are case-sensitive. `notes` is the default note color and
`background` the default background color. Label colors override `notes`.
Without overrides, roots use rust red, notes with a root use blue, and other
notes use black. Interval labels are drawn in dark or white text, whichever has
the better contrast against the note color (WCAG relative luminance), so
yellow, orange, gray and custom light colors stay readable in SVG and TikZ.

| Short name | English name | Color |
| --- | --- | --- |
| `r` | red | `#a53c16` |
| `y` | yellow | `#F5D547` |
| `g` | green | `#26834a` |
| `b` | blue | `#294b72` |
| `m` | magenta | `#a83e9a` |
| `c` | cyan | `#168a99` |
| `k` | black | `#111827` |
| `w` | white | `#ffffff` |
| — | gray / grey | `#9ca3af` |
| — | orange | `#e58b28` |
| — | purple | `#7c3ead` |

Palette names are case-insensitive. `#RGB` and `#RRGGBB` also work, optionally
quoted. Arbitrary CSS values are rejected.

## Harmonic layers

````markdown
```fretboard
root: A
frets: 5..8
layers:
    I:
        root: A
        harmony: major
        color: b
        notes: 4@7 3@6 2@5
        background: 4@7 3@6 2@5 2@7 color=b
    IV:
        root: D
        harmony: major
        color: g
        visible: false
        notes: 4@7 3@7 2@7
        background: 4..2 @6..7 color=g
```
````

Names such as `I`, `IV`, `CAGED-A` and `position-2` are unique and case-sensitive.
A layer accepts `root`, `harmony`, `color`, `visible`, `notes` (points or a full
matrix), `dots`, `dot`, `colors`, `background-opacity` and the three graphical
commands. It inherits the global root, colors and opacity. Viewport, string
count and fret mode come from the diagram.

For notes, a matching label color wins, then the layer's `color`, then the
inherited/default note color. For backgrounds, precedence is command `color`,
layer-local `colors.background`, layer `color`, global background color, then `b`.

`visible` defaults to `true`. Setting it to `false` omits **all** layer notes,
barres, arrows and backgrounds in both SVG and TikZ. These diagrams are static;
there are no generated visibility controls. API consumers may change the
immutable model with `dataclasses.replace` and render it again.

## Grammar and parsing contract

This is a small indentation language, not general YAML. Spaces define sections;
sibling indentation must match. Tabs in indentation are errors. Blank lines and
full-line `#` comments are ignored; inline comments are not supported. Scalar
strings may be unquoted or quoted. YAML tags, anchors, sequences and merge keys
have no special meaning. Property and fence-option names are case-insensitive,
except the string names `e`, `B`, `G`, `D`, `A`, `E` (and `b`, `g`, `d`, `a`):
`e` is the highest string and `E` the lowest in the body and in fence options.

```ebnf
Document   = { Property | Notes | Colors | Barre | Background | Arrows | Layers } ;
Property   = Key ":" Value Newline ;
Notes      = "notes:" ( PositionList | Newline Indent Matrix Dedent ) ;
Matrix     = Row { Row } ;
Row        = "[" Cell { Whitespace Cell } "]" Newline ;
Cell       = "-" | "." | Label ;
PositionList = Position { Whitespace Position } ;
Position   = String "@" Fret [ ":" Label ] ;
Point      = String "@" Fret ;
Barre      = "barre:" StringRange "@" Fret Newline ;
Background = "background:" Geometry { BackgroundOption } Newline ;
Geometry   = Polygon | Rectangle ;
Polygon    = Point Point Point { Point } ;
Rectangle  = StringRange "@" FretRange ;
StringRange = String ".." String ;
FretRange  = Fret ".." Fret ;
BackgroundOption = "color=" Color | "opacity=" Number | "stroke=" Color
                 | "width=" Number | "dash=" Boolean ;
Arrow      = Point ">" Point { ArrowOption } ;
Arrows     = "arrows:" ( Arrow Newline | Newline Indent { Arrow Newline } Dedent ) ;
ArrowOption = "color=" Color | "width=" Number | "dash=" Boolean ;
Colors     = "colors:" Newline Indent { Label ":" Color Newline } Dedent ;
Layers     = "layers:" Newline Indent { Name ":" Newline Indent LayerBody Dedent } Dedent ;
Boolean    = "true" | "false" ;
```

Position lists and arguments use whitespace separators; ranges keep their
endpoints together. The tables above define the property schema and bounds;
layer bodies follow the layer schema. The grammar shows the preferred
spelling; legacy aliases remain accepted.

Scalar properties and sections are unique. `notes`, `dots`, `dot`, `barre`,
`background`, `open`, `mute` and legacy string lines are repeatable. Use one
`arrows` section for multiple arrows. Unknown properties, removed commands,
duplicate scalar properties and invalid geometry raise `FretboardError`.
Fence options override scalar properties; collections and commands belong in
the body. No general YAML loader is used, so repeated backgrounds survive.

## Compatibility, API and output

Existing forms remain supported:

- Numeric `chord: 577655` and spaced `chord: x 12 14 14 13 12`.
- Per-string fret lists, `e`, `B`, `G`, `D`, `A`, `E` (high to low).
- `dots: 5:3:5 4:3:R` and `dot`.
- `barre: 1 6-1`.
- `open: 1 5` and `mute: 6` (explicit mute wins if both are supplied).

### Migrating existing diagrams

Existing shorthand can remain in place. Use these equivalents when adopting
the new notation:

| Existing form | Preferred form |
| --- | --- |
| `chord: x02210` | `chord: Am` followed by `shape: x02210` |
| `chord: x 12 14 14 13 12` | `shape: x 12 14 14 13 12` with an optional chord name |
| `dots: 6:5:R 6:8:b3` | `notes: 6@5:R 6@8:b3` |
| `barre: 5 6-1` | `barre: 6..1 @5` |
| Separate rectangle/region/stack proposals | Repeat `background` with ranges or polygon vertices |

Supply a symbolic chord name when using both `chord` and `shape`; a numeric
`chord` together with `shape` is an error. Matrix rows run high string to low
string, whereas compact shapes run low string to high string.

### Plugin options

```python
fretboard_plugin(
    md,
    names=("fretboard",),
    inline_svg=True,
    output_dir=None,
    strict=False,
)
```

| Option | Behavior |
| --- | --- |
| `names` | Recognized fence language names; default `("fretboard",)`. |
| `inline_svg` | Embed SVG in HTML when true; emit an `<img class="fretboard-img">` when false. |
| `output_dir` | Directory for generated SVG files; created when needed. Overrides `env["fretboard_output_dir"]`. |
| `strict` | Raise `FretboardError` when true; otherwise retain a diagnostic on the token. |

For an isolated HTML parser:

```python
from markdown_it import MarkdownIt
from mathmark import fretboard_plugin

md = MarkdownIt("commonmark").use(fretboard_plugin, strict=True)
html = md.render("```fretboard\nchord: Am\nshape: x02210\n```\n")
```

### Python API

Parse a body directly without a Markdown fence, then render the immutable model:

```python
from dataclasses import replace
from pathlib import Path
from mathmark import parse_fretboard, to_svg, to_tikz

fb = parse_fretboard("""\
title: A minor fragment
root: A
frets: 5..8
notes: 6@5:R 6@8:b3 5@5:4 5@7:5
background: 5..6 @5..8 color=b
""")
svg = to_svg(fb)
tikz = to_tikz(fb)
vertical = replace(fb, orientation="vertical")
Path("fragment.svg").write_text(to_svg(vertical), encoding="utf-8")
```

`parse_fretboard(text, **options)` always raises `FretboardError` on invalid
input. Its keyword options follow the scalar fence-option rules. The plugin's
`strict` setting controls Markdown integration, rather than direct API calls.

| API | Result |
| --- | --- |
| `parse_fretboard(text, **options)` | A `Fretboard` with normalized absolute positions. |
| `to_svg(fb)` | A self-contained accessible SVG string. |
| `to_tikz(fb)` | A native `tikzpicture` string; the host document needs `\usepackage{tikz}`. |
| `svg_filename(fb)` | The deterministic `fretboard-<hash>.svg` asset name; the hash covers the rendered SVG, so it changes whenever the drawing does. |
| `describe(fb)` | Plain-text summary of the drawn notes; it is also the SVG `<desc>`. |
| `fretboard_warnings(fb)` | Messages about elements cropped by the viewport. |

`Fretboard`, `Dot`, `Barre`, `Background`, `Arrow`, `Layer` and `FretboardError`
are exported from both `mathmark` and `mathmark.plugins.fretboard`. Collection
fields are tuples, string markers are frozensets, and models are frozen
dataclasses. Colors produced by the parser are resolved hexadecimal values.
Changing `orientation` preserves every parsed note and annotation coordinate.

To change a parsed layer's visibility, replace the layer and its parent model:

```python
from dataclasses import replace
from mathmark import parse_fretboard, to_svg

fb = parse_fretboard("""\
frets: 5..8
layers:
    I:
        notes: 4@7 3@6 2@5
        background: 4..2 @5..7 color=b
""")
hidden = replace(fb.layers[0], visible=False)
fb = replace(fb, layers=(hidden,))
svg = to_svg(fb)
```

### Output formats

| Format | Diagram output |
| --- | --- |
| HTML | `<figure class="fretboard">` with inline SVG by default, or a referenced SVG image. The SVG has a `<title>` and a `<desc>` listing the notes, linked with `aria-labelledby`. |
| LaTeX | Native TikZ, including orientation, colors, backgrounds and visible layers; note, barre and marker sizes equal the SVG sizes. |
| Markdown | `![caption](fretboard-<hash>.svg)` for valid diagrams (`[`, `]` and `\` in the caption are escaped). |
| Typst | `#figure(image("fretboard-<hash>.svg"), caption: [...]) <id>`; the label comes from `{#id}` so `@id` references resolve. |
| Plain text | `[Fretboard: caption]`. |

An invalid diagram is reported in every format: the `fretboard-error` block in
HTML, `% fretboard error: ...` (LaTeX), `// fretboard error: ...` (Typst),
`[Fretboard error: ...]` (plain text) and the unchanged fence (Markdown). A failed
diagram is not a figure: it gets no number and a reference to its `{#id}`
becomes an unresolved reference instead of a link to nothing.

### Saving SVG assets

Inline HTML includes the SVG and needs no separate image file. Markdown, Typst
and HTML with `inline_svg=False` reference generated filenames. With
`-o FILE` and `-f markdown` or `-f typst`, the CLI saves the referenced
`fretboard-<hash>.svg` files next to the output; it writes nothing extra for
stdout, LaTeX (native TikZ) or inline HTML. The Python API exports assets
explicitly:

```python
from pathlib import Path
from mathmark import render_mathmark

source = "```fretboard\nchord: Am\nshape: x02210\n```\n"
output_dir = Path("output/fretboard-export")
output_dir.mkdir(parents=True, exist_ok=True)
env = {"fretboard_output_dir": output_dir}
document = render_mathmark(source, output_format="markdown", env=env)
(output_dir / "chords.md").write_text(document, encoding="utf-8")
```

For Typst, use `output_format="typst"` and save the text with a `.typ` extension.
The same export directory setting applies. For an isolated parser, configure
`fretboard_plugin(..., output_dir=output_dir)` instead. To manage storage
yourself, read the SVG strings from `env["fretboard_assets"]`.

### Tokens and environment

The core rule is named `fretboard`, runs after `block`, and promotes matching
`fence` tokens to `type="fretboard"`, `tag="figure"`. Other fences keep their
normal rendering. Successful tokens retain these metadata entries:

| Token metadata | Value |
| --- | --- |
| `fretboard` | Parsed `Fretboard`. |
| `fretboard_svg` | Generated SVG string. |
| `fretboard_filename` | Generated SVG filename. |
| `fretboard_warnings` | List of cropping notices; present only when something is cropped. |

| Environment key | Purpose |
| --- | --- |
| `fretboard_assets` | Output mapping of SVG filenames to SVG strings. |
| `fretboard_warnings` | All cropping notices of the document. |
| `fretboard_output_dir` | Export directory used when the plugin has no `output_dir`. |
| `mathmark_references` | Figure references collected by `xref_plugin` for diagrams with IDs. |

### Errors and validation

The parser rejects unknown keys, duplicate scalar properties, malformed
options, wrong matrix dimensions, invalid strings/frets, unsupported colors
and invalid polygon geometry. Repeated `background` commands are valid and
preserved. For example, `opacity=1.2` is invalid; use a value from 0 to 1.

With `strict=False`, invalid blocks receive `token.meta["fretboard_error"]`
and produce no SVG asset. HTML displays an escaped
`<pre class="fretboard-error">` diagnostic; Markdown preserves the invalid
fence for correction. With `strict=True`, the error is raised during parsing.
