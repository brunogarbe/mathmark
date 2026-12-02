# EngDiag: engineering diagrams

`engdiag_plugin` turns fences named `eng-<dialect>` into engineering diagrams: schematics, gate diagrams,
waveforms, block diagrams, mass-spring-damper systems, free-body diagrams and optical layouts. They are drawn
by MathMark itself (pure Python, no extra packages, no TeX run, nothing sent over a network) and, where it
makes sense, **solved**: transfer functions, equations of motion, reactions, image positions.

| Fence | Draws | Solves (`solve: true`) |
| --- | --- | --- |
| [`eng-circuit`](#eng-circuit) | analog and power schematics from an lcapy-style netlist or a SPICE file | exact transfer function `H(s)` |
| [`eng-logic`](#eng-logic) | gate diagrams from Boolean expressions | truth table |
| [`eng-timing`](#eng-timing) | waveforms and register bit fields (WaveDrom's WaveJSON) | |
| [`eng-block`](#eng-block) | control, DSP and communication block diagrams | closed-loop `T(s)`, step and Bode plots |
| [`eng-mech`](#eng-mech) | lumped translational (m-k-c) and rotational (J-k-b) systems | equations of motion, natural frequencies |
| [`eng-fbd`](#eng-fbd) | free-body and kinetic diagrams, ropes over pulleys | reactions, tensions, friction, accelerations, internal forces |
| [`eng-optics`](#eng-optics) | ray diagrams, real lens layouts, laser benches | image position and size, EFL, spot diagrams |
| [`eng-beam`](#eng-beam) | beams, frames and trusses with their loads | reactions, shear, moment, axial force, deflection |
| [`eng-plot`](#eng-plot) | Bode, step, root locus, Nyquist, pole-zero, constellation, eye, BER | margins, overshoot, settling, stability limit |

````markdown
```eng-circuit {#fig-rc caption="RC low-pass"}
solve: true
show: [diagram, transfer]
---
V1 1 0 ac 1; down, l=v_{in}
R1 1 2 10k; right
C1 2 0_2 100n; down, v=v_{out}
W 0 0_2; right
```
````

Runnable examples: [`examples/32_engineering_diagrams.md`](../../examples/32_engineering_diagrams.md) shows every
dialect once, and one tutorial per dialect follows it:

| Dialect | Example |
| --- | --- |
| `eng-circuit` | [`33_eng_circuit.md`](../../examples/33_eng_circuit.md) |
| `eng-logic` | [`34_eng_logic.md`](../../examples/34_eng_logic.md) |
| `eng-timing` | [`35_eng_timing.md`](../../examples/35_eng_timing.md) |
| `eng-block` | [`36_eng_block.md`](../../examples/36_eng_block.md) |
| `eng-mech` | [`37_eng_mech.md`](../../examples/37_eng_mech.md) |
| `eng-fbd` | [`38_eng_fbd.md`](../../examples/38_eng_fbd.md) |
| `eng-optics` | [`39_eng_optics.md`](../../examples/39_eng_optics.md) |
| `eng-beam` | [`40_eng_beam.md`](../../examples/40_eng_beam.md) |
| `eng-plot` | [`41_eng_plot.md`](../../examples/41_eng_plot.md) |

## Why one envelope and several languages

A single grammar for every diagram would have to be either a generic graph language (it cannot draw a
resistor) or a generic drawing language (every diagram is placed by hand). The domains also differ in what
the source must hold: a circuit is a *graph* the renderer lays out, a free-body diagram is a *geometry* where
position carries meaning, timing is a list of cycles, optics is a table of surfaces. So every block shares
the **envelope** (fence name, header, quantities with units, labels, output rules) and each dialect keeps the
language its field already uses where one exists: an lcapy-style netlist, WaveDrom's WaveJSON, an arrow
syntax for block diagrams, a surface table for lenses.

`eng-raw` (passing a body straight to TikZ or another backend) is part of the original design but is not
available: every dialect is drawn natively, so there is no backend to hand a body to. It gives a clear error.
The general-purpose [`plot` fence](plot.md) draws function curves and data; `eng-plot` is for system
responses and communications plots.

## The envelope

````
```eng-<dialect> {#id .class caption="..." width=420}
key: value        <- optional YAML header
---               <- closes the header
...               <- the dialect's body
```
````

The fence line takes `{#id .class}` and the options `caption`, `title`, `width`, `height`, `theme`, `symbols`,
`units`, `solve`, `show` and, for `eng-circuit`, `spice` and `subckt` (`key=value`, quoted when they have spaces); they
override the header.

| Header key | Values | Meaning |
| --- | --- | --- |
| `title`, `caption` | text, `$...$` allowed | the figure caption (`caption` wins) and the SVG `<title>` |
| `id` | slug | the figure id when the fence has no `{#id}`; also the SVG file name |
| `symbols` | `ieee` (default), `iec` | symbol standard for circuits and logic |
| `units` | `SI`, `US` | reserved; quantities carry their own units |
| `theme` | `auto` (default), `light`, `dark`, `print` | `auto` follows the page (light/dark); the others fix the colours |
| `size` | `320`, `30em`, `[w, h]`, `{width, height}`, `WxH` | rendered size in pixels (`em` = 16 px); the drawing keeps its aspect |
| `solve` | `true`, `false` | run the dialect's analysis and print the result on the drawing |
| `show` | list of views | which panels to draw (`[diagram, transfer]`, `[fbd, kinetic]`, `[system, P]` ...) |
| `format`, `backend` | `svg`, `native` | accepted for compatibility; anything else is an error |

Each dialect adds a few keys (`layout`, `library`, `mode`, `analysis`, `dims`, `frame`, `columns`). **An unknown key is an
error with a suggestion**, so a misspelling cannot silently do nothing. The header is closed by a line of
`---`; a leading `---` line is also accepted. For [`eng-timing`](#eng-timing) the body is JSON, which has no
standalone `---` line, so there is no clash.

### Quantities, symbols and labels

* **Quantities** are a number, an optional SI prefix and an optional unit: `4.7uF`, `10 kN`, `-5 kN/m`,
  `200GPa`, `8e-6 m^4`, `1kN*s/m`, `2.4GHz`. Bare numbers take the unit of the place they are written (ohms
  for a resistor, millimetres for an optical position). A bare `m` is *milli* where that is natural
  (`5m` is 5 milliohms for a resistor, and also for capacitance, inductance, voltage, current and time) and
  *metres* everywhere else (`5m` is a length; for a force or a pressure it is an error, not 5 millinewtons).
  **Dimensions are checked**: a force where a length is expected is an error
  (`expected a length (such as 2m or 50mm), got '10 kN'`).
* **Labels** (`l=`, `"..."`, titles, captions) may contain `$...$` math: sub- and superscripts, Greek letters
  and common symbols, `\frac{a}{b}`, `\sqrt`, accents such as `\dot{x}`. It is typeset with Unicode (no TeX
  runs) and goes to SVG as `<tspan>`s and to TikZ as real math. It is a safe subset of LaTeX, not all of it.
* **Comments** start with `#` (at the start of a line or after a space); statements are one per line.
  `eng-mech` and `eng-fbd` also accept `;` between statements.

## Output formats

Every dialect builds one drawing, which is serialised twice.

| Output | What the block becomes |
| --- | --- |
| HTML | an inline `<svg>` in `<figure class="engdiag eng-circuit">` with the caption; follows light and dark mode |
| LaTeX | a `tikzpicture` (needs only the `tikz` package, added to the preamble) in a `figure` with `\caption` and `\label` |
| Typst | the SVG as `#figure(image("engdiag-circuit-<hash>.svg"), ...)` with a label |
| Markdown | `![caption](engdiag-circuit-<hash>.svg)` |
| Plain text | `[Circuit: caption]` followed by a description of every part and the solver results |

Typst and Markdown refer to the SVG by file name; `mathmark input.md -f typst -o out.typ` writes them next to
the output (`env["engdiag_assets"]` maps names to contents for the Python API). A failed block renders as a
small error box (and `% eng-circuit error: ...` in LaTeX, `// ...` in Typst) that names the line;
`mathmark check` reports it as an error with the line in the document and reports the notes a solver raised
(for example "no transfer function") as warnings. Blocks are limited in size (4000 lines, 200 kB, and per
dialect 400 components, 150 blocks, 120 gates, 200 signals, ...); larger ones are an error, never a hang.

## eng-circuit

An lcapy-style netlist, one component per line: `name node node [value or type]; hints`.

```
V1 1 0 ac 1; down, l=v_{in}
R1 1 2 10k; right
C1 2 0_2 100n; down, v=v_{out}
W 0 0_2; right
```

**Placement.** The first node of a component stays where it already is; the hint (`right`, `left`, `up`,
`down`, or `right=2` for twice the length, or `angle=30`) says where the second node goes. A node placed
earlier is never moved, so the netlist is also the layout. A component whose nodes are both placed is drawn
between them (a wire takes up the slack). `0_2` is another drawn place of node `0`; node `0` gets a ground symbol. Junction
dots appear where three terminals meet.

| Name starts with | Component | Words after the nodes |
| --- | --- | --- |
| `R` `C` `L` | resistor, capacitor, inductor | the value (`10k`, `100n`, `1m`), or a symbol (`R_f`) |
| `V` `I` | voltage / current source | `dc`, `ac`, `step`, `battery`, then the value |
| `W` `O` `P` | wire, open circuit, port | |
| `D` | diode | `led`, `zener` |
| `SW` | switch | `no` (default) or `nc` |
| `Z` `Y` | impedance / admittance box | the value |
| `E` `F` `G` `H` | controlled sources; `E out ref opamp in+ in-` is an ideal op-amp | gain |
| `Q` `M` `J` | `Q c b e npn\|pnp`, `M d g s nmos\|pmos`, `J d g s njf\|pjf` | the type |
| `TF` | transformer, `TF p1 p2 s1 s2 1:10` (four terminals, dots on the first of each winding) | the turns ratio |
| `FUSE` | fuse | the rating (`2A`) |
| `LAMP` | lamp | |
| `XTAL` | crystal | the frequency (`32.768k`) |
| `VMETER` `AMETER` | voltmeter, ammeter | |

A name is the kind word followed by anything that is not a letter (`FUSE1`, `LAMP_main`, `TF2`).

**Variable parts.** The hint `variable` puts the slanted arrow over a resistor, capacitor, inductor, impedance or
diode: `R1 1 2 10k; right, variable`.

**Rails and grounds.** A node with a supply name gets a rail symbol with its label instead of a plain dot: `vcc`,
`vdd`, `vee`, `vss`, and fixed voltages such as `+5v`, `+12V` or `-5v`. Besides node `0` (ground), the nodes `earth`,
`chassis`, `sgnd` and `agnd` draw the earth, chassis and signal-ground symbols. The symbol appears at every place the node is drawn.

**Net labels.** `net <node> <name>` puts a flag with a name on a node that is already placed (it is an error on a
node that is not). Nodes with flags of the same name are one node, so a connection needs no drawn wire:

```
R1 1 2 1k; right
net 2 mid; up
R9 7 5 1; right
net 7 mid
```

The solver treats `2` and `7` as one node, and the netlist export names it `mid`.

Hints: `l=` / `l_=` (label, replaces the name; `_` puts it on the other side), `v=` / `v_=` (voltage
across the component, drawn with `+` and `−`), `i=` / `i_=` (current arrow), `size=`, `color=`, `angle=`,
`mirror`, `dashed`, `variable`. Labels go to the side with more room. `symbols: iec` draws resistors and inductors as boxes.

**`solve: true`** analyses the circuit by modified nodal analysis in exact rational arithmetic: `show:
[diagram, transfer]` prints `H(s) = 1000/(s + 1000)` for the example above (also in `results["transfer"]` with
poles, zeros and DC gain). The input is the first source; the output is the voltage across the first component
with a `v=` label. Needs numeric values; diodes and transistors are not linear and are skipped with a note. The
header keys `input: V2` (a source name) and `output: out` (a node, measured against ground) choose them
explicitly; they work for both netlist styles. Wires, ammeters, fuses, closed switches and same-name net labels
join nodes in the solution; lamps, crystals and transformers are not solved (a note says so).

### Netlist export

**`show: netlist`** adds a **SPICE listing** of the drawing under the figure and returns it in
`diagram.results["netlist"]`, for inspection and use in a SPICE simulator:

````markdown
```eng-circuit
solve: true
show: [diagram, transfer, netlist]
---
V1 1 0 ac 1; down
R1 1 2 10k; right
C1 2 0_2 100n; down, v=v_o
W 0 0_2; right
```
````

gives `V1 1 0 AC 1`, `R1 1 2 10k`, `C1 2 0 100n` and `.end`. Wires, closed switches and same-name net labels make their
nodes one; a net label's text becomes the SPICE node name (so do `vcc`, `vee` ...). Values are written the SPICE way
(`10k`, `100n`, `1.5meg`). Diodes, transistors and JFETs get a `.model` line unless the model name was given.
A transformer becomes two coupled inductors (`K`), an ammeter a 0 V source, a fuse a 1 mΩ resistor, an impedance
an `RZ_` resistor. A lamp, a crystal and a current-controlled source have no SPICE card here: they are written as a
comment and a `* note:` line. Inspect those notes before simulation: an omitted part makes the listing
incomplete. Label text is sanitised for SPICE, with numeric suffixes where needed to keep distinct
nets separate, including names that differ only in case. A label named `0` does not ground its node.

A circuit read from SPICE repeats the supported components' original cards and the retained `.model`
and `.param` lines. Import limitation notes are also included as `* note:` comments. Unsupported cards,
analyses and subcircuit definitions are not preserved, so this is not a lossless SPICE file converter.
The RC example above can be read back with `netlist: spice` and gives the same `H(s)`.

### SPICE netlists

`eng-circuit` also reads **SPICE netlists** (`.cir`, `.sp`, `.net`): a file, or a block written in SPICE. A
netlist has no drawing information, so MathMark lays the circuit out itself and then draws, labels and solves it
like any other `eng-circuit`.

````markdown
```eng-circuit {#fig-rc spice=spice/rc_lowpass.cir caption="RC low-pass"}
solve: true
output: out
---
```

```eng-circuit
netlist: spice
---
* inverting amplifier
Vin in 0 AC 1
R1 in inn 10k
Rf inn out 100k
E1 out 0 0 inn 1e6
```
````

| Header key | Fence option | Meaning |
| --- | --- | --- |
| `spice` | `spice=file.cir` | the netlist file, read from the folder of the document (`base_dir`); nothing outside it is read, and a file larger than 200 kB is refused. The block then has no lines below the `---` |
| `netlist` | | `spice` says the lines below `---` are SPICE (`lcapy` is the default); implied by `spice` |
| `subckt` | `subckt=name` | draw one `.subckt` of the file (else the lines outside any subcircuit; a file that only defines subcircuits draws the first, with a note) |
| `input`, `output` | | the source and the node for `solve`; the first source and a `v=` label by default |

**Read.** The first line is the title (it becomes the figure title) unless it is already a component; `*`
comment lines, `;` and `$` comments and `+` continuation lines work; `.model` gives the type of diodes
(`BV=` or a `zener` name is a Zener, `led` in the name an LED), `Q` (NPN/PNP), `M` (NMOS/PMOS) and `J` (NJF/PJF); `.param` names
may be used as `{name}` in values; other cards (`.tran`, `.ac`, `.options`, `.include`, ...) are ignored.
Numbers follow SPICE: `meg` is mega and a lone `m` or `M` is milli (`1M` is 1 milli, `1Meg` is 1 mega).

**Node names.** SPICE names are case-insensitive: `MID_1` and `mid_1` name the same node.
Punctuation is preserved, so `mid_1`, `mid-1`, `mid.1` and `mid:1` are distinct nodes. In particular,
an underscore in a SPICE name does not create a drawing alias as it does in the lcapy-style dialect.
`0`, `gnd`, `gnd!` and `ground` are ground aliases. Other names such as `vcc` and `vcc!` remain distinct.
Use the original node name in `output:`; summaries and diagnostics also use those names.

This illustrative divider has three equal resistors, so `v(mid-1)/v(V1) = 1/3`:

````markdown
```eng-circuit {#fig-divider caption="Illustrative three-resistor divider"}
netlist: spice
solve: true
input: V1
output: mid-1
---
V1 in 0 AC 1
R1 in mid_1 1k
R2 mid_1 mid-1 1k
R3 mid-1 0 1k
```
````

| SPICE | Drawn as |
| --- | --- |
| `R` `C` `L` | resistor, capacitor, inductor with their value |
| `V` `I` | `DC v`, `AC mag` or `SIN(...)` (sine source, amplitude shown), `PULSE`/`PWL`/`EXP` (a source labelled with the kind) |
| `D` | diode (LED, Zener) with its model name |
| `Q` `M` `J` | transistor; `Q c b e model`, `M d g s body model` (the body node is not drawn), `J d g s model` (`.model` type `NJF` or `PJF`) |
| `E` `G` `F` `H` | controlled sources; an `E` with a gain of 10⁴ or more is an **ideal op-amp** (`E out ref in+ in- gain`) |
| `S` | switch (open) |
| `X` | an op-amp: `X in+ in- out model`, `X in+ in- V+ V- out model`, or a `.subckt` whose ports are named like `inp inn out` |

`B`, `K`, `T`, other subcircuits and `POLY` or `VALUE=` sources are not drawn; each is listed in the notes
(which `mathmark check` reports) and the rest of the circuit is drawn.

**Layout.** The first signal source (`AC`, `SIN`, `PULSE`; else the first source) stands at the left. From there the
netlist is walked: a part that reaches a new node runs **in series** along the top rail (up from a transistor's
collector, down from its emitter); a part to ground hangs **down**, and every ground end joins one bus along the
bottom; a part between two nodes that are both drawn is **bridged over the top** (feedback around an op-amp, a
part across another); a supply source hangs from the end of the rail. A base or gate is on the left, collector or
drain up, emitter or source down (the other way round for PNP and PMOS); op-amp inputs are on the left, the output
on the right. The result is deterministic. Ladders, filters, divider and bias networks, rectifiers, common-emitter
and common-source stages and inverting or non-inverting op-amp amplifiers come out as in a textbook.

**Hints.** Text after `;` on a component line may hold the usual hints, and a part that has them keeps its
direction (`R1 in out 10k ; right=2`, `D1 a b 1N4148 ; up`, `C1 out 0 1u ; l=C_{out}`); a `;` comment that is not a
hint is ignored. A mesh that is not a ladder, such as a diode bridge, is connected correctly but is not drawn as
a diamond, and when two parts end up on top of each other a note names them (`mathmark check` reports it as a
warning) so you know which one to move.

## eng-logic

A Boolean expression per line: `y = (a and b) or not c`. Operators `not and nand xor xnor or nor`
(also `! ~ & * ^ |` and `+` for or), calls such as `nand(a, b, c)`, parentheses, `0` and `1`; the usual
precedence. Several lines make several outputs. Gates are drawn with ANSI/IEEE shapes, or as IEC boxes with
`symbols: iec`. If a name is used twice it is drawn once on a vertical rail. `solve: true` (or `show: [diagram,
truth]`) adds a truth table for up to 5 inputs.

## eng-timing

The body is **WaveJSON**, as written for [WaveDrom](https://wavedrom.com), so existing sources paste in
unchanged (JSON, or YAML flow syntax with unquoted keys):

```
{ "signal": [
  { "name": "clk",  "wave": "p......." },
  { "name": "mosi", "wave": "x=.=.=.x", "data": ["CMD", "ADDR", "DATA"] }
 ], "head": { "text": "SPI write", "tick": 0 } }
```

Wave characters `p P n N` (clocks), `0 1 x z`, `= 2 3 4 5 6 7 9` (data), `u d h l` (weak levels), `.` repeats the
previous state and `|` draws a gap. Per signal: `name`, `wave`, `data`, `phase`, `period`, `node`. A list
whose first item is a string is a group. `head` (`text`, `tick`/`tock`), `foot`, `config.hscale`, and `edge`
(`"a->b text"`, `"a~>b"`, `"a-|>b"`, `"a<->b"`, joining `node` letters). **Bit fields:** `{"reg": [{"bits": 8, "name":
"ID", "attr": "RO", "type": 2}], "config": {"bits": 16, "lanes": 2}}`, least-significant field first.

## eng-block

Two kinds of line: a block `name: kind "label" params`, and a chain `a -> b -> c` with brackets for the
connection into the next block: `y -> e [-]` (sign at a sum), `lo -> mix [bottom]` (the side it enters),
`label="u(t)"` or `"u(t)"`, `dashed`.

```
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

| Kinds | |
| --- | --- |
| control and DSP | `input` `output` `sum` `sumsigma` `tf` `gain` `integrator` `derivative` `delay` `junction` `scope` `block` |
| communications (`library: rf`) | `antenna` `mixer` `oscillator` `filter low\|high\|band\|notch` `amp` `lna` `vga` `adc` `dac` `demod` `mod` `modem` `channel` `circulator` `isolator` `coupler` `speaker` `switch` |

`= expression` after a `tf` or `gain` is its transfer function in `s` (`(2 s + 1)/(s^2 + 2 s + 1)`; juxtaposition
multiplies). Parameters such as `f0=2.4GHz` or `gain=20dB` are checked for their units and written under the
block. **Layout:** left to right by longest path; connections that go back (feedback) are routed underneath, an
input that joins a sum is drawn above or below it, and a block with several outputs gets a junction dot.
**`solve: true`** combines the blocks into the closed-loop transfer function (exact, with poles, zeros, DC gain
and a stability flag); `show: [diagram, transfer, step, bode]` adds the step response (RK4 on a state-space
realisation) and the Bode magnitude and phase.

## eng-mech

```
layout: vertical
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

`ground NAME`, `mass NAME ["label"] m=`, `inertia NAME ["label"] J=`, `spring|damper|shaft|rdamper NAME A--B
k=|c=`, `force F -> body up|down|left|right`, `torque T -> body cw|ccw`, `coord x1 body direction`. Bodies are
placed by topology: the first ground is the base (bottom for `layout: vertical`, left for `horizontal`) and
every body sits one step further than the body it hangs on; parallel springs and dampers sit side by side.
`solve: true` writes the equations of motion (`300 kg x1″ + 16 kN/m (x1 − x2) + ... = F`) and the undamped
natural frequencies from `det(K − ω²M) = 0`.

## eng-fbd

A free-body diagram is drawn in the five steps of the statics textbook: **isolate** the body (`body`), choose
the **frame** (`frame:` in the header), add the **loads**, **replace every support** by its reactions, and
**label** everything. Header keys: `analysis` (`static` or `dynamic`), `frame` (`xy`, `incline` or an angle),
`dims` (`2d`; 3-D is not drawn).

| Statement | Meaning |
| --- | --- |
| `body NAME particle\|rigid\|deformable [rect 1m x 0.5m \| circle r=0.3m \| bar L=4m] m=2kg` | the body: a dot, an extended body, or a beam. A bar runs from `A` at the origin to `B` |
| `point A (x, y)` | a named point, in metres, from the origin |
| `force NAME 10N\|? DIRECTION [at POINT]` | a load; `?` is unknown. Directions: `gravity`, `up`, `left`, `right`, `@30deg` (from the frame axis), `normal`, `toward POINT`, `along` |
| `weight [NAME]`, `couple M 20N*m ccw`, `load w=2kN/m over A..B` | weight at the centre of mass, a couple, a distributed load (replaced by its resultant) |
| `support A pin\|roller\|fixed [at (x,y)]` | the reactions of the support: `pin`/`hinge` 2 forces, `roller`/`rocker`/`smooth`/`slot` 1 normal force (`normal=left`), `fixed` 2 forces and a couple |
| `cable\|link\|spring NAME [from POINT] toward POINT` | a two-force member: one unknown force along the member |
| `on ground\|incline 30deg rough mu_s= mu_k= state=static\|impending\|sliding` | a surface: a normal force, and friction (`F ≤ μ_s N`, `F = μ_s N`, `F = μ_k N`) |
| `components W` | draw the components of a force along the frame axes |
| `accel B up a`, `path circle r=50m center=left v=?` | accelerations for a dynamic analysis; a name is one shared unknown, `v=?` is solved |
| `accel bob tangential L*theta_dd normal L*theta_d^2 toward O`, `rope O -- bob L=1m angle=30deg from down` | a pendulum; these accelerations are drawn, not solved |
| `cut at 4m show N, V, M` | cut a beam: the left and right pieces with their internal forces |
| `pulley P fixed at (0,0) r=0.1m [m= shape=disk \| I=]`, `rope A -- P:over -- B` | a rope over a fixed pulley, see below |

Conventions of the drawing: applied loads (and weight) are red and reactions green; an unknown carries a symbolic
label (`A_x`, `T_OA`) with its value when solved; a **negative result means the true sense is opposite and the
arrow is not flipped**; a force that pushes on the body has its head at the point of application, one that pulls
has its tail there; the frame triad and every `@angle` are drawn; support symbols are left out (the body
floats free), `show: [context]` draws them faintly. Normal forces on a rigid body act where the moment
equation puts them (`N acts 0.256 m from the centre of the base`, with a tipping check).

**`solve: true`** assembles ΣF = 0, ΣM = 0 (statics) or ΣF = m·a (dynamics), solves for every unknown and reports
determinacy: `3 unknowns, 3 equations: determinate`, or `indeterminate (1 more equation needed)`, or that the
equations are inconsistent. `analysis: dynamic` draws the kinetic diagram (the `m·a` vectors, hollow) next to the
free-body diagram, joined by `=`: `show: [fbd, kinetic]`.

**Ropes and pulleys.** A rope is massless and inextensible. Over an ideal pulley both sides carry one tension;
a pulley with mass makes them differ and takes up `I·α` (a disk has `I = ½mr²`). Supported: a rope over one
fixed pulley with two particles (an Atwood machine, static or dynamic), or a particle and a `hand` pull
(`force hand ? @-60deg`). Views: `system` (a schematic of the rig), the pulley's name (its own free-body diagram
with the axle reaction), a body's name, and `kinetic`. Movable pulleys, block-and-tackle rigs and capstans
(`rough`) give an error saying they are not drawn yet.

## eng-optics

Three modes, set with `mode:` in the header; light travels left to right.

**`paraxial`** (default): textbook ray diagrams. Elements are placed along the axis with `@` (a length;
millimetres by default).

```
object  h=5mm             @0
lens    L1 f=50mm D=25mm  @100mm
image   auto
rays    principal
```

`object h= @z`, `lens NAME f= [D=] @z` (negative `f` is diverging), `mirror NAME f=|R= [D=] @z`, `stop NAME D= @z`,
`rays principal|fan n=7`. The image comes from tracing the principal rays through every element with
ray-transfer matrices: `image: 100 mm after L1 (real, inverted), magnification -1×`. Virtual images are drawn dashed.
The vertical scale is stretched, as in textbooks.

**`sequential`**: a lens prescription traced with real rays (3-D, Snell's law on spheres, Cauchy dispersion).

```
aperture   epd=25mm
field      angle 0, 5deg
wavelength 486.1nm, 587.6nm, 656.3nm
surface    r=62.8mm   t=4mm    glass=N-BK7  stop
surface    r=-45.7mm  t=2.5mm  glass=N-SF5
surface    r=-128.2mm t=auto
image
```

`surface r= t= [glass=] [D=] [stop]` (`r=inf` for a flat; `t=auto` on the last puts the image plane at the
paraxial focus); `glass` is a catalogue name (`N-BK7`, `N-SF5`, `SF11`, `SILICA`, ... a short built-in list),
`1.5168` or `1.5168/64.17` (n or nd/vd). Light comes from infinity and fills the entrance pupil at the first
surface (the `stop` is only drawn). `show: [layout, spot]` adds EFL, f/#, back focal distance and a spot diagram per
field with RMS radius.

**`bench`**: components at `@(x, y)` on a table, seen from above, joined by `beam` chains.

```
laser   L    @(0,0)        dir=right
bs      BS   @(150mm,0)    45deg  "50:50"
mirror  M1   @(300mm,0)    normal=left
beam    L -> BS -> M1 -> BS
```

Components: `laser`, `mirror` (`normal=` is the way the reflecting face points), `bs` (the angle of its plane),
`lens`, `camera`, `detector`, `photodiode`, `waveplate`, `iris`, `block`. Each hop of a `beam` is drawn between the
two components; the renderer checks the **law of reflection** at every mirror and splitter and a note (and
`mathmark check`) says when a beam does not leave where the chain says.

## eng-beam

A **beam** is one `beam` line, then supports and loads placed with `@` (lengths from the left end):

```
beam AB  L=6m  E=200GPa  I=8e-6m^4
support pin     @0
support roller  @6m
load point  -10kN    @2m
load udl    -5kN/m   @2m..6m
moment       3kN*m   @4m  ccw
```

| Statement | Meaning |
| --- | --- |
| `beam NAME L= [E= I= A=]` | the beam, one per block; `E` (modulus), `I` (second moment of area), `A` (area) |
| `support pin\|roller\|fixed @x` | a pin holds x and y, a roller y, a fixed end x, y and rotation (at an end only); several supports make a continuous beam |
| `load point F @x [up\|down\|left\|right]` | a point load; **a positive `F` is up, a negative one down**; `right`/`left` apply it as an axial force |
| `load udl w @a..b`, `load ramp w1 w2 @a..b` | a uniform or linearly varying load per metre (negative is down) |
| `moment M @x ccw\|cw` | an applied moment (counter-clockwise by default) |

A **frame** or **truss** uses `node` and `member` lines instead; `member AB truss` makes a pin-jointed bar
(a truss is all `truss` members and has pin and roller supports):

```
node A (0,0);  node B (0,4m);  node C (6m,4m);  node D (6m,0)
member AB;  member BC;  member CD
support fixed A;  support fixed D
load point  -20kN @BC.mid
load point   5kN  @B  right
```

Members may carry their own `E=`, `I=` and `A=` (`member AB E=200GPa I=8e-5m^4`); a position is a node
(`@B`), a point on a member (`@BC.mid`, `@BC.2m`) and `load udl w @BC` loads a whole member (vertical, per
metre of member). `support roller A normal=right` makes a roller that holds x instead of y.

**Solving.** Every structure is solved by the direct stiffness method for planar Euler-Bernoulli frames
(pure Python, dense matrices, at most 80 nodes), so determinate and indeterminate beams, continuous beams,
portal frames and trusses all work. `solve: true` (or asking for a view that needs it) gives the reactions
(`A_x`, `A_y`, `M_A`), the largest shear and moment, the **degree of static indeterminacy**
(`statically indeterminate to the 3rd degree`) and, in `results`, `axial_forces_N` per truss member. A
structure that is a mechanism is an error (`the structure is unstable`). A beam held only by rollers is held
horizontally at its first node, so it takes vertical loads only. Section properties default to `E` =
200 GPa, `I` = 8e-6 m⁴, `A` = 10⁻² m² for forces and moments (which do not depend on them for a determinate
structure); the `deflection` and `displaced` views need `E`/`I` (and `A` for a truss) to be written.

**Views.** `show:` is a list of `diagram` (the loaded structure with its reactions), `shear`, `moment`,
`axial`, `deflection` (beams) and `displaced` (frames and trusses; exaggerated, with the scale printed).
Under a beam the panels share one length axis and are filled by sign; the **moment is plotted sagging
positive, upward**. On a frame the shear, moment and axial diagrams are drawn on the members, the moment on the
**tension side**. A truss draws each bar blue for tension and red for compression with its force
(`36.06 kN C`). With `solve: true` and no `show`, the diagram, shear and moment are drawn.

## eng-plot

One panel per line. A system is a transfer function of `s` (`sys G = 10/(s (s + 2)(s + 5))`; it may use
earlier names and `feedback(G, H)` (negative feedback, `H` defaults to 1), `series(G, H)`, `parallel(G, H)`),
then the plot verbs:

```
sys G = 10/(s (s + 2)(s + 5))
bode   G  w=0.1..100rad/s  margins
step   feedback(G, 1)  t=0..10s
rlocus G
nyquist G
pzmap  feedback(G, 1)
```

| Verb | Draws | Computes |
| --- | --- | --- |
| `bode SYS [w=a..b[rad/s\|Hz]] [margins]` | magnitude and phase over a log frequency axis | `margins`: gain and phase margin and their crossover frequencies, marked on the plot |
| `step SYS [t=0..T s]` | the unit step response | final value, overshoot, 10-90 % rise time, 2 % settling time |
| `rlocus SYS [k=0..K]` | the root locus of `1 + K·SYS` | the `K` and frequency where it crosses the imaginary axis |
| `nyquist SYS [w=a..b]` | the Nyquist curve with the −1 point | |
| `pzmap SYS` | poles and zeros | |
| `constellation qpsk\|bpsk\|psk8\|qam16\|qam64 [snr=18dB] [n=2000]` | received symbols with AWGN around the ideal points | EVM |
| `eye rc\|rrc\|rect [rolloff=0.35] [sps=8] [span=2] [snr=]` | an eye diagram of a random binary signal | eye opening |
| `ber [bpsk, qpsk, qam16] [ebn0=0..12dB]` | theoretical bit error rate against Eb/N0 (semi-log) | the Eb/N0 needed for a BER of 10⁻³ |

The system algebra is exact (`Fraction` coefficients); the step response integrates a state-space
realisation with RK4, and the margins are evaluated exactly at the crossover frequencies. Random signals use a
fixed seed taken from the text of the block, so a diagram never changes between runs and an edit to the
block draws different noise. The header key `columns` (1 to 3, default 2) sets the grid. Plotting a system
defined in an earlier `eng-block` (`of:`) is not available; repeat the transfer function in a `sys` line.

## Python API

```python
from mathmark.plugins.engdiag import draw, parse_engdiag, quantity, to_svg, to_tikz

d = parse_engdiag("```eng-circuit\nV1 1 0 dc 5; down\nR1 1 2 1k; right\nW 2 0; down\n```")
d.svg          # inline SVG (themeable); d.svg_file is a stand-alone file with fixed colours
d.tikz         # the tikzpicture
d.diagram.summary, d.diagram.results, d.diagram.notes
quantity("4.7uF", "capacitance").value   # 4.7e-06
```

`parse_engdiag` accepts backtick or tilde fences. The legacy `eng-circuit\n...` form
and `parse_engdiag(body, dialect="circuit")` also work. Exported SVG filenames hash the
rendered drawing, so blocks with different fence options cannot overwrite each other's assets.

`engdiag_plugin(md, output_dir=..., strict=False, inline_svg=True)` registers the fences on a `MarkdownIt`
instance (`strict=True` raises `EngDiagError` instead of drawing an error box). Tokens are `eng_diagram`;
`token.meta["engdiag"]` is an `EngDiagram` and `meta["engdiag_error"]` holds a failure.

## Limits and safety

* Everything is parsed, never executed: no `eval`, no TeX and no shell. A `spice:` block can read a supplied
  netlist inside the document folder; `.include` and `.lib` cards are not followed. Blocks do not write files.
  Colours must be a role or `#rrggbb`; every label is escaped. The size limits above apply.
* Analysis needs **numeric** values (a symbolic `R1` draws but cannot be solved). The circuit solver is linear;
  `eng-mech` natural frequencies need numeric `m`, `J` and `k`.
* `eng-beam` is planar and linear: small deflections, no buckling, no member hinges, no support settlement.
  The block diagrams, circuits and beams share the exact-arithmetic or dense-matrix solvers, so they are
  limited to a few hundred unknowns.
* `eng-fbd` is 2-D. Pulley systems are limited to one fixed pulley (see above). Dynamic rigid-body rotation
  (`I·α` of a free body) is drawn only for pulleys.
* `eng-optics sequential` aims rays at the first surface; it does not model vignetting or a stop elsewhere.
* Math labels use a Unicode subset of LaTeX; there is no full typesetting inside an SVG.

Sources: `src/mathmark/plugins/engdiag/`.
