---
title: "Shear and Moment Diagrams, Frames and Trusses"
subtitle: "Example 40: the eng-beam fence"
lang: en
abstract: >
  Describe a beam, a frame or a truss by its supports and loads and get the reactions, the shear
  and bending-moment diagrams, the deflection and the member forces. Determinate and indeterminate
  structures are solved by the direct stiffness method, and every answer is checked against a textbook
  formula.
---

# Loads, supports and sign conventions

An `eng-beam` block is a `beam` line followed by its supports and loads, positioned with `@` (a length
measured from the left end). **A positive load is up and a negative load is down.** A moment is `ccw` or `cw`.
The bending moment is plotted **sagging positive, upward**; the shear at a section is the sum of the vertical
forces to its left, upward positive.

| Statement | Meaning |
| --- | --- |
| `beam AB L=6m E=200GPa I=8e-6m^4` | the beam; `E` and `I` are needed only for deflection |
| `support pin\|roller\|fixed @x` | pin: holds x and y; roller: y; fixed: x, y and rotation (ends only) |
| `load point -10kN @2m` | a point load |
| `load udl -5kN/m @2m..6m`, `load ramp -2kN/m -8kN/m @1m..5m` | uniform and linearly varying loads |
| `moment 3kN*m @4m ccw` | an applied moment |

# Simply supported: point load

````markdown
```eng-beam {#fig-point caption="A simply supported beam with a central point load"}
solve: true
show: [diagram, shear, moment, deflection]
---
beam AB L=6m E=200GPa I=8e-6m^4
support pin    @0
support roller @6m
load point -12kN @3m
```
````

```eng-beam {#fig-point caption="A simply supported beam with a central point load"}
solve: true
show: [diagram, shear, moment, deflection]
---
beam AB L=6m E=200GPa I=8e-6m^4
support pin    @0
support roller @6m
load point -12kN @3m
```

The panels of [[#fig-point]] share one length axis. By symmetry $A_y=B_y=P/2=6\ \mathrm{kN}$; the shear is
$+6\ \mathrm{kN}$ on the left half and $-6\ \mathrm{kN}$ on the right, jumping by $P$ at the load; the
moment rises linearly to $PL/4=18\ \mathrm{kN\,m}$ at midspan; and the deflection is
$PL^3/(48EI)=33.8\ \mathrm{mm}$ downward. The panels are filled by sign, so the shear is blue where it is
positive and red where it is negative.

# Uniform load

A uniform load makes the shear linear and the moment a parabola. Where the shear crosses zero the moment is
at its maximum, which MathMark labels.

```eng-beam {#fig-udl caption="A simply supported beam under a uniform load"}
solve: true
show: [diagram, shear, moment, deflection]
---
beam AB L=6m E=200GPa I=8e-6m^4
support pin    @0
support roller @6m
load udl -8kN/m @0..6m
```

Here $w=8\ \mathrm{kN/m}$ and $L=6\ \mathrm{m}$ give $R=wL/2=24\ \mathrm{kN}$, $M_{max}=wL^2/8=36\ \mathrm{kN\,m}$ at
midspan and $\delta_{max}=5wL^4/(384EI)=84.4\ \mathrm{mm}$, matching [[#fig-udl]].

# Mixed loads and an applied moment

Loads combine by superposition. A moment applied at a point shows up as a **jump** in the moment diagram.

```eng-beam {#fig-mixed caption="A point load, a uniform load and an applied moment"}
solve: true
show: [diagram, shear, moment, deflection]
---
beam AB  L=6m  E=200GPa  I=8e-6m^4
support pin     @0
support roller  @6m
load point  -10kN    @2m
load udl    -5kN/m   @2m..6m
moment       3kN*m   @4m  ccw
```

Moments about the pin give $6B_y=10\cdot2+20\cdot4-3$, so $B_y=16.17\ \mathrm{kN}$ and $A_y=13.83\ \mathrm{kN}$. The
shear in [[#fig-mixed]] changes sign 2.77 m from the pin, where the moment reaches its maximum of
29.1 kN·m, and the 3 kN·m couple appears as the small step in the moment diagram at 4 m.

# A cantilever

A `fixed` end holds position and rotation, so the reactions include a moment. The shear is largest at the wall
and the moment is negative (hogging) everywhere.

```eng-beam {#fig-cantilever caption="A cantilever with a tip load and a uniform load"}
solve: true
show: [diagram, shear, moment, deflection]
---
beam C L=3m E=200GPa I=8e-6m^4
support fixed @0
load point -5kN @3m
load udl -2kN/m @0..3m
```

At the wall $A_y=5+2\cdot3=11\ \mathrm{kN}$ and $M_A=5\cdot3+2\cdot3\cdot1.5=24\ \mathrm{kN\,m}$; the tip deflection is
$PL^3/(3EI)+wL^4/(8EI)=40.8\ \mathrm{mm}$, which is what [[#fig-cantilever]] reports.

# An overhang and a negative reaction

A load beyond the last support makes the beam hog over the support, and the reaction at the other support
acts *downward*. MathMark draws a negative reaction as an arrow pointing the other way.

```eng-beam {#fig-overhang caption="A beam overhanging its right support"}
solve: true
show: [diagram, shear, moment]
---
beam AB L=6m
support pin    @0
support roller @4m
load point -10kN @6m
```

Moments about the pin give $4B_y=10\cdot6$, so $B_y=15\ \mathrm{kN}$ and $A_y=-5\ \mathrm{kN}$: the pin has to
pull the beam *down*. The moment is $-20\ \mathrm{kN\,m}$ at the roller, the most negative value in
[[#fig-overhang]]. No section properties are given, so the deflection views are not offered; forces and moments
of a determinate beam do not depend on them.

# Indeterminate beams

With more supports than the equilibrium equations can determine, the reactions depend on the stiffness. A
propped cantilever (fixed at one end, roller at the other) and a beam fixed at both ends are the classic cases;
MathMark reports the degree of indeterminacy.

```eng-beam {#fig-propped caption="A propped cantilever under a uniform load"}
solve: true
show: [diagram, shear, moment]
---
beam AB L=4m
support fixed  @0
support roller @4m
load udl -10kN/m @0..4m
```

For a propped cantilever the textbook reactions are $B=3wL/8=15\ \mathrm{kN}$, $A_y=5wL/8=25\ \mathrm{kN}$ and
$M_A=wL^2/8=20\ \mathrm{kN\,m}$, which [[#fig-propped]] reproduces.

```eng-beam {#fig-fixed caption="A beam fixed at both ends"}
solve: true
show: [diagram, shear, moment, deflection]
---
beam AB L=6m E=200GPa I=8e-6m^4
support fixed @0
support fixed @6m
load udl -8kN/m @0..6m
```

Fixing both ends cuts the midspan moment to $wL^2/24=12\ \mathrm{kN\,m}$ and the deflection to
$wL^4/(384EI)=16.9\ \mathrm{mm}$ (compare [[#fig-udl]]) at the price of hogging moments of
$wL^2/12=24\ \mathrm{kN\,m}$ at the walls. A continuous beam over several supports is written the same way:

```eng-beam {#fig-continuous caption="Two equal spans on three supports"}
solve: true
show: [diagram, shear, moment]
---
beam AB L=8m
support pin    @0
support roller @4m
support roller @8m
load udl -10kN/m @0..8m
```

For two equal spans $l=4\ \mathrm{m}$ under $w=10\ \mathrm{kN/m}$ the textbook reactions are
$3wl/8=15\ \mathrm{kN}$ at each end and $10wl/8=50\ \mathrm{kN}$ at the middle support, and the hogging moment
over the middle support is $wl^2/8=20\ \mathrm{kN\,m}$. [[#fig-continuous]] reproduces all of them.

# A portal frame

`node` and `member` lines describe frames. Position a load at a node (`@B`), on a member (`@BC.mid`,
`@BC.2m`) or along a whole member (`load udl w @BC`). The moment diagram is drawn on the members on the
**tension side**, and `displaced` shows the deflected shape, exaggerated by a printed factor.

````markdown
```eng-beam {#fig-portal caption="A fixed-base portal frame"}
show: [diagram, moment, displaced]
---
node A (0,0);  node B (0,4m);  node C (6m,4m);  node D (6m,0)
member AB E=200GPa I=8e-5m^4;  member BC E=200GPa I=8e-5m^4;  member CD E=200GPa I=8e-5m^4
support fixed A;  support fixed D
load point  -20kN @BC.mid
load point   5kN  @B  right
```
````

```eng-beam {#fig-portal caption="A fixed-base portal frame"}
show: [diagram, moment, displaced]
---
node A (0,0);  node B (0,4m);  node C (6m,4m);  node D (6m,0)
member AB E=200GPa I=8e-5m^4;  member BC E=200GPa I=8e-5m^4;  member CD E=200GPa I=8e-5m^4
support fixed A;  support fixed D
load point  -20kN @BC.mid
load point   5kN  @B  right
```

This frame is statically indeterminate to the third degree: nine member equations and six reactions on four
joints. The check that the reactions of [[#fig-portal]] are consistent is that they balance the loads:
$A_x+D_x+5=0$ in kN and $A_y+D_y=20$. The corners carry the largest moments, and the sway load pushes the frame
to the right.

# A truss

`member AB truss` makes pin-jointed bars that carry only axial force. All members of a structure are either
`truss` or rigid. The `axial` view draws each bar blue for tension and red for compression, with its force.

```eng-beam {#fig-truss caption="A symmetric truss: the inner diagonals carry no force"}
show: [diagram, axial]
---
node A (0,0); node B (4m,0); node C (8m,0); node D (2m,3m); node E (6m,3m)
member AB truss; member BC truss; member AD truss; member DB truss
member BE truss; member EC truss; member DE truss
support pin A; support roller C
load point -30kN @D
load point -30kN @E
```

The loads are symmetric, so $A_y=C_y=30\ \mathrm{kN}$. By the method of joints at $A$, the end diagonal carries
$30/\sin\theta=30\sqrt{13}/3=36.06\ \mathrm{kN}$ in compression, the bottom chord $AB$ is in tension at
$20\ \mathrm{kN}$ and the top chord $DE$ in compression at the same value. The inner diagonals $DB$ and
$BE$ are zero-force members in [[#fig-truss]], drawn dashed.

# What the solver does

Every structure is solved by the direct stiffness method for planar Euler–Bernoulli frames, in pure Python with
dense matrices (up to 80 nodes). A structure that is a mechanism, such as a beam with only one roller, is an
error (`the structure is unstable`). A beam held only by rollers is held horizontally at its first node, so it takes
vertical loads only. Section properties default to $E=200\ \mathrm{GPa}$, $I=8\times10^{-6}\ \mathrm{m^4}$ for
forces and moments, but `deflection` and `displaced` need them written.

# Try it

Move the 12 kN load in [[#fig-point]] to `@2m` and see the moment peak shift under it ($Pab/L=16\ \mathrm{kN\,m}$).
Then change the supports of [[#fig-portal]] to pins (`support pin A; support pin D`): the frame becomes
indeterminate to the first degree only, and the moments at the bases drop to zero.
