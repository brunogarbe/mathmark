---
title: "Can a Pendulum Recover Gravity?"
subtitle: "A reproducible miniature scientific paper"
lang: en
theme: mathjax-stix2
bibliography: []
abstract: >
  We investigate a linearized pendulum model using six synthetic timing records.
  A free-intercept regression of squared period against length estimates gravity,
  while a residual plot tests what the fitted number can and cannot establish.
  This is an original teaching experiment, not a report of physical measurements.
---

# Introduction {#sec-introduction}

A pendulum turns a familiar motion into a measurable question: how does the time
of one swing depend on its length? For a point mass on a massless, inextensible
string, the small-angle model predicts a period proportional to the square root
of length. This approximation and its assumptions are developed by OpenStax
[@pendulum]. See [the source chapter](https://openstax.org/books/university-physics-volume-1/pages/15-4-pendulums).

Our question is narrower than "measure gravity": can a transparent analysis
recover a parameter that was deliberately hidden in an artificial dataset?
The distinction matters. Agreement with a generator checks an analysis pipeline;
it does not validate a physical instrument.

# Model and methods

For length $L$, period $T$ and gravitational acceleration $g$:

$$
T = 2\pi\sqrt{\frac{L}{g}}, \qquad T^2 = aL+b, \qquad g=\frac{4\pi^2}{a}.
$$ {#eq-pendulum}

The ideal model has $b=0$. We nevertheless fit the intercept: a nonzero value
can reveal an offset, but it can also arise from noise. A slope-only fit would
silently assume away that possibility.

The original generator `generate_learning_assets.py` uses $g=9.81$ and six lengths
from 0.20 to 0.70 metres. It adds deterministic errors of +0.04, -0.02, +0.03,
-0.04, +0.01 and +0.02 seconds to **ten-period** timings, then rounds to
milliseconds. These offsets are illustrative, not samples from a measured
uncertainty distribution. Taking ten periods reduces the per-period contribution
of a fixed stopwatch start/stop error; it does not remove systematic error.

![Synthetic timing records and their generating model](data/pendulum-study.csv){as=table #tbl-timings}

All lengths are in metres; `ten_periods_s` is in seconds; squared periods and
`residual_t2` are in seconds squared. The residual is derived from the free-intercept
fit below. [[#tbl-timings]] contains every input.

```plot {#fig-fit}
type: line
file: data/pendulum-study.csv
x: length_m
y: [measured_t2, ideal_t2]
markers: true
xlabel: Length (m)
ylabel: Squared period (s^2)
caption: Synthetic squared periods compared with the generating model
```

# Reproducible analysis

Save the following program in `examples/` and run it there, or adjust the CSV
path. It uses only Python's standard library.

```python {.numberLines title="pendulum_analysis.py"}
import csv
from math import pi, sqrt
from pathlib import Path
from statistics import mean

path = Path(__file__).resolve().parent / "data" / "pendulum-study.csv"
with path.open(newline="", encoding="utf-8") as handle:
    records = list(csv.DictReader(handle))
x = [float(row["length_m"]) for row in records]
y = [float(row["measured_t2"]) for row in records]
xbar, ybar = mean(x), mean(y)
slope = sum((a - xbar) * (b - ybar) for a, b in zip(x, y)) / sum(
    (a - xbar) ** 2 for a in x
)
intercept = ybar - slope * xbar
residuals = [b - (slope * a + intercept) for a, b in zip(x, y)]
rmse = sqrt(mean(error**2 for error in residuals))
print(f"slope={slope:.6f}, intercept={intercept:.6f}")
print(f"g={4 * pi**2 / slope:.4f} m/s^2; residual RMSE={rmse:.6f} s^2")
print("residuals:", [round(error, 6) for error in residuals])
```

The code fits ordinary least squares in the transformed variable. Squaring
noisy periods changes their error distribution, so this simple fit is not a
complete uncertainty analysis. A physical study should propagate timing and
length uncertainties and compare weighted or nonlinear fitting.

```plot {#fig-residual}
type: scatter
file: data/pendulum-study.csv
x: length_m
y: residual_t2
xlabel: Length (m)
ylabel: Residual in squared period (s^2)
caption: Measured T squared minus its fitted value; inspect patterns, not just size
```

[[#fig-residual]] separates the residuals from the large fitted trend.
A curved pattern would suggest investigating the model, while a single large
residual would suggest checking that record. Neither pattern diagnoses its own cause.

```plot {#fig-model-error}
type: function
expression: 100*((1 + x^2/16)-1)
domain: [0, 0.4]
xlabel: Release angle (radians)
ylabel: Leading period correction (%)
caption: Leading small-amplitude correction, 100 theta^2/16, as an approximation
```

The curve in [[#fig-model-error]] is a separate sensitivity calculation using
the leading finite-amplitude correction, not another dataset. The small-angle
model is the zeroth-order term; increasing release angle makes its approximation
less accurate. This plot is a prompt to test a model assumption before collecting
more decimal places.

# Results, limitations and conclusion

[[#fig-fit]] shows near agreement by construction. The free-intercept fit gives
$a=4.024753$ seconds squared per metre and $b=0.001268$ seconds squared.
The recovered gravity is $9.8089$ metres per second squared, compared with the
generating value of $9.81$. Residual RMSE is $0.007028$ seconds squared.
The printed residuals expose the small deliberate timing perturbations; do not
interpret their RMSE as a confidence interval on $g$.

::: remark title="A result is only as strong as its assumptions"
This example includes no air resistance, pivot friction, string mass, uncertainty
in the effective length, or real repeated trials. A small residual cannot exclude
a shared systematic error.
:::

An improved protocol would repeat each timing, randomize the order of lengths,
measure from pivot to bob centre, record release angle, and publish uncertainty
estimates with the raw records. The practical conclusion is methodological:
[[#eq-pendulum]] gives a testable relation, and reproducible records make its
assumptions inspectable.

**Replication challenge:** introduce a fixed 0.01 m length offset in the analysis.
Predict whether the slope or intercept changes, then explain the result.

::: bibtex
@misc{pendulum,
  author = {OpenStax},
  title = {University Physics Volume 1: 15.4 Pendulums},
  year = {2016},
  url = {https://openstax.org/books/university-physics-volume-1/pages/15-4-pendulums}
}
:::
