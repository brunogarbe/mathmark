---
title: "Reading and Writing Timing Diagrams"
subtitle: "Example 35: the eng-timing fence"
lang: en
abstract: >
  Draw digital waveforms and register layouts from WaveJSON, the format WaveDrom uses.
  Build up from a clock to an SPI transaction, then add groups, phase and period, long
  gaps, node-to-node timing arrows and bit fields.
---

# WaveJSON in one paragraph

The body of an `eng-timing` block is **WaveJSON**, so waveforms written for [WaveDrom](https://wavedrom.com)
paste in unchanged. A `signal` list holds one object per signal: its `name` and a `wave` string with one
character per clock cycle. YAML flow syntax, with unquoted keys, is accepted too.

| Character | Meaning |
| --- | --- |
| `p` `P` `n` `N` | positive / negative clock (`P` and `N` mark the edge with an arrow) |
| `0` `1` `x` `z` | low, high, unknown, high impedance |
| `=` `2`..`9` | a data value (the characters `2`..`9` use different colours) |
| `u` `d` `h` `l` | weak (pull-up, pull-down) levels, drawn dashed |
| `.` | repeat the previous state for another cycle |
| `\|` | repeat it and draw a break, for a long gap |

# A clock and a signal

````markdown
```eng-timing {#fig-basic caption="A clock, an enable and a data bus"}
{ "signal": [
  { "name": "clk",  "wave": "p........" },
  { "name": "en",   "wave": "0.1.....0" },
  { "name": "data", "wave": "x..=.=.x.", "data": ["A", "B"] }
 ],
 "head": { "text": "Enable and data", "tick": 0 } }
```
````

```eng-timing {#fig-basic caption="A clock, an enable and a data bus"}
{ "signal": [
  { "name": "clk",  "wave": "p........" },
  { "name": "en",   "wave": "0.1.....0" },
  { "name": "data", "wave": "x..=.=.x.", "data": ["A", "B"] }
 ],
 "head": { "text": "Enable and data", "tick": 0 } }
```

In [[#fig-basic]] `en` rises at cycle 2 and falls at cycle 8. The bus is unknown (`x`) outside its valid
window, and each `=` takes the next label from `data`. `head.tick` numbers the cycles from the value given.

# An SPI write

Real protocols are a few more signals. Here the chip select is active low, the master drives
`mosi` while `sck` toggles, and `miso` stays high-impedance (`z`) until the device answers.

```eng-timing {#fig-spi caption="SPI mode 0: a 3-byte write"}
{ "signal": [
  { "name": "cs_n", "wave": "10.......1" },
  { "name": "sck",  "wave": "0.p......0" },
  { "name": "mosi", "wave": "x.=.=.=..x", "data": ["CMD", "ADDR", "DATA"] },
  { "name": "miso", "wave": "z........." }
 ],
 "head": { "text": "SPI write", "tick": 0 }, "foot": { "text": "mode 0, MSB first" } }
```

# Groups, period and phase

A list whose first item is a string is a **group**: the string labels a bracket along the left. Per signal,
`period` stretches every cycle (here a signal that changes at half the clock rate) and `phase` shifts the
wave by a fraction of a cycle, to show a skew.

```eng-timing {#fig-groups caption="A group, a slow signal and a skewed signal"}
{ "signal": [
  { "name": "clk", "wave": "p........" },
  ["bus",
    { "name": "addr", "wave": "x=.=.=.=x", "data": ["A0", "A1", "A2", "A3"], "period": 1 },
    { "name": "wr",   "wave": "0.1.0.1.0" }
  ],
  { "name": "half", "wave": "010", "period": 3 },
  { "name": "late", "wave": "p........", "phase": 0.5 }
 ] }
```

# A handshake with timing arrows

`node` marks a position in a signal with a letter, and `edge` joins two letters with an arrow and a label:
`a->b` is a straight arrow, `a~>b` a curved one, and `a-|>b` bends at a right angle. Use them for
setup, hold and latency annotations.

```eng-timing {#fig-handshake caption="A request-acknowledge handshake"}
{ "signal": [
  { "name": "clk", "wave": "P........" },
  { "name": "req", "wave": "0.1....0.", "node": "..a....c." },
  { "name": "ack", "wave": "0...1....", "node": "....b...." },
  { "name": "data", "wave": "x.=....x.", "data": ["D0"] }
 ],
 "edge": ["a~>b latency", "b-|>c release"] }
```

# Long waits

A `|` stands for a cycle that is part of a longer wait and draws a break mark. Use it to show that something
takes "many" cycles without drawing them all.

```eng-timing {#fig-wait caption="A conversion that takes many cycles"}
{ "signal": [
  { "name": "start", "wave": "010...|..." },
  { "name": "busy",  "wave": "0.1...|0.." },
  { "name": "done",  "wave": "0.....|10." },
  { "name": "result", "wave": "x.....|.=x", "data": ["R"] }
 ] }
```

# Register bit fields

A top-level `reg` list draws a register instead of waveforms. Fields are listed from bit 0 upward, each
with `bits`, an optional `name`, an `attr` shown underneath (`RW`, `RO`, ...) and a `type` that chooses the
colour. `config.bits` sets the width and `config.lanes` splits a wide register over several rows.

````markdown
```eng-timing {#fig-reg caption="A 16-bit control register"}
{"reg": [
 {"bits": 8, "name": "ID",   "attr": "RO", "type": 2},
 {"bits": 4, "name": "MODE", "attr": "RW", "type": 3},
 {"bits": 3},
 {"bits": 1, "name": "EN",   "attr": "RW", "type": 4}
], "config": {"bits": 16}}
```
````

```eng-timing {#fig-reg caption="A 16-bit control register"}
{"reg": [
 {"bits": 8, "name": "ID",   "attr": "RO", "type": 2},
 {"bits": 4, "name": "MODE", "attr": "RW", "type": 3},
 {"bits": 3},
 {"bits": 1, "name": "EN",   "attr": "RW", "type": 4}
], "config": {"bits": 16}}
```

An unnamed field, such as the three reserved bits of [[#fig-reg]], is left blank. Bit 15 is on the left,
bit 0 on the right, as in a data sheet. A 32-bit register fits better in two lanes:

```eng-timing {#fig-reg32 caption="A 32-bit status register in two lanes"}
{"reg": [
 {"bits": 1, "name": "BUSY", "attr": "RO", "type": 2},
 {"bits": 1, "name": "ERR",  "attr": "RO", "type": 5},
 {"bits": 6, "name": "CODE", "attr": "RO", "type": 2},
 {"bits": 8, "name": "COUNT", "attr": "RO", "type": 3},
 {"bits": 16, "name": "ADDR", "attr": "RW", "type": 4}
], "config": {"bits": 32, "lanes": 2}}
```

# YAML flow syntax

The same data without quotes is accepted, which is shorter to type:

```eng-timing {#fig-yaml caption="The same kind of diagram in flow syntax"}
{ signal: [
  { name: clk, wave: 'p.....' },
  { name: q,   wave: '0.1.0.' }
 ], config: { hscale: 1.5 } }
```

`config.hscale` widens the cycles. A wave character that is not in the table is an error that names the signal
and lists the valid characters; so is a wave that starts with `.`, which has nothing to repeat.

# Try it

Give `en` in [[#fig-basic]] a `phase` of 0.5 to see it change between clock edges, then add a `node` letter
to `en` and to `data` and join them with an `edge` to annotate the delay between the enable and the first data.
