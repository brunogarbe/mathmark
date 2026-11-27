---
title: "Engineering diagrams in Markdown"
subtitle: "Example 32: one fence per discipline, nine dialects at a glance"
lang: en
abstract: "One fenced language, eng-<dialect>, draws schematics, gate diagrams, waveforms, block diagrams, mass-spring-damper systems, free-body diagrams, beams and frames, response plots and optical layouts as SVG (HTML, Typst, Markdown) or TikZ (LaTeX), and can solve what it draws. This page shows one small block of each dialect; examples 33 to 41 teach each of them in depth."
---

# How the language works

Every block is a fence named `eng-<dialect>`. An optional YAML header, closed by a line of `---`, sets the
title, the symbol standard, the theme, `solve` and `show`; the rest of the block is the dialect's own
language. Three things are the same everywhere:

* **Units are checked.** `4.7uF`, `10kN` and `2.4GHz` are quantities, and a mass written as `3m` is an error,
  not a guess.
* **Labels are typeset.** Wherever a label is allowed, `$...$` takes math: `l=v_{in}`, `"$K_p + K_i/s$"`.
* **The fence line takes options** in the attribute style used elsewhere in MathMark: `{#fig-rc caption="..."
  width=320}`. An `id` makes the figure numbered and citable with `[[#fig-rc]]`.

With `solve: true` a dialect also computes what it draws and prints the result under the figure, so the numbers
come from the same description as the drawing. See [the language reference](../docs/plugins/engdiag.md) for every
statement.

| Fence | Draws | Example |
| --- | --- | --- |
| `eng-circuit` | analog and digital schematics from a netlist | `33_eng_circuit.md` |
| `eng-logic` | gate diagrams and truth tables from Boolean expressions | `34_eng_logic.md` |
| `eng-timing` | waveforms and register bit fields (WaveJSON) | `35_eng_timing.md` |
| `eng-block` | control, signal-processing and communication block diagrams | `36_eng_block.md` |
| `eng-mech` | mass-spring-damper and rotational lumped systems | `37_eng_mech.md` |
| `eng-fbd` | free-body and kinetic diagrams | `38_eng_fbd.md` |
| `eng-optics` | ray diagrams, lens layouts and laser benches | `39_eng_optics.md` |
| `eng-beam` | beams, frames and trusses | `40_eng_beam.md` |
| `eng-plot` | response plots and communication-link plots | `41_eng_plot.md` |

# Circuits

An lcapy-style netlist: `name node node value; direction, hints`. Nodes keep the place where they were first
drawn, so the netlist is also the layout. [[#fig-rc]] prints its transfer function.

````markdown
```eng-circuit {#fig-rc}
title: RC low-pass, $f_c = 1/(2\pi RC)$
solve: true
show: [diagram, transfer]
---
V1 1 0 ac 1; down, l=v_{in}
R1 1 2 10k; right
C1 2 0_2 100n; down, v=v_{out}
W 0 0_2; right
```
````

```eng-circuit {#fig-rc}
title: RC low-pass, $f_c = 1/(2\pi RC)$
solve: true
show: [diagram, transfer]
---
V1 1 0 ac 1; down, l=v_{in}
R1 1 2 10k; right
C1 2 0_2 100n; down, v=v_{out}
W 0 0_2; right
```

# Logic and timing

A Boolean expression becomes a gate diagram, and `solve: true` adds the truth table. Timing diagrams use
WaveDrom's WaveJSON, so existing WaveDrom sources paste in unchanged.

```eng-logic {#fig-adder caption="Half adder"}
solve: true
---
s = a xor b
carry = a and b
```

```eng-timing {#fig-spi caption="An SPI write"}
{ "signal": [
  { "name": "clk",  "wave": "p......." },
  { "name": "cs_n", "wave": "10.....1" },
  { "name": "mosi", "wave": "x=.=.=.x", "data": ["CMD", "ADDR", "DATA"] }
 ], "head": { "text": "SPI write", "tick": 0 } }
```

# Control, signal processing and communications

Blocks and connections. The layout runs left to right, feedback is routed underneath and an input that joins a
sum is drawn above it. `solve: true` combines the blocks into the closed-loop transfer function.

```eng-block {#fig-pi caption="Unity feedback with PI control and a disturbance"}
solve: true
show: [diagram, transfer, step]
---
r:  input  "$r(t)$"
e:  sum
C:  tf "$K_p + K_i/s$"  = (2 s + 1)/s
u:  sum
d:  input  "$d(t)$"
G:  tf "Plant"  = 1/(s^2 + 2 s + 1)
y:  output "$y(t)$"

r -> e -> C -> u -> G -> y
d -> u
y -> e [-]
```

# Mechanics and free bodies

Lumped parameters are placed by topology from the ground, and `solve: true` writes the equations of motion and
the natural frequencies. A free-body diagram isolates a body, adds its loads, replaces every support by its
reactions and solves for the unknowns.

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

```eng-fbd {#fig-boom caption="Boom held by a pin and a cable"}
analysis: static
solve: true
---
body    AB rigid bar L=4m m=50kg
support A pin
cable   BC from B toward (0, 3m)
force   P 2kN gravity at B
weight
```

# Beams, frames and trusses

A direct-stiffness solver handles determinate and indeterminate structures. A positive load is up, a negative one
down; `show` picks the panels, all drawn on one shared length axis.

```eng-beam {#fig-beam caption="Simply supported beam with a point load, a UDL and an applied moment"}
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

# Response plots and signals

`eng-plot` draws one panel per line. A system is a transfer function, so the margins and the overshoot are
results, not annotations.

```eng-plot {#fig-checks caption="Open-loop design checks for G = 10/(s(s+2)(s+5))"}
sys G = 10/(s (s + 2)(s + 5))
bode   G  w=0.1..100rad/s  margins
step   feedback(G, 1)  t=0..10s
rlocus G
nyquist G
```

# Optics

`mode: paraxial` draws textbook ray diagrams and finds the image with ray-transfer matrices; [[#fig-lens]] forms
an inverted image of the same size at twice the focal length. `mode: sequential` traces real rays through a lens
prescription and `mode: bench` lays out lasers and mirrors.

```eng-optics {#fig-lens caption="A single lens at 2f, f = 50 mm"}
mode: paraxial
show: [diagram, image]
---
object  h=5mm             @0
lens    L1 f=50mm D=25mm  @100mm
image   auto
rays    principal
```

# Citing the figures

The figures are cited like any other: [[#fig-checks]] gives the margins of the plant that [[#fig-pi]] controls,
[[#fig-beam]] has the reactions of a beam, and [[#fig-boom]] the tension in a cable. Each of the nine
examples listed in the table above repeats this pattern with more depth, more variants and the hand calculation
that checks the printed numbers.
