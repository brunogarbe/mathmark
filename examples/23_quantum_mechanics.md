---
title: "A Quantum Room with Perfect Walls"
subtitle: "Wave functions, probability and energy in a one-dimensional box"
lang: en
abstract: >
  An idealized particle in a box makes normalization, quantized energy and
  superposition concrete. Dimensionless plots separate a wave's signed amplitude
  from the probability density used to predict measurement statistics.
---

# What is the wave function predicting?

Imagine preparing many identical particles and measuring each one's position.
Quantum mechanics predicts the distribution of those results through a wave
function. For a normalized state, its squared magnitude is a probability
**density**; probabilities for intervals require integration [@waves].
See [OpenStax on wave functions](https://openstax.org/books/university-physics-volume-3/pages/7-1-wave-functions).

$$
P(a\le x\le b)=\int_a^b |\psi(x)|^2\,dx,\qquad
\int_{-\infty}^{\infty}|\psi(x)|^2\,dx=1.
$$ {#eq-born}

A density is not a probability assigned to one exact point. Its numerical value
can exceed one; its integral over the full allowed region must equal one.

# Impose two walls

Take an ideal well of width $L$, zero potential inside and infinite potential
outside. Vanishing wave functions at both walls select standing waves and
discrete energies [@box]. This is a solvable model, not a literal description of
every atom. The [source derivation](https://openstax.org/books/university-physics-volume-3/pages/7-4-the-quantum-particle-in-a-box)
states the boundary conditions.

$$
\psi_n(x)=\sqrt{\frac{2}{L}}\sin\left(\frac{n\pi x}{L}\right),
\qquad E_n=\frac{n^2h^2}{8mL^2},\qquad n=1,2,3,\ldots
$$ {#eq-box}

For the plots, use $q=x/L$ and define a dimensionless amplitude
$u_n(q)=\sqrt{L}\psi_n(Lq)$. It is $u_n$ that is drawn below; the physical
wave function has units of inverse square root of length.

```plot {#fig-waves}
type: function
expressions:
  - {expression: "sqrt(2)*sin(pi*x)", label: "n=1"}
  - {expression: "sqrt(2)*sin(2*pi*x)", label: "n=2"}
  - {expression: "sqrt(2)*sin(3*pi*x)", label: "n=3"}
domain: [0, 1]
xlabel: Dimensionless position q = x/L
ylabel: Dimensionless amplitude u
caption: Allowed standing-wave amplitudes vanish at both walls
```

The sign changes in [[#fig-waves]] matter for interference. They do not mean
negative probabilities. Each larger integer fits another half-wavelength into
the same room.

```plot {#fig-density}
type: function
expressions:
  - {expression: "2*sin(pi*x)^2", label: "density n=1"}
  - {expression: "2*sin(2*pi*x)^2", label: "density n=2"}
domain: [0, 1]
xlabel: q
ylabel: Probability density with respect to q
caption: Squared amplitudes are nonnegative and each integrates to one
```

# A room gets expensive when it gets small

For an electron and $L=1$ nm, inserting rounded constants into [[#eq-box]]
gives $E_1\approx0.376$ eV. The next two levels are four and nine times that:
approximately 1.504 and 3.384 eV.

```plot {#fig-energy}
type: bar
data: {n1: 0.376, n2: 1.504, n3: 3.384, n4: 6.016}
xlabel: State index
ylabel: Energy (eV)
caption: Calculated infinite-well levels for an electron in a 1 nm well
```

These are calculated model values, not spectroscopic measurements. Halving the
width multiplies every energy by four. The lowest state cannot have zero energy
while also satisfying both walls and normalization: the identically zero
function would not describe a prepared particle.

# Add amplitudes before squaring

An equal superposition of the first two states has initial dimensionless
amplitude $u(q)=(u_1(q)+u_2(q))/\sqrt{2}$. Orthogonality makes its total
probability one. Compare two relative phases:

```plot {#fig-interference}
type: function
expressions:
  - {expression: "(sin(pi*x)+sin(2*pi*x))^2", label: "relative phase 0"}
  - {expression: "(sin(pi*x)-sin(2*pi*x))^2", label: "relative phase pi"}
domain: [0, 1]
xlabel: q
ylabel: Probability density
caption: The same two state weights can produce different spatial distributions
```

The two curves in [[#fig-interference]] contain an interference term with
opposite sign. A statistical mixture would instead average the two individual
densities. The distinction is experimentally meaningful.

Individual energy states acquire time-dependent phases. Because their energies
differ, the relative phase of this superposition evolves; the probability
distribution need not be stationary even though each constituent density is.

**Try it:** integrate the ground-state density over the middle half of the box,
$1/4\le q\le3/4$. The answer is $1/2+1/\pi\approx0.8183$. Explain why that
is greater than one half without treating the plotted height as a probability.

::: bibtex
@misc{waves,
  author = {OpenStax},
  title = {University Physics Volume 3: 7.1 Wave Functions},
  year = {2016},
  url = {https://openstax.org/books/university-physics-volume-3/pages/7-1-wave-functions}
}
@misc{box,
  author = {OpenStax},
  title = {University Physics Volume 3: 7.4 The Quantum Particle in a Box},
  year = {2016},
  url = {https://openstax.org/books/university-physics-volume-3/pages/7-4-the-quantum-particle-in-a-box}
}
:::
