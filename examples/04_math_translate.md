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
