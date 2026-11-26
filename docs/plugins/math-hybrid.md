# MathMark Hybrid math notation (`hybrid`)

> **Status: implemented** in `mathmark.plugins.math.hybrid` (parser) and `mathmark.plugins.math.unicode_map`
> (Unicode table). The other dialects are documented in [math](math.md). Example:
> [the combined math example](../../examples/04_math_translate.md#hybrid-math-usage). Deviations from the original proposal
> are listed under [Implementation notes](#implementation-notes).

**AsciiMath provides the grammar, Unicode provides alternative spellings, and LaTeX supplies additional
structures.** `hybrid` is a strict superset of AsciiMath: every existing AsciiMath expression keeps its meaning.
It is an explicit dialect, never guessed per expression, which removes the uncertainty of the heuristic detection
in [math](math.md#dialects):

```yaml
---
math: hybrid
---
```

The `latex` and `typst` dialects remain for those inputs. There is no strict AsciiMath mode any more: `asciimath`
is only an alias of `hybrid`.

## 1. AsciiMath is the foundation

Fractions, scripts, roots, functions, matrices, piecewise definitions, accents, oversets, undersets and braces
keep their AsciiMath syntax ([AsciiMath reference](https://asciimath.org/)):

```text
x = (-b +- sqrt(b^2 - 4ac))/(2a)
sum_(i=1)^n i = (n(n+1))/2
A = [[a,b],[c,d]]
f(x) = {(x^2, "if" x >= 0), (-x, "otherwise"):}
```

AsciiMath's grouping rules are preserved. Use explicit parentheses when a fraction or function argument has several
terms: `(a+b)/(c+d)`, `sin(x+y)`, `sqrt(x^2+y^2)`.

## 2. Resolution order

The parser reads one token at a time and takes the first rule that matches:

| # | Rule | Example | Result |
| --- | --- | --- | --- |
| 1 | `\name` is a **LaTeX command**. Brace arguments `{...}` are parsed recursively as hybrid. | `\mathbb{R}`, `\boxed{x^2}`, `\operatorname{rank}` | LaTeX command |
| 2 | `"..."` is **text** (as in AsciiMath). `tex"..."` is **verbatim LaTeX**. | `"if" x>0`, `tex"\begin{array}{c\|c}...\end{array}"` | text, or raw LaTeX |
| 3 | A **Unicode math character** is mapped to its LaTeX and Typst equivalent. | `∑ ∫ ≤ ∈ α ℝ √ ∂ → ⟨ ⟩` | symbol |
| 4 | An **AsciiMath word or operator** from the standard table. | `sum`, `oo`, `<=`, `sqrt`, `/`, `^` | AsciiMath meaning |
| 5 | A **LaTeX-name fallback** for words AsciiMath lacks, without a backslash, from a short whitelist (section 5). | `binom(n,k)`, `cancel(x)` | LaTeX command |
| 6 | Anything else is a variable or number. | `x`, `42` | as is |

`\` is already the "escape to LaTeX" signal in the LaTeX detection, so rule 1 never collides with AsciiMath. Rule 5
can be switched off with `hybrid_bare=false`. The whitelist is deliberately short (`binom cancel box cfrac op color
align pre`) so that variables such as `det` or `arg` do not turn into commands.

## 3. Symbol aliases: AsciiMath, Unicode, LaTeX

These spellings produce the same internal representation, and can be mixed freely:

| Meaning | AsciiMath | Unicode | LaTeX |
| --- | --- | --- | --- |
| Greek alpha | `alpha` | `α` | `\alpha` |
| Infinity | `oo` | `∞` | `\infty` |
| Less than or equal | `<=` | `≤` | `\leq` |
| Membership | `in` | `∈` | `\in` |
| Multiplication | `xx` | `×` | `\times` |
| Summation | `sum` | `∑` | `\sum` |
| Partial derivative | `del` | `∂` | `\partial` |
| Real numbers | `RR` | `ℝ` | `\mathbb{R}` |

```text
∀ x ∈ ℝ, x² ≥ 0
∑_(i=1)^n i = (n(n+1))/2
∫_0^∞ e^(-x²) dx = √π/2
```

Unicode is treated as a **defined set of aliases**, not as a full import of UnicodeMath parsing rules (grouping,
spaces, scripts and structures there deserve a separate dialect if full compatibility is wanted;
[UnicodeMath](https://www.unicode.org/notes/tn28/UTN28-PlainTextMath-v3.3.pdf)).

## 4. Unicode mapping

- **Symbols.** One table maps each Unicode math code point to both outputs, for example `≤` to `\leq` / `lt.eq`.
  It is generated from the `unicode-math` symbol list and checked in, so there is no runtime dependency.
- **Alphanumerics.** The Mathematical Alphanumeric block maps to the matching font command: `ℝ ℕ ℂ` to
  `\mathbb{...}`, `𝒜 ℒ` to `\mathcal{...}`, `𝔄 𝔤` to `\mathfrak{...}`, `𝐱` to `\mathbf{x}`, `𝑥` to plain italic
  `x`. Styles stay distinct: `𝐀`, `𝒜` and `𝔸` never collapse into one.
- **Scripts.** Unicode super- and subscripts fold into `^` and `_`: `x²` to `x^2`, `aₙ₊₁` to `a_(n+1)`.
- **Combining accents.** `x̂` to `\hat{x}`, `v⃗` to `\vec{v}`, `ȳ` to `\bar{y}`, `ẍ` to `\ddot{x}`.
- **Operators.** `√x` to `\sqrt{x}`, `∛x` to `\sqrt[3]{x}`, `½` to `\frac{1}{2}`.
- **Delimiters.** `⟨ψ|φ⟩`, `⌊x⌋` and `⌈x⌉` become paired, auto-sizing delimiters.
- **Normalisation.** Canonical (NFC) only, then lookup. Blanket compatibility normalisation (NFKC) is **not**
  used because it erases mathematical alphabet distinctions. Unknown code points pass through unchanged and
  MathJax draws them ([Unicode support for mathematics](https://www.unicode.org/reports/tr25/)).

## 5. Filling the AsciiMath gaps

LaTeX commands are supported as a **documented subset**. Each command declares its argument count and argument
types: mathematical arguments use hybrid notation, text arguments such as `\text{...}` stay literal, and an
unknown command produces a **diagnostic** instead of silently changing the dialect. The AMS commands follow
[MathJax's AMS documentation](https://docs.mathjax.org/en/latest/input/tex/extensions/ams.html).

| Need | Shorthand (rule 5) | LaTeX command |
| --- | --- | --- |
| Binomial | `binom(n,k)` | `\binom{n}{k}` |
| Boxed | `box(E=mc^2)` | `\boxed{...}` |
| Cancel | `cancel(x)` | `\cancel{x}` |
| Colour | `color(red)(x)` | `\textcolor{red}{x}` |
| Extensible arrows | `-->[f]`, `-->[f][g]` (above, below) | `\xrightarrow[g]{f}` |
| Named operator | `op"rank"` | `\operatorname{rank}` |
| Under/over braces | `underbrace`, `overbrace` (AsciiMath) | `\underbrace{...}_{n " terms"}` |
| Prescripts | `{}^14 C`, `pre(14)(C)` | `{}^{14}C` |
| Continued fraction | `cfrac(1)(1 + cfrac(1)(...))` | `\cfrac` |
| Spacing | `quad`, `qquad` | `\,` `\;` `\!` |
| Equation tag | | `\tag{*}`; labels stay `{#id}` |
| Modulo | | `\pmod{n}`, `\bmod` |
| Scaled delimiters | `\|_(x=0)` kept | `\left. ... \right\|_(x=0)` |
| Calligraphic and script | `ℱ(ω)` | `\mathcal{F}(ω)` |

```text
\binom{n}{k}
\boxed{x = (-b ± √(b²-4ac))/(2a)}
\underbrace{a_1 + ... + a_n}_{n " terms"}
A \xrightarrow{f ∘ g} B
\operatorname{argmax}_(x ∈ ℝ) f(x)
\mathcal{F}(ω) = ∫_(-∞)^∞ f(t)e^(-iωt) dt
```

## 6. Environments and layout

AsciiMath matrices and cases remain the compact forms. For alignment and richer layout, LaTeX environments are
accepted, with hybrid notation inside:

```latex
\begin{aligned}
  ∇ · E &= ρ/ε_0 \\
  ∇ × E &= -\frac{∂B}{∂t}
\end{aligned}

\begin{cases}
  x² & \text{if } x ≥ 0 \\
  -x & \text{otherwise}
\end{cases}
```

`&` means alignment and `\\` means a row break **only inside an environment** (and inside `mat(...)`, `cases(...)`
and `align(...)`, where `;` is also a row separator). Outside them AsciiMath's meaning applies.

## 7. Ambiguity rules

| Situation | Rule |
| --- | --- |
| A backslash command appears | Parse that command; the surrounding expression stays hybrid. |
| `{...}` follows a command expecting an argument | Invisible command-argument grouping. |
| Standalone `{...}` | AsciiMath's visible brace notation. |
| `x²`, `x₂` | Equivalent to `x^2`, `x_2`. |
| Consecutive scripts, such as `x²³` | One script: `x^(23)`. |
| Conflicting scripts, such as `x²^3` | Diagnostic; require explicit grouping. |
| Mathematical alphabet characters | Style preserved: `𝐀`, `𝒜`, `𝔸` stay distinct. |
| Vertical bars | AsciiMath behaviour; prefer `abs(x)`, `norm(x)` or explicit LaTeX delimiters when ambiguous. |
| Unknown `\command` | Diagnostic, not silent fallback. |

## 8. Escape for unsupported LaTeX

`\latex{...}` and `tex"..."` are two spellings of the same thing: an **opaque LaTeX** fragment.

```latex
\latex{\someSpecialCommand{...}}
tex"\begin{array}{c|c} a & b \end{array}"
```

Hybrid expressions translate through the shared AST to LaTeX **and** Typst. Opaque fragments reach LaTeX and HTML
output unchanged; for Typst they trigger a conversion warning or an explicit fallback. Documents that need full
LaTeX interpretation should use the separate `latex` dialect.

## 9. The same formulas, three ways

| LaTeX | AsciiMath | Hybrid |
| --- | --- | --- |
| `\sum_{i=1}^{n} i = \frac{n(n+1)}{2}` | `sum_(i=1)^n i = (n(n+1))/2` | `∑_(i=1)^n i = (n(n+1))/2` |
| `\mathbb{R}^n \to \mathbb{R}^m` | `RR^n -> RR^m` | `ℝⁿ → ℝᵐ` |
| `\binom{n}{k} = \frac{n!}{k!(n-k)!}` | not expressible | `binom(n,k) = (n!)/(k!(n-k)!)` |
| `\begin{aligned} a &= b \\ c &= d \end{aligned}` | not expressible | `align(a &= b ; c &= d)` |
| `\left.\frac{df}{dx}\right\|_{x=0}` | not expressible | `\left. (df)/(dx) \right\|_(x=0)` |
| `\boxed{\textcolor{red}{E}=mc^2}` | not expressible | `box(color(red)(E)=m c²)` |
| `\xrightarrow[g]{f}` | not expressible | `-->[f][g]` |

## Implementation notes

- **Where it applies.** `math: hybrid` (front matter) or `math_plugin(dialect="hybrid")` read every
  expression as hybrid. `` $`...`$ `` and the `asciimath`/`am` fences are always hybrid. With `dialect="auto"`
  an expression is hybrid when it contains Unicode math characters (and no LaTeX command), and guessed
  AsciiMath is also read by the hybrid parser (`root(3)(27)` now works). `dialect="asciimath"` and
  `math: asciimath` are accepted as aliases of `hybrid`, and `dialect="latex"` passes LaTeX through untouched.
- **API.** `hybrid_to_latex(src, bare=True)`, `hybrid_to_typst`, `parse_hybrid` (AST and diagnostics) and
  `interpret_hybrid` (the metadata dict, with a `diagnostics` list), plus `normalize_math(expr, "hybrid")`.
  `math_plugin(hybrid_bare=False)` turns off the backslash-free names (rule 5).
- **Diagnostics.** They are listed in `token.meta["diagnostics"]`, appended to `env["math_diagnostics"]` and
  issued as Python warnings, except the *opaque LaTeX has no exact Typst form* note, which is only recorded.
  The output is still produced: an unknown `\command` is passed through to LaTeX unchanged.
- **Bare names.** `binom box cancel cfrac color pre align mat cases` and `op"..."` are recognised only
  directly before `(` (or `"`), so `a box + cancel` stays plain variables.
- **Extensible arrows.** `-->` followed by up to two `[...]` groups (above, below). A literal interval
  after an arrow, such as `x --> [a, b]`, would be read as an arrow label; write `x --> ([a, b])` or use `\to`.
- **Vertical bars.** `|x|` still groups, but a `|` with no partner before the end of the enclosing group (as in
  `⟨ψ|φ⟩`) is a plain symbol.
- **Typst.** LaTeX-only constructs get a best-effort Typst form: `\boxed` becomes `#box(...)`, extensible arrows
  become `limits(arrow.r.long)^(..)_(..)`, and `\text{...}` becomes a string. Unknown names fall back to the
  LaTeX name.
  Every symbol the package can emit (about 730 spellings) is compiled with Typst 0.14 by
  `tests/test_math_typst_names.py`. `typst_names.py` maps LaTeX names without a Unicode-table entry to a verified
  Typst name or, where Typst has none, the literal character; style switches such as `\displaystyle` have no Typst
  form and are dropped.
- **Unicode table.** `unicode_map.py` holds about 190 curated symbols; Greek letters, the letter-like block and the
  Mathematical Alphanumeric block (`𝐀 𝒜 𝔸 𝔄 ...`) are derived from `unicodedata`, super/subscripts from
  the `<super>`/`<sub>` decompositions, and accents from combining marks (NFC only). It is not the full
  `unicode-math` list: add a row to `_CURATED` to support another symbol.

## Recovery and export diagnostics

Hybrid input is limited to 100,000 characters, 10,000 tokens and 64 nested
structural groups. Recursion failures during parsing or serialization produce
recovery diagnostics. Missing required arguments and mismatched environment
names are reported. Explicit empty arguments remain valid.

Unknown and opaque LaTeX is preserved in LaTeX output and represented by visible
`[unsupported LaTeX: ...]` text in Typst. Metadata includes `conversion_status`
(`supported` or `unsupported`), the existing string `diagnostics`, and
`diagnostic_details` with code, severity, message and an expression-wide source
range. These ranges currently identify the whole trimmed expression, not an
individual token. Supported indicates no reported issue, not compiler validation.

Use `math: hybrid` for predictable mixed notation. Automatic dialect selection
remains available for compatibility. Explicit LaTeX preserves its source while
using the structural hybrid converter for supported Typst constructs.
