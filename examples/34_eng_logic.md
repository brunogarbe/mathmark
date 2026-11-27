---
title: "From an Expression to Gates"
subtitle: "Example 34: the eng-logic fence"
lang: en
abstract: >
  Turn Boolean expressions into gate diagrams, read the truth table MathMark computes,
  and use the drawings to see why a NAND-NAND network equals AND-OR, how a multiplexer
  selects, and how a full adder is built from exclusive-or and majority.
---

# One line is one circuit

An `eng-logic` block holds Boolean expressions, one per line: `output = expression`. The operators are
`not`, `and`, `nand`, `xor`, `xnor`, `or` and `nor` (the symbols `! ~ & * ^ | +` also work), with the usual
precedence: not, then and, then xor, then or. Parentheses group.

````markdown
```eng-logic {#fig-basic caption="A small function with ANSI gate shapes"}
solve: true
---
y = (a and b) or not c
```
````

```eng-logic {#fig-basic caption="A small function with ANSI gate shapes"}
solve: true
---
y = (a and b) or not c
```

[[#fig-basic]] shows the distinctive-shape (ANSI/IEEE) symbols: the flat-backed AND, the curved OR and the
triangle-and-bubble inverter. `solve: true` appends the truth table, evaluated for every input
combination (up to five inputs). The function is 1 whenever $c=0$, and also when both $a$ and $b$ are 1.

# The same function with IEC boxes

`symbols: iec` draws rectangles marked `&` (AND), $\geq 1$ (OR), `=1` (XOR) and `1` (NOT), as in the IEC 60617
standard.

```eng-logic {#fig-iec caption="The same function with IEC symbols"}
symbols: iec
---
y = (a and b) or not c
```

# Shared inputs and several outputs

When a name appears in more than one place it is drawn once, on a vertical rail with a dot at every tap.
Several lines make several outputs that share the same rails. A full adder adds three bits
$a$, $b$ and the carry-in $c_{in}$:

````markdown
```eng-logic {#fig-adder caption="A full adder"}
solve: true
---
s = a xor b xor cin
cout = (a and b) or (cin and (a xor b))
```
````

```eng-logic {#fig-adder caption="A full adder"}
solve: true
---
s = a xor b xor cin
cout = (a and b) or (cin and (a xor b))
```

A chain of `xor` is a single three-input exclusive-or (odd parity) gate, which is exactly the sum bit. The
carry is 1 when at least two of the three inputs are 1. In the truth table of [[#fig-adder]], read the rows
as a binary count: `a b cin = 1 1 1` gives `s cout = 1 1`, that is $1+1+1=11_2$.

# De Morgan at work: NAND-NAND

Two levels of NAND gates compute the same function as an AND-OR network, because
$\overline{\overline{ab}\cdot\overline{cd}} = ab + cd$. Calls such as `nand(a, b)` take any number of inputs
(at least two) and can be nested.

```eng-logic {#fig-nandnand caption="A NAND-NAND realisation of ab + cd"}
solve: true
---
y = nand(nand(a, b), nand(c, d))
```

The sixteen rows of [[#fig-nandnand]] have $y=1$ exactly when $a=b=1$ or $c=d=1$. NAND gates are universal, so
a design with only one gate type is often cheaper to build; this is the standard way to do it.

# A multiplexer

A two-to-one multiplexer passes $a$ when the select line $s$ is 0 and $b$ when it is 1.

```eng-logic {#fig-mux caption="A 2:1 multiplexer"}
solve: true
---
y = (not s and a) or (s and b)
```

Rows with $s=0$ follow column $a$ and rows with $s=1$ follow column $b$, which is easy to verify in the table
of [[#fig-mux]]. The select line is used twice, so it gets a rail.

# Constants and gate names

`0` and `1` are constants, and `y = a` is a wire. Both are useful when a larger design ties an input off.

```eng-logic {#fig-tied caption="An input tied high and a wire"}
q = a and 1
r = a
```

# Try it

Replace `nand` by `nor` in [[#fig-nandnand]] and compare the truth table: the network now computes
$\overline{\overline{a+b}+\overline{c+d}}$, which is $(a+b)(c+d)$. Then add a fourth input to the multiplexer
to see how fast the table grows; beyond five inputs MathMark asks you to reduce the table.
