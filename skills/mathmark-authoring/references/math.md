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
may treat parts of them as symbols (`index` becomes `in d e x`). Write `\text{index}` or `"index"`,
and `\operatorname{rank}` for operator names.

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
