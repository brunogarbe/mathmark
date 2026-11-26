---
title: "Close the Loop on a Slow Sensor"
subtitle: "Block diagrams, analytic responses and a Python simulation"
lang: en
abstract: >
  Start with a first-order plant, add proportional feedback, and distinguish a
  faster response from accurate reference tracking. Compare numerical simulation
  with analytic curves before adding an actuator limit.
---

# State the plant before choosing the controller

Use a dimensionless teaching plant with time in seconds:

$$
2\frac{dy}{dt}+y=u,\qquad G(s)=\frac{1}{2s+1}.
$$ {#eq-plant}

Assume zero initial condition, an exactly known model and an ideal measurement.
The plant reaches about 63.2% of its unit-step final value after two seconds.
This is an original example; the
[python-control feedback API](https://python-control.readthedocs.io/en/stable/generated/control.feedback.html)
documents the negative-feedback convention used below [@feedback].

```mermaid {#fig-loop caption="Proportional control with negative unity feedback"}
flowchart LR
  R[Reference r] --> S((Sum))
  S -->|error e| C[Controller K]
  C -->|input u| P["Plant 1 / (2s + 1)"]
  P --> Y[Output y]
  Y -->|subtract measured y| S
```

[[#fig-loop]] means $e=r-y$ and $u=Ke$. The subtraction is essential:
positive feedback would produce a different denominator and different stability.

# Derive the answer before simulating

Substituting the controller into [[#eq-plant]] gives:

$$
2\frac{dy}{dt}+(1+K)y=Kr,\qquad
\frac{Y(s)}{R(s)}=\frac{K}{2s+1+K}.
$$ {#eq-closed}

For a unit step and $K>-1$, the stable response approaches $K/(1+K)$ and
has time constant $2/(1+K)$. With $K=2$, the time constant becomes two thirds
of a second, but the final output is only two thirds. Faster does not mean
zero tracking error.

For an exact nominal model, a reference prefilter $N=(1+K)/K$ with $K>0$
in $u=K(Nr-y)$ restores unit steady-state gain. This scales the command; it
does not provide integral action or guarantee rejection of constant disturbances.

```plot {#fig-response}
type: line
file: data/control-response.csv
x: time_s
y: [open_loop, feedback, prefilter]
xlabel: Time (s)
ylabel: Output y
caption: Exact responses - plant alone, K=2 feedback, and K=2 with N=1.5
```

The data in [[#fig-response]] is calculated from exponentials by
`generate_learning_assets.py`, not sampled from a physical sensor.

# Simulate with a transparent time step

```python {.numberLines title="feedback_lab.py"}
from math import exp


def simulate(dt=0.01, duration=6.0, gain=2.0, prefilter=1.5, limit=None):
    y = 0.0
    rows = [(0.0, y)]
    for step in range(round(duration / dt)):
        u = gain * (prefilter - y)  # Unit reference.
        if limit is not None:
            u = max(-limit, min(limit, u))
        y += dt * (-y + u) / 2.0   # Explicit Euler update.
        rows.append(((step + 1) * dt, y))
    return rows


for dt in (0.02, 0.01, 0.005):
    rows = simulate(dt=dt)
    error = max(abs(y - (1 - exp(-1.5 * t))) for t, y in rows)
    print(f"dt={dt:.3f}: maximum trajectory error={error:.6f}")

limited = simulate(limit=1.5)
print(f"With actuator limit: y(6)={limited[-1][1]:.6f}")
```

Reducing the time step should reduce the unsaturated numerical error. If it
does not, check the equation and update order before tuning the controller.
For this linear Euler discretization, stability requires
$|1-(1+K)\Delta t/2|<1$. The first three runs satisfy that condition.

The prefiltered command initially asks for $u=3$. With `limit=1.5` the actuator
cannot supply it, so the exact linear response no longer applies. This is a
proportional controller: there is no integrator state here to wind up.

# Cross-check with a control library

This optional second program requires `numpy` and `control` in the environment
where you run the snippet; they are not MathMark rendering dependencies.

```python {.numberLines title="library_crosscheck.py"}
import control as ct
import numpy as np

plant = ct.tf([1], [2, 1])
closed = ct.feedback(2 * plant, 1)
time = np.linspace(0, 6, 601)
response = ct.step_response(1.5 * closed, time)
expected = 1 - np.exp(-1.5 * response.time)
assert np.max(np.abs(response.outputs - expected)) < 1e-6
print(f"Nominal unit-reference final gain: {ct.dcgain(1.5 * closed):.3f}")
```

The library's [step-response documentation](https://python-control.readthedocs.io/en/stable/generated/control.step_response.html)
describes the returned time-response object [@step].

**Experiment:** add a constant disturbance at the plant input. Does the
prefilter still give perfect tracking? Then increase `gain` while keeping the
Euler time step fixed and predict when numerical instability appears.

::: bibtex
@misc{feedback,
  author = {Python Control Developers},
  title = {Python Control Systems Library: control.feedback},
  year = {n.d.},
  url = {https://python-control.readthedocs.io/en/stable/generated/control.feedback.html}
}
@misc{step,
  author = {Python Control Developers},
  title = {Python Control Systems Library: control.step_response},
  year = {n.d.},
  url = {https://python-control.readthedocs.io/en/stable/generated/control.step_response.html}
}
:::
