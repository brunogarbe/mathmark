---
title: "Math Usage and Examples"
subtitle: "The hybrid notation: AsciiMath grammar, Unicode symbols and LaTeX commands"
# MathJax draws math with a bundled font matched to the theme (Fira for the default theme).
# Override it with any MathJax 4 font: mathjax-stix2, mathjax-termes, mathjax-pagella, ...
---

# Math Usage and Examples (`math_plugin`)

Inline math uses `$...$`, display math uses `$$...$$` with an optional label such as `{#eq-name}`.
LaTeX commands pass through unchanged; AsciiMath and Typst-style input is translated.

This document is a guide to the **hybrid** notation and a test bench for it: AsciiMath supplies the
grammar, Unicode supplies alternative spellings, and LaTeX supplies the structures AsciiMath lacks. Every
topic follows the same pattern: a short rule, a table or list of examples, and the *rendered* result next
to the source, so the notation can be read and checked at a glance.

## Contents

1. **Hybrid Math Usage**: conventions, a first tour, and display fences.
2. **Symbols**: Greek letters, operators, relations, logic, arrows, functions, accents, fonts, text, spacing.
3. **Notation**: scripts, fractions, roots, n-ary operators, delimiters, alignment, matrices, differentials,
   stretchy characters, sizes and colour.
4. **Limits and caveats** and **References**.
5. **Examples**: common equations, the same formulas three ways, and a reference corpus of 300+ equations.

## Dialects

- AsciiMath summation: $sum_(i=1)^n i = (n(n+1))/2$
- Roots and Greek symbols: $alpha + beta <= sqrt(x^2 + y^2)$
- Native LaTeX passthrough: $\int_0^\infty e^{-x^2}\,dx = \frac{\sqrt{\pi}}{2}$

Gaussian integral in AsciiMath syntax:

$$
int_0^oo e^(-x^2) dx = sqrt(pi)/2
$$ {#eq-gaussian}

Piecewise function using `cases(...)`:

$$
f(x) = cases(x^2 "if" x >= 0, -x "if" x < 0)
$$ {#eq-piecewise}

Matrix expression:

$$
A = mat(1, 2; 3, 4)
$$ {#eq-matrix}

# Hybrid Math Usage

Set `math: hybrid` in front matter to interpret ordinary dollar math as hybrid throughout a document.
This combined example keeps automatic detection for its dialect tour, so the examples select hybrid
explicitly with dollar-backtick inline math (`` $`...`$ ``) and `asciimath` fences.

```yaml
---
math: hybrid
---
```

A mixed expression, with three spellings at once (AsciiMath `/` and `oo`, Unicode `∫`, LaTeX `\left … \right`):

```asciimath
\left( ∫_0^oo (a+b)/d \, dx \right)
```

## Conventions

### Writing math in Markdown

Write inline math as `` $`alpha + α`$ `` (dollar-backtick, always hybrid), display math between `$$`
delimiters, or use an `asciimath` fence (also `am`), which selects hybrid explicitly:

````markdown
```asciimath {#eq-demo}
\left( ∫_0^oo (a+b)/d \, dx \right)
```
````

The tables below show the source in code and the rendered formula beside it. A label such as `{#eq-demo}`
numbers a display equation and makes it a cross-reference target.

### Three spellings, one meaning

For the symbols in this table, all three spellings express the same notation and can be mixed in one expression.
Not every symbol or structure has all three forms. Equivalent spellings may emit different but equivalent TeX
commands, such as `\le` and `\leq`; glyph shape and spacing can also depend on context and the output font.

| Meaning | AsciiMath | LaTeX | Unicode | Rendered |
| --- | --- | --- | --- | --- |
| Greek alpha | `alpha` | `\alpha` | `α` | $`alpha`$ |
| Integral | `int` | `\int` | `∫` | $`int`$ |
| Infinity | `oo` | `\infty` | `∞` | $`oo`$ |
| Less or equal | `<=` | `\leq` | `≤` | $`<=`$ |
| Real numbers | `RR` | `\mathbb{R}` | `ℝ` | $`RR`$ |

| Source | Rendered |
| --- | --- |
| `alpha + \alpha + α` | $`alpha + \alpha + α`$ |
| `int_0^oo e^(-x) dx = ∫_0^∞ e^(-x) dx` | $`int_0^oo e^(-x) dx = ∫_0^∞ e^(-x) dx`$ |

### Which spelling to choose

The language is meant to be **typed on an ordinary keyboard and read as plain text**. Rules of style:

1. **Default to AsciiMath words** for anything it has: `sum`, `oo`, `sqrt`, `xx`, `<=`, `->`.
2. **Use Unicode where the glyph reads better than the word** and your editor can type it: `∑ ∫ ∞ ≤ → ∈ ℝ √ ∂ ∇`.
   These are optional alternatives to scripts (`x^2`, `a_(n+1)`) and accents (`hat x`, `vec v`).
3. **Use LaTeX for missing structures or explicit options**: `\binom`, `\xrightarrow`, `\begin{aligned}`,
   `\mathrm{d}`, `\operatorname`, `\substack`. Use `\left … \right` for explicit delimiter control;
   ordinary AsciiMath brackets already resize around tall content.
4. **Group explicitly.** Fractions, scripts and function arguments use local grouping rules: write
   `(a+b)/(c+d)`, `x_(i,j)`, `e^(-x)`, `sin(x+y)`. See [The traps](#the-traps).
5. **Quote words.** `"if"`, `"for all"`, `"m/s"`: text in double quotes is never parsed as math.
6. **Prefer a consistent spelling for repeated symbols.** Mixing forms is valid; consistency helps reading.
7. **Type the ASCII minus `-`.** The Unicode minus `−` is not translated and reaches LaTeX as a raw character
   (browsers draw it; a `pdflatex` run may not).

### How a token is resolved

Token recognition follows these rules. Reserved constructs are recognised before general AsciiMath names;
within the AsciiMath table the longest matching name wins. Names are case sensitive.

| # | Rule | Example | Rendered |
| --- | --- | --- | --- |
| 1 | `"…"` is literal text; `tex"…"` and `\latex{…}` are opaque LaTeX | `"if" x>0` | $`"if" x>0`$ |
| 2 | `\name` selects a known LaTeX command or reports an unknown command | `\mathbb{R}`, `\boxed{x^2}` | $`\mathbb{R}`$  $`\boxed{x^2}`$ |
| 3 | Reserved bare calls, `op"…"`, and `-->` select hybrid extensions or supported AsciiMath calls | `binom(n,k)`, `color(red)(x)` | $`binom(n,k)`$  $`color(red)(x)`$ |
| 4 | Supported Unicode symbols, scripts, fractions and accents map to structural forms | `∑ ≤ α √ x² x̂` | $`∑ ≤ α √ x² x̂`$ |
| 5 | An AsciiMath name or operator uses its registered meaning | `sum`, `oo`, `<=`, `sqrt`, `/`, `^` | $`sum`$  $`oo`$  $`<=`$ |
| 6 | Decimal numbers stay together; remaining letters are single variables and other characters pass through | `42`, `3.14`, `ab` | $`42`$  $`3.14`$  $`ab`$ |

Reserved bare calls: `binom box cancel cfrac color pre align mat cases`, plus `op"name"`.
`color` and `cancel` are also listed by the main AsciiMath reference. Other registered AsciiMath words, such as
`overset` and `underset`, keep their own syntax. An arbitrary LaTeX command name does not become a bare call.
`hybrid_bare=false` disables the listed parenthesised bare calls; `op"…"` and `-->` remain recognised.

Mathematical command arguments are parsed as hybrid. Text, operator names, colour names and length arguments
are literal according to the command definition: `\frac{a+b}{c+d}` contains math, while `\text{a+b}` contains
literal text. The accepted LaTeX subset is described by the examples and caveats, not by all of TeX's grammar.

### Grouping and binding

The core rules adapt the [AsciiMath grammar](https://asciimath.org/#syntax):

```text
simple       := atom | bracketed-expression | unary simple | binary simple simple
scripted     := simple [subscript] [superscript]   (either order, at most one each)
run          := scripted { scripted }              (written with no space or operator between)
fraction     := run "/" run                        (left associative: a/b/c is (a/b)/c)
expression   := sequence of fractions and other constructs
```

This is a summary of the core, not a grammar for environments or LaTeX commands. A script operand is one
simple expression. Parentheses consumed as an operand are removed once: `x_(i+j)` has subscript `i+j`, while
`x_((i+j))` retains parentheses inside that subscript.

**Fractions take the whole run on each side of `/`.** This differs from AsciiMath, which takes only one scripted
expression: `abc/d`, `dx/dy`, `1/2π`, `d^2y/dx^2` and `d²y/dx²` are single fractions. A run ends at

- **whitespace**: in `a c/d` only `c` is the numerator;
- **an operator or relation**: `+ - = < <= xx in , ;` and the like, so `a+c/d` is `a + (c/d)`;
- **a big operator or a limit**: `sum`, `int`, `lim_(x->0)`, `max_i`, so `lim_(x->0)(sin x)/x` fractions only the group;
- **a closing bracket**, and after a bracketed denominator: `(dy)/(du)(du)/(dx)` is two fractions, `1/(2π)e^x` is a fraction times `e^x`.

Whitespace around the slash itself is ignored (`a / b`). Factorials, primes and `%` stay on their operand (`n!/k!`,
`f'(x)/g'(x)`), and one bracket pair around a whole operand is dropped. A function and its argument count as one
operand (`sinx/x` is `(sin x)/x`), but the application stops after that one argument: in `sin2π/x` the argument is
`2`, so it reads `sin 2` followed by the fraction `π/x`. See
[Functions joined to their argument](#functions-joined-to-their-argument).
Standalone `{x+y}` draws braces; braces consumed by a command or script group its argument without printing
them. Empty `{}` is a special invisible base for prescripts.

A function name consumes the next operand, with that operand's own scripts (`sinx^2` is `sin` of `x^2`). No
arithmetic is evaluated or rearranged. Juxtaposition remains a sequence of symbols, conventionally read as
multiplication or function application.

### The traps

Hybrid's AsciiMath-based grouping can differ from how an ungrouped expression is usually read. These common
cases need explicit grouping:

| You type | You may expect | You get | Write instead |
| --- | --- | --- | --- |
| `a c/d` | (a c) over d | `a`, then c over d | `(a c)/d` |
| `a+c/d` | (a+c) over d | `a +`, then c over d | `(a+c)/d` |
| `1/(2)π` | 1 over 2π | (1 over 2) then `π` | `1/(2π)` |
| `sin^2 x/x` | (sin² x) over x | `sin²`, then x over x | `sin^2x/x` or `(sin^2 x)/x` |
| `sin2π/x` | (sin 2π) over x | `sin 2`, then π over x | `sin(2π)/x` |
| `sinx^2` | (sin x)² | sin of `x^2` | `sin^2 x` or `(sin x)^2` |
| `x^-1` | x to the minus one | `x^-` followed by `1` | `x^(-1)` or `x⁻¹` |
| `a_b_c` | a, sub b, sub c | a diagnostic (ambiguous) | `a_(b_c)` or `(a_b)_c` |

| Source | Rendered |
| --- | --- |
| `(a c)/d` | $`(a c)/d`$ |
| `(a+c)/d` | $`(a+c)/d`$ |
| `1/(2π)` | $`1/(2π)`$ |
| `sin^2x/x` | $`sin^2x/x`$ |
| `sin(2π)/x` | $`sin(2π)/x`$ |
| `sin^2 x` | $`sin^2 x`$ |
| `x^(-1)` | $`x^(-1)`$ |
| `a_(b_c)` | $`a_(b_c)`$ |

Also: `*` is the centred dot `⋅` (use `**` or `∗` for the asterisk), and `|…|` pairs greedily (prefer `abs(x)`).

### Escape hatch

Unsupported math commands can be preserved with `\latex{…}` or `tex"…"`. Their contents are not parsed as
hybrid, so use actual LaTeX inside. They remain subject to MathMark's export checks and the renderer's available
packages. Typst receives visible unsupported-LaTeX text and a recorded diagnostic. This is not a way to add a
portable language feature; supported constructs can also have approximate exports, listed below.

---

## A first tour

Hybrid input keeps AsciiMath unchanged, adds Unicode spellings, and reaches for LaTeX only where AsciiMath has no syntax.

### AsciiMath, unchanged

- Summation: $`sum_(i=1)^n i = (n(n+1))/2`$
- Quadratic formula: $`x = (-b +- sqrt(b^2 - 4ac))/(2a)`$
- Matrix: $`A = [[a, b], [c, d]]`$

### Unicode spellings

The same expression three ways: $`alpha <= oo`$, $`α ≤ ∞`$ and $`\alpha \leq \infty`$.

- Logic and sets: $`∀ x ∈ ℝ, x² ≥ 0`$
- Super- and subscripts: $`x²³ + aₙ₊₁ + ½`$ and $`ℝⁿ → ℝᵐ`$
- Accents: $`x̂ + v⃗ + ȳ + ẍ`$
- Styles: $`𝐱 + 𝒜 + 𝔸 + 𝔤`$
- Bra-ket: $`⟨ψ|φ⟩`$

```asciimath {#hybrid-eq-gauss}
∫_0^∞ e^(-x²) dx = √π/2
```

### LaTeX commands where AsciiMath has no syntax

- Binomial: $`\binom{n}{k}`$, or without a backslash $`binom(n,k) = (n!)/(k!(n-k)!)`$
- Boxed: $`\boxed{E = mc²}`$ and $`box(E = m c²)`$
- Cancel and colour: $`cancel(x)`$, $`color(red)(x)`$ and $`\textcolor{blue}{y}`$
- Named operator: $`\operatorname{argmax}_(x ∈ ℝ) f(x)`$ and $`op"rank" A`$
- Extensible arrows: $`A \xrightarrow{f ∘ g} B`$, and $`A -->[f][g] B`$ (above, below)
- Text inside math: $`x = 1 \text{ if } y > 0`$

```asciimath {#hybrid-eq-sum}
\underbrace{a_1 + a_2 + ... + a_n}_{n " terms"} = s
```

```asciimath {#hybrid-eq-fourier}
\mathcal{F}(ω) = ∫_(-∞)^∞ f(t) e^(-iωt) dt
```

### Environments and layout

```asciimath {#hybrid-eq-maxwell}
\begin{aligned}
  ∇ · E &= ρ/ε_0 \\
  ∇ × E &= -(∂B)/(∂t)
\end{aligned}
```

The shorthand form `align(...)` gives the same layout:

```asciimath {#hybrid-eq-align}
align(a &= b ; c &= d)
```

```asciimath
\begin{cases}
  x² & \text{if } x ≥ 0 \\
  -x & \text{otherwise}
\end{cases}
```

```asciimath
\left. (df)/(dx) \right|_(x=0) \qquad mat(1, 2; 3, 4)
```

### Opaque LaTeX

Anything the hybrid grammar does not know can be passed through: $`\latex{\mathrlap{/}}\,x`$.

## Display fences and labels

A fenced block with the info string `asciimath` (or `am`) is a display equation. A label makes it numbered,
and there is no strict AsciiMath mode: the fences use the hybrid parser.

### Display equations

A fenced block with the info string `asciimath` (or `am`) is a display equation. A label makes it numbered:

```asciimath {#am-eq-quadratic}
x = (-b +- sqrt(b^2 - 4ac))/(2a)
```

```am {#am-eq-gauss}
int_(-oo)^oo e^(-x^2) dx = sqrt(pi)
```

### Matrices and piecewise definitions

```asciimath {#am-eq-matrix}
A = [[a, b], [c, d]], quad det A = ad - bc
```

```asciimath {#am-eq-abs}
f(x) = {(x, "if" x >= 0), (-x, "otherwise"):} = |x|
```

### Symbols and fonts

```asciimath
AA x in RR, EE y in ZZ : |x - y| < 1/2
```

```asciimath
bb v = vec x + hat y, quad norm(bb v) <= abs(x) + abs(y)
```

# Symbols

## Greek letters

Lower case:

| Meaning | AsciiMath | LaTeX | Unicode | Rendered |
| --- | --- | --- | --- | --- |
| alpha | `alpha` | `\alpha` | `α` | $`alpha`$ |
| beta | `beta` | `\beta` | `β` | $`beta`$ |
| gamma | `gamma` | `\gamma` | `γ` | $`gamma`$ |
| delta | `delta` | `\delta` | `δ` | $`delta`$ |
| epsilon (ε, open) | `epsilon` | `\varepsilon` | `ε` | $`epsilon`$ |
| epsilon (ϵ, lunate) | `epsi` | `\epsilon` | `ϵ` | $`epsi`$ |
| zeta | `zeta` | `\zeta` | `ζ` | $`zeta`$ |
| eta | `eta` | `\eta` | `η` | $`eta`$ |
| theta | `theta` | `\theta` | `θ` | $`theta`$ |
| theta variant | `vartheta` | `\vartheta` | `ϑ` | $`vartheta`$ |
| iota | `iota` | `\iota` | `ι` | $`iota`$ |
| kappa | `kappa` | `\kappa` | `κ` | $`kappa`$ |
| lambda | `lambda` | `\lambda` | `λ` | $`lambda`$ |
| mu | `mu` | `\mu` | `μ` | $`mu`$ |
| nu | `nu` | `\nu` | `ν` | $`nu`$ |
| xi | `xi` | `\xi` | `ξ` | $`xi`$ |
| pi | `pi` | `\pi` | `π` | $`pi`$ |
| pi variant | `varpi` | `\varpi` | `ϖ` | $`varpi`$ |
| rho | `rho` | `\rho` | `ρ` | $`rho`$ |
| rho variant | `varrho` | `\varrho` | `ϱ` | $`varrho`$ |
| sigma | `sigma` | `\sigma` | `σ` | $`sigma`$ |
| final sigma | `varsigma` | `\varsigma` | `ς` | $`varsigma`$ |
| tau | `tau` | `\tau` | `τ` | $`tau`$ |
| upsilon | `upsilon` | `\upsilon` | `υ` | $`upsilon`$ |
| phi (ϕ, closed) | `phi` | `\phi` | `ϕ` | $`phi`$ |
| phi variant (φ, open) | `varphi` | `\varphi` | `φ` | $`varphi`$ |
| chi | `chi` | `\chi` | `χ` | $`chi`$ |
| psi | `psi` | `\psi` | `ψ` | $`psi`$ |
| omega | `omega` | `\omega` | `ω` | $`omega`$ |

Upper case (only the letters that differ from Latin ones):

| Meaning | AsciiMath | LaTeX | Unicode | Rendered |
| --- | --- | --- | --- | --- |
| Gamma | `Gamma` | `\Gamma` | `Γ` | $`Gamma`$ |
| Delta | `Delta` | `\Delta` | `Δ` | $`Delta`$ |
| Theta | `Theta` | `\Theta` | `Θ` | $`Theta`$ |
| Lambda | `Lambda` | `\Lambda` | `Λ` | $`Lambda`$ |
| Xi | `Xi` | `\Xi` | `Ξ` | $`Xi`$ |
| Pi | `Pi` | `\Pi` | `Π` | $`Pi`$ |
| Sigma | `Sigma` | `\Sigma` | `Σ` | $`Sigma`$ |
| Upsilon | `Upsilon` | `\Upsilon` | `Υ` | $`Upsilon`$ |
| Phi | `Phi` | `\Phi` | `Φ` | $`Phi`$ |
| Psi | `Psi` | `\Psi` | `Ψ` | $`Psi`$ |
| Omega | `Omega` | `\Omega` | `Ω` | $`Omega`$ |

Notes:

- **φ versus ϕ.** TeX's `\phi` is the closed glyph ϕ (U+03D5) and `\varphi` the open φ (U+03C6); the Unicode column
  follows conventional TeX fonts; exact shapes remain font dependent. The same convention pairs `\epsilon`
  with ϵ and `\varepsilon` with ε.
- **Epsilon spellings differ from the main AsciiMath reference.** MathMark currently maps `epsilon` to
  `\varepsilon` and `epsi` to `\epsilon`. Bare `varepsilon` is not registered. Use `ε` / `ϵ` or the explicit
  LaTeX command when moving formulas between implementations.
- **Omicron** has no name; type `ο` or a Latin `o`.
- **Math-italic Greek** (`𝛼 𝛽 𝜋 𝛥`) maps to the plain letter: `𝜋` is `π`.

| Source | Rendered |
| --- | --- |
| `Π ϖ 𝜋` | $`Π ϖ 𝜋`$ |
| `alpha_2^3/(beta_2^3 + gamma_2^3)` | $`alpha_2^3/(beta_2^3 + gamma_2^3)`$ |
| `\varkappa` | $`\varkappa`$ |

### Latin letters and Arabic numerals

- Latin: $a b c d e f g h i j k l m n o p q r s t u v w x y z$
- Capitals: $A B C D E F G H I J K L M N O P Q R S T U V W X Y Z$
- Digits: $0\ 1\ 2\ 3\ 4\ 5\ 6\ 7\ 8\ 9$

### Other basic alphabetic symbols

- $\hbar\ \imath\ \jmath\ \ell\ \wp\ \Re\ \Im\ \aleph\ \beth\ \gimel\ \daleth\ \partial\ \nabla\ \infty\ \emptyset\ \varnothing$

## Operation symbols

| Meaning | AsciiMath | LaTeX | Unicode | Rendered |
| --- | --- | --- | --- | --- |
| plus or minus | `+-` | `\pm` | `±` | $`+-`$ |
| minus or plus | — | `\mp` | `∓` | $`\mp`$ |
| times | `xx` | `\times` | `×` | $`xx`$ |
| divide | `-:` | `\div` | `÷` | $`-:`$ |
| centred dot | `*` | `\cdot` | `·` | $`*`$ |
| asterisk | `**` | `\ast` | `∗` | $`**`$ |
| star | `***` | `\star` | `⋆` | $`***`$ |
| composition | `@` | `\circ` | `∘` | $`@`$ |
| circled plus | `o+` | `\oplus` | `⊕` | $`o+`$ |
| circled minus | — | `\ominus` | `⊖` | $`\ominus`$ |
| circled times | `ox` | `\otimes` | `⊗` | $`ox`$ |
| circled slash | — | `\oslash` | `⊘` | $`\oslash`$ |
| circled dot | `o.` | `\odot` | `⊙` | $`o.`$ |
| and (wedge) | `^^` | `\wedge` | `∧` | $`^^`$ |
| or (vee) | `vv` | `\vee` | `∨` | $`vv`$ |
| intersection | `nn` | `\cap` | `∩` | $`nn`$ |
| union | `uu` | `\cup` | `∪` | $`uu`$ |
| set difference | — | `\setminus` | `∖` | $`\setminus`$ |
| disjoint union | — | `\uplus` | `⊎` | $`\uplus`$ |
| square cap | — | `\sqcap` | `⊓` | $`\sqcap`$ |
| square cup | — | `\sqcup` | `⊔` | $`\sqcup`$ |
| modulo | `mod` | `\bmod` | — | $`mod`$ |

| Source | Rendered |
| --- | --- |
| `a xx b + c -: d +- e` | $`a xx b + c -: d +- e`$ |
| `A uu B nn C` | $`A uu B nn C`$ |
| `x o+ y ox z` | $`x o+ y ox z`$ |
| `a ∘ b ≠ b ∘ a` | $`a ∘ b ≠ b ∘ a`$ |
| `a \bmod n` | $`a \bmod n`$ |

### More operators (LaTeX spelling)

- $+\ -\ \pm\ \mp\ \times\ \div\ \cdot\ \ast\ \star\ \circ\ \bullet$
- $\cap\ \cup\ \sqcap\ \sqcup\ \vee\ \wedge\ \setminus\ \wr\ \amalg$
- $\oplus\ \ominus\ \otimes\ \oslash\ \odot\ \bigcirc\ \triangleleft\ \triangleright$
- $\dotplus\ \ltimes\ \rtimes\ \boxplus\ \boxminus\ \boxtimes\ \boxdot$

## Relation symbols

| Meaning | AsciiMath | LaTeX | Unicode | Rendered |
| --- | --- | --- | --- | --- |
| not equal | `!=` | `\neq` | `≠` | $`!=`$ |
| less or equal | `<=` | `\leq` | `≤` | $`<=`$ |
| greater or equal | `>=` | `\geq` | `≥` | $`>=`$ |
| much less | `mlt` | `\ll` | `≪` | $`mlt`$ |
| much greater | `mgt` | `\gg` | `≫` | $`mgt`$ |
| equivalent | `-=` | `\equiv` | `≡` | $`-=`$ |
| congruent | `~=` | `\cong` | `≅` | $`~=`$ |
| approximately | `~~` | `\approx` | `≈` | $`~~`$ |
| similar | `~` | `\sim` | `∼` | $`~`$ |
| similar or equal | — | `\simeq` | `≃` | $`\simeq`$ |
| proportional | `prop` | `\propto` | `∝` | $`prop`$ |
| precedes | `-<` | `\prec` | `≺` | $`-<`$ |
| succeeds | `>-` | `\succ` | `≻` | $`>-`$ |
| element of | `in` | `\in` | `∈` | $`in`$ |
| not an element | `!in` | `\notin` | `∉` | $`!in`$ |
| contains | — | `\ni` | `∋` | $`\ni`$ |
| subset | `sub` | `\subset` | `⊂` | $`sub`$ |
| superset | `sup` | `\supset` | `⊃` | $`sup`$ |
| subset or equal | `sube` | `\subseteq` | `⊆` | $`sube`$ |
| superset or equal | `supe` | `\supseteq` | `⊇` | $`supe`$ |
| not subset or equal | — | `\nsubseteq` | `⊈` | $`\nsubseteq`$ |
| perpendicular | — | `\perp` | `⊥` | $`\perp`$ |
| parallel | — | `\parallel` | `∥` | $`\parallel`$ |
| divides | — | `\mid` | `∣` | $`\mid`$ |
| does not divide | — | `\nmid` | `∤` | $`\nmid`$ |
| proves | `\|--` | `\vdash` | `⊢` | $`\|--`$ |
| models | `\|==` | `\models` | `⊨` | $`\|==`$ |

| Source | Rendered |
| --- | --- |
| `x ∈ A ∖ B, A ⊆ B, f ≈ g` | $`x ∈ A ∖ B, A ⊆ B, f ≈ g`$ |
| `a ≤ b ≪ c` | $`a ≤ b ≪ c`$ |
| `p \|-- q` | $`p \|-- q`$ |

`<`, `>` and `=` need no alias. `lt` and `gt` exist for sources that must avoid raw angle brackets.
`_\|_` is the AsciiMath bottom symbol (`\bot`), not a dedicated perpendicular relation. Although `⊥` looks the
same, hybrid maps it to `\perp`; TeX spaces a relation differently from an ordinary bottom symbol.

### More relations (LaTeX spelling)

- $=\ \neq\ \equiv\ \not\equiv\ \sim\ \simeq\ \approx\ \cong\ \propto\ \asymp\ \doteq$
- $<\ >\ \leq\ \geq\ \ll\ \gg\ \lll\ \ggg\ \prec\ \succ\ \preceq\ \succeq$
- $\in\ \notin\ \ni\ \subset\ \supset\ \subseteq\ \supseteq\ \sqsubseteq\ \sqsupseteq$
- $\mid\ \nmid\ \parallel\ \nparallel\ \perp\ \vdash\ \dashv\ \models$

### Miscellaneous relations

- $\bowtie\ \smile\ \frown\ \between\ \pitchfork\ \therefore\ \because\ \vartriangle\ \Join$

## Logical symbols

| Meaning | AsciiMath | LaTeX | Unicode | Rendered |
| --- | --- | --- | --- | --- |
| for all | `AA` | `\forall` | `∀` | $`AA`$ |
| there exists | `EE` | `\exists` | `∃` | $`EE`$ |
| does not exist | — | `\nexists` | `∄` | $`\nexists`$ |
| not | `not` | `\neg` | `¬` | $`not`$ |
| and | `^^` | `\wedge` | `∧` | $`^^`$ |
| or | `vv` | `\vee` | `∨` | $`vv`$ |
| implies | `=>` | `\Rightarrow` | `⇒` | $`=>`$ |
| if and only if | `<=>` | `\Leftrightarrow` | `⇔` | $`<=>`$ |
| true (top) | `TT` | `\top` | `⊤` | $`TT`$ |
| false (bottom) | `_\|_` | `\bot` | `⊥` | $`_\|_`$ |
| therefore | `:.` | `\therefore` | `∴` | $`:.`$ |
| because | `:'` | `\because` | `∵` | $`:'`$ |

`neg` is a second spelling of `not`, and `iff` of `<=>`. Words in running logic are quoted text: `p "and" q`
(the bare words `and`, `or`, `if` also exist and add spacing).
For the bottom constant use `_\|_` or `\bot`. The Unicode `⊥` mapping uses relation spacing, as noted above.

| Source | Rendered |
| --- | --- |
| `AA x in RR, EE y : y > x` | $`AA x in RR, EE y : y > x`$ |
| `∀ ε > 0 ∃ δ > 0 : \|x - a\| < δ ⇒ \|f(x) - L\| < ε` | $`∀ ε > 0 ∃ δ > 0 : \|x - a\| < δ ⇒ \|f(x) - L\| < ε`$ |
| `p ^^ q => p vv q` | $`p ^^ q => p vv q`$ |
| `¬(p ∧ q) ⇔ ¬p ∨ ¬q` | $`¬(p ∧ q) ⇔ ¬p ∨ ¬q`$ |

## Grouping brackets

Delimiters have their own section: [Brackets and Parentheses](#brackets-and-parentheses-delimiters).

## Miscellaneous symbols and punctuation

| Meaning | AsciiMath | LaTeX | Unicode | Rendered |
| --- | --- | --- | --- | --- |
| empty set | `O/` | `\emptyset` | `∅` | $`O/`$ |
| infinity | `oo` | `\infty` | `∞` | $`oo`$ |
| aleph | `aleph` | `\aleph` | `ℵ` | $`aleph`$ |
| partial differential | `del` | `\partial` | `∂` | $`del`$ |
| nabla | `grad` | `\nabla` | `∇` | $`grad`$ |
| ellipsis on baseline | `...` | `\ldots` | `…` | $`...`$ |
| centred ellipsis | `cdots` | `\cdots` | `⋯` | $`cdots`$ |
| vertical ellipsis | `vdots` | `\vdots` | `⋮` | $`vdots`$ |
| diagonal ellipsis | `ddots` | `\ddots` | `⋱` | $`ddots`$ |
| angle | `/_` | `\angle` | `∠` | $`/_`$ |
| triangle | `/_\` | `\triangle` | `△` | $`/_\`$ |
| square | `square` | `\square` | `□` | $`square`$ |

A decimal point inside a number belongs to that number (`3.14`). A comma separates entries, not decimal digits:
`1,5` is two entries. For a decimal comma use literal text such as `"1,5"`, accepting text typography.
Elsewhere `,`, `.` and `:` are punctuation; quote prose. Hybrid does not import UnicodeMath's rules in which
spaces can change a colon into a ratio symbol or an extra space changes comma spacing.

### More simple symbols (LaTeX spelling)

- $\forall\ \exists\ \nexists\ \neg\ \angle\ \measuredangle\ \triangle\ \square\ \diamond\ \bot\ \top$
- $\dagger\ \ddagger\ \S\ \P\ \copyright\ \flat\ \natural\ \sharp\ \clubsuit\ \diamondsuit\ \heartsuit\ \spadesuit$
- $\prime\ \backprime\ \degree\ \checkmark\ \maltese\ \star\ \bigstar\ \surd$

### More dots (LaTeX spelling)

- $a_1, a_2, \ldots, a_n$ and $a_1 + a_2 + \cdots + a_n$
- $\vdots$ vertical, $\ddots$ diagonal, $\iddots$ anti-diagonal
- $x_1 \cdots x_n$, $\dotsb$, $\dotsc$, $\dotsm$, $\dotsi$

## Arrows

| Meaning | AsciiMath | LaTeX | Unicode | Rendered |
| --- | --- | --- | --- | --- |
| right | `->` | `\to` | `→` | $`->`$ |
| left | `larr` | `\leftarrow` | `←` | $`larr`$ |
| left-right | `harr` | `\leftrightarrow` | `↔` | $`harr`$ |
| up | `uarr` | `\uparrow` | `↑` | $`uarr`$ |
| down | `darr` | `\downarrow` | `↓` | $`darr`$ |
| up-down | — | `\updownarrow` | `↕` | $`\updownarrow`$ |
| implies | `=>` | `\Rightarrow` | `⇒` | $`=>`$ |
| implied by | `lArr` | `\Leftarrow` | `⇐` | $`lArr`$ |
| iff | `<=>` | `\Leftrightarrow` | `⇔` | $`<=>`$ |
| double up | — | `\Uparrow` | `⇑` | $`\Uparrow`$ |
| double down | — | `\Downarrow` | `⇓` | $`\Downarrow`$ |
| maps to | `\|->` | `\mapsto` | `↦` | $`\|->`$ |
| injective (tail) | `>->` | `\rightarrowtail` | — | $`>->`$ |
| surjective (two heads) | `->>` | `\twoheadrightarrow` | `↠` | $`->>`$ |
| long right | — | `\longrightarrow` | `⟶` | $`\longrightarrow`$ |
| long left | — | `\longleftarrow` | `⟵` | $`\longleftarrow`$ |
| long implies | — | `\Longrightarrow` | `⟹` | $`\Longrightarrow`$ |
| hook right | — | `\hookrightarrow` | `↪` | $`\hookrightarrow`$ |
| north-east | — | `\nearrow` | `↗` | $`\nearrow`$ |
| south-east | — | `\searrow` | `↘` | $`\searrow`$ |
| harpoons | — | `\rightleftharpoons` | `⇌` | $`\rightleftharpoons`$ |

**Arrows with labels.** `-->` takes up to two bracketed labels, above then below. The LaTeX forms are
`\xrightarrow`, `\xleftarrow` and `\xRightarrow`:

| Source | Rendered |
| --- | --- |
| `A -->[f] B` | $`A -->[f] B`$ |
| `A -->[f][g] B` | $`A -->[f][g] B`$ |
| `A \xrightarrow[g]{f} B` | $`A \xrightarrow[g]{f} B`$ |
| `A \xleftarrow{f ∘ g} B` | $`A \xleftarrow{f ∘ g} B`$ |
| `X overset(f)(->) Y` | $`X overset(f)(->) Y`$ |

A literal interval right after an arrow is read as a label; write `x --> ([a, b])` or use `→`.

### More arrows (LaTeX spelling)

- $\leftarrow\ \rightarrow\ \leftrightarrow\ \uparrow\ \downarrow\ \updownarrow\ \mapsto\ \hookrightarrow$
- $\Leftarrow\ \Rightarrow\ \Leftrightarrow\ \Uparrow\ \Downarrow\ \implies\ \impliedby\ \iff$
- $\longleftarrow\ \longrightarrow\ \longleftrightarrow\ \longmapsto\ \rightsquigarrow\ \nearrow\ \searrow$
- $\rightleftharpoons\ \leftharpoonup\ \rightharpoondown\ \twoheadrightarrow\ \curvearrowright$

### Extensible Arrows

$$
A \xrightarrow{f} B \xrightarrow[g]{h} C \xleftarrow{\text{long label}} D
$$ {#eq-arrows}

$$
X \xrightarrow[\text{below}]{\text{above}} Y \xleftrightarrow{\ \sim\ } Z
$$

## Standard functions (Mathematical operators)

Upright, spaced like `\sin`. These words need no backslash:

`sin cos tan cot sec csc` · `arcsin arccos arctan` · `sinh cosh tanh coth sech csch` · `log ln exp` ·
`det dim gcd min max lim mod` · and the alternative names `tg ctg arctg arcctg` for tangent and cotangent
(written `\operatorname{tg}` and so on)

`lg liminf limsup` work bare too. These **need** the backslash (or `op"…"`), because the bare word would be read as
separate letters or as another symbol (`sup` is the superset relation, `Re` is often a Reynolds number):

`\ker \deg \arg \hom \Pr \inf \sup \Re \Im`

| Meaning | AsciiMath | LaTeX | Unicode | Rendered |
| --- | --- | --- | --- | --- |
| sine | `sin x` | `\sin x` | — | $`sin x`$ |
| natural logarithm | `ln x` | `\ln x` | — | $`ln x`$ |
| determinant | `det A` | `\det A` | — | $`det A`$ |
| limit | `lim_(x->0)` | `\lim_{x \to 0}` | — | $`lim_(x->0)`$ |
| real part | — | `\Re z` | `ℜ z` | $`\Re z`$ |
| imaginary part | — | `\Im z` | `ℑ z` | $`\Im z`$ |
| user-defined operator | — | `\operatorname{sgn}(x)` | — | $`\operatorname{sgn}(x)`$ |
| operator with limits | — | `\operatorname*{argmin}_{x} f(x)` | — | $`\operatorname*{argmin}_{x} f(x)`$ |

| Source | Rendered |
| --- | --- |
| `sin^2 x + cos^2 x = 1` | $`sin^2 x + cos^2 x = 1`$ |
| `sin^(-1) x = arcsin x` | $`sin^(-1) x = arcsin x`$ |
| `log_2 n, ln(1+x)` | $`log_2 n, ln(1+x)`$ |
| `op"rank"(A), op"argmax"_(x in RR) f(x)` | $`op"rank"(A), op"argmax"_(x in RR) f(x)`$ |
| `\operatorname*{argmin}_(x) f(x)` | $`\operatorname*{argmin}_(x) f(x)`$ |
| `\limsup_(n -> oo) a_n` | $`\limsup_(n -> oo) a_n`$ |
| `\ker f` | $`\ker f`$ |
| `a ≡ b \pmod{n}` | $`a ≡ b \pmod{n}`$ |

A function binds the **next operand**: `sin x/x` is `(sin x)/x`. Write `sin(x+y)`, never `sin x+y`.

### Functions joined to their argument

A function name is recognised wherever it starts, so the space before its argument is optional: `sinx`, `cosθ`,
`logx` and `tgx` read as `\sin x`, `\cos θ`, `\log x` and `\operatorname{tg} x`. The function takes **one operand**,
with that operand's scripts; whatever follows is not part of the application.

| You type | Reads as | Notes | Rendered |
| --- | --- | --- | --- |
| `sinx`, `logx`, `lnx`, `tgx` | `\sin x`, `\log x`, `\ln x`, `\operatorname{tg} x` | no space needed | $`sinx`$  $`logx`$  $`lnx`$  $`tgx`$ |
| `sinθ`, `cos2θ` | `\sin θ`, `\cos 2 θ` | a Greek letter or a number is the argument | $`sinθ`$  $`cos2θ`$ |
| `sin^2x`, `sin²x` | `\sin^2 x` | a script after the name squares the function | $`sin^2x`$  $`sin²x`$ |
| `sinx^2` | `\sin x^2` | the script belongs to the argument | $`sinx^2`$ |
| `sinx/x` | `\frac{\sin x}{x}` | function and argument are the numerator | $`sinx/x`$ |
| `sin^2x/x`, `sin²x/x` | `\frac{\sin^2 x}{x}` |  | $`sin^2x/x`$  $`sin²x/x`$ |
| `sin(2π)/x` | `\frac{\sin (2π)}{x}` | a bracket is the argument; it keeps its parentheses | $`sin(2π)/x`$ |
| `sin2π/x` | `\sin 2 \frac{π}{x}` | the argument is `2`; `π/x` is a separate fraction | $`sin2π/x`$ |
| `sinπx/x` | `\sin π \frac{x}{x}` | likewise, the argument is `π` | $`sinπx/x`$ |

| Source | Rendered |
| --- | --- |
| `sinx` | $`sinx`$ |
| `cosθ` | $`cosθ`$ |
| `logx` | $`logx`$ |
| `tgx` | $`tgx`$ |
| `sin^2x` | $`sin^2x`$ |
| `sin²x` | $`sin²x`$ |
| `sinx^2` | $`sinx^2`$ |
| `sinx/x` | $`sinx/x`$ |
| `sin^2x/x` | $`sin^2x/x`$ |
| `sin²x/x` | $`sin²x/x`$ |
| `sin(2π)/x` | $`sin(2π)/x`$ |
| `sin2π/x` | $`sin2π/x`$ |

Use brackets whenever the argument has several parts: `sin(2π)`, `sin(x+y)`, `log(ab)`. A longer name always wins
over a shorter one (`arctgx`, `sinhx`, `arcsinx`). To keep letters apart that would otherwise form a name, put a
space between them (`s i n x`).

`op"sgn"(x)` is a hybrid shorthand for `\operatorname{sgn}(x)`, not a standard AsciiMath function.
`lcm`, `lub` and `glb` also have bare forms; renderer support for `\lcm` must be checked.

**Spacing classes.** TeX spaces a symbol by its class. Force a class when a symbol is used out of its usual role:

| Command | Class | Typical use |
| --- | --- | --- |
| `\mathop{…}` | large operator | a user-defined operator with limits |
| `\mathrel{…}` | relation | a custom relation symbol |
| `\mathbin{…}` | binary operator | a custom infix operator |
| `\mathord{…}` | ordinary | a symbol that must not be spaced |
| `\mathpunct{…}`, `\mathopen{…}`, `\mathclose{…}` | punctuation, opening, closing | |

| Source | Rendered |
| --- | --- |
| `\mathop{lim}_{x} f` | $`\mathop{lim}_{x} f`$ |
| `a \mathrel{R} b` | $`a \mathrel{R} b`$ |
| `a \mathbin{\star} b` | $`a \mathbin{\star} b`$ |
| `\mathord{+} 1` | $`\mathord{+} 1`$ |

Other LaTeX spellings accepted without further notice: `\mod`, `\dag`, `\ddag`, `\varGamma … \varOmega` (italic
capitals), `\bigtriangleup`, `\bigtriangledown`.

### More operators and functions

- $\sin\ \cos\ \tan\ \cot\ \sec\ \csc\ \arcsin\ \arccos\ \arctan\ \sinh\ \cosh\ \tanh$
- $\log\ \ln\ \lg\ \exp\ \det\ \dim\ \ker\ \deg\ \gcd\ \hom\ \arg\ \Pr$
- With limits: $\lim_{x \to 0}\ \max_{i}\ \min_{j}\ \sup_{n}\ \inf_{n}\ \limsup_{n \to \infty}$
- Custom: $\operatorname{rank} A$, $\operatorname{Var}(X)$, $\operatorname*{argmax}_{x} f(x)$
- Modular arithmetic: $a \equiv b \pmod{n}$, $a \bmod n$

$$
\lim_{x \to 0} \frac{\sin x}{x} = 1
$$ {#eq-limit}

## Accent operators

| Meaning | AsciiMath | LaTeX | Unicode (combining) | Rendered |
| --- | --- | --- | --- | --- |
| hat | `hat x` | `\hat{x}` | `x̂` | $`hat x`$ |
| wide hat | `arc(AB)` | `\widehat{AB}` | — | $`arc(AB)`$ |
| overline | `bar x` | `\overline{x}` | — | $`bar x`$ |
| short bar | — | `\bar{x}` | `x̄` | $`\bar{x}`$ |
| underline | `ul x` | `\underline{x}` | — | $`ul x`$ |
| vector arrow | `vec x` | `\vec{x}` | `x⃗` | $`vec x`$ |
| dot (time derivative) | `dot x` | `\dot{x}` | `ẋ` | $`dot x`$ |
| double dot | `ddot x` | `\ddot{x}` | `ẍ` | $`ddot x`$ |
| triple dot | — | `\dddot{x}` | — | $`\dddot{x}`$ |
| tilde | `tilde x` | `\tilde{x}` | `x̃` | $`tilde x`$ |
| wide tilde | — | `\widetilde{xy}` | — | $`\widetilde{xy}`$ |
| check | — | `\check{x}` | — | $`\check{x}`$ |
| breve | — | `\breve{x}` | — | $`\breve{x}`$ |
| acute | — | `\acute{x}` | — | $`\acute{x}`$ |
| grave | — | `\grave{x}` | — | $`\grave{x}`$ |
| ring | — | `\mathring{x}` | — | $`\mathring{x}`$ |
| arrow over a segment | — | `\overrightarrow{AB}` | — | $`\overrightarrow{AB}`$ |

Accents take **one simple expression**: write `hat(x+y)`, `bar(AB)`. MathMark does not register bare `overline`,
`underline` or `overarc`; use `bar`, `ul` or explicit LaTeX. Its `arc(AB)` is a wide hat, not an arc-shaped
overparen. `vec(AB)` emits `\vec{AB}`; use `\overrightarrow{AB}` to request an arrow sized over a segment.

| Source | Rendered |
| --- | --- |
| `hat(x+y), bar(AB), vec(AB), ul(AB)` | $`hat(x+y), bar(AB), vec(AB), ul(AB)`$ |
| `x̂, v⃗, ẍ` | $`x̂, v⃗, ẍ`$ |
| `\overrightarrow{AB}, \widehat{ABC}` | $`\overrightarrow{AB}, \widehat{ABC}`$ |
| `\overline{x+y}, \underline{x+y}` | $`\overline{x+y}, \underline{x+y}`$ |

### More accents (LaTeX spelling)

- $\hat{a}\ \check{a}\ \tilde{a}\ \acute{a}\ \grave{a}\ \dot{a}\ \ddot{a}\ \dddot{a}\ \breve{a}\ \bar{a}\ \vec{a}$
- Wide: $\widehat{xyz}\ \widetilde{xyz}\ \overline{xyz}\ \underline{xyz}$
- Over arrows: $\overrightarrow{AB}\ \overleftarrow{AB}\ \overleftrightarrow{AB}$

## Font commands

| Style | AsciiMath | LaTeX | Unicode | Rendered |
| --- | --- | --- | --- | --- |
| bold | `bb A` | `\mathbf{A}` | `𝐀` | $`bb A`$ |
| blackboard bold | `bbb R` | `\mathbb{R}` | `ℝ` | $`bbb R`$ |
| calligraphic | `cc F` | `\mathcal{F}` | `ℱ` | $`cc F`$ |
| fraktur | `fr g` | `\mathfrak{g}` | `𝔤` | $`fr g`$ |
| monospace | `tt x` | `\mathtt{x}` | — | $`tt x`$ |
| sans serif | `sf x` | `\mathsf{x}` | — | $`sf x`$ |
| script | — | `\mathscr{L}` | — | $`\mathscr{L}`$ |
| upright (roman) | — | `\mathrm{d}` | — | $`\mathrm{d}`$ |
| italic | — | `\mathit{x}` | `𝑥` | $`\mathit{x}`$ |
| bold symbol (Greek) | — | `\boldsymbol{\alpha}` | — | $`\boldsymbol{\alpha}`$ |

Shorthand for the number sets: `RR CC NN ZZ QQ` = `ℝ ℂ ℕ ℤ ℚ` = `\mathbb{R} \mathbb{C} \mathbb{N} \mathbb{Z} \mathbb{Q}`.

Supported Unicode **Mathematical Alphanumeric** Latin letters keep their style: `𝐀`, `𝒜`, `𝔄`, `𝔸` stay
distinct, and `𝑥` is plain math-italic `x`. Styled Greek currently reduces to ordinary Greek; use
`\boldsymbol{α}` when bold Greek is required. Avoid compatibility normalisation (NFKC), which would erase
alphabet distinctions before parsing.

| Source | Rendered |
| --- | --- |
| `bb(x) in RR^n, A in RR^(m xx n)` | $`bb(x) in RR^n, A in RR^(m xx n)`$ |
| `cc(F)(f)(ω) = ∫ f(t) e^(-iωt) dt` | $`cc(F)(f)(ω) = ∫ f(t) e^(-iωt) dt`$ |
| `f: ℕ → ℝ` | $`f: ℕ → ℝ`$ |
| `\mathfrak{g} = \mathfrak{sl}_2` | $`\mathfrak{g} = \mathfrak{sl}_2`$ |

### Symbol styles from the front matter

A letter that always means the same thing (the force `F`, the differential `d`, Euler's `e`) can be styled once in
the front matter instead of in every formula. This document does not set the keys (every `d` and `e` above would
change), so the tables show the result with the keys below and the Rendered column writes it out by hand.

```yaml
---
math: hybrid
math-bb:  [F, v]       # bold
math-bbb: [N]          # blackboard bold
math-rm:  [d, e, i]    # upright: differential, Euler's e, imaginary unit
math-vec: [r, a]       # vectors
math-vec-style: arrow  # optional: arrow (default) or bold
---
```

| Key | Draws the listed symbols | LaTeX | Typst | Rendered |
| --- | --- | --- | --- | --- |
| `math-bb` | bold (the AsciiMath `bb`) | `\mathbf{F}` | `bold(F)` | $`\mathbf{F}`$ |
| `math-bbb` | blackboard bold (`bbb`) | `\mathbb{N}` | `bb(N)` | $`\mathbb{N}`$ |
| `math-rm` | upright (roman) | `\mathrm{d}` | `upright(d)` | $`\mathrm{d}`$ |
| `math-vec` | as vectors | `\vec{a}` | `arrow(a)` | $`\vec{a}`$ |

| Source | LaTeX | Rendered |
| --- | --- | --- |
| `F = m a` | `\mathbf{F} = m \vec{a}` | $`\mathbf{F} = m \vec{a}`$ |
| `dx/dy` | `\frac{\mathrm{d} x}{\mathrm{d} y}` | $`\frac{\mathrm{d} x}{\mathrm{d} y}`$ |
| `e^(i pi) + 1 = 0` | `\mathrm{e}^{\mathrm{i} \pi} + 1 = 0` | $`\mathrm{e}^{\mathrm{i} \pi} + 1 = 0`$ |
| `v_1 + v^2` | `\mathbf{v}_{1} + \mathbf{v}^{2}` | $`\mathbf{v}_{1} + \mathbf{v}^{2}`$ |
| `N + n` | `\mathbb{N} + n` | $`\mathbb{N} + n`$ |
| `bb(d) + vec(a)` | `\mathbf{d} + \vec{a}` | $`\mathbf{d} + \vec{a}`$ |
| `\mathit{i}` | `\mathit{i}` | $`\mathit{i}`$ |

Rules:

- A value is a YAML list or a string separated by spaces or commas. An entry is one letter or ordinary symbol in any
  spelling (`alpha`, `α` and `\alpha` are one entry; so are `grad`, `∇` and `\nabla`). Operators, numbers, several
  letters and shorthands such as `RR` are not symbols and are reported by `mathmark check`.
- The styles are applied after parsing, so grouping never changes: `dx/dy` is one fraction and `sin` stays a function.
  Every occurrence of the letter is restyled, scripts included (`a_i` with `i` listed is `a_{\mathrm{i}}`).
- Markup written in the formula wins and is never wrapped twice: nothing changes inside `bb(...)`, `\mathrm{...}`,
  `\mathit{...}`, `text(...)` and the other font commands, and a `vec(...)` already drawn gets no second arrow.
  `\mathit{i}` is how one `i` stays an index while `math-rm: [i]` makes the others the imaginary unit.
- A font and the vector accent are independent (`math-bb: v` with `math-vec: v` gives `\vec{\mathbf{v}}`). A symbol
  listed under two fonts uses the first of `math-bb`, `math-bbb`, `math-rm`. With `math-vec-style: bold` the vector
  symbols are bold and carry no arrow.
- Only hybrid math is restyled (`math: hybrid`, `$`...`$` and the `asciimath` fences); LaTeX and Typst expressions
  are written as they are. Math in `title` and `abstract` follows the same keys.

### Math font switches

- Roman: $\mathrm{Roman}\ \mathrm{d}x$, italic: $\mathit{Italic}$, bold: $\mathbf{Bold}$, bold italic: $\boldsymbol{\alpha x}$
- Sans-serif: $\mathsf{Sans}$, typewriter: $\mathtt{Mono}$, normal: $\mathnormal{x + y}$

### Blackboard Bold letters

- $\mathbb{N}\ \mathbb{Z}\ \mathbb{Q}\ \mathbb{R}\ \mathbb{C}\ \mathbb{H}\ \mathbb{P}\ \mathbb{E}\ \mathbb{1}$
- AsciiMath shortcuts: $NN\ ZZ\ QQ\ RR\ CC$

### Calligraphic letters (no lowercase)

- $\mathcal{A}\ \mathcal{B}\ \mathcal{C}\ \mathcal{F}\ \mathcal{H}\ \mathcal{L}\ \mathcal{M}\ \mathcal{O}\ \mathcal{P}\ \mathcal{S}\ \mathcal{Z}$

### Non-CM calligraphic and script letters

- Script: $\mathscr{A}\ \mathscr{B}\ \mathscr{E}\ \mathscr{F}\ \mathscr{L}\ \mathscr{R}$
- Bold calligraphic: $\boldsymbol{\mathcal{A}}\ \bm{\mathcal{L}}$

### Fraktur letters

- Upper: $\mathfrak{A}\ \mathfrak{B}\ \mathfrak{G}\ \mathfrak{M}\ \mathfrak{P}\ \mathfrak{S}$
- Lower: $\mathfrak{a}\ \mathfrak{b}\ \mathfrak{g}\ \mathfrak{m}\ \mathfrak{p}\ \mathfrak{s}$

## Ordinary text inside math zones

| Form | Meaning |
| --- | --- |
| `"text"` | AsciiMath text; padded with a space on both sides |
| `text(some words)` | same, when the text has no quotes |
| `\text{ if } x` | LaTeX text; **the spacing is yours** |
| `\textbf{…}` `\textit{…}` `\texttt{…}` `\textsf{…}` | styled text |

| Source | Rendered |
| --- | --- |
| `x > 0 "for all" x in A` | $`x > 0 "for all" x in A`$ |
| `f(x) = {(1, "if" x > 0), (0, "otherwise"):}` | $`f(x) = {(1, "if" x > 0), (0, "otherwise"):}`$ |
| `\text{rate} = 9.81 " m/s"^2` | $`\text{rate} = 9.81 " m/s"^2`$ |
| `5 "kg", 10 "m"` | $`5 "kg", 10 "m"`$ |

Units: quote them so they are not italic variables (`5 "kg"`), or use `\mathrm{kg}` when a script follows.

### Text in LaTeX spelling

Words inside `\text{...}` use the surrounding page font, so they match the sentence around them:

$$
\text{speed} = \frac{\text{distance}}{\text{time}}
$$ {#eq-speed}

- Mixed: $x = 1 \text{ if the input is valid, } x = 0 \text{ otherwise}$
- Fonts in text: $\text{plain } \textbf{bold } \textit{italic } \texttt{mono}$
- Quoted AsciiMath text: $`f(x) = x^2 "for all" x`$

## Space characters

Source whitespace separates tokens rather than adding typographic space. It can change token recognition
(`sin x` versus `s i n x`). Inside text or raw arguments it is preserved as part of that argument. Explicit spacing:

| Width | AsciiMath | LaTeX | Notes | Rendered |
| --- | --- | --- | --- | --- |
| thin (3 mu) | — | `\,` | between a number and a unit, before `dx` | $`\,`$ |
| medium (4 mu) | — | `\:` |  | $`\:`$ |
| thick (5 mu) | — | `\;` |  | $`\;`$ |
| negative thin | — | `\!` | pulls the next symbol back | $`\!`$ |
| word space | — | `\ ` | backslash then a space | — |
| 1 em | `quad` | `\quad` |  | $`quad`$ |
| 2 em | `qquad` | `\qquad` |  | $`qquad`$ |
| any width | — | `\hspace{1em}` | units `em ex pt mm cm in`; any other length becomes `0pt` in Typst | $`\hspace{1em}`$ |

| Source | Rendered |
| --- | --- |
| `∫_0^1 x^2 \, dx` | $`∫_0^1 x^2 \, dx`$ |
| `a quad b` | $`a quad b`$ |
| `a qquad b` | $`a qquad b`$ |
| `a \qquad b` | $`a \qquad b`$ |
| `a \hspace{1em} b` | $`a \hspace{1em} b`$ |
| `a \hspace{-3pt} b` | $`a \hspace{-3pt} b`$ |
| `a \mathstrut b` | $`a \mathstrut b`$ |

## Phantoms and Smashes

A phantom reserves the space of an expression without drawing it; a smash draws it with zero height or depth.

| Command | Reserves |
| --- | --- |
| `\phantom{x}` | width and height |
| `\hphantom{x}` | width only |
| `\vphantom{x}` | height only |
| `\smash{x}` | draws `x`, reserves no height or depth |
| `\mathstrut` | the height of a parenthesis |

| Source | Rendered |
| --- | --- |
| `x = \phantom{-}1` | $`x = \phantom{-}1`$ |
| `\vphantom{\frac{a}{b}} y` | $`\vphantom{\frac{a}{b}} y`$ |
| `\smash{y}` | $`\smash{y}`$ |
| `\hphantom{xyz}` | $`\hphantom{xyz}`$ |

The current Typst exporter uses `hide` for all three phantoms, so `\hphantom` and `\vphantom` reserve the full
hidden expression there. This is an exporter approximation. `\smash` is also approximate, and `\mathstrut`
is dropped. TeX supplies the documented phantom dimensions when the corresponding commands are available.

For aligning rows prefer [`align(…)`](#equation-breaking-and-alignment), which needs no phantoms.

# Subscripts and superscripts

`_` is a subscript and `^` a superscript. One simple expression follows each; group several with `( )` or `{ }`.

| Source | Rendered |
| --- | --- |
| `x_i` | $`x_i`$ |
| `x^2` | $`x^2`$ |
| `x_i^2` | $`x_i^2`$ |
| `x_(i,j)^(2n)` | $`x_(i,j)^(2n)`$ |
| `e^(-x^2)` | $`e^(-x^2)`$ |
| `x^(a_b)` | $`x^(a_b)`$ |
| `a_(b_c)` | $`a_(b_c)`$ |

Rules:

- A sub and a super attach to the same base in either order: `x_i^2` and `x^2_i` are equal.
- **No chained scripts.** `a_b_c` and `a^b^c` are ambiguous, and the parser reports a diagnostic. Nest explicitly:
  `a_(b_c)`, `a^(b^c)`, `(a_b)_c`.
- `x^-1` is `x^-` followed by `1`; write `x^(-1)` or `x⁻¹`.
- A script after a bracket group scripts the whole group: `(x+1)^2`, `f(x)^2`.

## Unicode subscripts and superscripts

Unicode script characters fold into `^` and `_`; consecutive characters become one group.

| Unicode | Equivalent | Rendered |
| --- | --- | --- |
| `x²` | `x^2` | $`x²`$ |
| `x²³` | `x^(23)` | $`x²³`$ |
| `aₙ₊₁` | `a_(n+1)` | $`aₙ₊₁`$ |
| `x₂³` | `x_2^3` | $`x₂³`$ |
| `αₙ²` | `alpha_n^2` | $`αₙ²`$ |
| `x⁻¹` | `x^(-1)` | $`x⁻¹`$ |

Available: `⁰ ¹ ² ³ ⁴ ⁵ ⁶ ⁷ ⁸ ⁹ ⁺ ⁻ ⁼ ⁽ ⁾ ⁿ ⁱ` and `₀ … ₉ ₊ ₋ ₌ ₍ ₎` plus the letters
`ₐ ₑ ₒ ₓ ₙ ᵢ ⱼ ₖ ₗ ₘ ₚ ᵣ ₛ ₜ ᵤ ᵥ`. Mixing a Unicode script with an explicit one on the same side (`x²^3`) is a
diagnostic.

Unicode negative scripts such as `x⁻¹` currently expand to a raw Unicode minus (`−`) in the generated TeX.
They express the same signed exponent, but `x^(-1)` is the portable spelling for TeX engines that do not
support that character. The equivalence table describes notation, not byte-identical output.

| Source | Rendered |
| --- | --- |
| `𝛼₂³/( 𝛽₂³ + 𝛾₂³)` | $`𝛼₂³/( 𝛽₂³ + 𝛾₂³)`$ |
| `∑ᵢ₌₁ⁿ i²` | $`∑ᵢ₌₁ⁿ i²`$ |
| `x₁² + x₂² = r²` | $`x₁² + x₂² = r²`$ |

The first line is the fraction `\frac{\alpha_2^3}{\beta_2^3+\gamma_2^3}`. The TeX spelling of the same thing also
works (see [Stacks](#stacks)):

| Source | Rendered |
| --- | --- |
| `\alpha_2^3 \over \beta_2^3 + \gamma_2^3` | $`\alpha_2^3 \over \beta_2^3 + \gamma_2^3`$ |

## Prescript and above/below scripts

A script **before** the base (isotopes, tensors) uses an empty group as the base:

| Hybrid input | LaTeX | Notes | Rendered |
| --- | --- | --- | --- |
| `{}^14 C` | `{}^{14}C` | superscript only | $`{}^14 C`$ |
| `{}_6^14 C` | `{}_{6}^{14}C` | both | $`{}_6^14 C`$ |
| `pre(14)(C)` | `{}^{14}C` | bare command form | $`pre(14)(C)`$ |
| `{}_6^14 C` | `\prescript{14}{6}{C}` | mathtools spelling; emits `{}_{6}^{14}{C}` | $`{}_6^14 C`$ |

| Source | Rendered |
| --- | --- |
| `{}^14 C` | $`{}^14 C`$ |
| `{}_6^14 C` | $`{}_6^14 C`$ |
| `{}^(235)_(92) U` | $`{}^(235)_(92) U`$ |
| `\prescript{14}{6}{C}` | $`\prescript{14}{6}{C}`$ |

**Above and below** a base. Operators such as sums and limits use their normal placement rules for the current
display or inline style; integral limits normally stay to the side. For another base use `overset`,
`underset` or `stackrel`:

| Source | Rendered |
| --- | --- |
| `sum_(i=1)^n i` | $`sum_(i=1)^n i`$ |
| `lim_(x->0) f(x)` | $`lim_(x->0) f(x)`$ |
| `underset(x->0)(lim) f(x)` | $`underset(x->0)(lim) f(x)`$ |
| `a overset(?)(=) b` | $`a overset(?)(=) b`$ |
| `overset("def")(=)` | $`overset("def")(=)`$ |
| `\overset{!}{=}` | $`\overset{!}{=}`$ |

Several lines under an operator use `\substack`:

| Source | Rendered |
| --- | --- |
| `sum_(\substack{i in I \\ j in J}) a_(ij)` | $`sum_(\substack{i in I \\ j in J}) a_(ij)`$ |

Force the position with `\limits` and `\nolimits`: `\sum\limits_{i=1}^n`, `\int\nolimits_a^b`.

## More script examples (LaTeX spelling)

- $x_i^2\ \ x^{y^z}\ \ x_{i_j}\ \ {}^{14}\mathrm{C}\ \ {}_{2}^{4}\mathrm{He}$
- Prescripts and stacked: ${}_{n}C_{k}$, $\sideset{_a^b}{_c^d}\sum_{i}$
- Above and below: $\overset{!}{=}\ \underset{n \to \infty}{\lim}\ \stackrel{\mathrm{def}}{=}$
- AsciiMath: $x_1^2 + x_2^2 = r^2$

### Unicode scripts in running text

- Plain: x₁ + x₂ = y², H₂O, E = mc², aⁿ⁺¹ and CO₂
- Inside math: $x₁ + x₂ = y²$

# Fractions, Binomials and Stacks

`/` makes a fraction from the **run of operands written against it on each side**, as defined in
[Grouping and binding](#grouping-and-binding). A run ends at a space or an operator. One surrounding bracket
pair is dropped from an operand that is only that bracket.

| You type | Result | Rendered |
| --- | --- | --- |
| `a/b` | a over b | $`a/b`$ |
| `abc/d` | abc over d | $`abc/d`$ |
| `dx/dy`, `d²y/dx²`, `d^2y/dx^2` | dx over dy, d²y over dx² | $`dx/dy`$  $`d²y/dx²`$  $`d^2y/dx^2`$ |
| `1/2π`, `1/3.1416` | 1 over 2π, 1 over 3.1416 | $`1/2π`$  $`1/3.1416`$ |
| `(a+c)/d` | (a+c) over d (the brackets disappear) | $`(a+c)/d`$ |
| `a c/d` | `a`, then c over d (the space ends the run) | $`a c/d`$ |
| `a+c/d` | `a +`, then c over d (the operator ends the run) | $`a+c/d`$ |
| `a/b/c` | (a over b) over c, left to right | $`a/b/c`$ |
| `a/(b/c)` | a over (b over c) | $`a/(b/c)`$ |
| `a / b` | a over b (spaces around the slash are ignored) | $`a / b`$ |
| `n!/k!`, `f'(x)/g'(x)` | factorial and prime stay on their operand | $`n!/k!`$  $`f'(x)/g'(x)`$ |
| `sin x/x` | (sin x) over x | $`sin x/x`$ |
| `(dy)/(du)(du)/(dx)` | two fractions: a bracketed denominator ends at its bracket | $`(dy)/(du)(du)/(dx)`$ |
| `a//b` | an inline slash, not a fraction | $`a//b`$ |
| `½ ¾ ⅓` | vulgar-fraction characters become `\frac` | $`½ ¾ ⅓`$ |
| `frac(a)(b)` | explicit prefix form, same as `a/b` | $`frac(a)(b)`$ |

| Source | Rendered |
| --- | --- |
| `(a + c)/d` | $`(a + c)/d`$ |
| `abc/d` | $`abc/d`$ |
| `dx/dy` | $`dx/dy`$ |
| `1/2π` | $`1/2π`$ |
| `1/3.1416` | $`1/3.1416`$ |
| `d^2y/dx^2` | $`d^2y/dx^2`$ |
| `d²y/dx²` | $`d²y/dx²`$ |
| `a+c/d` | $`a+c/d`$ |
| `a c/d` | $`a c/d`$ |
| `(x+y)/(x-y)` | $`(x+y)/(x-y)`$ |
| `n!/k!` | $`n!/k!`$ |
| `frac(a+b)(c+d)` | $`frac(a+b)(c+d)`$ |
| `\frac{n!}{k!(n-k)!}` | $`\frac{n!}{k!(n-k)!}`$ |
| `½ + ⅓` | $`½ + ⅓`$ |

`\dfrac` (display size) and `\tfrac` (text size) force the style; `\frac` follows the context.

## Binomials

| Source | Rendered |
| --- | --- |
| `binom(n,k) = (n!)/(k!(n-k)!)` | $`binom(n,k) = (n!)/(k!(n-k)!)`$ |
| `\binom{n}{k}` | $`\binom{n}{k}`$ |
| `\dbinom{n}{k}, \tbinom{n}{k}` | $`\dbinom{n}{k}, \tbinom{n}{k}`$ |
| `sum_(k=0)^n binom(n,k) x^k y^(n-k) = (x+y)^n` | $`sum_(k=0)^n binom(n,k) x^k y^(n-k) = (x+y)^n`$ |

## Stacks

| Need | AsciiMath / hybrid | TeX primitive | Rendered |
| --- | --- | --- | --- |
| fraction | `a/b` | `a \over b` | $`a/b`$ |
| binomial | `binom(a,b)` | `a \choose b` | $`binom(a,b)`$ |
| two lines, no bar | `\substack{a \\ b}` | `a \atop b` | $`\substack{a \\ b}`$ |
| a label above a symbol | `overset(a)(b)` | — | $`overset(a)(b)`$ |
| a label below a symbol | `underset(a)(b)` | — | $`underset(a)(b)`$ |

| Source | Rendered |
| --- | --- |
| `a \over b` | $`a \over b`$ |
| `n \choose k` | $`n \choose k`$ |
| `x \atop y` | $`x \atop y`$ |
| `\substack{i<n \\ j<m}` | $`\substack{i<n \\ j<m}`$ |
| `sum_(\substack{0<i<n \\ i "odd"}) a_i` | $`sum_(\substack{0<i<n \\ i "odd"}) a_i`$ |

The TeX primitives are **infix** and, as in TeX, split the whole enclosing group: `a + b \over c + d` is
`(a+b)/(c+d)`, and a second primitive in the same group is a diagnostic. They work inside `\frac{…}{…}`,
`\left … \right`, and each cell of an environment. Plain `{ … }` is AsciiMath's *visible* brace (it prints `{ }`),
so write `a \over b`, not `{a \over b}`.

## Continued fractions

| Source | Rendered |
| --- | --- |
| `a + 1/(b + 1/(c + 1/d))` | $`a + 1/(b + 1/(c + 1/d))`$ |
| `cfrac(1)(1 + cfrac(1)(1 + cfrac(1)(x)))` | $`cfrac(1)(1 + cfrac(1)(1 + cfrac(1)(x)))`$ |
| `\cfrac{1}{1 + \cfrac{1}{x}}` | $`\cfrac{1}{1 + \cfrac{1}{x}}`$ |
| `1/(1+1/(1+1/(1+...)))` | $`1/(1+1/(1+1/(1+...)))`$ |

`cfrac` keeps full-size numerators at every depth; plain `/` shrinks them as TeX normally does.

## Multiplication of two numbers

| Form | AsciiMath | LaTeX | Unicode | Rendered |
| --- | --- | --- | --- | --- |
| implicit (juxtaposition) | `2x`, `ab` | `2x`, `ab` | — | $`2x`$  $`ab`$ |
| explicit times | `3 xx 4` | `3 \times 4` | `3 × 4` | $`3 xx 4`$ |
| dot | `3 * 4` | `3 \cdot 4` | `3 · 4` | $`3 * 4`$ |
| factors in brackets | `(2)(3)` | `(2)(3)` | — | $`(2)(3)`$ |
| scientific notation | `1.5 xx 10^3` | `1.5 \times 10^3` | `1.5 × 10³` | $`1.5 xx 10^3`$ |

Rules: between **two numbers** always write `xx`, `×` or `·`, because `2 3` reads as the digits "2 3". Between a
number and a letter, or two letters, juxtaposition is multiplication (`2x`, `ab`). Write `10^(-2)` or `10⁻²`, never
`10^-2`.

| Source | Rendered |
| --- | --- |
| `3.14 xx 2 = 6.28` | $`3.14 xx 2 = 6.28`$ |
| `1.5 × 10³` | $`1.5 × 10³`$ |
| `6.02 xx 10^23 " mol"^(-1)` | $`6.02 xx 10^23 " mol"^(-1)`$ |
| `a_1 b_2 c` | $`a_1 b_2 c`$ |

A written (column) multiplication is a LaTeX `array`; `\hline` draws the rule between rows (LaTeX and HTML; Typst's
`mat` has no rules and ignores it):

```text
\begin{array}{r}
  123 \\
  \times\ 45 \\
  \hline
  615 \\
  492 \\
  \hline
  5535
\end{array}
```

```asciimath
\begin{array}{r}
  123 \\
  \times\ 45 \\
  \hline
  615 \\
  492 \\
  \hline
  5535
\end{array}
```

## More fraction examples (LaTeX spelling)

- Inline: $\frac{1}{2}$, $\tfrac{1}{2}$, $\dfrac{1}{2}$, and AsciiMath $a/b$, $(a+b)/(c+d)$
- Binomials: $\binom{n}{k}$, $\dbinom{n}{k}$, $\tbinom{n}{k}$
- Stacked, without a bar: $\genfrac{}{}{0pt}{}{a}{b}$, $\atop$ style: ${n \atop k}$

$$
\frac{\partial^2 u}{\partial x^2} + \frac{\partial^2 u}{\partial y^2} = 0
$$ {#eq-laplace}

### Continued fractions in LaTeX

$$
\varphi = 1 + \cfrac{1}{1 + \cfrac{1}{1 + \cfrac{1}{1 + \cdots}}}
$$ {#eq-golden}

$$
\pi = 3 + \cfrac{1^2}{6 + \cfrac{3^2}{6 + \cfrac{5^2}{6 + \cdots}}}
$$

# Square roots and radicals

| Meaning | AsciiMath | LaTeX | Unicode | Rendered |
| --- | --- | --- | --- | --- |
| square root | `sqrt(x)` or `sqrt x` | `\sqrt{x}` | `√x`, `√(x+1)` | $`sqrt(x)`$  $`sqrt x`$ |
| cube root | `root(3)(x)` | `\sqrt[3]{x}` | `∛x` | $`root(3)(x)`$ |
| fourth root | `root(4)(x)` | `\sqrt[4]{x}` | `∜x` | $`root(4)(x)`$ |
| n-th root | `root(n)(a^n)` | `\sqrt[n]{a^n}` | — | $`root(n)(a^n)`$ |

| Source | Rendered |
| --- | --- |
| `sqrt(x^2 + y^2)` | $`sqrt(x^2 + y^2)`$ |
| `sqrt(a/b)` | $`sqrt(a/b)`$ |
| `sqrt(1 + ((dy)/(dx))^2)` | $`sqrt(1 + ((dy)/(dx))^2)`$ |
| `root(n)(a^n)` | $`root(n)(a^n)`$ |
| `√2, ∛(x+1)` | $`√2, ∛(x+1)`$ |
| `x = (-b +- sqrt(b^2 - 4ac))/(2a)` | $`x = (-b +- sqrt(b^2 - 4ac))/(2a)`$ |
| `x = (-b ± √(b² - 4ac))/(2a)` | $`x = (-b ± √(b² - 4ac))/(2a)`$ |
| `\sqrt[3]{x}` | $`\sqrt[3]{x}`$ |

`sqrt x^2` is the root of `x`, squared. Write `sqrt(x^2)` to put the square inside.
An identity involving radicals needs domain assumptions: for real `a`, `sqrt(a^2) = abs(a)`, not generally `a`.
The parser renders a proposed identity without checking those assumptions.

## More root examples

- Square root: $\sqrt{2}$, nested: $\sqrt{1 + \sqrt{1 + \sqrt{x}}}$
- $n$-th root: $\sqrt[3]{x}$, $\sqrt[n]{a^n} = |a|$
- AsciiMath: $sqrt(x^2 + y^2)$ and $`root(3)(27) = 3`$

$$
x = \frac{-b \pm \sqrt{b^2 - 4ac}}{2a}
$$ {#eq-quadratic}

# Integrals, sums and limits (n-ary operators)

## Integrals

| Meaning | AsciiMath | LaTeX | Unicode | Rendered |
| --- | --- | --- | --- | --- |
| integral | `int` | `\int` | `∫` | $`int`$ |
| contour integral | `oint` | `\oint` | `∮` | $`oint`$ |
| double integral | — | `\iint` | `∬` | $`\iint`$ |
| triple integral | — | `\iiint` | `∭` | $`\iiint`$ |

| Source | Rendered |
| --- | --- |
| `int_0^oo e^(-x) dx` | $`int_0^oo e^(-x) dx`$ |
| `∫_a^b f(x) \, dx` | $`∫_a^b f(x) \, dx`$ |
| `∫_(-oo)^(oo) e^(-x^2) dx = sqrt(pi)` | $`∫_(-oo)^(oo) e^(-x^2) dx = sqrt(pi)`$ |
| `\int_0^\infty \mathrm{e}^{-x}\,\mathrm{d}x` | $`\int_0^\infty \mathrm{e}^{-x}\,\mathrm{d}x`$ |
| `∫_0^1 x^2 dx = [x^3/3]_0^1` | $`∫_0^1 x^2 dx = [x^3/3]_0^1`$ |

Limits of integration are scripts: `int_a^b`. A thin space `\,` before `dx` is the typographic convention, and
`\mathrm{d}x` makes the `d` upright (see [Differential, exponential and imaginary symbols](#differential-exponential-and-imaginary-symbols)).

## Multiple integrals

| Source | Rendered |
| --- | --- |
| `∬_D f(x,y) \, dA` | $`∬_D f(x,y) \, dA`$ |
| `∭_V ρ \, dV` | $`∭_V ρ \, dV`$ |
| `∮_C F · dr` | $`∮_C F · dr`$ |
| `∮_(∂S) F · dr = ∬_S (∇ × F) · dS` | $`∮_(∂S) F · dr = ∬_S (∇ × F) · dS`$ |

`∫∫` also works (two separate signs); `∬` sets them closer together and is preferred.

## Sums and products

| Meaning | AsciiMath | LaTeX | Unicode | Rendered |
| --- | --- | --- | --- | --- |
| sum | `sum` | `\sum` | `∑` | $`sum`$ |
| product | `prod` | `\prod` | `∏` | $`prod`$ |
| coproduct | — | `\coprod` | `∐` | $`\coprod`$ |
| big union | `uuu` | `\bigcup` | `⋃` | $`uuu`$ |
| big intersection | `nnn` | `\bigcap` | `⋂` | $`nnn`$ |
| big and | `^^^` | `\bigwedge` | `⋀` | $`^^^`$ |
| big or | `vvv` | `\bigvee` | `⋁` | $`vvv`$ |
| big circled plus | — | `\bigoplus` | `⨁` | $`\bigoplus`$ |
| big square union | — | `\bigsqcup` | — | $`\bigsqcup`$ |

For supported big operators, the forms include the AsciiMath symbol (`uuu`), registered words (`bigcup`,
`bigcap`, `bigvee`, `bigwedge`, `bigoplus`, `bigotimes`, `bigsqcup`), and LaTeX commands. Unicode aliases are
available only where registered; a Unicode name alone does not establish support.

| Source | Rendered |
| --- | --- |
| `sum_(i=1)^10 t_i` | $`sum_(i=1)^10 t_i`$ |
| `∑_(n=0)^∞ x^n/(n!) = e^x` | $`∑_(n=0)^∞ x^n/(n!) = e^x`$ |
| `prod_(k=1)^n k = n!` | $`prod_(k=1)^n k = n!`$ |
| `uuu_(i=1)^n A_i` | $`uuu_(i=1)^n A_i`$ |
| `⋂_(i∈I) U_i` | $`⋂_(i∈I) U_i`$ |
| `\sum_{i=1}^{10} t_i` | $`\sum_{i=1}^{10} t_i`$ |

Force the style with `\displaystyle ∑_(i=1)^n` or `\textstyle ∑_(i=1)^n`.

## Limits

| Source | Rendered |
| --- | --- |
| `lim_(x->0) sin(x)/x = 1` | $`lim_(x->0) sin(x)/x = 1`$ |
| `lim_(n→∞) (1+1/n)^n = e` | $`lim_(n→∞) (1+1/n)^n = e`$ |
| `lim_(x→0⁺) f(x)` | $`lim_(x→0⁺) f(x)`$ |
| `\limsup_(n -> oo) a_n` | $`\limsup_(n -> oo) a_n`$ |
| `\liminf_(n -> oo) a_n` | $`\liminf_(n -> oo) a_n`$ |
| `max_(x in RR) f(x)` | $`max_(x in RR) f(x)`$ |
| `\operatorname{argmax}_(x ∈ ℝ) f(x)` | $`\operatorname{argmax}_(x ∈ ℝ) f(x)`$ |

`liminf` and `limsup` work with or without the backslash.

## More n-ary examples

- Sums and products: $\sum_{i=1}^{n} i\ \ \prod_{i=1}^{n} i\ \ \coprod_{i}\ \ \bigcup_{i}\ \bigcap_{i}$
- Big operators: $\bigoplus_{i}\ \bigotimes_{i}\ \bigvee_{i}\ \bigwedge_{i}\ \bigsqcup_{i}\ \biguplus_{i}$
- Integrals: $\int\ \iint\ \iiint\ \oint\ \oiint\ \int_a^b f(x)\,\mathrm{d}x$
- Inline versus display limits: $\sum_{i=1}^{n} x_i$ versus the display below

$$
\sum_{n=1}^{\infty} \frac{1}{n^2} = \frac{\pi^2}{6}
$$ {#eq-basel}

$$
\int_{-\infty}^{\infty} e^{-x^2}\,\mathrm{d}x = \sqrt{\pi},
\qquad
\oint_{C} \vec{F} \cdot \mathrm{d}\vec{r} = \iint_{S} (\nabla \times \vec{F}) \cdot \mathrm{d}\vec{S}
$$ {#eq-stokes}

$$
\sum_{\substack{0 \le i \le m \\ 0 < j < n}} P(i, j)
\qquad
\prod_{k=1}^{n} \left( 1 + \frac{1}{k} \right) = n + 1
$$

# Brackets and Parentheses (Delimiters)

| Name | AsciiMath | LaTeX | Unicode | Rendered |
| --- | --- | --- | --- | --- |
| parentheses | `(x+y)` | `(x+y)` | — | $`(x+y)`$ |
| square brackets | `[x+y]` | `[x+y]` | — | $`[x+y]`$ |
| braces | `{x+y}` | `\{ x+y \}` | — | $`{x+y}`$ |
| angle brackets | `(:x+y:)` | `\langle x+y \rangle` | `⟨x+y⟩` | $`(:x+y:)`$ |
| pipes (absolute value) | `abs(x+y)` | `\left\| x+y \right\|` | — | $`abs(x+y)`$ |
| double pipes (norm) | `norm(x+y)` | `\left\\| x+y \right\\|` | `‖x+y‖` | $`norm(x+y)`$ |
| floor | `floor(x)` | `\lfloor x \rfloor` | `⌊x⌋` | $`floor(x)`$ |
| ceiling | `ceil(x)` | `\lceil x \rceil` | `⌈x⌉` | $`ceil(x)`$ |

AsciiMath also writes floor and ceiling as `|__x__|` and `|~x~|`, and absolute value as `|x|`. Prefer `abs(x)`:
`|x|` pairs greedily (`|x|+|y|` works, but `a | b` is a bar).

## Automatic sizing

AsciiMath brackets **grow around tall content** (such as fractions and matrices) with no command. The LaTeX
equivalent is `\left … \right`, which you may also write by hand:

| Source | Rendered |
| --- | --- |
| `(a/b)^2` | $`(a/b)^2`$ |
| `((a+b)/(c+d))^2` | $`((a+b)/(c+d))^2`$ |
| `[x^3/3]_0^1` | $`[x^3/3]_0^1`$ |
| `\left( \frac{a}{b} \right)^2` | $`\left( \frac{a}{b} \right)^2`$ |
| `\left[ \frac{x^3}{3} \right]_0^1` | $`\left[ \frac{x^3}{3} \right]_0^1`$ |
| `\left\{ \frac{a}{b} \right.` | $`\left\{ \frac{a}{b} \right.`$ |
| `\left. \frac{df}{dx} \right\|_(x=0)` | $`\left. \frac{df}{dx} \right\|_(x=0)`$ |
| `\left\langle a \middle\| b \right\rangle` | $`\left\langle a \middle\| b \right\rangle`$ |

`\left` and `\right` must pair. A dot selects an invisible delimiter (`\right.`); AsciiMath uses `{:` and `:}`
for invisible opening and closing delimiters, including one-sided forms such as `{:x)` and `(x:}`.
`\middle` stretches a separator in the middle.

| Source | Rendered |
| --- | --- |
| `{: x \| y :}` | $`{: x \| y :}`$ |
| `{x : x > 0}` | $`{x : x > 0}`$ |

## Manual sizing

Fix the size when the automatic one is wrong. The levels are `\big < \Big < \bigg < \Bigg`; the suffix `l`, `r` or
`m` says opening, closing or middle.

| Source | Rendered |
| --- | --- |
| `\bigl( x \bigr)` | $`\bigl( x \bigr)`$ |
| `\Bigl[ \frac{a}{b} \Bigr]` | $`\Bigl[ \frac{a}{b} \Bigr]`$ |
| `\biggl\{ x \biggr\}` | $`\biggl\{ x \biggr\}`$ |
| `\Biggl\langle x \Biggr\rangle` | $`\Biggl\langle x \Biggr\rangle`$ |
| `\bigl\lfloor x \bigr\rfloor` | $`\bigl\lfloor x \bigr\rfloor`$ |
| `\big\| x \big\|` | $`\big\| x \big\|`$ |

## Bra-ket and intervals

| Source | Rendered |
| --- | --- |
| `⟨ψ\|φ⟩` | $`⟨ψ\|φ⟩`$ |
| `\left\langle ψ \middle\| A \middle\| φ \right\rangle` | $`\left\langle ψ \middle\| A \middle\| φ \right\rangle`$ |
| `\left\| ψ \right\rangle` | $`\left\| ψ \right\rangle`$ |
| `[a, b)` | $`[a, b)`$ |
| `(a, b]` | $`(a, b]`$ |
| `x ∈ [0, 1]` | $`x ∈ [0, 1]`$ |

A reversed bracket for an open interval (`]a, b[`) is not paired by the parser; write `(a, b)`.
Use explicit delimiters for matrix elements and kets: the two bars in `⟨ψ|A|φ⟩` would otherwise be paired as
an absolute-value group around `A`. Identical visible bars do not imply identical grouping.

## More delimiter examples

- Plain: $( )\ [ ]\ \{ \}\ \langle \rangle\ \lfloor \rfloor\ \lceil \rceil\ \lvert \rvert\ \lVert \rVert$
- Scaling: $\left( \frac{a}{b} \right)$, $\left[ \sum_{i} x_i \right]$, $\left\langle \psi \middle| \phi \right\rangle$
- Manual sizes: $\big( \Big( \bigg( \Bigg($
- Groupings: $\left\{ \frac{x}{y} \;\middle|\; x, y \in \mathbb{R} \right\}$
- Floor and ceiling: $\lfloor x \rfloor \leq x \leq \lceil x \rceil$

## Nonpairing Extensible Symbols

- $\left. \frac{\mathrm{d}f}{\mathrm{d}x} \right|_{x=0}$
- $\left| \frac{a}{b} \right|\ \left\| \frac{a}{b} \right\|$
- $\Bigg|\ \bigg|\ \Big|\ \big|$ in increasing sizes

# Equation breaking and alignment

`&` marks the alignment point and `\\` ends a row, **only inside an environment** (and inside `mat(…)`,
`cases(…)` and `align(…)`, where `;` is also a row separator).

## Cases

AsciiMath: `{` opens, `:}` closes, rows are in parentheses, cells separated by commas.

| Source | Rendered |
| --- | --- |
| `f(x) = {(x^2, "if" x >= 0), (-x, "otherwise"):}` | $`f(x) = {(x^2, "if" x >= 0), (-x, "otherwise"):}`$ |
| `{(2x,+,17y,=,23),(x,-,y,=,5):}` | $`{(2x,+,17y,=,23),(x,-,y,=,5):}`$ |
| `f(x) = cases(x^2 & "if" x >= 0; -x & "otherwise")` | $`f(x) = cases(x^2 & "if" x >= 0; -x & "otherwise")`$ |

The LaTeX environment, with hybrid notation inside:

```text
\begin{cases}
  x² & \text{if } x ≥ 0 \\
  -x & \text{otherwise}
\end{cases}
```

```asciimath
\begin{cases}
  x² & \text{if } x ≥ 0 \\
  -x & \text{otherwise}
\end{cases}
```

In `cases(…)` the `;` separates rows and `&` separates cells.

## Aligned equations

| Source | Rendered |
| --- | --- |
| `align(a &= b + c; &= d)` | $`align(a &= b + c; &= d)`$ |
| `align(x &= 1; y &= 2)` | $`align(x &= 1; y &= 2)`$ |

```text
\begin{aligned}
  ∇ · E &= ρ/ε_0 \\
  ∇ × E &= -\frac{∂B}{∂t}
\end{aligned}
```

```asciimath
\begin{aligned}
  ∇ · E &= ρ/ε_0 \\
  ∇ × E &= -\frac{∂B}{∂t}
\end{aligned}
```

Other recognised environments include `align`, `gathered`, `split`, `alignedat`, `multline` and `equation`.
`alignedat` requires its column-pair count, for example `\begin{alignedat}{1} x &= y \end{alignedat}`.
Use `aligned` or `gathered` inside MathMark display math; top-level LaTeX `align` and `equation` cannot be nested
in another display environment. Recognition by the parser does not make every nesting valid in a renderer.
Supply an explicit equation tag with `\tag{1}`; numbering and cross-references belong to the surrounding document.

| Source | Rendered |
| --- | --- |
| `a = b \tag{1}` | $`a = b \tag{1}`$ |
| `\begin{gathered} a = b \\ c = d \end{gathered}` | $`\begin{gathered} a = b \\ c = d \end{gathered}`$ |

`\tag*{…}` prints the tag without parentheses. The current Typst exporter drops both forms; this is an exporter
limitation, not a general limitation of Typst.

## More alignment examples

$$
\begin{aligned}
(a + b)^2 &= a^2 + 2ab + b^2 \\
(a - b)^2 &= a^2 - 2ab + b^2 \\
(a + b)(a - b) &= a^2 - b^2
\end{aligned}
$$ {#eq-aligned}

$$
\begin{gathered}
x = 1 \\
y = 2
\end{gathered}
$$

$$
\begin{cases}
x^2 & \text{if } x \geq 0 \\
-x & \text{if } x < 0
\end{cases}
$$ {#eq-cases}

### Breaking a long equation

$$
\begin{aligned}
f(x) &= (x + 1)^3 \\
     &= x^3 + 3x^2 + 3x + 1 \\
     &\geq 3x + 1 \quad \text{for } x \geq 0
\end{aligned}
$$

$$
\begin{alignedat}{2}
  x + y &= 1 &\qquad 2x - y &= 0 \\
  x - y &= 3 &\qquad x + 3y &= 4
\end{alignedat}
$$

# Matrices

AsciiMath uses nested brackets: the **outer** bracket type picks the fence, and the rows are in the inner brackets.

| You type | Fence | Rendered |
| --- | --- | --- |
| `[[a,b],[c,d]]` | square brackets (`bmatrix`) | $`[[a,b],[c,d]]`$ |
| `((a,b),(c,d))` | round brackets (`pmatrix`) | $`((a,b),(c,d))`$ |
| `{[a,b],[c,d]}` | braces (`Bmatrix`) | $`{[a,b],[c,d]}`$ |
| `mat(a,b;c,d)` | round brackets, `;` between rows | $`mat(a,b;c,d)`$ |

| Source | Rendered |
| --- | --- |
| `[[a,b],[c,d]]` | $`[[a,b],[c,d]]`$ |
| `((a),(b))` | $`((a),(b))`$ |
| `mat(1,0,0;0,1,0;0,0,1)` | $`mat(1,0,0;0,1,0;0,0,1)`$ |
| `[[a,b],[c,d]]^T` | $`[[a,b],[c,d]]^T`$ |

LaTeX environments are accepted with hybrid notation inside: `matrix pmatrix bmatrix Bmatrix vmatrix Vmatrix
smallmatrix array`.

| Source | Rendered |
| --- | --- |
| `\begin{vmatrix} a & b \\ c & d \end{vmatrix}` | $`\begin{vmatrix} a & b \\ c & d \end{vmatrix}`$ |
| `\begin{Vmatrix} a & b \\ c & d \end{Vmatrix}` | $`\begin{Vmatrix} a & b \\ c & d \end{Vmatrix}`$ |
| `\begin{smallmatrix} a & b \\ c & d \end{smallmatrix}` | $`\begin{smallmatrix} a & b \\ c & d \end{smallmatrix}`$ |

**Augmented matrix.** The AsciiMath reference defines `[[a,b,|,c],[d,e,|,f]]` with a vertical rule. MathMark
currently renders that input as an extra bar column instead. Use an `array` with the rule in its column
specification for TeX output:

| Source | Rendered |
| --- | --- |
| `\left[ \begin{array}{cc\|c} a & b & c \\ d & e & f \end{array} \right]` | $`\left[ \begin{array}{cc\|c} a & b & c \\ d & e & f \end{array} \right]`$ |

For a determinant use `\begin{vmatrix}` or `det`; `|(a,b),(c,d)|` is not a matrix.
The current Typst exporter discards `array` column alignment and rules. Its `Vmatrix` output also fails to
compile because it supplies a two-character delimiter (`"||"`). These forms are not portable exports.

## More matrix examples (LaTeX environments)

$$
\begin{pmatrix} a & b \\ c & d \end{pmatrix}
\begin{bmatrix} 1 & 0 \\ 0 & 1 \end{bmatrix}
\begin{Bmatrix} x & y \\ z & w \end{Bmatrix}
$$ {#eq-matrices}

$$
\begin{vmatrix} a & b \\ c & d \end{vmatrix} = ad - bc,
\qquad
\begin{Vmatrix} u \end{Vmatrix}
$$

$$
\begin{pmatrix}
  a_{11} & \cdots & a_{1n} \\
  \vdots & \ddots & \vdots \\
  a_{m1} & \cdots & a_{mn}
\end{pmatrix}
$$

Small inline matrix: $\left(\begin{smallmatrix} a & b \\ c & d \end{smallmatrix}\right)$

# Differential, exponential and imaginary symbols

Some scientific styles use upright `d`, `e` and `i`; many mathematical texts use italic letters. Hybrid supports
both conventions and does not infer whether a letter is a constant or a variable. Choose a style per document.

| Meaning | Italic (default) | Upright (LaTeX) | Rendered (italic) | Rendered (upright) |
| --- | --- | --- | --- | --- |
| differential | `dx` | `\mathrm{d}x` | $`dx`$ | $`\mathrm{d}x`$ |
| Euler's number | `e^(iπ)` | `\mathrm{e}^{\mathrm{i}\pi}` | $`e^(iπ)`$ | $`\mathrm{e}^{\mathrm{i}\pi}`$ |
| imaginary unit | `i^2 = -1` | `\mathrm{i}` | $`i^2 = -1`$ | $`\mathrm{i}`$ |
| partial derivative | `del` | `\partial`, `∂` | $`del`$ | $`\partial`$  $`∂`$ |
| gradient | `grad` | `\nabla`, `∇` | $`grad`$ | $`\nabla`$  $`∇`$ |
| reduced Planck constant | — | `\hbar`, `ℏ` | — | $`\hbar`$  $`ℏ`$ |

The Unicode letters `ⅆ ⅇ ⅈ ⅉ` are accepted but **pass through as raw characters**; their look and availability
depend on the renderer and font. For portable upright letters use `\mathrm{…}`. `op"d"` is an operator,
with operator spacing, so it is not an exact replacement for an upright differential.

**Derivatives.** Write each side of the fraction as one run; a space or an operator ends it:

| Source | Rendered |
| --- | --- |
| `dy/dx` | $`dy/dx`$ |
| `d²y/dx²` | $`d²y/dx²`$ |
| `d/dx f(x)` | $`d/dx f(x)`$ |
| `∂f/∂x` | $`∂f/∂x`$ |
| `∂²f/∂x²` | $`∂²f/∂x²`$ |
| `(df)/(dx)` | $`(df)/(dx)`$ |
| `(del f)/(del x)` | $`(del f)/(del x)`$ |
| `\frac{\partial^2 f}{\partial x^2}` | $`\frac{\partial^2 f}{\partial x^2}`$ |
| `f'(x), f''(x)` | $`f'(x), f''(x)`$ |
| `f^((n))(x)` | $`f^((n))(x)`$ |
| `ẏ, ÿ` | $`ẏ, ÿ`$ |

`d/dx f(x)` is the operator `d/dx` applied to `f(x)`, because the space ends the denominator.
For the nth derivative, `f^((n))(x)` retains the parenthesised superscript. `f^(n)(x)` prints a bare exponent
`n` and can be read as a power. One bracket level is consumed by script grouping.

**Nabla operators and physics:**

| Source | Rendered |
| --- | --- |
| `∇f, ∇ · F, ∇ × F, ∇² f` | $`∇f, ∇ · F, ∇ × F, ∇² f`$ |
| `iℏ (∂ψ)/(∂t) = -ℏ²/(2m) ∇² ψ + V ψ` | $`iℏ (∂ψ)/(∂t) = -ℏ²/(2m) ∇² ψ + V ψ`$ |
| `\mathrm{e}^{\mathrm{i}\pi} + 1 = 0` | $`\mathrm{e}^{\mathrm{i}\pi} + 1 = 0`$ |

## More examples (LaTeX spelling)

- Differentials: $\mathrm{d}x\ \partial_x\ \mathrm{d}^2 y\ \nabla f\ \Delta u$
- Exponential: $\mathrm{e}^{\mathrm{i}\pi} + 1 = 0$
- Imaginary unit: $z = a + b\,\mathrm{i}$, with $\mathrm{i}^2 = -1$ and $\Re z,\ \Im z$

# Use of blank space

Outside literal arguments, spaces and line breaks do not add visible space. They can separate tokens that would
otherwise match a number or a reserved name: `sin x` and `sinx` are the function, while `s i n x` is a sequence of
variables.
Line breaks alone do not create equation rows; use an alignment construct.

| Source | Rendered |
| --- | --- |
| `a b` | $`a b`$ |
| `ab` | $`ab`$ |
| `a_1 a_2` | $`a_1 a_2`$ |
| `a quad b` | $`a quad b`$ |

- `ab` is two variables `a b`. Reserved names take precedence: `sin`, `in`, `or` and `oo` are not products
  of their letters. Insert spaces when separate letters are intended.
- For a multi-letter name quote it or use an operator: `"rate"`, `op"rate"`, `\mathrm{rate}`.
- Inside `"…"` spaces **do** count: `"is positive"`.
- Explicit spacing commands are in [Space characters](#space-characters).

# Stretchy characters

## Overbraces and underbraces

AsciiMath's `ubrace` and `obrace` (long forms `underbrace`, `overbrace`) and the LaTeX commands are
equivalent. The label goes in the opposite script: below an underbrace, above an overbrace.

| Source | Rendered |
| --- | --- |
| `ubrace(1+2+3+4)_("4 terms")` | $`ubrace(1+2+3+4)_("4 terms")`$ |
| `obrace(1+2+3+4)^("4 terms")` | $`obrace(1+2+3+4)^("4 terms")`$ |
| `\underbrace{a_1 + ... + a_n}_{n " terms"}` | $`\underbrace{a_1 + ... + a_n}_{n " terms"}`$ |
| `\overbrace{a+b}^{c}` | $`\overbrace{a+b}^{c}`$ |

In Typst the label becomes the second argument: `underbrace(1 + 2, "n")`.

## Other stretching elements

| Element | AsciiMath / hybrid input | LaTeX | Rendered |
| --- | --- | --- | --- |
| auto-sized brackets | `(a/b)` | `\left( … \right)` | $`(a/b)`$ |
| arrow with labels | `-->[f][g]` | `\xrightarrow[g]{f}` | $`-->[f][g]`$ |
| wide hat | `arc(AB)` | `\widehat{AB}` | $`arc(AB)`$ |
| bar / underline | `bar(AB)`, `ul(AB)` | `\overline{AB}`, `\underline{AB}` | $`bar(AB)`$  $`ul(AB)`$ |
| arrow over letters | `\overrightarrow{AB}` | `\overrightarrow{AB}` | $`\overrightarrow{AB}`$ |
| stacked label | `overset(f)(->)` | `\overset{f}{\to}` | $`overset(f)(->)`$ |

| Source | Rendered |
| --- | --- |
| `x \xrightarrow[g]{f ∘ g} y` | $`x \xrightarrow[g]{f ∘ g} y`$ |
| `bar(x+y), ul(x+y)` | $`bar(x+y), ul(x+y)`$ |

## Top and Bottom Embellishments

- $\overbrace{a + b + c}^{3\text{ terms}}$ and $\underbrace{a + b + c}_{=\,s}$
- $\overline{AB}\ \underline{AB}\ \overset{\frown}{AB}\ \underset{\sim}{x}$

# Size overrides

Style switches apply to the following material through the current parsed group or argument.
For a local override use a command argument, for example `\boxed{\scriptstyle x} + y`; bare `{…}` would draw
visible braces in hybrid.

| Command | Effect |
| --- | --- |
| `\displaystyle` | display-size fractions and the operator's display limit placement |
| `\textstyle` | inline size |
| `\scriptstyle` | script size |
| `\scriptscriptstyle` | second-level script size |

| Source | Rendered |
| --- | --- |
| `\displaystyle ∑_(i=1)^n 1/i` | $`\displaystyle ∑_(i=1)^n 1/i`$ |
| `\textstyle ∫_a^b f` | $`\textstyle ∫_a^b f`$ |
| `\scriptstyle x` | $`\scriptstyle x`$ |

The current Typst exporter drops these style switches. Delimiter sizes are under
[Manual sizing](#manual-sizing).

# Math color

| Source | Rendered |
| --- | --- |
| `color(red)(x+y)` | $`color(red)(x+y)`$ |
| `\textcolor{red}{x+y}` | $`\textcolor{red}{x+y}`$ |
| `color(blue)(x) + color(green)(y)` | $`color(blue)(x) + color(green)(y)`$ |
| `\colorbox{yellow}{x}` | $`\colorbox{yellow}{x}`$ |
| `\fcolorbox{red}{yellow}{x}` | $`\fcolorbox{red}{yellow}{x}`$ |
| `\boxed{\textcolor{red}{E} = mc^2}` | $`\boxed{\textcolor{red}{E} = mc^2}`$ |
| `box(E=mc^2)` | $`box(E=mc^2)`$ |
| `cancel(x)` | $`cancel(x)`$ |

- Prefer named colours supported by the target renderer, such as `red`, `blue` and `green`. The Typst exporter
  accepts `#rrggbb` and substitutes a fallback for unknown names, but `\textcolor{#ff8800}{x}` is not portable
  LaTeX: `xcolor` normally needs a colour model such as `\textcolor[HTML]{FF8800}{x}`. That optional-model
  syntax is outside this hybrid command subset; use the explicit LaTeX dialect or an opaque fragment if needed.
- In TeX, `\colorbox` and `\fcolorbox` use text-mode content. The hybrid AST treats their content as math,
  so general mathematical arguments are not portable through these commands. Prefer `\boxed` for math frames.
- `\boxed` and `box(…)` draw a frame; `cancel`, `\bcancel` and `\xcancel` strike through.

## Colour in LaTeX spelling

- Text colour: $\color{red}{x^2} + \color{blue}{y^2} = \color{green}{r^2}$
- Named: $\textcolor{orange}{\alpha}\ \textcolor{purple}{\beta}\ \textcolor{teal}{\gamma}$
- Hex: $\textcolor{#cc3300}{\mathbb{R}}\ \textcolor{#0066cc}{\mathbb{C}}$
- Background: $\colorbox{yellow}{highlighted}\ \fcolorbox{red}{pink}{boxed}$

$$
\textcolor{crimson}{E} = \textcolor{royalblue}{m}\,\textcolor{seagreen}{c^2}
$$ {#eq-colour}

$$
\begin{aligned}
\color{red}{a} + \color{blue}{b} &= \color{purple}{c} \\
\color{red}{a} &= \color{purple}{c} - \color{blue}{b}
\end{aligned}
$$

## Boxed Formulas and Enclosures

$$
\boxed{E = mc^2}
$$

- Cancel: $\cancel{x}\ \bcancel{y}\ \xcancel{z}\ \frac{\cancel{a}\,b}{\cancel{a}\,c}$
- Framed: $\fbox{x + y}$, $\boxed{\frac{a}{b}}$
- Enclosed: $\enclose{circle}{n}\ \enclose{box}{m}\ \enclose{updiagonalstrike}{k}$

# Limits and caveats

Current language boundaries and exporter limitations:

| Topic | Behaviour |
| --- | --- |
| `Re`, `Im` without a backslash | Stay variables (`Re` is the Reynolds number). Write `\Re`, `\Im`, `ℜ`, `ℑ`. |
| `sup`, `sub`, `in`, `or`, `and`, `if` | AsciiMath words with their AsciiMath meaning (`sup` is `⊃`, not supremum); write `\sup` for the supremum. |
| `{ … }` | AsciiMath's visible braces, so TeX's grouping braces around `\over` print as `{ }`. |
| `n choose k` | Not a word; write `binom(n,k)` or `n \choose k`. |
| `\hline`, `\tag`, style switches such as `\displaystyle` | Preserved for TeX-based renderers, dropped by the current Typst exporter. |
| `\hphantom`, `\vphantom` | Both hide the whole expression in Typst. |
| `\smash`, `\mathstrut` | Approximate smash and dropped strut in the current Typst exporter. |
| `array`, `smallmatrix`, `cases` variants | Typst loses column specifications and rules, small-matrix sizing and some variant-specific layout. |
| `Vmatrix` | Recognised, but its current Typst output does not compile. Use a different form for Typst export. |
| `\textcolor` and colour boxes | Named colours are the portable subset; optional colour models and general math inside text-mode colour boxes need explicit LaTeX. |
| `\hspace{…}` | Only a number and one of `em ex pt mm cm in` reaches Typst; anything else becomes `0pt`. |
| Unicode minus `−` | Passes through unchanged. Type the ASCII `-`. |
| Unicode outside the mapping rules (for example `⊊ ⇝ ↣ ⟦ ⟧ ★ ♠ ⅆ`) | Passes through unchanged. A renderer needs an appropriate font and Unicode support; successful parsing does not guarantee a glyph or valid TeX. |
| `\oiint`, `\lcm` | Emitted as written; not every renderer defines them (MathJax needs an extension for `\oiint`). |
| Unknown `\command` | A diagnostic, with the command passed through to LaTeX unchanged. Use `\latex{…}` to say it is intentional. |

Unknown-command recovery and opaque fragments are represented as visible unsupported-LaTeX text in Typst.
`interpret_hybrid` returns the AST, both translations, `diagnostics`, `diagnostic_details` and
`conversion_status`. The value `supported` means that no diagnostic was reported; it is not a compiler check,
an equivalence check or a guarantee of exact visual output.

Required arguments, mismatched environments, conflicting scripts and recovery failures can produce diagnostics.
Some malformed or unintended expressions still parse without one (`x^-1`, `sin^2 x/x`), so check grouping as well.
Inputs are limited to 100,000 characters, 10,000 tokens and 64 nested structural groups.

---

# Reference compatibility

The intended authoring order is **AsciiMath first, Unicode for readable aliases, LaTeX for additional structure
or explicit options**. Existing gaps are implementation limitations, not reasons to invent a second grouping
rule. This document records the behaviour authors can use today; it does not silently redefine a source syntax.

| Reference feature | Current MathMark behaviour and authoring guidance |
| --- | --- |
| AsciiMath aliases | The full reference symbol table is not implemented. For example, bare `varepsilon` and `overarc` do not have their reference meaning. Use the supported forms documented here. |
| AsciiMath fractions | The reference fractions one scripted expression on each side (`abc/d` is `ab` times `c/d`). Hybrid fractions the whole run written without spaces or operators (`abc/d`, `dy/dx`, `1/2π`), so `dy/dx` needs no special case. Pure AsciiMath sources that relied on the one-operand rule, such as `a(b+c)/d`, read differently here; add a space (`a (b+c)/d`). |
| AsciiMath signed scripts | Some reference implementations accept `sin^-1(x)`. MathMark needs `sin^(-1)(x)`. |
| Augmented matrices | The reference bar becomes an extra column here. An explicit LaTeX `array` provides the TeX rule; Typst currently drops it. |
| AsciiMath script order | The main reference specifies subscript before superscript. Hybrid accepts either order when there is one of each; repeated scripts need explicit nesting. |
| Hybrid bare calls | `binom`, `box`, `cfrac`, `pre`, `align`, `mat`, `cases` and `op"…"` are dialect conveniences. `color` and `cancel` already appear in the main AsciiMath reference. |
| LaTeX grouping | Standalone braces are visible AsciiMath braces; command arguments and script arguments consume braces as grouping. Do not paste arbitrary TeX and assume its scope is unchanged. |
| LaTeX capabilities | This is a registered command/environment subset, not a macro processor. Package loading, arbitrary macros, optional arguments and document-level environments are not generally available inside hybrid. |
| UnicodeMath | Unicode aliases, scripts and supported accents are accepted. UnicodeMath operand boundaries, space semantics, matrix markers and other structural syntax are not imported. Hybrid's run rule resembles UnicodeMath for `abc/d`, but it ends a run at a space or operator by its own rules and does not follow UnicodeMath's other operand boundaries. |
| Plurimath | Its catalogues help compare meanings and identify possible future additions. They describe Plurimath's own supported languages, not MathMark's supported set. |
| Strict superset claim | Hybrid is **not** a strict superset of AsciiMath: fractions take whole runs, so some AsciiMath sources change meaning (see the fractions row). Unsupported aliases and differences in layout also prevent claiming complete reference compatibility, and new reserved calls change how some formerly literal letter sequences parse. |

---

# References

Use the main AsciiMath reference for baseline forms, the LaTeX guides for command semantics, and Unicode TN28
for UnicodeMath comparison. Tutorials and other implementations provide examples; they do not override the
documented MathMark dialect.

| Source | Used for |
| --- | --- |
| [AsciiMath syntax and grammar](https://asciimath.org/) | Baseline symbols, grouping, matrices, functions, accents, colour and cancellation. |
| [Overleaf: Greek letters and symbols](https://www.overleaf.com/learn/latex/List_of_Greek_letters_and_math_symbols) | LaTeX symbol names and Greek variants. |
| [Overleaf: brackets and parentheses](https://www.overleaf.com/learn/latex/Brackets_and_Parentheses) | Delimiter pairing, invisible sides and sizing. |
| [Overleaf: scripts](https://www.overleaf.com/learn/latex/Subscripts_and_superscripts) | Script grouping and limit placement. |
| [Overleaf: fractions and binomials](https://www.overleaf.com/learn/latex/Fractions_and_Binomials) | Fraction and binomial commands and style variants. |
| [Overleaf: alignment](https://www.overleaf.com/learn/latex/Aligning_equations_with_amsmath) | Alignment points, row breaks and environment scope. |
| [Overleaf: operators](https://www.overleaf.com/learn/latex/Operators) | Upright function names and custom operators. |
| [Overleaf: integrals, sums and limits](https://www.overleaf.com/learn/latex/Integrals%2C_sums_and_limits) | Calculus notation; direct page retrieval redirected repeatedly, so its indexed content was used. |
| [Wikibooks: LaTeX mathematics](https://en.wikibooks.org/wiki/LaTeX/Mathematics) | Supplementary topic coverage and examples. |
| [LaTeX Math for Undergrads](https://tug.ctan.org/info/undergradmath/undergradmath.pdf) | Compact notation and layout checklist. |
| [AMS Short Math Guide, version 2.0](https://tug.ctan.org/info/short-math-guide/short-math-guide.pdf) | Command semantics, math classes, fractions, fonts and spacing. |
| [Unicode TN28 landing page](https://www.unicode.org/notes/tn28/) and [UnicodeMath 3.3](https://www.unicode.org/notes/tn28/UTN28-PlainTextMath-v3.3.pdf) | Comparison of linear notation, scripts, Unicode alphabets and operand boundaries. |
| [Plurimath usage](https://www.plurimath.org/usage/), [functions](https://www.plurimath.org/functions/) and [symbols](https://www.plurimath.org/symbols/) | Cross-language comparisons; broader support is not assumed here. |
| [James Gray's ASCIIMath tutorial](https://www.wjagray.co.uk/maths/ASCIIMathTutorial.html) | Readable authoring examples and grouping practice. |
| [Peter Jipsen's ASCIIMathJax reference](https://math.chapman.edu/~jipsen/asciimathjax/asciimathjax.pdf) | Historical dialect comparison, including derivative and signed-script differences. |
| [xyzEditor AsciiMath guide](https://xyzeditor.com/guides/asciimath) | Authoring and Markdown-fence examples; host-specific features are not assumed. |
| [IMathAS AsciiMath reference](https://www.imathas.com/imathas/docs/asciimathref.html) | Additional cross-check of common forms and dialect variation. |

# Examples

Complete formulas in context. The first group is prose with labelled equations and cross-references; the
second shows the same formulas in LaTeX, AsciiMath and hybrid; the last is a reference corpus checked by
`tests/test_math_equations.py`, which compares each hybrid expression with its expected LaTeX.

## Common Mathematics and Physics Equations

These formulas show everyday mathematical and physical notation in context. Each display has a
label for cross-references, such as [[#eq-pythagoras]] and [[#eq-newton-second-law]].
AsciiMath, Unicode symbols and LaTeX commands can express the same ideas; parentheses make the
scope of fractions, roots and exponents explicit.

### Algebra and Geometry

**Pythagorean theorem.** For a right triangle, with legs a and b and hypotenuse c:

$$
a² + b² = c²
$$ {#eq-pythagoras}

**Quadratic formula.** The roots of a quadratic polynomial, with a nonzero leading coefficient:

$$
\begin{aligned}
ax^2 + bx + c &= 0 \\
x &= \frac{-b \pm \sqrt{b^2 - 4ac}}{2a}, \qquad a \ne 0
\end{aligned}
$$ {#eq-quadratic-roots}

**Euler's identity.** Here i is the imaginary unit:

$$
e^(i pi) + 1 = 0
$$ {#eq-euler-identity}

### Calculus and Differential Equations

**Power rule.** For a positive integer n:

$$
\frac{\mathrm{d}}{\mathrm{d}x} x^n = n x^{n-1}
$$ {#eq-power-rule}

**Fundamental theorem of calculus.** If f is continuous on the interval from a to b and F is an
antiderivative of f:

$$
\int_a^b f(x)\,\mathrm{d}x = F(b) - F(a)
$$ {#eq-fundamental-calculus}

**Exponential growth or decay.** For a constant rate k and initial value y at time zero:

$$
\frac{\mathrm{d}y}{\mathrm{d}t} = ky, \qquad y(t) = y_0 e^{kt}
$$ {#eq-exponential-growth}

### Probability and Statistics

**Bayes' theorem.** For events A and B with nonzero probability of B:

$$
P(A \mid B) = \frac{P(B \mid A)P(A)}{P(B)}
$$ {#eq-bayes}

**Normal distribution.** The probability density with mean mu and positive standard deviation sigma:

$$
f(x) = \frac{1}{\sigma\sqrt{2\pi}}\exp\left(-\frac{(x-\mu)^2}{2\sigma^2}\right)
$$ {#eq-normal-density}

### Classical Mechanics

**Newton's second law.** In an inertial frame, for constant mass m, the net force equals mass times
acceleration:

$$
\sum_i \vec{F}_i = m\vec{a}
$$ {#eq-newton-second-law}

**Kinetic energy.** For nonrelativistic motion at speed v:

$$
K = \frac{1}{2}mv^2
$$ {#eq-kinetic-energy}

**Universal gravitation.** The magnitude of the gravitational force between two point masses a
distance r apart, with gravitational constant G:

$$
F = G\frac{m_1m_2}{r^2}
$$ {#eq-gravitation}

**Simple harmonic motion.** A mass m on an ideal spring of stiffness k, with displacement x from
equilibrium and angular frequency omega:

$$
\begin{aligned}
m\frac{\mathrm{d}^2x}{\mathrm{d}t^2} + kx &= 0 \\
\omega &= \sqrt{\frac{k}{m}} \\
x(t) &= A\cos(\omega t + \phi)
\end{aligned}
$$ {#eq-harmonic-motion}

### Waves and Electromagnetism

**Wave speed.** Frequency f times wavelength lambda:

$$
v = f λ
$$ {#eq-wave-speed}

**Ohm's law.** For an ohmic resistor with resistance R, voltage V and current I:

$$
V = IR
$$ {#eq-ohm}

**Maxwell's equations in vacuum, with charge and current sources (SI units).** E and B are the
fields, rho is charge density, J is current density, and epsilon-zero and mu-zero are the vacuum
permittivity and permeability:

$$
\begin{aligned}
\nabla \cdot \vec{E} &= \frac{\rho}{\varepsilon_0} \\
\nabla \cdot \vec{B} &= 0 \\
\nabla \times \vec{E} &= -\frac{\partial\vec{B}}{\partial t} \\
\nabla \times \vec{B} &= \mu_0\vec{J} + \mu_0\varepsilon_0\frac{\partial\vec{E}}{\partial t}
\end{aligned}
$$ {#eq-maxwell}

### Thermodynamics and Modern Physics

**Ideal gas law.** For n moles at absolute temperature T, with universal gas constant R:

$$
pV = nRT
$$ {#eq-ideal-gas}

**First law of thermodynamics.** The change in internal energy equals heat added to the system
minus work done by the system:

$$
ΔU = Q - W
$$ {#eq-first-law}

**Rest energy.** For rest mass m and vacuum speed of light c:

$$
E_0 = mc^2
$$ {#eq-rest-energy}

**Photon energy.** With Planck's constant h, frequency nu and vacuum wavelength lambda:

$$
E = h\nu = \frac{hc}{\lambda}
$$ {#eq-photon-energy}

**Time-dependent Schrödinger equation.** For a nonrelativistic particle of mass m in a scalar
potential V, with wavefunction psi and reduced Planck constant h-bar:

$$
i\hbar\frac{\partial\psi}{\partial t} = -\frac{\hbar^2}{2m}\nabla^2\psi + V\psi
$$ {#eq-schrodinger}

## The same formulas, three ways

| Formula | LaTeX | AsciiMath | Hybrid (recommended) | Rendered |
| --- | --- | --- | --- | --- |
| sum of integers | `\sum_{i=1}^{n} i = \frac{n(n+1)}{2}` | `sum_(i=1)^n i = (n(n+1))/2` | `∑_(i=1)^n i = (n(n+1))/2` | $`∑_(i=1)^n i = (n(n+1))/2`$ |
| Gaussian integral | `\int_{-\infty}^{\infty} e^{-x^2}\,dx = \sqrt{\pi}` | `int_(-oo)^oo e^(-x^2) dx = sqrt(pi)` | `∫_(-∞)^∞ e^(-x²) dx = √π` | $`∫_(-∞)^∞ e^(-x²) dx = √π`$ |
| quadratic formula | `x = \frac{-b \pm \sqrt{b^2-4ac}}{2a}` | `x = (-b +- sqrt(b^2-4ac))/(2a)` | `x = (-b ± √(b²-4ac))/(2a)` | $`x = (-b ± √(b²-4ac))/(2a)`$ |
| Euler identity | `e^{i\pi}+1=0` | `e^(i pi) + 1 = 0` | `e^(iπ) + 1 = 0` | $`e^(iπ) + 1 = 0`$ |
| binomial | `\binom{n}{k} = \frac{n!}{k!(n-k)!}` | column layout `((n),(k))`; no dedicated binomial command | `\binom{n}{k} = (n!)/(k!(n-k)!)` | $`\binom{n}{k} = (n!)/(k!(n-k)!)`$ |
| limit | `\lim_{x \to 0} \frac{\sin x}{x} = 1` | `lim_(x->0) (sin x)/x = 1` | `lim_(x→0) (sin x)/x = 1` | $`lim_(x→0) (sin x)/x = 1`$ |
| sets | `\mathbb{R}^n \to \mathbb{R}^m` | `RR^n -> RR^m` | `ℝⁿ → ℝᵐ` | $`ℝⁿ → ℝᵐ`$ |
| aligned | `\begin{aligned} a &= b \\ c &= d \end{aligned}` | matrix layout; no dedicated alignment environment | `\begin{aligned} a &= b \\ c &= d \end{aligned}` | $`\begin{aligned} a &= b \\ c &= d \end{aligned}`$ |
| Faraday | `\nabla \times \mathbf{E} = -\frac{\partial \mathbf{B}}{\partial t}` | `grad xx bb(E) = -(del bb(B))/(del t)` | `∇ × bb(E) = -(∂ bb(B))/(∂t)` | $`∇ × bb(E) = -(∂ bb(B))/(∂t)`$ |

Larger formulas:

| Source | Rendered |
| --- | --- |
| `f(x) = {(x^2, "if" x >= 0), (-x, "otherwise"):}` | $`f(x) = {(x^2, "if" x >= 0), (-x, "otherwise"):}`$ |
| `∮_C F · dr = ∬_S (∇ × F) · dS` | $`∮_C F · dr = ∬_S (∇ × F) · dS`$ |
| `iℏ (∂ψ)/(∂t) = -ℏ²/(2m) ∇² ψ + V ψ` | $`iℏ (∂ψ)/(∂t) = -ℏ²/(2m) ∇² ψ + V ψ`$ |
| `(f ∗ g)(t) = ∫_(-∞)^∞ f(τ) g(t - τ) dτ` | $`(f ∗ g)(t) = ∫_(-∞)^∞ f(τ) g(t - τ) dτ`$ |
| `\mathcal{F}(ω) = ∫_(-∞)^∞ f(t) e^(-iωt) dt` | $`\mathcal{F}(ω) = ∫_(-∞)^∞ f(t) e^(-iωt) dt`$ |
| `A = [[a,b],[c,d]], det A = ad - bc` | $`A = [[a,b],[c,d]], det A = ad - bc`$ |
| `∀ ε > 0 ∃ δ > 0 : \|x - a\| < δ ⇒ \|f(x) - L\| < ε` | $`∀ ε > 0 ∃ δ > 0 : \|x - a\| < δ ⇒ \|f(x) - L\| < ε`$ |

---

## Equation Reference

A reference collection of mathematics and physics equations, written in the hybrid notation: AsciiMath grammar, Unicode symbols, and LaTeX commands where AsciiMath has no syntax. Every expression below is checked in `tests/test_math_equations.py`, which compares its LaTeX translation with the expected LaTeX source.

### 1. Mathematics

#### 1.1 Arithmetic and elementary algebra

| Name | Equation |
| --- | --- |
| Commutative law | $`a+b=b+a`$ |
| Associative law | $`(a+b)+c=a+(b+c)`$ |
| Distributive law | $`a(b+c)=ab+ac`$ |
| Division algorithm | $`a=bq+r, 0<=r<b`$ |
| Fundamental theorem of arithmetic | $`n=prod_(i=1)^k p_i^(a_i)`$ |
| Arithmetic progression | $`a_n=a_1+(n-1)d`$ |
| Arithmetic series | $`S_n=(n(a_1+a_n))/2`$ |
| Geometric progression | $`a_n=a_1 r^(n-1)`$ |
| Geometric series | $`S_n=a_1(1-r^n)/(1-r)`$ |
| Infinite geometric series | $`S=a_1/(1-r), abs(r)<1`$ |
| Linear equation | $`ax+b=0`$ |
| Quadratic equation | $`ax^2+bx+c=0`$ |
| Quadratic formula | $`x=(-b±sqrt(b^2-4ac))/(2a)`$ |
| Discriminant | $`Δ=b^2-4ac`$ |
| Viète's formulas | $`x_1+x_2=-b/a, x_1 x_2=c/a`$ |
| Square of a sum | $`(a+b)^2=a^2+2ab+b^2`$ |
| Difference of squares | $`a^2-b^2=(a-b)(a+b)`$ |
| Binomial theorem | $`(a+b)^n=sum_(k=0)^n binom(n,k) a^(n-k) b^k`$ |
| Exponential function | $`f(x)=a^x`$ |
| Logarithm definition | $`log_a x=y iff a^y=x`$ |
| Logarithm product rule | $`log(ab)=log a+log b`$ |
| Logarithm change of base | $`log_a x=(ln x)/(ln a)`$ |
| Fundamental theorem of algebra | $`P(z)=a_n prod_(k=1)^n(z-z_k)`$ |

#### 1.2 Geometry and trigonometry

| Name | Equation |
| --- | --- |
| Pythagorean theorem | $`a^2+b^2=c^2`$ |
| Triangle angle sum | $`α+β+γ=π`$ |
| Triangle area | $`A=(bh)/2`$ |
| Heron's formula | $`A=sqrt(s(s-a)(s-b)(s-c))`$ |
| Circle circumference | $`C=2 π r`$ |
| Circle area | $`A=π r^2`$ |
| Circular arc length | $`s=r θ`$ |
| Sphere surface area | $`A=4 π r^2`$ |
| Sphere volume | $`V=4/3 π r^3`$ |
| Cylinder volume | $`V=π r^2 h`$ |
| Cone volume | $`V=1/3 π r^2 h`$ |
| Polygon interior angle sum | $`S=(n-2)π`$ |
| Euler's polyhedron formula | $`V-E+F=2`$ |
| Sine definition | $`sin θ="opposite"/"hypotenuse"`$ |
| Cosine definition | $`cos θ="adjacent"/"hypotenuse"`$ |
| Tangent definition | $`tan θ=(sin θ)/(cos θ)`$ |
| Pythagorean identity | $`sin^2 θ+cos^2 θ=1`$ |
| Law of sines | $`a/(sin A)=b/(sin B)=c/(sin C)`$ |
| Law of cosines | $`c^2=a^2+b^2-2ab cos C`$ |
| Sine addition formula | $`sin(a+b)=sin a cos b+cos a sin b`$ |
| Cosine addition formula | $`cos(a+b)=cos a cos b-sin a sin b`$ |
| Sine double-angle formula | $`sin 2x=2 sin x cos x`$ |

#### 1.3 Analytic geometry and complex numbers

| Name | Equation |
| --- | --- |
| Distance formula | $`d=sqrt((x_2-x_1)^2+(y_2-y_1)^2)`$ |
| Midpoint formula | $`M=(P_1+P_2)/2`$ |
| Slope formula | $`m=(y_2-y_1)/(x_2-x_1)`$ |
| Straight line | $`y=mx+b`$ |
| General line equation | $`ax+by+c=0`$ |
| Plane equation | $`ax+by+cz+d=0`$ |
| Circle equation | $`(x-a)^2+(y-b)^2=r^2`$ |
| Parabola equation | $`y^2=4px`$ |
| Ellipse equation | $`x^2/a^2+y^2/b^2=1`$ |
| Hyperbola equation | $`x^2/a^2-y^2/b^2=1`$ |
| General conic equation | $`Ax^2+Bxy+Cy^2+Dx+Ey+F=0`$ |
| Imaginary unit | $`i^2=-1`$ |
| Complex number | $`z=a+bi`$ |
| Complex modulus | $`abs(z)=sqrt(a^2+b^2)`$ |
| Complex conjugate product | $`z bar(z)=abs(z)^2`$ |
| Polar representation | $`z=re^(i θ)`$ |
| De Moivre's theorem | $`(cos θ+i sin θ)^n=cos n θ+i sin n θ`$ |
| Euler's formula | $`e^(ix)=cos x+i sin x`$ |
| Euler's identity | $`e^(i π)+1=0`$ |

#### 1.4 Calculus and analysis

| Name | Equation |
| --- | --- |
| Limit notation | $`lim_(x->a) f(x)=L`$ |
| Euler's number | $`e=lim_(n->∞)(1+1/n)^n`$ |
| Fundamental trigonometric limit | $`lim_(x->0)(sin x)/x=1`$ |
| L'Hôpital's rule | $`lim_(x->a) (f(x))/(g(x))=lim_(x->a) (f'(x))/(g'(x))`$ |
| Infinite series | $`sum_(n=0)^∞ a_n`$ |
| Riemann zeta series | $`ζ(s)=sum_(n=1)^∞ 1/n^s`$ |
| Derivative definition | $`f'(x)=lim_(h->0)(f(x+h)-f(x))/h`$ |
| Power rule | $`d/(dx)x^n=nx^(n-1)`$ |
| Product rule | $`(fg)'=f'g+fg'`$ |
| Quotient rule | $`(f/g)'=(f'g-fg')/g^2`$ |
| Chain rule | $`(dy)/(dx)=(dy)/(du)(du)/(dx)`$ |
| Exponential derivative | $`d/(dx)e^x=e^x`$ |
| Logarithmic derivative | $`d/(dx)ln x=1/x`$ |
| Mean value theorem | $`f'(c)=(f(b)-f(a))/(b-a)`$ |
| Taylor series | $`f(x)=sum_(n=0)^∞ (f^((n))(a))/(n!)(x-a)^n`$ |
| Maclaurin series | $`f(x)=sum_(n=0)^∞ (f^((n))(0))/(n!)x^n`$ |
| Riemann integral | $`int_a^b f(x)dx=lim_(norm(P)->0) sum_i f(ξ_i)Δ x_i`$ |
| Fundamental theorem of calculus | $`int_a^b f(x)dx=F(b)-F(a)`$ |
| Integration by parts | $`int u dv=uv-int v du`$ |
| Integration by substitution | $`int f(g(x))g'(x)dx=int f(u)du`$ |
| Gaussian integral | $`int_(-∞)^∞ e^(-x^2)dx=sqrt(π)`$ |
| Arc length | $`L=int_a^b sqrt(1+[f'(x)]^2)dx`$ |
| Volume of revolution | $`V=π int_a^b [f(x)]^2 dx`$ |
| Gamma function | $`Γ(z)=int_0^∞ t^(z-1)e^(-t)dt`$ |
| Beta function | $`B(x,y)=(Γ(x)Γ(y))/(Γ(x+y))`$ |

#### 1.5 Multivariable and vector calculus

| Name | Equation |
| --- | --- |
| Total differential | $`df=sum_i (∂ f)/(∂ x_i)dx_i`$ |
| Gradient | $`∇ f=(∂_x f,∂_y f,∂_z f)`$ |
| Directional derivative | $`D_(bb u)f=∇ f*bb u`$ |
| Divergence | $`op"div" bb F=∇*bb F`$ |
| Curl | $`op"curl" bb F=∇ × bb F`$ |
| Laplacian | $`∇^2 f=f_(x x)+f_(y y)+f_(z z)`$ |
| Jacobian matrix | $`J_(ij)=(∂ f_i)/(∂ x_j)`$ |
| Hessian matrix | $`H_(ij)=(∂^2 f)/(∂ x_i ∂ x_j)`$ |
| Lagrange multipliers | $`∇ f=λ ∇ g`$ |
| Green's theorem | $`oint_C(P dx+Q dy)=int int_D(Q_x-P_y)dA`$ |
| Divergence theorem | $`\iiint_V ∇*bb F dV=\oiint_(∂ V) bb F*d bb S`$ |
| Stokes' theorem | $`int int_S(∇ × bb F)*d bb S=oint_(∂ S)bb F*d bb r`$ |
| Generalized Stokes' theorem | $`int_M d ω=int_(∂ M)ω`$ |

#### 1.6 Differential equations

| Name | Equation |
| --- | --- |
| General ODE | $`F(x,y,y',...,y^((n)))=0`$ |
| First-order linear ODE | $`y'+p(x)y=q(x)`$ |
| Exponential growth and decay | $`(dy)/(dt)=ky`$ |
| Logistic equation | $`(dy)/(dt)=ry(1-y/K)`$ |
| Harmonic oscillator | $`y''+ω^2 y=0`$ |
| State-space equation | $`dot(bb x)=A bb x+B bb u`$ |
| Euler–Lagrange equation | $`d/(dt) (∂ L)/(∂ dot q) - (∂ L)/(∂ q) = 0`$ |
| Laplace equation | $`∇^2 u=0`$ |
| Poisson equation | $`∇^2 u=f`$ |
| Heat equation | $`(∂ u)/(∂ t)=α ∇^2 u`$ |
| Wave equation | $`(∂^2 u)/(∂ t^2)=c^2 ∇^2 u`$ |
| Burgers' equation | $`u_t+u u_x=ν u_(x x)`$ |
| Navier–Stokes momentum equation | $`ρ(∂_t bb u+(bb u*∇)bb u)=-∇ p+μ ∇^2 bb u+bb f`$ |

#### 1.7 Integral transforms and analytical methods

| Name | Equation |
| --- | --- |
| Fourier series | $`f(x)=sum_(n=-∞)^∞ c_n e^(i n x)`$ |
| Fourier transform | $`F(ω)=int_(-∞)^∞ f(t)e^(-i ω t)dt`$ |
| Inverse Fourier transform | $`f(t)=1/(2π) int_(-∞)^∞ F(ω)e^(i ω t)d ω`$ |
| Laplace transform | $`F(s)=int_0^∞ f(t)e^(-st)dt`$ |
| Z-transform | $`X(z)=sum_(n=-∞)^∞ x[n]z^(-n)`$ |
| Convolution | $`(f**g)(t)=int_(-∞)^∞ f(τ)g(t-τ)d τ`$ |
| Convolution theorem | $`cc F(f**g)=cc F(f)cc F(g)`$ |
| Parseval's identity | $`int abs(f(t))^2 dt=1/(2π) int abs(F(ω))^2 d ω`$ |
| Green's function | $`cc L G(x,ξ)=δ(x-ξ)`$ |
| Sturm–Liouville equation | $`(py')'+(λ w-q)y=0`$ |

### 2. Linear Algebra

#### 2.1 Vectors and vector spaces

| Name | Equation |
| --- | --- |
| Linear combination | $`bb v=sum_i a_i bb v_i`$ |
| Linear independence | $`sum_i a_i bb v_i=0 ⇒ a_i=0 ∀ i`$ |
| Dot product | $`bb u*bb v=sum_i u_i v_i`$ |
| Geometric dot product | $`bb u*bb v=norm(bb u)norm(bb v)cos θ`$ |
| Euclidean norm | $`norm(bb v)=sqrt(bb v*bb v)`$ |
| Cross product magnitude | $`norm(bb u × bb v)=norm(bb u)norm(bb v)sin θ`$ |
| Orthogonal projection | $`op"proj"_(bb u)bb v=(bb v*bb u)/(bb u*bb u)bb u`$ |
| Cauchy–Schwarz inequality | $`abs(:u,v:)<=norm(u)norm(v)`$ |
| Triangle inequality | $`norm(u+v)<=norm(u)+norm(v)`$ |

#### 2.2 Matrices and linear systems

| Name | Equation |
| --- | --- |
| Linear system | $`A bb x=bb b`$ |
| Matrix multiplication | $`C_(ij)=sum_k A_(ik)B_(kj)`$ |
| Matrix inverse | $`A A^(-1)=I`$ |
| 2×2 determinant | $`det A=ad-bc`$ |
| Cramer's rule | $`x_i=(det(A_i))/(det A)`$ |
| Trace | $`op"tr" A=sum_i A_(ii)`$ |
| Orthogonal matrix | $`Q^T Q=I`$ |
| Rank–nullity theorem | $`dim V=op"rank" T+op"nullity" T`$ |
| Least-squares normal equation | $`A^T A hat(bb x)=A^T bb b`$ |
| Moore–Penrose solution | $`hat(bb x)=A^+ bb b`$ |

#### 2.3 Eigenvalues and matrix decompositions

| Name | Equation |
| --- | --- |
| Eigenvalue equation | $`A bb v=λ bb v`$ |
| Characteristic equation | $`det(A-λ I)=0`$ |
| Cayley–Hamilton theorem | $`p_A(A)=0`$ |
| Matrix diagonalization | $`A=PDP^(-1)`$ |
| Spectral decomposition | $`A=Q Λ Q^T`$ |
| LU decomposition | $`A=LU`$ |
| QR decomposition | $`A=QR`$ |
| Cholesky decomposition | $`A=LL^T`$ |
| Singular value decomposition | $`A=U Σ V^T`$ |
| Jordan normal form | $`A=PJP^(-1)`$ |
| Matrix exponential | $`e^A=sum_(n=0)^∞ A^n/(n!)`$ |

### 3. Probability and Statistics

#### 3.1 Combinatorics

| Name | Equation |
| --- | --- |
| Factorial | $`n! = prod_(k=1)^n k`$ |
| Partial permutations | $`P(n,r)=(n!)/((n-r)!)`$ |
| Combinations | $`binom(n,r) = (n!)/(r!(n-r)!)`$ |
| Pascal's identity | $`binom(n,k) = binom(n-1,k-1) + binom(n-1,k)`$ |
| Inclusion–exclusion principle | $`abs(A ∪ B)=abs(A)+abs(B)-abs(A ∩ B)`$ |
| Stirling's approximation | $`n!~sqrt(2π n)(n/e)^n`$ |
| Catalan numbers | $`C_n = 1/(n+1) binom(2n,n)`$ |

#### 3.2 Probability theory

| Name | Equation |
| --- | --- |
| Classical probability | $`P(A)=abs(A)/abs(Ω)`$ |
| Complement rule | $`P(A^c)=1-P(A)`$ |
| Addition rule | $`P(A ∪ B)=P(A)+P(B)-P(A ∩ B)`$ |
| Conditional probability | $`P(A ∣ B) = (P(A ∩ B))/(P(B))`$ |
| Independent events | $`P(A ∩ B)=P(A)P(B)`$ |
| Total probability theorem | $`P(A)=sum_i P(A∣B_i)P(B_i)`$ |
| Bayes' theorem | $`P(A ∣ B) = (P(B ∣ A) P(A))/(P(B))`$ |
| Discrete expected value | $`E[X]=sum_x xp(x)`$ |
| Continuous expected value | $`E[X]=int_(-∞)^∞ xf(x)dx`$ |
| Variance | $`op"Var"(X)=E[X^2]-E[X]^2`$ |
| Covariance | $`op"Cov"(X,Y)=E[(X-μ_X)(Y-μ_Y)]`$ |
| Chebyshev's inequality | $`P(abs(X-μ)>=k σ)<=1/k^2`$ |

#### 3.3 Probability distributions

| Name | Equation |
| --- | --- |
| Bernoulli distribution | $`P(X=k)=p^k(1-p)^(1-k)`$ |
| Binomial distribution | $`P(X=k) = binom(n,k) p^k (1-p)^(n-k)`$ |
| Geometric distribution | $`P(X=k)=(1-p)^(k-1)p`$ |
| Poisson distribution | $`P(X=k)=(λ^k e^(-λ))/(k!)`$ |
| Uniform distribution | $`f(x)=1/(b-a)`$ |
| Exponential distribution | $`f(x)=λ e^(-λ x)`$ |
| Gaussian distribution | $`f(x)=1/(σ sqrt(2π))e^(-(x-μ)^2/(2σ^2))`$ |
| Gamma distribution | $`f(x) = (β^α)/(Γ(α)) x^(α-1) e^(-β x)`$ |
| Standard Cauchy distribution | $`f(x)=1/(π(1+x^2))`$ |

#### 3.4 Descriptive and inferential statistics

| Name | Equation |
| --- | --- |
| Arithmetic mean | $`bar x=1/n sum_i x_i`$ |
| Weighted mean | $`bar x=(sum_i w_i x_i)/(sum_i w_i)`$ |
| Geometric mean | $`G = (prod_i x_i)^(1/n)`$ |
| Harmonic mean | $`H = n/(sum_i 1/x_i)`$ |
| Sample variance | $`s^2=1/(n-1)sum_i(x_i-bar x)^2`$ |
| Standard deviation | $`s=sqrt(s^2)`$ |
| Standard score | $`z=(x-μ)/σ`$ |
| Standard error | $`SE=σ/sqrt(n)`$ |
| Pearson correlation | $`ρ_(X Y) = (op"Cov"(X,Y))/(σ_X σ_Y)`$ |
| Linear regression | $`hat y=β_0+β_1 x`$ |
| Coefficient of determination | $`R^2=1-(SS_(\mathrm{res}))/(SS_(\mathrm{tot}))`$ |
| Maximum likelihood estimation | $`hat θ = "arg" max_θ L(θ)`$ |
| Student's t-statistic | $`t = (bar x-μ_0)/(s/sqrt(n))`$ |
| Chi-square statistic | $`χ^2=sum_i (O_i-E_i)^2/E_i`$ |
| Weak law of large numbers | $`bar X_n -->[P] μ`$ |
| Central limit theorem | $`(sqrt(n)(bar X_n-μ))/σ -->[d] N(0,1)`$ |

### 4. Modern and Advanced Mathematics

#### 4.1 Number theory

| Name | Equation |
| --- | --- |
| Modular congruence | $`a ≡ b \pmod n`$ |
| Bézout's identity | $`ax+by=gcd(a,b)`$ |
| Euclidean algorithm | $`gcd(a,b)=gcd(b,a mod b)`$ |
| Fermat's little theorem | $`a^(p-1) ≡ 1 \pmod p`$ |
| Euler's theorem | $`a^(varphi(n)) ≡ 1 \pmod n`$ |
| Wilson's theorem | $`(p-1)! ≡ -1 \pmod p`$ |
| Fermat's last theorem | $`x^n+y^n!=z^n, n>2`$ |
| Euler product | $`ζ(s)=prod_(p "prime")(1-p^(-s))^(-1)`$ |
| Basel problem | $`sum_(n=1)^∞ 1/n^2=π^2/6`$ |
| Prime number theorem | $`π(x)~x/(ln x)`$ |
| Riemann hypothesis | $`ζ(s)=0, 0<\Re(s)<1 ⇒ \Re(s)=1/2`$ |
| Elliptic curve | $`y^2=x^3+ax+b`$ |

#### 4.2 Abstract algebra

| Name | Equation |
| --- | --- |
| Group associativity | $`(ab)c=a(bc)`$ |
| Identity element | $`ae=ea=a`$ |
| Inverse element | $`aa^(-1)=e`$ |
| Group homomorphism | $`varphi(ab)=varphi(a)varphi(b)`$ |
| Lagrange's theorem | $`abs(G)=[G:H]abs(H)`$ |
| Orbit–stabilizer theorem | $`abs(G*x)=abs(G)/abs(G_x)`$ |
| First isomorphism theorem | $`G/(\ker varphi) ≅ op"im" varphi`$ |
| Class equation | $`abs(G)=abs(Z(G))+sum_i[G:C_G(x_i)]`$ |
| Lie bracket | $`[X,Y]=XY-YX`$ |
| Jacobi identity | $`[X,[Y,Z]]+[Y,[Z,X]]+[Z,[X,Y]]=0`$ |
| Clifford algebra relation | $`uv+vu=2(:u,v:)`$ |

#### 4.3 Set theory and mathematical logic

| Name | Equation |
| --- | --- |
| De Morgan's law | $`(A ∪ B)^c=A^c ∩ B^c`$ |
| De Morgan's law | $`not(P \land Q) ≡ not P \lor not Q`$ |
| Logical implication | $`(P ⇒ Q) ≡ (not P \lor Q)`$ |
| Power set cardinality | $`abs(cc P(A))=2^(abs(A))`$ |
| Cantor's theorem | $`abs(A)<abs(cc P(A))`$ |
| Cantor–Bernstein theorem | $`abs(A) <= abs(B) \land abs(B) <= abs(A) => abs(A) = abs(B)`$ |
| Continuum hypothesis | $`2^(aleph_0)=aleph_1`$ |
| Quantifier negation | $`not ∀ x P(x)≡∃ x not P(x)`$ |

#### 4.4 Graph theory and discrete mathematics

| Name | Equation |
| --- | --- |
| Handshaking lemma | $`sum_(v in V)\deg(v)=2 abs(E)`$ |
| Complete graph edges | $`abs(E(K_n))=(n(n-1))/2`$ |
| Tree edge count | $`abs(E)=abs(V)-1`$ |
| Euler's planar graph formula | $`V-E+F=2`$ |
| Cayley's tree formula | $`T_n=n^(n-2)`$ |
| Fibonacci recurrence | $`F_n=F_(n-1)+F_(n-2)`$ |
| Binet's formula | $`F_n=(varphi^n-ψ^n)/sqrt(5)`$ |
| Graph Laplacian | $`L=D-A`$ |
| Bellman equation | $`V(s)=max_a[R(s,a)+γ sum_(s')P(s'∣s,a)V(s')]`$ |

#### 4.5 Complex analysis

| Name | Equation |
| --- | --- |
| Cauchy–Riemann equations | $`u_x=v_y, u_y=-v_x`$ |
| Cauchy's integral theorem | $`oint_C f(z)dz=0`$ |
| Cauchy's integral formula | $`f(a) = 1/(2π i) oint_C (f(z))/(z-a) dz`$ |
| Laurent series | $`f(z)=sum_(n=-∞)^∞ a_n(z-z_0)^n`$ |
| Residue theorem | $`oint_C f(z)dz=2π i sum_k op"Res"(f,z_k)`$ |
| Argument principle | $`1/(2π i) oint_C (f'(z))/(f(z)) dz = N-P`$ |
| Riemann zeta functional equation | $`ζ(s)=2^s π^(s-1)sin((π s)/2)Γ(1-s)ζ(1-s)`$ |

#### 4.6 Real and functional analysis

| Name | Equation |
| --- | --- |
| Hölder's inequality | $`norm(fg)_1<=norm(f)_p norm(g)_q`$ |
| Minkowski's inequality | $`norm(f+g)_p<=norm(f)_p+norm(g)_p`$ |
| Lp norm | $`norm(f)_p=(int abs(f)^p d μ)^(1/p)`$ |
| Monotone convergence theorem | $`int lim_n f_n d μ = lim_n int f_n d μ`$ |
| Dominated convergence theorem | $`lim_n int f_n d μ = int lim_n f_n d μ`$ |
| Radon–Nikodym derivative | $`ν(A)=int_A (d ν)/(d μ)d μ`$ |
| Banach fixed-point theorem | $`T(x^**)=x^**`$ |
| Riesz representation theorem | $`F(x)=(:x,y:)`$ |
| Operator eigenvalue equation | $`T ψ=λ ψ`$ |

#### 4.7 Differential geometry and tensor analysis

| Name | Equation |
| --- | --- |
| Metric tensor | $`ds^2=g_(ij)dx^i dx^j`$ |
| Vector coordinate transformation | $`v'^i=(∂ x'^i)/(∂ x^j)v^j`$ |
| Christoffel symbols | $`Γ_(jk)^i=1/2 g^(il)(∂_j g_(lk)+∂_k g_(lj)-∂_l g_(jk))`$ |
| Covariant derivative | $`∇_j v^i=∂_j v^i+Γ_(jk)^i v^k`$ |
| Geodesic equation | $`(d^2 x^i)/(ds^2)+Γ_(jk)^i (dx^j)/(ds) (dx^k)/(ds)=0`$ |
| Riemann curvature tensor | $`R^ρ{}_(σ μ ν) = ∂_μ Γ^ρ_(ν σ) - ∂_ν Γ^ρ_(μ σ) + Γ^ρ_(μ λ) Γ^λ_(ν σ) - Γ^ρ_(ν λ) Γ^λ_(μ σ)`$ |
| Ricci tensor | $`R_(μ ν) = R^λ{}_(μ λ ν)`$ |
| Scalar curvature | $`R=g^(μ ν)R_(μ ν)`$ |
| Gauss–Bonnet theorem | $`int_M K dA=2π χ(M)`$ |
| Ricci flow | $`(∂ g_(ij))/(∂ t)=-2R_(ij)`$ |

#### 4.8 Topology and algebraic topology

| Name | Equation |
| --- | --- |
| Euler characteristic | $`χ=sum_k(-1)^k c_k`$ |
| Euler characteristic of a surface | $`χ=2-2g`$ |
| Fundamental group of a circle | $`π_1(S^1)≅ℤ`$ |
| Boundary operator identity | $`∂^2=0`$ |
| Homology groups | $`H_n = (\ker ∂_n)/(op"im" ∂_(n+1))`$ |
| Exterior derivative identity | $`d^2=0`$ |
| De Rham cohomology | $`H_("dR")^k(M) = (\ker(d_k))/(op"im" d_(k-1))`$ |
| Euler–Poincaré formula | $`χ=sum_k(-1)^k β_k`$ |
| Poincaré duality | $`H^k(M)≅H_(n-k)(M)`$ |

#### 4.9 Dynamical systems and chaos theory

| Name | Equation |
| --- | --- |
| Continuous dynamical system | $`dot(bb x)=bb f(bb x)`$ |
| Discrete dynamical system | $`bb x_(n+1)=bb f(bb x_n)`$ |
| Fixed point | $`f(x^**)=x^**`$ |
| Logistic map | $`x_(n+1)=rx_n(1-x_n)`$ |
| Lyapunov exponent | $`λ=lim_(n->∞)1/n sum_(k=0)^(n-1)ln abs(f'(x_k))`$ |
| Mandelbrot iteration | $`z_(n+1)=z_n^2+c`$ |
| Self-similar fractal dimension | $`D = (ln N)/(ln(1/r))`$ |
| Lorenz system | $`{(dot x=σ(y-x)),(dot y=x(ρ-z)-y),(dot z=xy-β z):}`$ |

#### 4.10 Information theory

| Name | Equation |
| --- | --- |
| Information content | $`I(x)=-log_2 p(x)`$ |
| Shannon entropy | $`H(X)=-sum_i p_i log_2 p_i`$ |
| Joint entropy chain rule | $`H(X,Y)=H(X)+H(Y∣X)`$ |
| Mutual information | $`I(X;Y)=H(X)-H(X∣Y)`$ |
| Kullback–Leibler divergence | $`D_("KL")(P \Vert Q) = sum_x p(x) ln \frac{p(x)}{q(x)}`$ |
| Shannon–Hartley theorem | $`C=B log_2(1+S/N)`$ |

#### 4.11 Optimization and numerical analysis

| Name | Equation |
| --- | --- |
| General optimization problem | $`x^** = "arg" min_x f(x)`$ |
| Gradient descent | $`x_(n+1)=x_n-α ∇ f(x_n)`$ |
| Newton–Raphson method | $`x_(n+1) = x_n-(f(x_n))/(f'(x_n))`$ |
| Newton optimization method | $`x_(n+1)=x_n-H^(-1)∇ f(x_n)`$ |
| Euler numerical method | $`y_(n+1)=y_n+hf(t_n,y_n)`$ |
| Trapezoidal integration | $`int_a^b f(x)dx≈(b-a)/2 [f(a)+f(b)]`$ |
| Simpson's rule | $`int_a^b f(x)dx≈(b-a)/6 [f(a)+4f((a+b)/2)+f(b)]`$ |
| Complementary slackness (KKT) | $`λ_i g_i(x^**)=0`$ |

### 5. Physics

#### 5.1 Classical mechanics

| Name | Equation |
| --- | --- |
| Newton's second law | $`bb F=m bb a`$ |
| Newton's universal gravitation | $`F=G (m_1 m_2)/r^2`$ |
| Linear momentum | $`bb p=m bb v`$ |
| Conservation of energy | $`E_("total") = "constant"`$ |
| Kinetic energy | $`K=1/2 mv^2`$ |
| Hooke's law | $`F=-kx`$ |
| Euler–Lagrange equation | $`d/(dt) (∂ L)/(∂ dot q) - (∂ L)/(∂ q) = 0`$ |
| Hamilton's first equation | $`dot q_i=(∂ H)/(∂ p_i)`$ |
| Hamilton's second equation | $`dot p_i=-(∂ H)/(∂ q_i)`$ |

#### 5.2 Oscillations and waves

| Name | Equation |
| --- | --- |
| Wave speed relation | $`v=f λ`$ |
| Simple harmonic motion | $`x(t)=A cos(omega t+phi)`$ |
| Harmonic oscillator equation | $`ddot x+ω^2 x=0`$ |
| Wave equation | $`(∂^2 u)/(∂ t^2)=c^2 ∇^2 u`$ |
| Fourier transform | $`F(ω)=int_(-∞)^∞ f(t)e^(-i ω t)dt`$ |

#### 5.3 Electromagnetism

| Name | Equation |
| --- | --- |
| Coulomb's law | $`F=k (q_1 q_2)/r^2`$ |
| Electric field definition | $`bb E=(bb F)/q`$ |
| Ohm's law | $`V=IR`$ |
| Electrical power | $`P=VI`$ |
| Gauss's law | $`∇*bb E=ρ/epsi_0`$ |
| Gauss's law for magnetism | $`∇*bb B=0`$ |
| Faraday's law | $`∇ × bb E=-(∂ bb B)/(∂ t)`$ |
| Ampère–Maxwell law | $`∇ × bb B=μ_0 bb J+μ_0 epsi_0 (∂ bb E)/(∂ t)`$ |

#### 5.4 Thermodynamics and statistical mechanics

| Name | Equation |
| --- | --- |
| Ideal gas law | $`PV=nRT`$ |
| First law of thermodynamics | $`Δ U=Q-W`$ |
| Boltzmann entropy | $`S=k_B ln Ω`$ |

#### 5.5 Fluid mechanics

| Name | Equation |
| --- | --- |
| Continuity equation (incompressible flow) | $`A_1 v_1=A_2 v_2`$ |
| Bernoulli's equation | $`P+1/2 ρ v^2+ρ g h="constant"`$ |
| Navier–Stokes momentum equation | $`ρ((∂ bb v)/(∂ t)+(bb v*∇)bb v)=-∇ p+μ ∇^2 bb v+bb f`$ |

#### 5.6 Special and general relativity

| Name | Equation |
| --- | --- |
| Mass–energy equivalence | $`E=mc^2`$ |
| Lorentz factor | $`γ = 1/sqrt(1-v^2/c^2)`$ |
| Energy–momentum relation | $`E^2=p^2 c^2+m^2 c^4`$ |
| Einstein field equations | $`G_(μ ν)+Λ g_(μ ν)=(8π G)/c^4 T_(μ ν)`$ |

#### 5.7 Quantum mechanics

| Name | Equation |
| --- | --- |
| Planck–Einstein relation | $`E=hf`$ |
| De Broglie wavelength | $`λ=h/p`$ |
| Schrödinger equation | $`i \hbar (∂ ψ)/(∂ t) = hat H ψ`$ |
| Heisenberg uncertainty principle | $`Δ x Δ p >= (\hbar)/2`$ |
| Born rule (position density) | $`p(x)=abs(ψ(x))^2`$ |
| Dirac equation | $`(i γ^μ ∂_μ-m)ψ=0`$ |
| Einstein photoelectric equation | $`K_(max)=hf-phi`$ |
| Radioactive decay law | $`N(t)=N_0 e^(-λ t)`$ |
| Standard Model Lagrangian (symbolic) | $`cc L_("SM")`$ |
| Standard Model Lagrangian (schematic) | $`cc L_("SM") = cc L_("gauge") + cc L_("fermion") + cc L_("Higgs") + cc L_("Yukawa")`$ |

