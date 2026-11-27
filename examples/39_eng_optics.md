---
title: "Ray Diagrams, Lens Layouts and Laser Benches"
subtitle: "Example 39: the eng-optics fence"
lang: en
abstract: >
  Three modes of one fence. Paraxial mode draws textbook ray diagrams and finds the image
  with ray-transfer matrices; sequential mode traces real rays through a lens prescription and
  draws spot diagrams; bench mode lays out lasers, mirrors and splitters and checks the law
  of reflection.
---

# Three modes

`eng-optics` draws three kinds of picture, chosen by `mode:` in the header. Light always travels left to right.

| Mode | Draws | Body |
| --- | --- | --- |
| `paraxial` (default) | textbook ray diagrams with thin lenses and mirrors | elements placed along the axis with `@` |
| `sequential` | a real lens with surface curvature, ray fans, spot diagrams | a surface table, as in lens-design programs |
| `bench` | lasers and mirrors on a table, seen from above | components at `@(x, y)` joined by `beam` chains |

Positions and sizes are lengths with units; a bare number is in millimetres.

# Paraxial: a lens at twice the focal length

````markdown
```eng-optics {#fig-2f caption="A single lens, object at 2f"}
mode: paraxial
show: [diagram, image]
---
object  h=5mm             @0
lens    L1 f=50mm D=25mm  @100mm
image   auto
rays    principal
```
````

```eng-optics {#fig-2f caption="A single lens, object at 2f"}
mode: paraxial
show: [diagram, image]
---
object  h=5mm             @0
lens    L1 f=50mm D=25mm  @100mm
image   auto
rays    principal
```

The three principal rays of [[#fig-2f]] are the ray parallel to the axis (it leaves through the far focal point),
the ray through the centre of the lens (it does not bend) and the ray through the near focal point (it leaves
parallel). They are traced through the lens with ray-transfer matrices and meet where the image forms. With
`show: [diagram, image]` the result is printed: 100 mm after the lens, real, inverted, magnification
$-1$. This is the thin-lens equation $1/s+1/s'=1/f$ with $s=s'=2f$. The vertical scale is stretched, as in
textbooks.

# Inside the focal length: a virtual image

When the object is closer than $f$, the rays leave diverging and cannot form a real image. They only *appear*
to come from a point behind the object, which MathMark draws with dashed extensions.

```eng-optics {#fig-magnifier caption="A magnifier: the object inside the focal length"}
mode: paraxial
show: [diagram, image]
---
object  h=6mm             @0
lens    L1 f=60mm D=40mm  @40mm
rays    principal
```

For [[#fig-magnifier]] $1/s'=1/60-1/40$, so $s'=-120\ \mathrm{mm}$: a virtual, upright image three times
taller ($m=+3$) on the object's side. That is how a magnifying glass works. The lens diameter matters here:
the ray aimed through the near focal point meets the lens 18 mm off axis, so `D=` must be at least 36 mm, or
MathMark warns that the ray misses the lens.

# A diverging lens

A negative `f` makes a diverging lens, drawn with inward arrowheads. Its image is always virtual, upright and
smaller:

```eng-optics {#fig-diverging caption="A diverging lens, f = -50 mm"}
mode: paraxial
show: [diagram, image]
---
object  h=5mm              @0
lens    L1 f=-50mm D=25mm  @100mm
rays    principal
```

With $s=100\ \mathrm{mm}$ and $f=-50\ \mathrm{mm}$ the image is at $-33.3\ \mathrm{mm}$ (on the object's side of the
lens) with $m=+1/3$, as [[#fig-diverging]] prints.

# Two lenses

Elements are traced in order, so the image of the first lens is the object of the second. When that image
falls beyond the second lens, it acts as a *virtual object* and the solver handles that without special
syntax.

```eng-optics {#fig-two caption="Two lenses in a row"}
mode: paraxial
show: [diagram, image]
---
object  h=4mm             @0
lens    L1 f=50mm D=24mm  @80mm
lens    L2 f=40mm D=24mm  @200mm
rays    principal
```

The first lens alone would image at 133 mm behind itself, at $z=213\ \mathrm{mm}$, which is beyond $L_2$
(at 200 mm). The second lens turns the converging beam into a shorter focus: the final image is at
$z=210\ \mathrm{mm}$, real and inverted, with $m=m_1m_2=(-1.67)(+0.75)=-1.25$.

# Mirrors and fans of rays

A `mirror` has a focal length (or a radius `R=`, with $f=R/2$) and reflects the rays back. `rays fan n=7`
draws seven rays from the tip across the whole aperture instead of the three principal ones.

```eng-optics {#fig-mirror caption="A concave mirror, f = 50 mm"}
mode: paraxial
show: [diagram, image]
---
object  h=5mm             @0
mirror  M f=50mm D=30mm   @150mm
rays    principal
```

```eng-optics {#fig-fan caption="A fan of rays through a lens"}
mode: paraxial
---
object  h=3mm             @0
lens    L1 f=60mm D=30mm  @120mm
rays    fan n=7
```

For [[#fig-mirror]] the image is 75 mm in front of the mirror, real, inverted and half size
($1/s'=1/50-1/150$). An aperture `stop NAME D= @z` draws two jaws and blocks rays outside its diameter.

# Sequential: a real lens

`mode: sequential` is a lens prescription: one `surface` line per surface with its radius of curvature `r`
(negative when the centre is to the left; `r=inf` for a flat), the thickness `t` to the next surface and
the `glass`. The light comes from infinity, fills the entrance pupil `aperture epd=` and is traced with
Snell's law in three dimensions, with the glass dispersion taken from its index and Abbe number.

````markdown
```eng-optics {#fig-singlet caption="A biconvex N-BK7 singlet"}
mode: sequential
show: [layout, spot]
solve: true
---
aperture   epd=20mm
field      angle 0, 3deg
wavelength 486.1nm, 587.6nm, 656.3nm
surface    r=100mm   t=5mm   glass=N-BK7  stop
surface    r=-100mm  t=auto
image
```
````

```eng-optics {#fig-singlet caption="A biconvex N-BK7 singlet"}
mode: sequential
show: [layout, spot]
solve: true
---
aperture   epd=20mm
field      angle 0, 3deg
wavelength 486.1nm, 587.6nm, 656.3nm
surface    r=100mm   t=5mm   glass=N-BK7  stop
surface    r=-100mm  t=auto
image
```

`t=auto` on the last surface puts the image plane at the paraxial focus. [[#fig-singlet]] has an effective
focal length of 97.6 mm and $f/4.9$, and the spot diagram of each field angle (RMS radius under the
plot) shows the aberrations of a single lens: spherical aberration on axis, and coma and astigmatism off axis. Colours are
the wavelengths.

A cemented doublet of crown and flint glass cancels much of the colour and spherical error:

```eng-optics {#fig-doublet caption="A cemented doublet"}
mode: sequential
show: [layout, spot]
solve: true
---
aperture   epd=25mm
field      angle 0, 5deg
wavelength 486.1nm, 587.6nm, 656.3nm
surface    r=62.8mm   t=4mm    glass=N-BK7  stop
surface    r=-45.7mm  t=2.5mm  glass=N-SF5
surface    r=-128.2mm t=auto
image
```

The glass is a catalogue name (`N-BK7`, `N-SF5`, `SF11`, `SILICA`, ...), an index (`1.5`) or `nd/vd`
(`1.5168/64.17`). Rays are aimed at the first surface, so the `stop` is only drawn.

# Bench: a Michelson interferometer

`mode: bench` places components at `@(x, y)` (in length units, with $y$ up) on a table. `beam` chains say
how the light goes from one component to the next. The renderer draws each segment and **checks the law of
reflection** at every mirror and beam splitter, so if a mirror is turned and no longer sends the beam where the
chain says, MathMark reports it.

````markdown
```eng-optics {#fig-michelson caption="Michelson interferometer"}
mode: bench
---
laser   L    @(0,0)        dir=right
bs      BS   @(150mm,0)    45deg  "50:50"
mirror  M1   @(300mm,0)    normal=left
mirror  M2   @(150mm,150mm) normal=down
camera  CAM  @(150mm,-150mm)
beam    L -> BS -> M1 -> BS -> CAM
beam    BS -> M2 -> BS
```
````

```eng-optics {#fig-michelson caption="Michelson interferometer"}
mode: bench
---
laser   L    @(0,0)        dir=right
bs      BS   @(150mm,0)    45deg  "50:50"
mirror  M1   @(300mm,0)    normal=left
mirror  M2   @(150mm,150mm) normal=down
camera  CAM  @(150mm,-150mm)
beam    L -> BS -> M1 -> BS -> CAM
beam    BS -> M2 -> BS
```

A beam splitter is described by the angle of its plane: `45deg` is a plane like `/`, which transmits the beam
and reflects it upward. A mirror's `normal` is the way its reflecting face points. Here the splitter sends half
of the light to each arm, the mirrors return it, and the splitter recombines the two beams on the camera.

# Bench: a Mach–Zehnder interferometer

The Mach–Zehnder uses two splitters and two mirrors and has two output ports. The mirrors turn the beams by
$90^\circ$, so their normals are at $-45^\circ$ and $135^\circ$.

```eng-optics {#fig-mz caption="Mach–Zehnder interferometer with two outputs"}
mode: bench
---
laser  L   @(-100mm,0)    dir=right
bs     BS1 @(0,0)         45deg
mirror M1  @(0,100mm)     normal=@-45deg
mirror M2  @(150mm,0)     normal=135deg
bs     BS2 @(150mm,100mm) 45deg
camera C1  @(250mm,100mm)
camera C2  @(150mm,200mm)
beam L -> BS1 -> M2 -> BS2 -> C2
beam M2 -> BS2 -> C1
beam BS1 -> M1 -> BS2 -> C1
beam M1 -> BS2 -> C2
```

Each camera sees the sum of one transmitted and one reflected beam, so their intensities vary in
opposition as the path difference changes. If you rotate `M2` to `normal=120deg`, [[#fig-mz]] warns that the
beam at that mirror would not leave toward `BS2`.

# Component reference

| Kind | Place with | Notes |
| --- | --- | --- |
| `laser NAME @(x,y) dir=` | | emits along `dir` (`right`, `up`, ... or an angle) |
| `mirror NAME @(x,y) normal=` | | the reflecting side points along `normal` |
| `bs NAME @(x,y) 45deg "50:50"` | | the angle of the splitting plane; an optional label |
| `lens`, `camera`, `detector`, `photodiode`, `waveplate`, `iris`, `block` | | drawn with their names |

# Try it

In [[#fig-2f]] move the lens to `@150mm` and read the new image position from the summary. Then change the lens
of [[#fig-singlet]] to `glass=SF11` and compare the chromatic spread of the spot diagram.
