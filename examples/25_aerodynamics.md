---
title: "An Airfoil's Budget"
subtitle: "Lift, drag and the assumptions behind a useful engineering estimate"
lang: en
abstract: >
  Use dynamic pressure and dimensionless coefficients to estimate aerodynamic
  forces. A deliberately simplified drag polar explains a tradeoff, while a
  force diagram keeps lift, weight, drag and thrust conceptually distinct.
---

# Four forces, one bookkeeping problem

Imagine a small fixed-wing aircraft in steady, level, unaccelerated flight.
Resolve forces along the flight direction and vertically. In the idealized
alignment used here, lift balances weight and thrust balances drag.

```mermaid {#fig-forces caption="Force bookkeeping in an idealized level-flight sketch"}
flowchart TB
  L[Lift upward] --> A[Aircraft]
  W[Weight downward] --> A
  T[Thrust forward] --> A
  D[Drag backward] --> A
```

[[#fig-forces]] is a labelled conceptual diagram, not a vector-scale drawing.
In general, lift and drag are defined relative to the oncoming flow, and thrust
need not align with either axis.

# Dynamic pressure gives the scale

NASA describes aerodynamic forces through coefficients that collect dependencies
on geometry and flow [@lift; @drag]. See the
[lift equation](https://www1.grc.nasa.gov/beginners-guide-to-aeronautics/lift-equation/)
and [drag equation](https://www1.grc.nasa.gov/beginners-guide-to-aeronautics/drag-equation/).

$$
q=\frac{1}{2}\rho V^2,\qquad L=qSC_L,\qquad D=qSC_D.
$$ {#eq-forces}

Here $\rho$ is density, $V$ is speed relative to the air, and $S$ is the chosen
reference area. Coefficients are meaningful only with their reference convention
and operating conditions. They are not universal constants of a vehicle.

For an original numerical illustration, assume $\rho=1.225$ kg per cubic metre,
$S=0.8$ square metres, $V=30$ metres per second, and $C_L=0.6$.
Then $q=551.25$ Pa and $L=264.6$ N. This is a model calculation, not a flight test.

```plot {#fig-lift}
type: function
expression: 0.5*1.225*0.8*0.6*x^2
domain: [10, 40]
xlabel: Airspeed (m/s)
ylabel: Lift (N)
caption: Lift versus speed when density, area and CL are held fixed
```

Doubling speed quadruples this modeled lift. To keep the same weight supported
at another speed, a real aircraft generally needs a different lift coefficient.
[[#fig-lift]] is therefore not a complete level-flight performance curve.

# Spend the coefficient budget

Consider an illustrative parabolic drag polar:

$$
C_D=C_{D0}+kC_L^2=0.03+0.06C_L^2.
$$ {#eq-polar}

The chosen coefficients are invented for this exercise. The constant term and
the lift-dependent term separate two contributions in a reduced model; they do
not replace measured aerodynamic data.

```plot {#fig-polar}
type: function
expression: 0.03+0.06*x^2
domain: [0, 1.4]
xlabel: CL
ylabel: CD
caption: An illustrative drag polar; no stall model is included
```

Since the same dynamic pressure and area multiply both coefficients,
$L/D=C_L/C_D$ in this convention. Differentiating the ratio for the assumed
polar gives its maximum at:

$$
C_L=\sqrt{\frac{C_{D0}}{k}}\approx0.707,\qquad
\left(\frac{L}{D}\right)_{\max}=\frac{1}{2\sqrt{C_{D0}k}}\approx11.79.
$$ {#eq-efficiency}

```plot {#fig-efficiency}
type: function
expression: x/(0.03+0.06*x^2)
domain: [0, 1.4]
xlabel: CL
ylabel: Lift-to-drag ratio
caption: The optimum is inside the assumed polar, not a universal aircraft setting
```

[[#fig-efficiency]] illustrates an optimization inside a model. It does not
identify the best climb, minimum-power or safest operating condition for an
actual aircraft.

# Verify the arithmetic in Python

```python {.numberLines title="force_budget.py"}
rho, area, speed, cl = 1.225, 0.8, 30.0, 0.6
cd = 0.03 + 0.06 * cl**2
q = 0.5 * rho * speed**2
lift = q * area * cl
drag = q * area * cd
air_power = drag * speed
print(f"L={lift:.3f} N, D={drag:.3f} N, L/D={lift / drag:.3f}")
print(f"Mechanical power delivered against drag={air_power:.3f} W")
```

The result is approximately 22.756 N of drag and 682.668 W delivered against it.
Required electrical or shaft power would also involve propulsive efficiency and
other losses.

# Know when the sketch stops working

The plots omit stall, compressibility, variation with Reynolds number, ground
effect and changes in trim. A curve that keeps increasing cannot predict stall.
Changing density, geometry or surface condition may change the coefficients too.

**Design challenge:** keep lift at 264.6 N while varying speed. Solve for the
required $C_L$ first, insert it into [[#eq-polar]], and then calculate drag.
Explain why that curve differs from [[#fig-lift]].

::: bibtex
@misc{lift,
  author = {NASA Glenn Research Center},
  title = {Beginner's Guide to Aeronautics: Lift Equation},
  year = {n.d.},
  url = {https://www1.grc.nasa.gov/beginners-guide-to-aeronautics/lift-equation/}
}
@misc{drag,
  author = {NASA Glenn Research Center},
  title = {Beginner's Guide to Aeronautics: Drag Equation},
  year = {n.d.},
  url = {https://www1.grc.nasa.gov/beginners-guide-to-aeronautics/drag-equation/}
}
:::
