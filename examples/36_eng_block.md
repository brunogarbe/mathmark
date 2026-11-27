---
title: "Block Diagrams from Control to RF"
subtitle: "Example 36: the eng-block fence"
lang: en
abstract: >
  Describe signal flow with blocks and arrows. Close a loop around a first-order plant,
  add integral action and a disturbance, read the closed-loop transfer function, the step
  response and the Bode plot, then use the same syntax for a DSP loop and a radio chain.
---

# Blocks and chains

An `eng-block` body has two kinds of line. A **block** is `name: kind "label" params`; a **chain** is
`a -> b -> c`. After a hop, brackets set the sign, the side or the label of that connection: `y -> e [-]`
makes the signal `y` enter the sum `e` with a minus sign. The layout runs left to right; connections that go
back (feedback) are routed underneath, and an input that joins a sum is drawn above or below it.

````markdown
```eng-block {#fig-p caption="Proportional control of a first-order plant"}
solve: true
show: [diagram, transfer, step]
---
r: input  "$r$"
e: sum
K: gain   "K" = 4
G: tf     "Plant" = 1/(2 s + 1)
y: output "$y$"

r -> e -> K -> G -> y
y -> e [-]
```
````

```eng-block {#fig-p caption="Proportional control of a first-order plant"}
solve: true
show: [diagram, transfer, step]
---
r: input  "$r$"
e: sum
K: gain   "K" = 4
G: tf     "Plant" = 1/(2 s + 1)
y: output "$y$"

r -> e -> K -> G -> y
y -> e [-]
```

A transfer function follows `=` and is written in `s` (juxtaposition multiplies, `^` raises to an integer
power). With `solve: true` MathMark writes the signal equations of the whole diagram and solves them exactly:
for [[#fig-p]] the closed loop is
$T(s)=\dfrac{K}{2s+1+K}=\dfrac{4}{2s+5}$. The pole moved from $-0.5$ to $-2.5$, so the loop is five times
faster, but the DC gain is $K/(1+K)=0.8$: the output settles at 80 % of the reference. Speed and
accuracy are different goals, which the step plot makes visible.

# Integral action and a disturbance

A disturbance enters a sum like any other signal. A second input that joins a sum is drawn straight above it.
Replacing the gain by a PI controller $C(s)=(2s+1)/s$ removes the steady-state error:

```eng-block {#fig-pi caption="PI control of a second-order plant with a disturbance"}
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

The transfer function printed under [[#fig-pi]] is
$T(s)=(2s+1)/(s^3+2s^2+3s+1)$ from $r$ to $y$ (the first input to the first output). Its DC gain is exactly 1,
because the integrator forces the error to zero, and its poles all have negative real parts, so the
loop is stable. Both facts are returned in `results["transfer"]`, with the poles, zeros and a `stable` flag.

# Frequency response of a chain

Ask for `bode` instead of `step` to see the frequency response of the same kind of chain. Without a loop, the
`transfer` is the product of the blocks.

```eng-block {#fig-bode caption="A gain and an integrating plant"}
solve: true
show: [diagram, transfer, bode]
---
u: input "$u$"
K: gain "K" = 10
G: tf = 1/(s (s + 2))
y: output "$y$"
u -> K -> G -> y
```

A block with no label draws its transfer function as a fraction. The integrator makes the magnitude fall at
$-20$ dB/decade at low frequency and the phase start at $-90^\circ$, as the plot shows.

# Branches and parallel paths

A `junction` makes a branch explicit and `sumsigma` draws a summing block with $\Sigma$. A parallel
path adds a second route from the junction to the sum:

```eng-block {#fig-parallel caption="A filter in parallel with a gain"}
solve: true
show: [diagram, transfer]
---
x:   input "$x$"
j:   junction
H1:  tf = (s + 1)/(s + 3)
H2:  gain "2"
sum: sumsigma
y:   output "$y$"

x -> j -> H1 -> sum -> y
j -> H2 -> sum
```

The two paths add: $y/x = (s+1)/(s+3) + 2 = (3s+7)/(s+3)$.

# A DSP loop

Discrete-time diagrams use `delay`, `gain` and `sum` the same way. The diagram below is the first-order
recursive filter $y[n] = x[n] + 0.5\,y[n-1]$. (A delay has no transfer function in $s$, so this one is
only drawn.)

```eng-block {#fig-iir caption="A first-order recursive filter"}
x:  input "$x[n]$"
s:  sum
d:  delay
g:  gain "0.5"
y:  output "$y[n]$"

x -> s -> y
s -> d -> g
g -> s
```

# A communications chain

The communication blocks (`antenna`, `mixer`, `oscillator`, `filter`, `amp`, `adc`, `dac`, `mod`, `demod`,
`channel`, ...) take parameters with units that are checked: `f0=2.4GHz`, `gain=20dB`. A mixer fed
from the side by an oscillator is the usual shape of a receiver.

```eng-block {#fig-rx caption="Superheterodyne receiver front end"}
library: rf
---
ant: antenna
bpf: filter band "RF BPF"  f0=2.4GHz
lna: amp "LNA"  gain=20dB
mix: mixer
lo:  oscillator "LO"  f=2.33GHz
if:  filter band "IF BPF"  f0=70MHz
adc: adc

ant -> bpf -> lna -> mix -> if -> adc
lo -> mix
```

The LO at 2.33 GHz mixes the 2.4 GHz signal down to $2.4-2.33=70\ \mathrm{MHz}$, the intermediate frequency of
the second filter. A source that feeds a block which already has an input, like the LO, is drawn above that
block; a second one goes below it, and `lo -> mix [bottom]` puts a source there explicitly.

```eng-block {#fig-link caption="A transmit-receive link"}
bits: input "bits"
mod:  mod "QPSK"
pa:   amp "PA" gain=30dB
ch:   channel "AWGN"
dem:  demod "QPSK"
out:  output "bits"

bits -> mod -> pa -> ch -> dem -> out
```

# Kinds at a glance

| Kind | Draws |
| --- | --- |
| `input`, `output`, `junction`, `scope` | terminals, a branch dot, a scope |
| `sum`, `sumsigma` | a summing circle (signs from the connections), or one with $\Sigma$ |
| `tf`, `gain`, `integrator`, `derivative`, `delay`, `block` | rectangles and a triangle |
| `antenna`, `mixer`, `oscillator`, `filter low\|high\|band\|notch`, `amp`, `lna`, `vga` | RF symbols |
| `adc`, `dac`, `mod`, `demod`, `modem`, `channel`, `circulator`, `isolator`, `coupler`, `speaker`, `switch` | labelled boxes and small symbols |

# Try it

In [[#fig-p]] change `K` to 20: the pole moves to $-10.5$ and the DC gain rises to $20/21\approx0.95$. The
loop gets faster *and* more accurate, at the price of needing a larger actuator.
