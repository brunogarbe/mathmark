---
title: "Calculus as a Zoom Lens and an Accumulator"
subtitle: "A visual laboratory for derivatives, integrals and numerical error"
lang: en
abstract: >
  Approach a tangent with secants, recover a function from accumulated change,
  and compare analytic answers with a small numerical experiment. Every plotted
  curve comes from an explicit formula rather than an unexplained dataset.
---

# Start with a moving point

Let $f(x)=x^2$. A secant measures average change between two points; a derivative
is the limiting slope as those points approach. OpenStax develops this
[difference-quotient definition](https://openstax.org/books/calculus-volume-1/pages/3-1-defining-the-derivative)
[@derivative]. We will work out one example rather than memorize a rule.

At $x=1$, compare the point $(1,1)$ with $(1+h,(1+h)^2)$:

$$
\frac{f(1+h)-f(1)}{h}
=\frac{(1+h)^2-1}{h}=2+h,\qquad h\ne0.
$$ {#eq-secant}

The quotient tends to 2. Therefore the tangent line is $y=1+2(x-1)=2x-1$.
The point of taking a limit is that the original quotient is undefined at $h=0$.

```plot {#fig-secants}
type: function
expressions:
  - {expression: "x^2", label: curve}
  - {expression: "3*x-2", label: "secant h=1"}
  - {expression: "2.25*x-1.25", label: "secant h=0.25"}
  - {expression: "2*x-1", label: tangent, style: dashed}
domain: [0, 2]
range: [-1, 4]
xlabel: x
ylabel: y
caption: Secants approach the tangent at (1,1)
```

In [[#fig-secants]], all lines pass through $(1,1)$. The secant for $h=1$
also passes through $(2,4)$; the one for $h=0.25$ passes through
$(1.25,1.5625)$. These points are useful checks on a graph.

# The accumulator reverses the question

Suppose the rate is $v(t)=2t$. Define accumulated change from time zero:

$$
A(x)=\int_0^x 2t\,dt=x^2.
$$ {#eq-accumulation}

The Fundamental Theorem of Calculus connects accumulation to differentiation
[@fundamental]; see [the theorem and its hypotheses](https://openstax.org/books/calculus-volume-1/pages/5-3-the-fundamental-theorem-of-calculus).
In this example, differentiating the accumulated area recovers $2x$.

```plot {#fig-accumulator}
type: function
expressions:
  - {expression: "2*x", label: "rate 2x"}
  - {expression: "x^2", label: "accumulation x^2"}
domain: [0, 3]
xlabel: x
ylabel: Function value (different physical units)
caption: Rate and accumulated change are related, but are different quantities
```

At $x=2$, the numerical values happen to agree at 4. This does not make rate
and accumulated change interchangeable: a velocity has units of distance per
time, while its time integral has units of distance.

::: theorem #thm-ftc title="Accumulation for a continuous rate"
If $v$ is continuous on an interval and $A(x)=\int_a^x v(t)\,dt$, then
$A'(x)=v(x)$ in the interval's interior.
:::

Continuity is a sufficient hypothesis in [[#thm-ftc]]. A picture alone does
not establish the theorem's assumptions.

# Build a numerical instrument

The following midpoint sum approximates the integral of $x^2$ from 0 to 1.
Its exact value is $1/3$, so we can measure numerical error directly.

```python {.numberLines title="midpoint_lab.py"}
def midpoint_square(n):
    if n <= 0:
        raise ValueError("n must be positive")
    width = 1.0 / n
    return width * sum(((i + 0.5) * width) ** 2 for i in range(n))


for n in (4, 8, 16, 32):
    estimate = midpoint_square(n)
    print(n, f"{estimate:.8f}", f"error={1 / 3 - estimate:.8f}")
```

For this particular quadratic, algebra gives the error $1/(12n^2)$. Doubling
the number of intervals divides the error by four. That is a statement about
this method and function, not a guarantee for discontinuous data.

```plot {#fig-error}
type: function
expression: 1/(12*x^2)
domain: [2, 32]
xlabel: Number of subintervals n
ylabel: Exact midpoint error
caption: Quadratic convergence for the integral of x^2 on [0,1]
```

# Explore, then explain

1. Repeat [[#eq-secant]] at $x=2$. The limiting slope should be 4.
2. Integrate $3x^2$ from zero to $x$ and predict the resulting cubic.
3. Replace the midpoint sample by the left endpoint. For $x^2$ on this interval,
   will the sum lie above or below the integral? Explain before running it.
4. Plot $|x|$ and investigate the slopes approaching zero from each side.

**Checkpoint:** the derivative is local change, the integral is accumulated
change, and a numerical approximation needs an error argument as well as a plot.

::: bibtex
@misc{derivative,
  author = {OpenStax},
  title = {Calculus Volume 1: 3.1 Defining the Derivative},
  year = {2016},
  url = {https://openstax.org/books/calculus-volume-1/pages/3-1-defining-the-derivative}
}
@misc{fundamental,
  author = {OpenStax},
  title = {Calculus Volume 1: 5.3 The Fundamental Theorem of Calculus},
  year = {2016},
  url = {https://openstax.org/books/calculus-volume-1/pages/5-3-the-fundamental-theorem-of-calculus}
}
:::
