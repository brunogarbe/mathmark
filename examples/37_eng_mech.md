---
title: "Mass–Spring–Damper Systems"
subtitle: "Example 37: the eng-mech fence"
lang: en
abstract: >
  Draw lumped translational and rotational systems from their parts and connections, and let
  MathMark write the equations of motion and the undamped natural frequencies: one degree of
  freedom, a two-mass chain, a quarter-car suspension and two inertias on a shaft.
---

# Parts and connections

An `eng-mech` body lists the parts of a lumped-parameter system and how they connect. `ground NAME` is the
base; `mass NAME m=` is a translating body; `spring` and `damper` join two parts with `A--B`. Bodies are
placed by topology: the first ground is the base (at the bottom for `layout: vertical`, at the left for
`layout: horizontal`) and every body sits one step further out than the body it hangs on.

````markdown
```eng-mech {#fig-sdof caption="One mass on a spring and a damper"}
layout: horizontal
solve: true
---
ground wall
mass   m1 "m" m=2kg
spring k1 wall--m1 k=800N/m
damper c1 wall--m1 c=16N*s/m
force  F -> m1 right
coord  x1 m1 right
```
````

```eng-mech {#fig-sdof caption="One mass on a spring and a damper"}
layout: horizontal
solve: true
---
ground wall
mass   m1 "m" m=2kg
spring k1 wall--m1 k=800N/m
damper c1 wall--m1 c=16N*s/m
force  F -> m1 right
coord  x1 m1 right
```

A spring and a damper between the same two parts sit side by side. `force F -> m1 right` applies an external
force and `coord x1 m1 right` marks the displacement coordinate. With `solve: true` the equation of motion is
written under the drawing, together with the undamped natural frequency from $\det(K-\omega^2 M)=0$.

For [[#fig-sdof]]: $\omega_n=\sqrt{k/m}=\sqrt{800/2}=20\ \mathrm{rad/s}$ (3.18 Hz). The critical damping
is $2\sqrt{km}=80\ \mathrm{N\,s/m}$, so $c=16$ gives $\zeta=0.2$: lightly damped, with a ringing response.
(MathMark reports the undamped frequencies; the damping ratio follows from the numbers.)

# Two masses in a chain

Each extra part hangs on the one before it. Two modes appear: the masses can move together or against each
other, and the solver returns both frequencies.

```eng-mech {#fig-chain caption="Two coupled masses between a wall and a force"}
layout: horizontal
solve: true
---
ground wall
mass m1 m=2kg
mass m2 m=1kg
spring k1 wall--m1 k=200N/m
spring k2 m1--m2 k=100N/m
damper c2 m1--m2 c=3N*s/m
force F -> m2 right
```

The equations printed under [[#fig-chain]] are
$m_1\ddot x_1 + k_1x_1 + k_2(x_1-x_2) + c_2(\dot x_1-\dot x_2)=0$ and
$m_2\ddot x_2 + k_2(x_2-x_1) + c_2(\dot x_2-\dot x_1)=F$, and the two undamped natural frequencies are
7.07 rad/s and 14.14 rad/s.

# A quarter-car suspension

Switch to `layout: vertical` and the ground is at the bottom, like a road. This is the textbook
model of a car corner: the sprung mass (body), the suspension spring and damper, the unsprung mass (wheel),
and the tyre as a spring to the road.

```eng-mech {#fig-car caption="Quarter-car model"}
layout: vertical
solve: true
---
ground road
mass   ms "sprung"    m=300kg
mass   mu "unsprung"  m=40kg
spring ks ms--mu  k=16kN/m
damper cs ms--mu  c=1kN*s/m
spring kt mu--road k=190kN/m
force  F -> ms up
coord  x1 ms up;  coord x2 mu up
```

Statements can share a line with `;`. The natural frequencies of [[#fig-car]] are 1.12 Hz (the body bouncing
on the suspension, the "ride" mode) and 11.4 Hz (the wheel hopping on the tyre), a factor of ten apart as
suspension designers intend.

# Rotation: inertias, shafts and torques

Rotational parts use the same grammar with different names: `inertia` (with `J=`), `shaft` (a torsional spring
with a stiffness in N·m/rad), `rdamper` (a torsional damper) and `torque`. Inertias are drawn as disks and
the springs and dampers in a different colour.

```eng-mech {#fig-shaft caption="Two inertias on an elastic shaft"}
layout: horizontal
solve: true
---
ground bearing
inertia J1 "$J_1$" J=0.05kg*m^2
inertia J2 J=0.02kg*m^2
shaft  kt bearing--J1 k=120N*m/rad
shaft  k2 J1--J2 k=80N*m/rad
rdamper b2 J1--J2 c=0.5N*m*s/rad
torque T -> J1 ccw
coord  th2 J2 ccw
```

`torque T -> J1 ccw` draws a curved arrow over the disk (`cw` or `ccw`) and `coord` marks the angle. The
printed equations are $J\ddot\theta$ balances in the same form as the translational ones, and the natural
frequencies come from the same determinant.

# What the layout rules do

| Statement | Effect |
| --- | --- |
| `ground NAME` | the base; further grounds sit at the far end |
| `mass`, `inertia` | a body; `m=` / `J=` are optional, but the equations need them to give numbers |
| `spring`, `damper`, `shaft`, `rdamper` | a link `A--B`; several between the same pair sit side by side |
| `force F -> m up\|down\|left\|right`, `torque T -> J cw\|ccw` | an applied load |
| `coord x1 m up` | a displacement coordinate beside the body |

A part that no spring, damper or shaft joins to the rest is an error (`` `m3` is not connected to the rest of
the system ``), and so is a quantity of the wrong kind (`m=3m`, a length where a mass is expected).

# Try it

Double `k1` in [[#fig-chain]] and watch both frequencies rise; then remove `c2` to see the undamped
frequencies are unchanged, because damping does not enter $\det(K-\omega^2M)$.
