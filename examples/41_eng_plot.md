---
title: "Frequency and Time Response, and Link Plots"
subtitle: "Example 41: the eng-plot fence"
lang: en
abstract: >
  Define a system once and plot it every way: step response, Bode plot with stability margins, root
  locus, Nyquist curve and pole-zero map. Then look at a digital link: constellations at different
  signal-to-noise ratios, eye diagrams for three pulse shapes, and bit error rate curves.
---

# A system, then plots

An `eng-plot` block defines **systems** as transfer functions of $s$ and then lists **plots**, one panel per
line. `sys G = ...` names a system; later lines may use the name, and combine systems with `feedback(G, H)`
(negative feedback, `H` defaults to 1), `series(G, H)` and `parallel(G, H)`. Everything is computed from the
transfer function: the numbers printed above each panel are results, not annotations.

````markdown
```eng-plot {#fig-damping caption="Step response and damping ratio"}
columns: 2
---
sys G1 = 400/(s^2 + 8 s + 400)
sys G2 = 400/(s^2 + 20 s + 400)
sys G3 = 400/(s^2 + 28 s + 400)
sys G4 = 400/(s^2 + 40 s + 400)
step G1  t=0..1s
step G2  t=0..1s
step G3  t=0..1s
step G4  t=0..1s
```
````

```eng-plot {#fig-damping caption="Step response and damping ratio"}
columns: 2
---
sys G1 = 400/(s^2 + 8 s + 400)
sys G2 = 400/(s^2 + 20 s + 400)
sys G3 = 400/(s^2 + 28 s + 400)
sys G4 = 400/(s^2 + 40 s + 400)
step G1  t=0..1s
step G2  t=0..1s
step G3  t=0..1s
step G4  t=0..1s
```

The four systems of [[#fig-damping]] share $\omega_n=20\ \mathrm{rad/s}$ and have $\zeta=0.2,\ 0.5,\ 0.7,\ 1$ (the
middle coefficient is $2\zeta\omega_n=8,\ 20,\ 28,\ 40$). Each panel reports the overshoot, the 10–90 % rise time
and the 2 % settling time. The overshoot of a second-order system is $e^{-\pi\zeta/\sqrt{1-\zeta^2}}$, which gives
52.7 %, 16.3 %, 4.6 % and 0 %: more damping removes the overshoot but slows the rise (0.06 s to 0.17 s), and the
settling time is shortest for $\zeta=0.7$ to 1. The header key `columns` (1 to 3) sets the grid.

# Loop shaping: Bode, margins, root locus, Nyquist

A plant with an integrator and two real poles, $G(s)=10/(s(s+2)(s+5))$, is the classic example for the
stability margins. `margins` marks the gain crossover (where $|G|=1$) and the phase crossover (where the
phase is $-180^\circ$) on the Bode plot and prints the **phase margin** and the **gain margin**.

````markdown
```eng-plot {#fig-loop caption="Open-loop design checks"}
sys G = 10/(s (s + 2)(s + 5))
bode    G  w=0.1..100rad/s  margins
rlocus  G
nyquist G
step    feedback(G, 1)  t=0..10s
```
````

```eng-plot {#fig-loop caption="Open-loop design checks"}
sys G = 10/(s (s + 2)(s + 5))
bode    G  w=0.1..100rad/s  margins
rlocus  G
nyquist G
step    feedback(G, 1)  t=0..10s
```

Reading [[#fig-loop]] together:

* **Bode.** The phase crosses $-180^\circ$ at $\sqrt{10}=3.16\ \mathrm{rad/s}$, where the gain is $1/7$:
  a gain margin of $20\log_{10}7=16.9\ \mathrm{dB}$. At the gain crossover, 0.90 rad/s, the phase margin is
  55.6°.
* **Root locus.** As the loop gain grows by a factor $K$, the closed-loop poles move along the branches. They
  reach the imaginary axis at $K=7$ and $\omega=3.16\ \mathrm{rad/s}$ (the marked point): exactly the gain
  margin and the phase-crossover frequency, seen from the other side.
* **Nyquist.** The curve crosses the negative real axis at $-1/7$, to the right of the critical point $-1$
  (the red cross), so the loop does not encircle it and is stable; the grey curve is the mirror image for
  negative frequency.
* **Step.** With unity feedback the closed loop settles at 1 (the integrator removes the error) with about
  12 % overshoot, which the phase margin of 55.6° predicts well.

# Poles and zeros

`pzmap` plots the poles ($\times$) and zeros ($\circ$) of any expression. The closed loop of the plant above is
$T=G/(1+G)=10/(s^3+7s^2+10s+10)$:

```eng-plot {#fig-pz caption="Poles of the closed loop"}
columns: 2
---
sys G = 10/(s (s + 2)(s + 5))
sys T = feedback(G, 1)
pzmap G
pzmap T
```

The open loop has poles at $0,\ -2,\ -5$. In closed loop the poles at 0 and $-2$ have met and left the real axis
as the complex pair $-0.74\pm1.12j$, and the pole at $-5$ has moved to $-5.52$. All real parts are negative, so
the loop is stable, and the slow complex pair dominates the response.

# A digital link: the constellation

The communications plots take no system. `constellation qam16 snr=18dB n=2000` draws 2000 random 16-QAM symbols
(received points in blue, ideal points as rings) with additive Gaussian noise at an $E_s/N_0$ of 18 dB, and prints
the **error vector magnitude**. Available: `bpsk`, `qpsk`, `psk8`, `qam16`, `qam64`.

```eng-plot {#fig-const caption="Constellations at 18 dB and 12 dB"}
columns: 3
---
constellation qpsk   snr=18dB n=1500
constellation qam16  snr=18dB n=1500
constellation qam16  snr=12dB n=1500
```

The noise is the same in the first two panels of [[#fig-const]] (EVM $=10^{-18/20}\approx12.6\ \%$ of the
average symbol amplitude), but at equal average power the 16-QAM points are 2.2 times closer together than the
QPSK points, so the clouds nearly touch. At 12 dB the 16-QAM clouds overlap and symbol errors become frequent. The
random symbols use a fixed seed taken from the text of the block, so a diagram never changes between runs.

# Eye diagrams and pulse shaping

`eye PULSE rolloff= sps= span=` overlays segments of a random binary signal shaped by a pulse. `rc` is the raised
cosine (zero intersymbol interference at the sampling instants), `rrc` the root raised cosine (what a
transmitter uses before a matched filter, which leaves some interference by itself) and `rect` a plain rectangular
pulse. `sps` is the samples per symbol and `span` the number of symbol periods shown.

```eng-plot {#fig-eye caption="Eye diagrams: three pulse shapes, and noise"}
columns: 2
---
eye rect sps=8 span=2
eye rc   rolloff=0.35 sps=8 span=2
eye rrc  rolloff=0.35 sps=8 span=2
eye rc   rolloff=0.35 sps=8 span=2 snr=15dB
```

The rectangular eye in [[#fig-eye]] is fully open (100 %), at the price of unlimited bandwidth. The raised-cosine
eye is fully open at the sampling instants too, with a smoother signal. The root-raised-cosine eye is partly
closed (about 54 %): by design it is only half of a raised-cosine pair, and the matched filter at the receiver
supplies the other half. The fourth panel adds noise (`snr=15dB`) to the raised-cosine signal, which closes the
eye to about 57 %. These openings are measured on 96 random symbols, so they change a little if the block
changes.

# Bit error rate

`ber [bpsk, qpsk, qam16] ebn0=0..12dB` plots the theoretical bit error rate against $E_b/N_0$ on a logarithmic
axis, one curve per modulation, from 0 to 12 dB unless `ebn0=` says otherwise.

```eng-plot {#fig-ber caption="Theoretical bit error rate"}
columns: 1
---
ber [bpsk, psk8, qam16, qam64]  ebn0=0..16dB
```

BPSK and QPSK have the same curve against $E_b/N_0$: $Q(\sqrt{2E_b/N_0})$ reaches $10^{-3}$ at 6.8 dB. Packing
more bits into each symbol is cheaper in bandwidth but costs power: 8-PSK needs about 10.0 dB, 16-QAM 10.5 dB
and 64-QAM 14.8 dB for the same error rate, as [[#fig-ber]] shows. (Gray coding and the usual high-SNR
approximations are assumed, so the curves are theory, not simulation.)

# Verbs at a glance

| Verb | Options | Printed on the panel |
| --- | --- | --- |
| `bode SYS` | `w=0.1..100rad/s` (or `Hz`), `margins` | gain and phase margin, with `margins` |
| `step SYS` | `t=0..10s` | overshoot, rise time, settling time |
| `rlocus SYS` | `k=0..500` (the largest gain) | the imaginary-axis crossing, as $K$ and $\omega$ |
| `nyquist SYS` | `w=0.01..100rad/s` | the critical point $-1$ |
| `pzmap SYS` | | poles ($\times$) and zeros ($\circ$) |
| `constellation KIND` | `snr=`, `n=` | EVM |
| `eye PULSE` | `rolloff=`, `sps=`, `span=`, `snr=` | eye opening |
| `ber [KINDS]` | `ebn0=0..12dB` | one curve per modulation |

# Try it

Multiply `G` in [[#fig-loop]] by 7: `sys G = 70/(s (s + 2)(s + 5))`. The gain margin falls to 0 dB, the root locus
touches the imaginary axis at the operating point, and the step response of `feedback(G, 1)` oscillates
without decaying.
