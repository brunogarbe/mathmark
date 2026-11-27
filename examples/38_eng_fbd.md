---
title: "Free-Body Diagrams in Five Steps"
subtitle: "Example 38: the eng-fbd fence"
lang: en
abstract: >
  Isolate a body, choose axes, add the loads, replace the supports by their reactions and
  label everything, then let MathMark solve the equilibrium or Newton equations. Particles,
  rigid bodies, friction, an incline, a pendulum, a banked curve, a cut beam and ropes over a
  pulley, each with the answer printed on the drawing.
---

# The five steps

A free-body diagram is drawn by following five steps, and each `eng-fbd` statement is one of them:
**isolate** the body (`body`), choose the **frame** (`frame:` in the header), add the **loads** (`force`,
`weight`, `couple`, `load`), **replace every support** by its reactions (`support`, `cable`, `on`) and
**label** everything, which is done for you. Unknowns are written `?` or come from supports and cables;
`solve: true` finds them.

Conventions used throughout: applied loads and weights are red, reactions green; an unknown carries a
symbolic label (`A_x`, `T_OA`) and its value once solved; and a **negative result means the real sense is
opposite while the arrow keeps its assumed direction**.

# A particle on two cables

A particle has no size, so every force acts through one point and there are two equations. `cable OA toward
(-3m, 4m)` replaces the cable by a tension along it, toward the given point.

````markdown
```eng-fbd {#fig-cables caption="A 500 N weight hung from two cables"}
analysis: static
solve: true
---
body   O particle
force  W 500N gravity at O
cable  OA toward (-3m, 4m)
cable  OB toward (4m, 3m)
```
````

```eng-fbd {#fig-cables caption="A 500 N weight hung from two cables"}
analysis: static
solve: true
---
body   O particle
force  W 500N gravity at O
cable  OA toward (-3m, 4m)
cable  OB toward (4m, 3m)
```

The two unknown tensions satisfy $-0.6\,T_{OA}+0.8\,T_{OB}=0$ and $0.8\,T_{OA}+0.6\,T_{OB}=500$, so
$T_{OA}=400\ \mathrm{N}$ and $T_{OB}=300\ \mathrm{N}$ in [[#fig-cables]]. MathMark checks that the
system is determinate: two unknowns, two equations.

# A rigid body: pin and cable

A rigid body adds the moment equation, so three unknowns can be solved. A `bar` runs from `A` at the origin
to `B`; a `pin` gives two reaction components, and `weight` puts the body's weight at its centre.

```eng-fbd {#fig-boom caption="A boom held by a pin and a cable"}
analysis: static
solve: true
---
body    AB rigid bar L=4m m=50kg
support A pin
cable   BC from B toward (0, 3m)
force   P 2kN gravity at B
weight
```

Taking moments about the pin, with the cable at 3-4-5 to the boom:
$0.6\,T\cdot4 = 2000\cdot4 + 490.3\cdot2$, so $T=3.74\ \mathrm{kN}$ in [[#fig-boom]], and the pin reaction is
$A_x=0.8\,T=2.99\ \mathrm{kN}$, $A_y=245\ \mathrm{N}$.

# Supports and what they provide

| Statement | Reactions drawn |
| --- | --- |
| `support A pin` or `hinge` | two forces, $A_x$ and $A_y$ |
| `support A roller` (also `rocker`, `smooth`, `slot`) | one force normal to the surface (`normal=left\|right\|up\|down\|@angle`) |
| `support A fixed` | two forces and a couple $M_A$ |
| `cable`, `link`, `spring` | one force along the member |
| `on ground\|incline ...` | a normal force, and friction when `rough` |

A distributed load is replaced by its resultant, and a couple is drawn as a curved arrow. A bar with a pin and
a roller carrying 2 kN/m over its 2 m length:

```eng-fbd {#fig-udl caption="A bar under a distributed load"}
analysis: static
solve: true
---
body AB rigid bar L=2m
support A pin
support B roller at (2m, 0)
load w=2kN/m over A..B
```

By symmetry each support carries half of the 4 kN resultant, $A_y=B=2\ \mathrm{kN}$. A pure couple instead
produces an equal and opposite pair:

```eng-fbd {#fig-couple caption="A couple on a pinned bar"}
analysis: static
solve: true
---
body AB rigid bar L=2m
support A pin
support B roller at (2m, 0)
couple M 100N*m ccw
```

The pair has to cancel the 100 N·m couple over a 2 m arm, so $A_y=+50\ \mathrm{N}$ and $B=-50\ \mathrm{N}$ in
[[#fig-couple]]: a negative value means the roller pulls rather than pushes.

# Friction: three laws

`on ground rough mu_s= mu_k= state=` adds the normal force $N$ and a friction force. The state picks the law:
`static` (friction $F$ unknown, checked against $\mu_sN$), `impending` ($F=\mu_sN$) or `sliding` ($F=\mu_kN$).
Friction is drawn opposite the motion, or the impending motion. `P ?` leaves the push unknown.

```eng-fbd {#fig-crate caption="A crate about to slide: friction is μs·N"}
analysis: static
solve: true
---
body   C rigid rect 1m x 0.8m m=40kg
on     ground rough mu_s=0.5 mu_k=0.4 state=impending
force  P ? @30deg at C.top_right
weight
```

Now $N=mg-P\sin30^\circ$ and $P\cos30^\circ=\mu_sN$, so $P=\mu_s mg/(\cos30^\circ+\mu_s\sin30^\circ)=175.7\ \mathrm{N}$
and $N=304.4\ \mathrm{N}$ in [[#fig-crate]]. For a rigid body the normal force acts where the moment equation
puts it: MathMark reports that $N$ acts 0.256 m from the centre of the base and checks that this is
inside it (otherwise the crate would tip).

# An incline, with axes along the slope

`frame: incline` turns the axes so that $x'$ runs along the slope and $y'$ is normal to it, and `components W`
draws the weight's components as dashed arrows. With the default `static` friction the friction force is an
unknown, and MathMark compares it with the limit.

```eng-fbd {#fig-incline caption="A block on a 30° incline"}
analysis: static
frame: incline
solve: true
---
body   B rigid rect 0.4m x 0.3m m=10kg
on     incline 30deg rough mu_s=0.3
force  P 50N @20deg at B.center
weight
components W
```

Along the slope, $P\cos20^\circ + F = mg\sin30^\circ$ gives $F=2.05\ \mathrm{N}$ up the slope, while
$\mu_sN=20.4\ \mathrm{N}$, so the block does not slip. MathMark prints that check under the drawing.

# Dynamics: the kinetic diagram

With `analysis: dynamic` the free-body diagram can be drawn next to its **kinetic diagram**, joined by an equals
sign: the sum of the forces equals the vector $m\mathbf a$ (hollow arrows), term by term. A pendulum
splits its acceleration into a tangential part $L\ddot\theta$ and a normal part $L\dot\theta^2$ toward the
pivot.

```eng-fbd {#fig-pendulum caption="A simple pendulum at 30°"}
analysis: dynamic
show: [fbd, kinetic]
---
support O pin at (0,0)
body    bob particle m=1kg
rope    O -- bob L=1m angle=30deg from down
weight  bob
accel   bob tangential L*theta_dd normal L*theta_d^2 toward O
```

Those accelerations are symbolic, so [[#fig-pendulum]] is drawn but not solved. When the motion is known
numerically, MathMark solves for it: a car on a banked curve moves on a circle of radius 50 m, and the
unknown speed comes out of Newton's second law. `path circle r= center= v=?` supplies the acceleration
$v^2/r$ toward the centre.

```eng-fbd {#fig-bank caption="A car on a frictionless banked curve"}
analysis: dynamic
solve: true
---
body   car particle m=1200kg
on     incline 15deg smooth
path   circle r=50m center=left v=?
weight
```

For a frictionless 15° bank, $N\cos15^\circ=mg$ and $N\sin15^\circ=mv^2/r$, so
$v=\sqrt{rg\tan15^\circ}=11.5\ \mathrm{m/s}$ in [[#fig-bank]], and $N=12.2\ \mathrm{kN}$.
`accel B up a` names an unknown acceleration `a` (the same name is one shared unknown), which is how a
simple block pushed by a force is solved:

```eng-fbd {#fig-push caption="A block pushed across a smooth floor"}
analysis: dynamic
solve: true
---
body B particle m=4kg
force F 20N right
accel B right a
weight
on ground smooth
```

# A beam, cut

A `deformable` body is a beam. `cut at 4m show N, V, M` cuts it and draws both pieces with the internal axial
force, shear force and bending moment that the other piece applies, as an equal and opposite pair.

```eng-fbd {#fig-cut caption="Internal forces at x = 4 m"}
analysis: static
solve: true
---
body     AB deformable bar L=6m
support  A pin;  support B roller
force    P 10kN gravity at 2m
cut      at 4m show N, V, M
```

The reactions of [[#fig-cut]] are $A_y=6.67\ \mathrm{kN}$ and $B=3.33\ \mathrm{kN}$. At the cut, the left piece
carries $V=3.33\ \mathrm{kN}$ and $M=6.67\ \mathrm{kN\,m}$. (Example 40 draws the whole shear and moment
diagrams of a beam, not just one cut.)

# Ropes over a pulley

A rope is massless and inextensible. Over an ideal pulley both sides carry one tension; a pulley with mass makes
them differ. `pulley P fixed at (0,0) r=0.1m m=2kg shape=disk` is a disk with $I=\tfrac12mr^2$, and
`rope A -- P:over -- B` passes the rope over the top. The `system` view is a schematic of the rig, the pulley's
name draws its own free-body diagram (with the axle reaction), and `kinetic` draws the $m\mathbf a$ and
$I\alpha$ terms.

```eng-fbd {#fig-atwood caption="An Atwood machine whose pulley has mass"}
analysis: dynamic
solve: true
show: [system, P, kinetic]
---
pulley P fixed at (0,0) r=0.1m m=2kg shape=disk
body   A particle m=3kg
body   B particle m=5kg
rope   A -- P:over -- B
weight A;  weight B
```

Because the pulley has mass, the tensions on the two sides differ, and
$(T_B-T_A)\,r=I\alpha$ with $\alpha=a/r$. The solution of [[#fig-atwood]] is $a=2.18\ \mathrm{m/s^2}$ (an ideal
pulley would give 2.45), $T_A=36.0\ \mathrm{N}$ and $T_B=38.1\ \mathrm{N}$.

A load held by a pull over a fixed pulley needs a `hand`, a free end whose pull direction you give:

```eng-fbd {#fig-pull caption="A pull over a fixed pulley: the axle reaction"}
analysis: static
solve: true
show: [P]
---
pulley P fixed at (0,0) r=0.1m axle pin
body   L particle m=10.19kg
rope   L -- P:over -- hand
force  hand ? @-60deg
weight L
```

The tension is the load's weight, about 100 N, on both sides. The axle has to resist both pulls, so $R$ is
their vector sum, 193 N at 15° from the vertical, as the pulley's own diagram in [[#fig-pull]] shows.

# Try it

Raise `mu_s` of [[#fig-incline]] to 0.6 and the answer does not change: static friction is whatever the
equations need, up to the limit. Lower it to 0.02 and the limit $\mu_sN\approx1.4\ \mathrm{N}$ is below the
2.05 N required, so MathMark reports that the block slips.
