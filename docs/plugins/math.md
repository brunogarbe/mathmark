# `math_plugin`

One plugin owns all math: delimiters, labels, numbering and translation of hybrid notation (AsciiMath grammar
with Unicode and LaTeX constructs), Typst-style and LaTeX input to LaTeX and Typst. Module: `mathmark.plugins.math`.
Examples: [`examples/03_math.md`](../../examples/03_math.md), including
the hybrid notation topic by topic (symbols, scripts, fractions, n-ary operators, delimiters, alignment, matrices,
colour) with each source rendered beside it, followed by common equations and a reference corpus of 300+ equations.

There is no separate strict-AsciiMath mode: AsciiMath is read by the `hybrid` dialect, which follows it except that `/`
fractions a whole run of operands (`abc/d` is `\frac{abc}{d}`; see [math-hybrid](math-hybrid.md) and
[Compatibility](#compatibility)). `math_translate_plugin` remains as a thin preset of `math_plugin`.

The `hybrid` dialect (AsciiMath grammar plus Unicode spellings and LaTeX structures) is specified in
[math-hybrid](math-hybrid.md).

## Syntax

| Form | Meaning |
| --- | --- |
| `$expr$` | Inline math, Pandoc rules: `costs $5 and $10` stays text; `\$` is a literal dollar. |
| `` $`expr`$ `` | Inline math, GitHub style; always hybrid. |
| `` `expr` `` | Inline hybrid math in plain backticks, only with `backticks=True` (replaces code spans). |
| `$$ ... $$` | Display math, one line or several. |
| `$$a=1$$ {eq1}`, `{#eq1}` or `(eq1)` | Display math with a label (`allow_labels`). |
| ```` ```math ````, ```` ```asciimath ````, ```` ```am ```` | Display math as a fence; label with `{#id}`, `{id}` or `(id)` after the language. |

Inline `$...$` follows Pandoc's rules for telling math from currency:

- the opening `$` must be followed immediately by a non-whitespace character;
- the closing `$` must be preceded immediately by a non-whitespace character;
- the closing `$` must not be followed immediately by a digit.

So `$x$`, `$2x$` and `$a +\nb$` (a soft line break) are math, while `costs $5 and $10`, `$ x$`, `$x $` and
`$x$5` are text. A `$` preceded by an odd number of backslashes is escaped: it never opens or closes math,
and `\$` renders as a plain `$`. The rules do not apply to `` $`...`$ ``, which is unambiguous.

A stray `$$` that does not form a display block stays literal text. ` ```latex ` and ` ```tex ` fences stay
code; use ` ```math ` for display math.

Labelled equations are numbered, get `id="eq1"`, and can be referenced with `[[#eq1]]`
(see [xref](xref.md)). A purely numeric label (`$$ x $$ (7)`) sets the displayed number instead of an id.
Every equation, whichever syntax it uses, shares one numbering sequence in document order.

## Dialects

| Dialect | Converter | Typical input |
| --- | --- | --- |
| `latex` | passed through (best-effort Typst form) | `\frac{a}{b}`, `\alpha` |
| `hybrid` | AsciiMath grammar plus Unicode and LaTeX, see [math-hybrid](math-hybrid.md) | `sum_(i=1)^n i = (n(n+1))/2`, `[[a,b],[c,d]]`, `∀ x ∈ ℝ, x² ≥ 0`, `binom(n,k)`, `\boxed{x}` |
| `typst` | loose Typst-style parser | `mat(1, 2; 3, 4)`, `cases(x^2 "if" x >= 0, ...)` |

With `dialect="auto"` each expression is classified by `guess_math_dialect`:

| Result | Detected when |
| --- | --- |
| `latex` | `looks_like_latex`: backslash commands, braces, etc. |
| `hybrid` | Unicode math characters (`∑ ≤ ℝ x²`), curried roots (`root(n)(x)`), or `/`, `^` or `_` when no other rule applies. |
| `typst` | contains `mat cases hat bar vec dot ddot tilde ...` or `RR ZZ NN QQ CC forall AA EE oo` and similar |
| `plain` | anything else |

Detection is heuristic, so set a dialect when you know it: the `dialect` option, or `math:` in the front matter
for one document (`math: hybrid`, `latex`, `typst` or `auto`). `$`...`$` and the `asciimath`/`am` fences are
always read as hybrid. `asciimath` is still accepted as a name for the `dialect` option and `math:` key, and means
`hybrid`; there is no longer a strict AsciiMath interpreter.

## Options

```python
math_plugin(md, *, dialect="auto", number_equations=False, allow_labels=True, dollar_math=True,
            dollar_backtick=True, backticks=False, fence_names=("math", "asciimath", "am"),
            hybrid_bare=True, allow_unsafe_latex=None)
```

| Option | Meaning |
| --- | --- |
| `dialect` | `auto`, `latex`, `hybrid` or `typst` (`asciimath` is an alias of `hybrid`). |
| `number_equations` | Number every display equation (labelled ones always are). Also front matter `number-equations: true`. |
| `allow_labels` | Capture a label after the closing `$$`. Without it, text after `$$` stops the block. |
| `dollar_math` | Handle `$...$` and `$$...$$`. Off also disables the `$$` block rule. |
| `dollar_backtick` | Handle `` $`...`$ ``. |
| `backticks` | Treat plain backtick spans as hybrid math. |
| `fence_names` | Fence languages converted to display math. |
| `hybrid_bare` | Allow `binom(n,k)`, `box(x)` and the other backslash-free names in `hybrid`. |
| `allow_unsafe_latex` | Keep `\href`, `\input` and the other [unsafe commands](#safety-untrusted-documents). Default: follow `allow_html`. |

Calling `math_plugin` again on the same parser replaces the earlier configuration.

## AsciiMath grammar

The hybrid parser is built on an AsciiMath grammar (symbols, unary/binary operators, brackets, scripts,
`/` fractions over a run of operands, matrices and piecewise definitions) and also translates to Typst. Supported: Greek letters and the
standard symbol table (`oo`, `->`, `<=`, `!=`, `AA`, `EE`, `in`, `xx`, `nn`, `uu`, ...), `sum prod int oint`,
functions (`sin`, `tg`, `lim`, `max`, ...) taking the following operand, with or without a space (`sinx`, `sin2π/x`), `sqrt`, `root(n)(x)`, `frac a b`,
`stackrel`, accents and fonts (`hat`, `bar`, `vec`, `bb`, `bbb`, `cc`, ...), `abs floor ceil norm`, `|x|`,
`text(...)` and `"..."`, `(: :)` angle brackets, `[[a,b],[c,d]]` matrices and `{(x, "if" x>0), (-x, "else"):}`
cases. Malformed input never raises: unmatched brackets are closed implicitly.

```python
from mathmark.plugins.math import hybrid_to_latex, hybrid_to_typst

hybrid_to_latex("sum_(i=1)^n i = (n(n+1))/2")  # \sum_{i = 1}^{n} i = \frac{n (n + 1)}{2}
hybrid_to_typst("x = (-b +- sqrt(b^2-4ac))/(2a)")
hybrid_to_latex("[[a,b],[c,d]]")                # \begin{bmatrix} a & b \\ c & d \end{bmatrix}
```

## Symbol styles

With the [front matter](front-matter.md) a document draws chosen symbols bold, blackboard bold, upright or as
vectors everywhere (hybrid math only):

```yaml
math: hybrid
math-bb:  [F, v]       # bold          F  -> \mathbf{F}
math-bbb: [N]          # blackboard    N  -> \mathbb{N}
math-rm:  [d, e, i]    # upright       d  -> \mathrm{d}
math-vec: [r, a]       # vectors       a  -> \vec{a}   (`math-vec-style: bold` for \mathbf{a})
```

Explicit markup in a formula (`bb(x)`, `\mathrm{d}`, `vec(a)`) wins and is never wrapped twice, and the grammar is
unaffected (`dx/dy` is still one fraction, now `\frac{\mathrm{d} x}{\mathrm{d} y}`). Rules, examples and the
diagnostics reported by `mathmark check` are in [math-hybrid](math-hybrid.md#symbol-styles-from-the-front-matter).

## Tokens, `env`, output

- Tokens: `math_inline` and `math_block` (labelled blocks carry an `id` attribute). `token.content` is the
  LaTeX; `token.meta` has `source`, `normalized`, `latex`, `typst`, `dialect`, `ast` and `number`.
- `env["equation_counter"]`; labelled equations are added to `env["mathmark_references"]` (kind `equation`).
  Problems in the `math-*` front-matter keys are listed in `env["math_style_diagnostics"]`.
- HTML: `<span class="math-inline" data-dialect=...>\(...\)</span>` and `<div class="math-block equation" id=...>`
  for MathJax. LaTeX: `equation` environment with `\label`. Typst: the Typst translation. Plain and Markdown:
  the source.

## Safety: untrusted documents

The HTML renderers escape math content as text before placing it inside the page, so angle brackets,
ampersands and HTML-looking text remain mathematical input rather than becoming HTML elements.
This applies to both trusted and untrusted documents.

Math is handed to MathJax or a LaTeX/Typst compiler, so a document could reach commands that are not math:
`\href{javascript:...}{x}` runs a script when the formula is clicked, `\bbox[background:url(...)]` makes the
reader's browser fetch a URL, and `\input`, `\write` or `\catcode` read and write files when the LaTeX output is
compiled. Unless the parser is created with `allow_html=True` (the CLI's `--allow-html`, for trusted input only),
these defences apply to every expression, whatever its dialect:

- `neutralize_latex` (`mathmark.plugins.math.safety`) replaces the control words in `UNSAFE_COMMANDS`
  (`href url class style cssId require mmlToken bbox`, the TeX file and macro-construction primitives such as
  `input write openout catcode csname`, and package loading) by literal text. The formula still renders and shows
  the command; a warning `blocked unsafe LaTeX command \href` is issued and recorded in `diagnostics`.
- The HTML page contains a click guard that refuses every link scheme except `http(s)` and `mailto` on MathJax
  links, even if a link reached the page some other way. Trusted pages do not include it.
- Typst output never copies user text into code: `\substack` is parsed as math, colour names become Typst colours
  (unknown ones become black), `#`, `$`, `@` and backticks are escaped, and opaque LaTeX is emitted as a string.

`math_plugin(allow_unsafe_latex=True)` passes those commands through for one parser; the default `None` follows the
parser's `html` option. The translating functions (`hybrid_to_latex`, `normalize_math`, ...) are pure converters and
do not filter; the filter runs in the plugin.

## Compatibility

| Old entry point | Now |
| --- | --- |
| `math_translate_plugin(md, number_equations=False)` | `math_plugin` with `$`/`$$` and ` ```math `, automatic dialects. |
| `asciimath_plugin(...)`, `interpret_asciimath`, `parse_asciimath`, `asciimath_to_latex`, `asciimath_to_typst` | Removed. Use `math_plugin` (`$`...`$` and the ` ```asciimath ` / ` ```am ` fences are hybrid), `interpret_hybrid`, `parse_hybrid`, `hybrid_to_latex` and `hybrid_to_typst`. |
| `dialect="asciimath"`, `math: asciimath` | Accepted as aliases of `hybrid`. |

The old module paths `mathmark.plugins.math_translate` and `mathmark.plugins.asciimath` as public entry points are gone; import from `mathmark.plugins.math` (or `mathmark.plugins`). `mathmark.plugins.math.asciimath` still exists but is the internal grammar layer of `hybrid`. `normalize_math(expr, dialect="auto")`, `guess_math_dialect`, `looks_like_latex`, `MathParser`, `interpret_hybrid`, `parse_hybrid`, `hybrid_to_latex` and `hybrid_to_typst` are exported from there.

Because AsciiMath now goes through the hybrid parser, its LaTeX spacing differs slightly from the old heuristic output (`\frac{n (n + 1)}{2}` instead of `\frac{n(n + 1)}{2}`); the rendered math is the same.

## Math font in HTML

MathJax 4 (CHTML output) draws math with one of its bundled fonts. MathMark picks the one closest to the
theme's text, so symbols and prose look related: `default` theme uses MathJax's own font (`mathjax-newcm`, New Computer Modern), `pubcss`
uses `mathjax-termes` (Times-like) and `demo` uses `mathjax-pagella` (Palatino-like). Text inside math, such as
`\text{speed}`, inherits the page font exactly (`mtextInheritFont`). Choose another font with `mathjax_font` in
the front matter (see [front-matter](front-matter.md)); [`examples/03_math.md`](../../examples/03_math.md)
shows it. MathJax cannot render its symbols in an arbitrary CSS font, so the match for a custom theme is
approximate: pick the closest bundled font.

An unknown `mathjax_font` (for example the typo `dafault`) would make MathJax fail to load its font and draw no
equation at all, so the renderer falls back to the theme's font and `mathmark check` reports the name with a
"did you mean" hint.

### Math size

MathJax draws each formula at 113% of the surrounding text with the default font (it writes
`style="font-size: 113.1%"` on every `mjx-container`). To make math larger or smaller, override that inline
style from your own stylesheet; `!important` is required:

```css
/* 100% = the surrounding text; MathJax's own default is 113% */
article mjx-container[jax="CHTML"] { font-size: 125% !important; }
/* display equations only */
article mjx-container[jax="CHTML"][display="true"] { font-size: 130% !important; }
```

Text inside a formula (`\text{...}`) grows with it, and the equation number `(3)` is page text and keeps its
size. Add the rule with `--css my.css` or in a copy of the theme (see [themes](../themes.md)).
