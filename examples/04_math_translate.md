---
title: "Math Usage and Examples"
subtitle: "AsciiMath, hybrid notation, symbols, and common equations"
# MathJax draws math with a bundled font matched to the theme (Fira for the default theme).
# Override it with any MathJax 4 font: mathjax-stix2, mathjax-termes, mathjax-pagella, ...
mathjax_font: default
---

# Math Usage and Examples (`math_plugin`)

Inline math uses `$...$`, display math uses `$$...$$` with an optional label such as `{#eq-name}`.
LaTeX commands pass through unchanged; AsciiMath and Typst-style input is translated.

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

# Math Symbols

## Alphabets and Digits

### Latin letters and Arabic numerals

- Latin: $a b c d e f g h i j k l m n o p q r s t u v w x y z$
- Capitals: $A B C D E F G H I J K L M N O P Q R S T U V W X Y Z$
- Digits: $0\ 1\ 2\ 3\ 4\ 5\ 6\ 7\ 8\ 9$

### Greek letters

- Lowercase: $\alpha\ \beta\ \gamma\ \delta\ \epsilon\ \varepsilon\ \zeta\ \eta\ \theta\ \vartheta\ \iota\ \kappa\ \lambda\ \mu$
- Lowercase, continued: $\nu\ \xi\ \pi\ \varpi\ \rho\ \varrho\ \sigma\ \varsigma\ \tau\ \upsilon\ \phi\ \varphi\ \chi\ \psi\ \omega$
- Uppercase: $\Gamma\ \Delta\ \Theta\ \Lambda\ \Xi\ \Pi\ \Sigma\ \Upsilon\ \Phi\ \Psi\ \Omega$

### Other basic alphabetic symbols

- $\hbar\ \imath\ \jmath\ \ell\ \wp\ \Re\ \Im\ \aleph\ \beth\ \gimel\ \daleth\ \partial\ \nabla\ \infty\ \emptyset\ \varnothing$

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

## Miscellaneous Simple Symbols

- $\forall\ \exists\ \nexists\ \neg\ \angle\ \measuredangle\ \triangle\ \square\ \diamond\ \bot\ \top$
- $\dagger\ \ddagger\ \S\ \P\ \copyright\ \flat\ \natural\ \sharp\ \clubsuit\ \diamondsuit\ \heartsuit\ \spadesuit$
- $\prime\ \backprime\ \degree\ \checkmark\ \maltese\ \star\ \bigstar\ \surd$

## Binary Operator Symbols

- $+\ -\ \pm\ \mp\ \times\ \div\ \cdot\ \ast\ \star\ \circ\ \bullet$
- $\cap\ \cup\ \sqcap\ \sqcup\ \vee\ \wedge\ \setminus\ \wr\ \amalg$
- $\oplus\ \ominus\ \otimes\ \oslash\ \odot\ \bigcirc\ \triangleleft\ \triangleright$
- $\dotplus\ \ltimes\ \rtimes\ \boxplus\ \boxminus\ \boxtimes\ \boxdot$

## Relation Symbols

- $=\ \neq\ \equiv\ \not\equiv\ \sim\ \simeq\ \approx\ \cong\ \propto\ \asymp\ \doteq$
- $<\ >\ \leq\ \geq\ \ll\ \gg\ \lll\ \ggg\ \prec\ \succ\ \preceq\ \succeq$
- $\in\ \notin\ \ni\ \subset\ \supset\ \subseteq\ \supseteq\ \sqsubseteq\ \sqsupseteq$
- $\mid\ \nmid\ \parallel\ \nparallel\ \perp\ \vdash\ \dashv\ \models$

### Arrows

- $\leftarrow\ \rightarrow\ \leftrightarrow\ \uparrow\ \downarrow\ \updownarrow\ \mapsto\ \hookrightarrow$
- $\Leftarrow\ \Rightarrow\ \Leftrightarrow\ \Uparrow\ \Downarrow\ \implies\ \impliedby\ \iff$
- $\longleftarrow\ \longrightarrow\ \longleftrightarrow\ \longmapsto\ \rightsquigarrow\ \nearrow\ \searrow$
- $\rightleftharpoons\ \leftharpoonup\ \rightharpoondown\ \twoheadrightarrow\ \curvearrowright$

### Miscellaneous relations

- $\bowtie\ \smile\ \frown\ \between\ \pitchfork\ \therefore\ \because\ \vartriangle\ \Join$

## Differential, Exponential and Imaginary Symbols

- Differentials: $\mathrm{d}x\ \partial_x\ \mathrm{d}^2 y\ \nabla f\ \Delta u$
- Exponential: $\mathrm{e}^{\mathrm{i}\pi} + 1 = 0$
- Imaginary unit: $z = a + b\,\mathrm{i}$, with $\mathrm{i}^2 = -1$ and $\Re z,\ \Im z$

## Accent Operators

- $\hat{a}\ \check{a}\ \tilde{a}\ \acute{a}\ \grave{a}\ \dot{a}\ \ddot{a}\ \dddot{a}\ \breve{a}\ \bar{a}\ \vec{a}$
- Wide: $\widehat{xyz}\ \widetilde{xyz}\ \overline{xyz}\ \underline{xyz}$
- Over arrows: $\overrightarrow{AB}\ \overleftarrow{AB}\ \overleftrightarrow{AB}$

## Named Operators and Mathematical Functions

- $\sin\ \cos\ \tan\ \cot\ \sec\ \csc\ \arcsin\ \arccos\ \arctan\ \sinh\ \cosh\ \tanh$
- $\log\ \ln\ \lg\ \exp\ \det\ \dim\ \ker\ \deg\ \gcd\ \hom\ \arg\ \Pr$
- With limits: $\lim_{x \to 0}\ \max_{i}\ \min_{j}\ \sup_{n}\ \inf_{n}\ \limsup_{n \to \infty}$
- Custom: $\operatorname{rank} A$, $\operatorname{Var}(X)$, $\operatorname*{argmax}_{x} f(x)$
- Modular arithmetic: $a \equiv b \pmod{n}$, $a \bmod n$

$$
\lim_{x \to 0} \frac{\sin x}{x} = 1
$$ {#eq-limit}

# Notations

## Subscripts and Superscripts

- $x_i^2\ \ x^{y^z}\ \ x_{i_j}\ \ {}^{14}\mathrm{C}\ \ {}_{2}^{4}\mathrm{He}$
- Prescripts and stacked: ${}_{n}C_{k}$, $\sideset{_a^b}{_c^d}\sum_{i}$
- Above and below: $\overset{!}{=}\ \underset{n \to \infty}{\lim}\ \stackrel{\mathrm{def}}{=}$
- AsciiMath: $x_1^2 + x_2^2 = r^2$

### Unicode subscripts and superscripts

- Plain: x₁ + x₂ = y², H₂O, E = mc², aⁿ⁺¹ and CO₂
- Inside math: $x₁ + x₂ = y²$

## Top and Bottom Embellishments

- $\overbrace{a + b + c}^{3\text{ terms}}$ and $\underbrace{a + b + c}_{=\,s}$
- $\overline{AB}\ \underline{AB}\ \overset{\frown}{AB}\ \underset{\sim}{x}$

## Extensible Arrows

$$
A \xrightarrow{f} B \xrightarrow[g]{h} C \xleftarrow{\text{long label}} D
$$ {#eq-arrows}

$$
X \xrightarrow[\text{below}]{\text{above}} Y \xleftrightarrow{\ \sim\ } Z
$$

## Dots

- $a_1, a_2, \ldots, a_n$ and $a_1 + a_2 + \cdots + a_n$
- $\vdots$ vertical, $\ddots$ diagonal, $\iddots$ anti-diagonal
- $x_1 \cdots x_n$, $\dotsb$, $\dotsc$, $\dotsm$, $\dotsi$

## Roots and Radicals

- Square root: $\sqrt{2}$, nested: $\sqrt{1 + \sqrt{1 + \sqrt{x}}}$
- $n$-th root: $\sqrt[3]{x}$, $\sqrt[n]{a^n} = |a|$
- AsciiMath: $sqrt(x^2 + y^2)$ and $`root(3)(27) = 3`$

$$
x = \frac{-b \pm \sqrt{b^2 - 4ac}}{2a}
$$ {#eq-quadratic}

## Boxed Formulas and Enclosures

$$
\boxed{E = mc^2}
$$

- Cancel: $\cancel{x}\ \bcancel{y}\ \xcancel{z}\ \frac{\cancel{a}\,b}{\cancel{a}\,c}$
- Framed: $\fbox{x + y}$, $\boxed{\frac{a}{b}}$
- Enclosed: $\enclose{circle}{n}\ \enclose{box}{m}\ \enclose{updiagonalstrike}{k}$

## Matrices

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

## Equation Arrays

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

### Equation breaking and alignment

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

## Nonpairing Extensible Symbols

- $\left. \frac{\mathrm{d}f}{\mathrm{d}x} \right|_{x=0}$
- $\left| \frac{a}{b} \right|\ \left\| \frac{a}{b} \right\|$
- $\Bigg|\ \bigg|\ \Big|\ \big|$ in increasing sizes

## Fractions and Related Constructions

- Inline: $\frac{1}{2}$, $\tfrac{1}{2}$, $\dfrac{1}{2}$, and AsciiMath $a/b$, $(a+b)/(c+d)$
- Binomials: $\binom{n}{k}$, $\dbinom{n}{k}$, $\tbinom{n}{k}$
- Stacked, without a bar: $\genfrac{}{}{0pt}{}{a}{b}$, $\atop$ style: ${n \atop k}$

$$
\frac{\partial^2 u}{\partial x^2} + \frac{\partial^2 u}{\partial y^2} = 0
$$ {#eq-laplace}

### Continued fractions

$$
\varphi = 1 + \cfrac{1}{1 + \cfrac{1}{1 + \cfrac{1}{1 + \cdots}}}
$$ {#eq-golden}

$$
\pi = 3 + \cfrac{1^2}{6 + \cfrac{3^2}{6 + \cfrac{5^2}{6 + \cdots}}}
$$

## Delimiters

- Plain: $( )\ [ ]\ \{ \}\ \langle \rangle\ \lfloor \rfloor\ \lceil \rceil\ \lvert \rvert\ \lVert \rVert$
- Scaling: $\left( \frac{a}{b} \right)$, $\left[ \sum_{i} x_i \right]$, $\left\langle \psi \middle| \phi \right\rangle$
- Manual sizes: $\big( \Big( \bigg( \Bigg($
- Groupings: $\left\{ \frac{x}{y} \;\middle|\; x, y \in \mathbb{R} \right\}$
- Floor and ceiling: $\lfloor x \rfloor \leq x \leq \lceil x \rceil$

## Text Inside Math

Words inside `\text{...}` use the surrounding page font, so they match the sentence around them:

$$
\text{speed} = \frac{\text{distance}}{\text{time}}
$$ {#eq-speed}

- Mixed: $x = 1 \text{ if the input is valid, } x = 0 \text{ otherwise}$
- Fonts in text: $\text{plain } \textbf{bold } \textit{italic } \texttt{mono}$
- Quoted AsciiMath text: $`f(x) = x^2 "for all" x`$

## n-ary Operators: Integrals and Sums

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

# Math Color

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


# Common Mathematics and Physics Equations

These formulas show everyday mathematical and physical notation in context. Each display has a
label for cross-references, such as [[#eq-pythagoras]] and [[#eq-newton-second-law]].
AsciiMath, Unicode symbols and LaTeX commands can express the same ideas; parentheses make the
scope of fractions, roots and exponents explicit.

## Algebra and Geometry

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

## Calculus and Differential Equations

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

## Probability and Statistics

**Bayes' theorem.** For events A and B with nonzero probability of B:

$$
P(A \mid B) = \frac{P(B \mid A)P(A)}{P(B)}
$$ {#eq-bayes}

**Normal distribution.** The probability density with mean mu and positive standard deviation sigma:

$$
f(x) = \frac{1}{\sigma\sqrt{2\pi}}\exp\left(-\frac{(x-\mu)^2}{2\sigma^2}\right)
$$ {#eq-normal-density}

## Classical Mechanics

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

## Waves and Electromagnetism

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

## Thermodynamics and Modern Physics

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


# AsciiMath Usage

Inline AsciiMath-compatible notation uses dollar-backtick delimiters (`` $`...`$ ``): the sum $`sum_(i=1)^n i = (n(n+1))/2`$ and the
limit $`lim_(x->0) sin(x)/x = 1`$. Dollar amounts such as $5 and $10 stay plain text, and `code spans`
are untouched.

The `asciimath` / `am` fences and dollar-backtick form use the hybrid parser, which extends
AsciiMath. There is no strict AsciiMath mode: ordinary dollar math can use `math: hybrid` in front matter.

## Display equations

A fenced block with the info string `asciimath` (or `am`) is a display equation. A label makes it numbered:

```asciimath {#am-eq-quadratic}
x = (-b +- sqrt(b^2 - 4ac))/(2a)
```

```am {#am-eq-gauss}
int_(-oo)^oo e^(-x^2) dx = sqrt(pi)
```

## Matrices and piecewise definitions

```asciimath {#am-eq-matrix}
A = [[a, b], [c, d]], quad det A = ad - bc
```

```asciimath {#am-eq-abs}
f(x) = {(x, "if" x >= 0), (-x, "otherwise"):} = |x|
```

## Symbols and fonts

```asciimath
AA x in RR, EE y in ZZ : |x - y| < 1/2
```

```asciimath
bb v = vec x + hat y, quad norm(bb v) <= abs(x) + abs(y)
```


# Hybrid Math Usage

Set `math: hybrid` in front matter to interpret ordinary dollar math as hybrid throughout a
document. This combined example retains automatic detection for its dialect tour, so the
examples below select hybrid explicitly with dollar-backtick inline math and `asciimath`
fences. AsciiMath supplies the grammar, Unicode supplies alternative spellings, and LaTeX
commands supply additional structures.

## AsciiMath, unchanged

- Summation: $`sum_(i=1)^n i = (n(n+1))/2`$
- Quadratic formula: $`x = (-b +- sqrt(b^2 - 4ac))/(2a)`$
- Matrix: $`A = [[a, b], [c, d]]`$

## Unicode spellings

The same expression three ways: $`alpha <= oo`$, $`α ≤ ∞`$ and $`\alpha \leq \infty`$.

- Logic and sets: $`∀ x ∈ ℝ, x² ≥ 0`$
- Super- and subscripts: $`x²³ + aₙ₊₁ + ½`$ and $`ℝⁿ → ℝᵐ`$
- Accents: $`x̂ + v⃗ + ȳ + ẍ`$
- Styles: $`𝐱 + 𝒜 + 𝔸 + 𝔤`$
- Bra-ket: $`⟨ψ|φ⟩`$

```asciimath {#hybrid-eq-gauss}
∫_0^∞ e^(-x²) dx = √π/2
```

## LaTeX commands where AsciiMath has no syntax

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

## Environments and layout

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

## Opaque LaTeX

Anything the hybrid grammar does not know can be passed through: $`\latex{\mathrlap{/}}\,x`$.


# Equation Reference

A reference collection of mathematics and physics equations, written in the hybrid notation: AsciiMath grammar, Unicode symbols, and LaTeX commands where AsciiMath has no syntax. Every expression below is checked in `tests/test_math_equations.py`, which compares its LaTeX translation with the expected LaTeX source.

## 1. Mathematics

### 1.1 Arithmetic and elementary algebra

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

### 1.2 Geometry and trigonometry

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

### 1.3 Analytic geometry and complex numbers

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

### 1.4 Calculus and analysis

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

### 1.5 Multivariable and vector calculus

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

### 1.6 Differential equations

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

### 1.7 Integral transforms and analytical methods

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

## 2. Linear Algebra

### 2.1 Vectors and vector spaces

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

### 2.2 Matrices and linear systems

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

### 2.3 Eigenvalues and matrix decompositions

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

## 3. Probability and Statistics

### 3.1 Combinatorics

| Name | Equation |
| --- | --- |
| Factorial | $`n! = prod_(k=1)^n k`$ |
| Partial permutations | $`P(n,r)=(n!)/((n-r)!)`$ |
| Combinations | $`binom(n,r) = (n!)/(r!(n-r)!)`$ |
| Pascal's identity | $`binom(n,k) = binom(n-1,k-1) + binom(n-1,k)`$ |
| Inclusion–exclusion principle | $`abs(A ∪ B)=abs(A)+abs(B)-abs(A ∩ B)`$ |
| Stirling's approximation | $`n!~sqrt(2π n)(n/e)^n`$ |
| Catalan numbers | $`C_n = 1/(n+1) binom(2n,n)`$ |

### 3.2 Probability theory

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

### 3.3 Probability distributions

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

### 3.4 Descriptive and inferential statistics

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

## 4. Modern and Advanced Mathematics

### 4.1 Number theory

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

### 4.2 Abstract algebra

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

### 4.3 Set theory and mathematical logic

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

### 4.4 Graph theory and discrete mathematics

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

### 4.5 Complex analysis

| Name | Equation |
| --- | --- |
| Cauchy–Riemann equations | $`u_x=v_y, u_y=-v_x`$ |
| Cauchy's integral theorem | $`oint_C f(z)dz=0`$ |
| Cauchy's integral formula | $`f(a) = 1/(2π i) oint_C (f(z))/(z-a) dz`$ |
| Laurent series | $`f(z)=sum_(n=-∞)^∞ a_n(z-z_0)^n`$ |
| Residue theorem | $`oint_C f(z)dz=2π i sum_k op"Res"(f,z_k)`$ |
| Argument principle | $`1/(2π i) oint_C (f'(z))/(f(z)) dz = N-P`$ |
| Riemann zeta functional equation | $`ζ(s)=2^s π^(s-1)sin((π s)/2)Γ(1-s)ζ(1-s)`$ |

### 4.6 Real and functional analysis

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

### 4.7 Differential geometry and tensor analysis

| Name | Equation |
| --- | --- |
| Metric tensor | $`ds^2=g_(ij)dx^i dx^j`$ |
| Vector coordinate transformation | $`v'^i=(∂ x'^i)/(∂ x^j)v^j`$ |
| Christoffel symbols | $`Γ_(jk)^i=1/2 g^(il)(∂_j g_(lk)+∂_k g_(lj)-∂_l g_(jk))`$ |
| Covariant derivative | $`∇_j v^i=∂_j v^i+Γ_(jk)^i v^k`$ |
| Geodesic equation | $`(d^2 x^i)/(ds^2)+Γ_(jk)^i(dx^j)/(ds)(dx^k)/(ds)=0`$ |
| Riemann curvature tensor | $`R^ρ{}_(σ μ ν) = ∂_μ Γ^ρ_(ν σ) - ∂_ν Γ^ρ_(μ σ) + Γ^ρ_(μ λ) Γ^λ_(ν σ) - Γ^ρ_(ν λ) Γ^λ_(μ σ)`$ |
| Ricci tensor | $`R_(μ ν) = R^λ{}_(μ λ ν)`$ |
| Scalar curvature | $`R=g^(μ ν)R_(μ ν)`$ |
| Gauss–Bonnet theorem | $`int_M K dA=2π χ(M)`$ |
| Ricci flow | $`(∂ g_(ij))/(∂ t)=-2R_(ij)`$ |

### 4.8 Topology and algebraic topology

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

### 4.9 Dynamical systems and chaos theory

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

### 4.10 Information theory

| Name | Equation |
| --- | --- |
| Information content | $`I(x)=-log_2 p(x)`$ |
| Shannon entropy | $`H(X)=-sum_i p_i log_2 p_i`$ |
| Joint entropy chain rule | $`H(X,Y)=H(X)+H(Y∣X)`$ |
| Mutual information | $`I(X;Y)=H(X)-H(X∣Y)`$ |
| Kullback–Leibler divergence | $`D_("KL")(P \Vert Q) = sum_x p(x) ln \frac{p(x)}{q(x)}`$ |
| Shannon–Hartley theorem | $`C=B log_2(1+S/N)`$ |

### 4.11 Optimization and numerical analysis

| Name | Equation |
| --- | --- |
| General optimization problem | $`x^** = "arg" min_x f(x)`$ |
| Gradient descent | $`x_(n+1)=x_n-α ∇ f(x_n)`$ |
| Newton–Raphson method | $`x_(n+1) = x_n-(f(x_n))/(f'(x_n))`$ |
| Newton optimization method | $`x_(n+1)=x_n-H^(-1)∇ f(x_n)`$ |
| Euler numerical method | $`y_(n+1)=y_n+hf(t_n,y_n)`$ |
| Trapezoidal integration | $`int_a^b f(x)dx≈(b-a)/2[f(a)+f(b)]`$ |
| Simpson's rule | $`int_a^b f(x)dx≈(b-a)/6[f(a)+4f((a+b)/2)+f(b)]`$ |
| Complementary slackness (KKT) | $`λ_i g_i(x^**)=0`$ |

## 5. Physics

### 5.1 Classical mechanics

| Name | Equation |
| --- | --- |
| Newton's second law | $`bb F=m bb a`$ |
| Newton's universal gravitation | $`F=G(m_1 m_2)/r^2`$ |
| Linear momentum | $`bb p=m bb v`$ |
| Conservation of energy | $`E_("total") = "constant"`$ |
| Kinetic energy | $`K=1/2 mv^2`$ |
| Hooke's law | $`F=-kx`$ |
| Euler–Lagrange equation | $`d/(dt) (∂ L)/(∂ dot q) - (∂ L)/(∂ q) = 0`$ |
| Hamilton's first equation | $`dot q_i=(∂ H)/(∂ p_i)`$ |
| Hamilton's second equation | $`dot p_i=-(∂ H)/(∂ q_i)`$ |

### 5.2 Oscillations and waves

| Name | Equation |
| --- | --- |
| Wave speed relation | $`v=f λ`$ |
| Simple harmonic motion | $`x(t)=A cos(omega t+phi)`$ |
| Harmonic oscillator equation | $`ddot x+ω^2 x=0`$ |
| Wave equation | $`(∂^2 u)/(∂ t^2)=c^2 ∇^2 u`$ |
| Fourier transform | $`F(ω)=int_(-∞)^∞ f(t)e^(-i ω t)dt`$ |

### 5.3 Electromagnetism

| Name | Equation |
| --- | --- |
| Coulomb's law | $`F=k(q_1 q_2)/r^2`$ |
| Electric field definition | $`bb E=(bb F)/q`$ |
| Ohm's law | $`V=IR`$ |
| Electrical power | $`P=VI`$ |
| Gauss's law | $`∇*bb E=ρ/epsi_0`$ |
| Gauss's law for magnetism | $`∇*bb B=0`$ |
| Faraday's law | $`∇ × bb E=-(∂ bb B)/(∂ t)`$ |
| Ampère–Maxwell law | $`∇ × bb B=μ_0 bb J+μ_0 epsi_0(∂ bb E)/(∂ t)`$ |

### 5.4 Thermodynamics and statistical mechanics

| Name | Equation |
| --- | --- |
| Ideal gas law | $`PV=nRT`$ |
| First law of thermodynamics | $`Δ U=Q-W`$ |
| Boltzmann entropy | $`S=k_B ln Ω`$ |

### 5.5 Fluid mechanics

| Name | Equation |
| --- | --- |
| Continuity equation (incompressible flow) | $`A_1 v_1=A_2 v_2`$ |
| Bernoulli's equation | $`P+1/2 ρ v^2+ρ g h="constant"`$ |
| Navier–Stokes momentum equation | $`ρ((∂ bb v)/(∂ t)+(bb v*∇)bb v)=-∇ p+μ ∇^2 bb v+bb f`$ |

### 5.6 Special and general relativity

| Name | Equation |
| --- | --- |
| Mass–energy equivalence | $`E=mc^2`$ |
| Lorentz factor | $`γ = 1/sqrt(1-v^2/c^2)`$ |
| Energy–momentum relation | $`E^2=p^2 c^2+m^2 c^4`$ |
| Einstein field equations | $`G_(μ ν)+Λ g_(μ ν)=(8π G)/c^4 T_(μ ν)`$ |

### 5.7 Quantum mechanics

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
