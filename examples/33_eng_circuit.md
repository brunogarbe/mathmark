---
title: "From a Netlist to a Transfer Function"
subtitle: "Example 33: the eng-circuit fence"
lang: en
abstract: >
  Draw analog circuits from an lcapy-style netlist, let MathMark solve them in exact
  arithmetic, and read the transfer function off the result: a low-pass filter, a
  voltage divider, a series RLC circuit and an op-amp amplifier, then transistors,
  diodes, switches and the IEC symbol set.
---

# The netlist is the layout

An `eng-circuit` block is a list of components, one per line: `name node node value`, then a
semicolon and hints. The first node of a component stays where it already is, and the hint
(`right`, `left`, `up`, `down`) says where the second node goes. A node that was placed earlier is
never moved, so the same few lines describe the connections *and* the picture. Node `0` is ground;
`0_2` is a second drawn place of node `0`, joined to it by the wire `W`.

````markdown
```eng-circuit {#fig-rc caption="RC low-pass filter"}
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

```eng-circuit {#fig-rc caption="RC low-pass filter"}
title: RC low-pass, $f_c = 1/(2\pi RC)$
solve: true
show: [diagram, transfer]
---
V1 1 0 ac 1; down, l=v_{in}
R1 1 2 10k; right
C1 2 0_2 100n; down, v=v_{out}
W 0 0_2; right
```

Values carry units and prefixes: `10k` is $10\ \mathrm{k\Omega}$ and `100n` is $100\ \mathrm{nF}$. `l=` replaces a component's
label, and `v=` draws the voltage across it with its polarity (the output of [[#fig-rc]]).

With `solve: true` MathMark analyses the circuit by modified nodal analysis, using exact fractions
rather than floating point. The input is the first source and the output is the voltage across the first
component that has a `v=` label, so [[#fig-rc]] prints

$$
H(s)=\frac{1000}{s+1000}.
$$

The single pole is at $-1000\ \mathrm{rad/s}$, so the corner frequency is
$f_c = 1000/(2\pi) \approx 159\ \mathrm{Hz}$, exactly $1/(2\pi RC)$ for $R=10\ \mathrm{k\Omega}$ and
$C=100\ \mathrm{nF}$. The poles, zeros and DC gain are also returned in the block's `results`.

# A divider, solved

The same lines work for a DC circuit. A transfer function with no `s` in it is just a ratio.

````markdown
```eng-circuit {#fig-divider caption="A loaded voltage divider"}
solve: true
show: [diagram, transfer]
---
V1 1 0 dc 12; down
R1 1 2 1k; right
R2 2 0_2 2.2k; down, v=v_o
W 0 0_2; right
```
````

```eng-circuit {#fig-divider caption="A loaded voltage divider"}
solve: true
show: [diagram, transfer]
---
V1 1 0 dc 12; down
R1 1 2 1k; right
R2 2 0_2 2.2k; down, v=v_o
W 0 0_2; right
```

[[#fig-divider]] has $v_o/v_1 = R_2/(R_1+R_2) = 2.2/3.2 = 11/16$, which MathMark prints as the exact
fraction. For a 12 V source that is 8.25 V across $R_2$.

# A second-order circuit

Add an inductor and the transfer function becomes second order. A `step` source is drawn as a source
circle; only its type changes.

```eng-circuit {#fig-rlc caption="Series RLC circuit, output across the capacitor"}
solve: true
show: [diagram, transfer]
---
V1 1 0 step 1; down
R1 1 2 10; right
L1 2 3 1m; right
C1 3 0_2 10u; down, v=v_C
W 0 0_2; right
```

The result is $H(s)=\omega_0^2/(s^2+2\zeta\omega_0 s+\omega_0^2)$ with
$\omega_0 = 1/\sqrt{LC} = 10^4\ \mathrm{rad/s}$ and $\zeta=\tfrac{R}{2}\sqrt{C/L}=0.5$, so the poles are
$-5000\pm j\,8660$. A damping ratio of 0.5 means the step response overshoots by about 16 %. The block
returns the poles as `results["transfer"]["poles"]`.

# Op-amps and the order of the lines

An ideal op-amp is `E out ref opamp in+ in-`. Because nodes keep their first position, the feedback
resistor of [[#fig-inverting]] is routed *over* the amplifier by lifting a node with a wire (`W 1 1u; up`),
running the resistor along the top and dropping back to the output.

```eng-circuit {#fig-inverting caption="Inverting amplifier"}
solve: true
show: [diagram, transfer]
---
V1 vin 0 ac 1; down, l=v_{in}
R1 vin 1 10k; right
E1 out 0 opamp 0_9 1; right, v=v_{out}
W 1 1u; up
R2 1u 2u 100k; right, l=R_f
W 2u out; down
W 0_9 0; down
```

The solver finds $v_{out}/v_{in}=-10$, which is $-R_f/R_1$. Nodes can have any name: `vin` and `out` are
as good as numbers.

# Transistors, diodes and switches

Three-terminal parts list their nodes in a fixed order: `Q collector base emitter npn|pnp` and
`M drain gate source nmos|pmos`. They are drawn but not solved (they are not linear), and `solve: true`
says so in a note instead of guessing.

```eng-circuit {#fig-ce caption="Common-emitter amplifier stage"}
W 1 1_2; up
Rc 1 2 4.7k; down
Q1 2 3 4 npn; right
Re 4 0 1k; down
Rb 1b 3 100k; down
W 1 1b; left
```

Diodes take an optional kind (`led`, `zener`), and `SW` is a switch that is open unless it is `nc`.

```eng-circuit {#fig-led caption="A battery, a switch, a resistor and an LED"}
V1 1 0 battery 9; down
SW1 1 2 nc; right
R1 2 3 470; right
D1 3 0_2 led; down
W 0 0_2; right
```

With a forward drop of about 2 V, the $470\ \Omega$ resistor in [[#fig-led]] would pass roughly
$(9-2)/470 \approx 15\ \mathrm{mA}$.

# The IEC symbol set

`symbols: iec` replaces the zigzag resistor and the coil with boxes. Nothing else about the netlist changes.

```eng-circuit {#fig-iec caption="The filter with IEC symbols"}
symbols: iec
---
V1 1 0 ac 1; down, l=v_{in}
R1 1 2 10k; right
L1 2 3 5m; right
C1 3 0_2 100n; down, v=v_{out}
W 0 0_2; right
```

# SPICE netlists

A SPICE file says what is connected, not where it goes, so MathMark lays it out for you: the first signal
source stands at the left, parts in series run along the top, parts to ground hang down onto one ground bus,
and a part that closes a loop (feedback around an op-amp, a part across another) is bridged over the top.
Name the file with `spice:` in the header (or `{spice=file.cir}` on the fence line); it is read from the folder
of the document, and nothing outside that folder is ever read.

````markdown
```eng-circuit {#fig-spice-rc caption="The RC filter, read from a SPICE file"}
spice: spice/rc_lowpass.cir
solve: true
output: out
---
```
````

```eng-circuit {#fig-spice-rc caption="The RC filter, read from a SPICE file"}
spice: spice/rc_lowpass.cir
solve: true
output: out
---
```

The file is `examples/spice/rc_lowpass.cir`: a title line, a source, two parts and a `.ac` card. `output: out` names the
node whose voltage is the output (`input:` names the source, the first one by default), so `solve` prints the same
$H(s)=1000/(s+1000)$ as the lcapy version above. SPICE suffixes are read the SPICE way (`meg` is mega, a lone
`m` is milli), and the title becomes the figure title.

A SPICE block can also sit in the document: say `netlist: spice` and write the netlist below the `---`.
An `E` source with a gain of $10^4$ or more is an ideal op-amp, so the inverting amplifier needs no special
syntax; the transistor takes its type from the `.model` card.

````markdown
```eng-circuit {#fig-spice-inv caption="Inverting amplifier in SPICE"}
netlist: spice
solve: true
output: out
---
* inverting amplifier
Vin in 0 AC 1
R1 in inn 10k
Rf inn out 100k
E1 out 0 0 inn 1e6
RL out 0 10k
```
````

```eng-circuit {#fig-spice-inv caption="Inverting amplifier in SPICE"}
netlist: spice
solve: true
output: out
---
* inverting amplifier
Vin in 0 AC 1
R1 in inn 10k
Rf inn out 100k
E1 out 0 0 inn 1e6
RL out 0 10k
```

[[#fig-spice-inv]] has $v_{out}/v_{in}=-10$ again. A bigger file works the same way: [[#fig-spice-ce]] is
`examples/spice/common_emitter.cir`, with its supply, bias divider, coupling capacitors and load.

````markdown
```eng-circuit {#fig-spice-ce spice=spice/common_emitter.cir caption="Common-emitter stage, from a SPICE file"}
```
````

```eng-circuit {#fig-spice-ce spice=spice/common_emitter.cir caption="Common-emitter stage, from a SPICE file"}
```

A file with several `.subckt` definitions draws the one you name with `subckt:`:

````markdown
```eng-circuit {#fig-spice-hp spice=spice/filters.cir caption="The high-pass subcircuit"}
subckt: highpass
---
```
````

```eng-circuit {#fig-spice-hp spice=spice/filters.cir caption="The high-pass subcircuit"}
subckt: highpass
---
```

When the layout puts a part where you would not, add a hint after `;` on that line, exactly as in the lcapy
dialect (`R1 in a 1k ; right=2`, `D1 a b 1N4148 ; up`). Such a part keeps its direction and the layout works
around it. If two parts still land on top of each other, `mathmark check` says which ones, and the hint to move
one of them is the way out. Ladders, amplifiers, filters and rectifiers come out well; a diamond bridge is
connected correctly but is not drawn as a diamond.

# Rails, net labels and more parts

A node named like a supply (`vcc`, `vdd`, `vee`, `vss`, `+5v`) is drawn as a rail, and `earth`, `chassis` and `sgnd`
get their own ground symbols. `net <node> <name>` puts a flag on a node; flags with the same name are one node, so
two places of a schematic can be joined without a wire. In [[#fig-flags]] the divider output `2` and the load at `7`
are the same node `mid`.

````markdown
```eng-circuit {#fig-flags caption="Net labels join nodes without a wire"}
solve: true
show: [diagram, transfer, netlist]
---
V1 1 0 ac 1; down
R1 1 2 1k; right
net 2 mid; up
R9 7 5 1; right
net 7 mid
C1 5 0_2 1u; down, v=v_o
W 0 0_2; right
```
````

```eng-circuit {#fig-flags caption="Net labels join nodes without a wire"}
solve: true
show: [diagram, transfer, netlist]
---
V1 1 0 ac 1; down
R1 1 2 1k; right
net 2 mid; up
R9 7 5 1; right
net 7 mid
C1 5 0_2 1u; down, v=v_o
W 0 0_2; right
```

`show: netlist` wrote the SPICE listing under the figure (also in `results["netlist"]`), with the label `mid` as the node
name. The JFET `J d g s njf|pjf`, the transformer `TF p1 p2 s1 s2 1:10`, `FUSE`, `LAMP`, `XTAL`, `VMETER` and
`AMETER` are drawn too, and the hint `variable` puts the slanted arrow on a resistor, capacitor or inductor.

```eng-circuit {#fig-parts caption="A fuse, a lamp, a crystal, meters and a variable resistor"}
V1 1 0 dc 12; down
FUSE1 1 2 2A; right
LAMP1 2 3; right
XTAL1 3 4 32.768k; right
AMETER1 4 5; right
VMETER1 5 0_2; down
R1 5 6 1k; right, variable
```

# Hints at a glance

| Hint | Effect |
| --- | --- |
| `right`, `left`, `up`, `down` | direction of the second node; `right=2` doubles the length |
| `l=text`, `l_=text` | replace the label (the `_` form puts it on the other side) |
| `v=text`, `v_=text` | voltage across the component, drawn with its `+` and `-` signs |
| `i=text` | current arrow beside the component |
| `size=`, `angle=`, `color=`, `mirror`, `dashed` | geometry and style |
| `variable` | slanted arrow over a resistor, capacitor, inductor or diode |

# Try it

Change `C1` in [[#fig-rc]] to `1u`. The pole moves to $-100\ \mathrm{rad/s}$ and the corner to 15.9 Hz.
Then replace `R1` with a symbol (`R1 1 2 R_1`): the drawing stays, and `solve` reports that it needs a
numeric value.
