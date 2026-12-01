# Math

MathMark reads math in the **hybrid** notation: AsciiMath grammar, plus LaTeX commands and Unicode
symbols where AsciiMath has no syntax. For anything beyond trivial formulas, write standard LaTeX
(`\frac`, `\sum`, `\begin{aligned}`); it is the most predictable.

## Delimiters

| Form | Use |
| --- | --- |
| `$ ... $` | inline math |
| `$$` on its own line, formula, `$$` on its own line | display math |
| `$$` ... `$$ {#eq-name}` | numbered display math with an id, referenced by `[[#eq-name]]` |

Inline rules (as in Pandoc): no space right after the opening `$` or right before the closing `$`,
and the closing `$` is not followed by a digit. So `costs $5 and $10` is text, `$x$` is math. Write
a literal dollar as `\$`. Display math must be its own block; `$$ x $$` in the middle of a sentence is
not a display equation.

<!-- check -->
````markdown
---
title: Energy and Motion
---

Mass-energy equivalence says that $E = mc^2$. The kinetic energy is

$$
E_k = \frac{1}{2} m v^2
$$ {#eq-kinetic}

and Equation [[#eq-kinetic]] gives the energy of a body with velocity $v$.
````

## Writing formulas

| Want | LaTeX (preferred) | AsciiMath |
| --- | --- | --- |
| fraction | `\frac{a}{b}` | `a/b`, `(a+b)/(c+d)` |
| power, index | `x^2`, `x_i`, `x_{i+1}` | `x^2`, `x_i`, `x_(i+1)` |
| root | `\sqrt{x}`, `\sqrt[3]{x}` | `sqrt(x)`, `root(3)(x)` |
| sum, integral | `\sum_{i=1}^{n} i`, `\int_0^1 f(x)\,dx` | `sum_(i=1)^n i`, `int_0^1 f(x) dx` |
| Greek | `\alpha \beta \Gamma` | `alpha beta Gamma` or `α β Γ` |
| relations | `\leq \geq \neq \approx \in` | `<= >= != ~~ in` or `≤ ≥ ≠ ≈ ∈` |
| sets | `\mathbb{R}`, `\mathbb{N}` | `RR`, `NN` or `ℝ`, `ℕ` |
| vectors, accents | `\vec{v}`, `\hat{x}`, `\bar{x}` | `vec(v)`, `hat(x)`, `bar(x)` |
| text inside math | `\text{if } x > 0` | `"if" x > 0` |
| upright letters | `\mathrm{d}x`, `\mathrm{e}^{i\pi}` | |
| binomial, boxed | `\binom{n}{k}`, `\boxed{E=mc^2}` | `binom(n,k)`, `box(E=mc^2)` |

**Words inside formulas must be quoted.** The AsciiMath reader splits unknown words into letters and
may treat parts of them as symbols (`index` becomes `in d e x`, `logic` becomes `log i c`). Write
`\text{index}` or `"index"`, and `\operatorname{rank}` for operator names.

## Fractions and function names in AsciiMath input

With AsciiMath-style input (set `math: hybrid` in the front matter, or use `` $`...`$ `` inline), `/` makes
a fraction from the **run** of symbols touching it: no spaces and no operators between them.

| Write | Reads as |
| --- | --- |
| `abc/d`, `dx/dy`, `1/2π` | `\frac{abc}{d}`, `\frac{dx}{dy}`, `\frac{1}{2π}` |
| `d^2y/dx^2`, `d²y/dx²` | `\frac{d^2y}{dx^2}` |
| `a+c/d` | `a + \frac{c}{d}`: an operator ends the run |
| `a c/d` | `a \frac{c}{d}`: a space ends the run |
| `(a+b)/(c+d)` | one fraction; the brackets disappear |
| `(dy)/(du)(du)/(dx)` | two fractions: a bracketed denominator ends at its bracket |

Function names need no space before their argument: `sinx`, `cosθ`, `logx`, `lnx` and `tgx` are
`\sin x`, `\cos θ`, `\log x`, `\ln x` and `\operatorname{tg} x`. A function takes **one** operand, and
the rest is not part of it:

| Write | Reads as |
| --- | --- |
| `sinx/x`, `sin^2x/x`, `sin²x/x` | `\frac{\sin x}{x}`, `\frac{\sin^2 x}{x}` |
| `sin(2π)/x` | `\frac{\sin (2π)}{x}`: use brackets when the argument has several parts |
| `sin2π/x` | `\sin 2 \frac{π}{x}`: the argument is only `2` |
| `sinx^2` | `\sin x^2`: write `sin^2 x` to square the function |

When in doubt, add brackets or write the fraction with `\frac{}{}`.

## Bold, upright and vector letters for the whole document

With `math: hybrid`, the front matter can say once how some letters are drawn, so formulas stay plain:

| Key | Draws the listed symbols | Example |
| --- | --- | --- |
| `math-bb` | bold | `math-bb: [F, v]`: `F` is `\mathbf{F}` |
| `math-bbb` | blackboard bold | `math-bbb: [N]`: `N` is `\mathbb{N}` |
| `math-rm` | upright (roman) | `math-rm: [d, e, i]`: `dx/dy` is `\frac{\mathrm{d} x}{\mathrm{d} y}` |
| `math-vec` | vectors | `math-vec: [r, a]`: `a` is `\vec{a}`; `math-vec-style: bold` gives `\mathbf{a}` |

Use a YAML list or `d e i`; an entry is one letter or ordinary symbol (`alpha`, `α` and `\alpha` are the same). Markup in
the formula wins and is not wrapped twice (`bb(d)`, `\mathrm{e}`, `vec(a)`), so `\mathit{i}` keeps one `i` an index.
Only hybrid math is styled, not `math: latex`. `mathmark check` reports a misspelt key (`math-bold`) or an entry that
is not a symbol (`sin`, `RR`).

<!-- check -->
````markdown
---
title: Newton's Second Law
math: hybrid
math-bb: [F]
math-rm: [d, e, i]
math-vec: [a, v]
---

The force is $F = m a$. The acceleration is $a = dv/dt$, and a phase is $e^(i omega t)$.
````

<!-- check -->
````markdown
---
title: Slopes and Waves
math: hybrid
---

The slope is $dy/dx$ and the sinc function is $sinx/x$. A sum ends the fraction, so $a+c/d$
means $a + c/d$ with only $c$ over $d$. The period of a wave is

$$
sin(2π)/x = sin^2x/x - cosθ
$$
````

## Multi-line formulas, matrices and cases

<!-- check -->
````markdown
---
title: Matrices and Systems
---

A system of equations:

$$
\begin{aligned}
x + y &= 3 \\
x - y &= 1
\end{aligned}
$$

Its coefficient matrix and a piecewise function:

$$
A = \begin{pmatrix} 1 & 1 \\ 1 & -1 \end{pmatrix}, \qquad
|x| = \begin{cases} x & \text{if } x \ge 0 \\ -x & \text{if } x < 0 \end{cases}
$$
````

Other environments that work: `bmatrix`, `vmatrix`, `gathered`, `cases`. AsciiMath shorthand also
works: `[[a,b],[c,d]]` is a 2x2 matrix.

## Numbering and references

A label after the closing `$$` numbers the equation and makes it referable: `$$ {#eq-id}` (or
`(eq-id)`). Refer with `[[#eq-id]]`, which renders as "Equation N". To number every display
equation set `number-equations: true` in the front matter. Labels are unique across the document.

## Unicode and notation tips

Unicode symbols are accepted: `∀ x ∈ ℝ, x² ≥ 0`, `∑`, `∫`, `√`, `α`. Superscript and subscript
digits become real scripts. Prefer LaTeX for long expressions and Unicode only for short inline
symbols.

## Do not use

`\href`, `\url`, `\class`, `\style`, `\cssId`, `\bbox`, `\require`, `\input`, `\write`: they are blocked
and reported as errors. Unknown commands render but are reported as warnings by `mathmark check`.
