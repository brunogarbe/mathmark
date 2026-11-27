"""``eng-optics`` with ``mode: sequential``: a lens prescription traced with real rays.

::

    aperture   epd=25mm
    field      angle 0, 5deg
    wavelength 486.1nm, 587.6nm, 656.3nm
    surface    r=62.8mm   t=4mm    glass=N-BK7  stop
    surface    r=-45.7mm  t=2.5mm  glass=N-SF5
    surface    r=-128.2mm t=auto
    image

Each ``surface`` is a sphere (``r``, negative when the centre is to the left; ``r=inf`` for a flat)
followed by ``t`` of ``glass`` (or air). Light comes from infinity at the given field angles and
fills the entrance pupil ``epd`` at the first surface. ``t=auto`` on the last surface places the
image plane at the paraxial focus. The layout draws meridional rays; ``show: [layout, spot]`` adds a
spot diagram per field. Glass is given by catalogue name (a short built-in list), as ``n`` or as
``nd/vd``; dispersion follows a Cauchy fit through the d, F and C lines.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from .envelope import EngDiagError, Header
from .miniplot import nice_ticks
from .model import Diagram, cap, keyword_args, statements, words
from .scene import Scene
from .units import UnitError, quantity

MAX_SURFACES = 40
LAMBDA_D, LAMBDA_F, LAMBDA_C = 587.56, 486.13, 656.27

#: name -> (nd, vd)
GLASSES: dict[str, tuple[float, float]] = {
    "N-BK7": (1.5168, 64.17),
    "BK7": (1.5168, 64.17),
    "N-SF5": (1.6727, 32.21),
    "N-SF6": (1.8052, 25.36),
    "N-SF11": (1.7847, 25.68),
    "SF11": (1.7847, 25.68),
    "N-F2": (1.6200, 36.37),
    "F2": (1.6200, 36.37),
    "SF10": (1.7283, 28.53),
    "SF2": (1.6477, 33.85),
    "SF4": (1.7552, 27.58),
    "SF57": (1.8467, 23.78),
    "N-SK16": (1.6204, 60.32),
    "N-LAK9": (1.6910, 54.71),
    "N-BAF10": (1.6700, 47.11),
    "N-FK51A": (1.4866, 84.47),
    "SILICA": (1.4585, 67.82),
    "FUSED-SILICA": (1.4585, 67.82),
    "AIR": (1.0, 0.0),
}


@dataclass
class Surface:
    r: float | None  # radius of curvature in metres; None for a flat
    t: float | None  # distance to the next surface; None for `auto`
    glass: str = "air"
    nd: float = 1.0
    vd: float = 0.0
    stop: bool = False
    semi: float | None = None
    z: float = 0.0
    line: int = 0

    def index(self, wavelength_nm: float) -> float:
        if self.vd <= 0 or self.nd == 1.0:
            return self.nd
        d = (self.nd - 1.0) / self.vd  # n_F - n_C
        b = d / (1 / LAMBDA_F**2 - 1 / LAMBDA_C**2)
        a = self.nd - b / LAMBDA_D**2
        return a + b / wavelength_nm**2


@dataclass
class Prescription:
    surfaces: list[Surface] = field(default_factory=list)
    epd: float = 0.0
    fields: list[float] = field(default_factory=lambda: [0.0])  # degrees
    wavelengths: list[float] = field(default_factory=lambda: [LAMBDA_D])  # nm
    image: bool = False


def _length(text: str, what: str, line: int) -> float:
    try:
        return quantity(text, "length", "mm").value
    except UnitError as exc:
        raise EngDiagError(f"{what}: {exc}", line) from None


def _list(tokens: list[str]) -> list[str]:
    return [p for p in " ".join(tokens).replace(",", " ").split() if p]


def parse(body: str) -> Prescription:
    p = Prescription()
    for line, text in statements(body):
        tokens = words(text)
        head = tokens[0].lower()
        rest, named = keyword_args(tokens[1:])
        if head == "aperture":
            if "epd" not in named:
                raise EngDiagError("write `aperture epd=25mm`", line)
            p.epd = _length(named["epd"], "aperture", line)
            if p.epd <= 0:
                raise EngDiagError("the entrance pupil diameter must be positive", line)
        elif head == "field":
            items = _list(rest[1:] if rest and rest[0].lower() == "angle" else rest)
            if not items or (rest and rest[0].lower() not in ("angle",)):
                raise EngDiagError("write `field angle 0, 5deg`", line)
            try:
                p.fields = [quantity(i, "angle", "deg").to("deg") for i in items]
            except UnitError as exc:
                raise EngDiagError(f"field: {exc}", line) from None
            cap(len(p.fields), 5, "field angles", line)
        elif head == "wavelength":
            items = _list(rest)
            if not items:
                raise EngDiagError("write `wavelength 486.1nm, 587.6nm, 656.3nm`", line)
            try:
                p.wavelengths = [quantity(i, "length", "nm").value * 1e9 for i in items]
            except UnitError as exc:
                raise EngDiagError(f"wavelength: {exc}", line) from None
            cap(len(p.wavelengths), 6, "wavelengths", line)
            if any(not 200 <= w <= 3000 for w in p.wavelengths):
                raise EngDiagError("wavelengths are between 200 nm and 3000 nm", line)
        elif head == "surface":
            p.surfaces.append(_surface(rest, named, line))
            cap(len(p.surfaces), MAX_SURFACES, "surfaces", line)
        elif head == "image":
            p.image = True
        else:
            raise EngDiagError(
                f"unknown statement `{head}` (use aperture, field, wavelength, surface, image)",
                line,
            )
    if not p.surfaces:
        raise EngDiagError("add at least one `surface`")
    if p.epd <= 0:
        raise EngDiagError("add the entrance pupil: `aperture epd=25mm`")
    return p


def _surface(rest: list[str], named: dict[str, str], line: int) -> Surface:
    flags = {r.lower() for r in rest}
    r_text = named.pop("r", "inf")
    radius = None if r_text.lower() in ("inf", "flat", "infinity") else _length(r_text, "r", line)
    if radius == 0:
        raise EngDiagError("r=0 is not a surface; use r=inf for a flat", line)
    t_text = named.pop("t", None)
    if t_text is None:
        raise EngDiagError(
            "each surface needs a thickness `t=` (or `t=auto` on the last one)", line
        )
    t = None if t_text.lower() == "auto" else _length(t_text, "t", line)
    if t is not None and t < 0:
        raise EngDiagError("t must not be negative", line)
    glass = named.pop("glass", "air")
    s = Surface(radius, t, glass, stop="stop" in flags, line=line)
    key = glass.upper()
    if key in GLASSES:
        s.nd, s.vd = GLASSES[key]
    else:
        try:
            parts = glass.split("/")
            s.nd = float(parts[0])
            s.vd = float(parts[1]) if len(parts) > 1 else 0.0
        except ValueError:
            raise EngDiagError(
                f"unknown glass `{glass}` "
                f"(catalogue: {', '.join(sorted(GLASSES))}; or give n or nd/vd)",
                line,
            ) from None
        if s.nd < 1.0 or s.nd > 4.0:
            raise EngDiagError(f"the refractive index {s.nd} is not plausible", line)
    if "D" in named:
        s.semi = _length(named.pop("D"), "D", line) / 2
    if named:
        raise EngDiagError(
            f"unknown option `{next(iter(named))}` for a surface (use r, t, glass, D, stop)", line
        )
    return s


# --- tracing ------------------------------------------------------------------------------------


def _trace(
    p: Prescription,
    wavelength: float,
    pos: tuple[float, float, float],
    d: tuple[float, float, float],
    z_end: float | None,
):
    """Trace one ray; returns its points (x, y, z) or ``None`` if it is lost (TIR or a miss)."""
    pts = [pos]
    x, y, z = pos
    dx, dy, dz = d
    n1 = 1.0
    for k, s in enumerate(p.surfaces):
        if s.r is None:
            if abs(dz) < 1e-12:
                return None
            t = (s.z - z) / dz
            hx, hy, hz = x + t * dx, y + t * dy, s.z
            nx, ny, nz = 0.0, 0.0, -1.0
        else:
            cz = s.z + s.r
            mx, my, mz = x, y, z - cz
            b = mx * dx + my * dy + mz * dz
            c = mx * mx + my * my + mz * mz - s.r * s.r
            disc = b * b - c
            if disc < 0:
                return None
            root = math.sqrt(disc)
            t = -b - root if s.r > 0 else -b + root
            hx, hy, hz = x + t * dx, y + t * dy, z + t * dz
            nx, ny, nz = (hx) / s.r, (hy) / s.r, (hz - cz) / s.r
        if t < -1e-12:
            return None
        if s.semi is not None and math.hypot(hx, hy) > s.semi + 1e-12:
            pts.append((hx, hy, hz))
            return None
        # refract at the surface: n1 -> n2, normal facing against the ray
        if nx * dx + ny * dy + nz * dz > 0:
            nx, ny, nz = -nx, -ny, -nz
        n2 = s.index(wavelength) if k < len(p.surfaces) else 1.0
        n = n1 / n2
        cos1 = -(nx * dx + ny * dy + nz * dz)
        k2 = 1 - n * n * (1 - cos1 * cos1)
        if k2 < 0:
            return None  # total internal reflection
        f = n * cos1 - math.sqrt(k2)
        dx, dy, dz = n * dx + f * nx, n * dy + f * ny, n * dz + f * nz
        x, y, z = hx, hy, hz
        pts.append((x, y, z))
        n1 = n2
    if z_end is not None and dz > 1e-12:
        t = (z_end - z) / dz
        pts.append((x + t * dx, y + t * dy, z_end))
    return pts


def place_surfaces(p: Prescription) -> tuple[float, float]:
    """Set each surface's z, resolve ``t=auto``; returns (EFL, back focal distance) in metres."""
    z = 0.0
    for s in p.surfaces:
        s.z = z
        z += s.t if s.t is not None else 0.0
    wl = p.wavelengths[len(p.wavelengths) // 2]
    efl, bfd = _paraxial(p, wl)
    last = p.surfaces[-1]
    if last.t is None:
        if bfd is None or bfd <= 0:
            raise EngDiagError(
                "`t=auto` needs a system that focuses behind its last surface", last.line
            )
        last.t = bfd
    return efl, bfd


def _paraxial(p: Prescription, wavelength: float) -> tuple[float, float]:
    """EFL and back focal distance from a paraxial ray parallel to the axis."""
    y, u, n1 = 1e-3, 0.0, 1.0
    z_prev = None
    for s in p.surfaces:
        if z_prev is not None:
            y += u * (s.z - z_prev)
        n2 = s.index(wavelength)
        c = 0.0 if s.r is None else 1.0 / s.r
        u = (n1 * u - y * c * (n2 - n1)) / n2
        n1, z_prev = n2, s.z
    if abs(u) < 1e-15:
        return math.inf, math.inf
    efl = -1e-3 / u
    bfd = -y / u
    return efl, bfd


# --- drawing ----------------------------------------------------------------------------------

FIELD_ROLES = ("accent", "load", "reaction", "signal", "warn")


def _sag(s: Surface, h: float) -> float:
    if s.r is None:
        return 0.0
    return s.r - math.copysign(math.sqrt(max(s.r * s.r - h * h, 0.0)), s.r)


def build(header: Header, body: str) -> Diagram:
    p = parse(body)
    efl, bfd = place_surfaces(p)
    diagram = Diagram(Scene())
    sc = diagram.scene
    z_img = p.surfaces[-1].z + (p.surfaces[-1].t or 0.0)
    wl = p.wavelengths[len(p.wavelengths) // 2]
    # which rays: meridional fan per field
    half_pupil = p.epd / 2
    z_start = -max(0.25 * z_img, 0.5 * p.epd)
    paths: list[tuple[int, list[tuple[float, float, float]]]] = []
    for fi, ang in enumerate(p.fields):
        t = math.tan(math.radians(ang))
        d = (0.0, math.sin(math.radians(ang)), math.cos(math.radians(ang)))
        for k in range(7):
            yp = -half_pupil + 2 * half_pupil * k / 6
            origin = (
                0.0,
                yp + t * z_start,
                z_start,
            )  # a ray that meets the first vertex plane at yp
            pts = _trace(p, wl, origin, d, z_img)
            if pts is None:
                diagram.notes.append(
                    f"a ray at field {ang:g}° was lost "
                    "(total internal reflection or outside a surface's diameter)"
                )
                continue
            paths.append((fi, pts))
    heights = [abs(pt[1]) for _, pts in paths for pt in pts] or [half_pupil]
    for k, s in enumerate(p.surfaces):
        if (
            s.semi is None
        ):  # the clear semi-diameter: the highest ray hit on this surface, plus 12 %
            hits = [math.hypot(pts[1 + k][0], pts[1 + k][1]) for _, pts in paths]
            s.semi = (max(hits) if hits else half_pupil) * 1.12 + 1e-4
    scale = min(560.0 / (z_img - z_start), 120.0 / max(max(s.semi or 0 for s in p.surfaces), 1e-9))
    X = lambda z: (z - z_start) * scale  # noqa: E731
    Y = lambda y: -y * scale  # noqa: E731
    sc.line((X(z_start) - 10, 0), (X(z_img) + 20, 0), stroke="muted", width=1.0, dash="dash")
    _draw_lenses(sc, p, X, Y)
    for fi, pts in paths:
        sc.line(
            *[(X(pt[2]), Y(pt[1])) for pt in pts],
            stroke=FIELD_ROLES[fi % len(FIELD_ROLES)],
            width=1.4,
        )
    sc.line(
        (X(z_img), Y(-max(heights) * 1.15)),
        (X(z_img), Y(max(heights) * 1.15)),
        stroke="fg",
        width=1.6,
        dash="dot",
    )
    sc.text((X(z_img), Y(-max(heights) * 1.15) + 14), "image", size=11.5, fill="muted")
    for fi, ang in enumerate(p.fields):
        sc.text(
            (X(z_start), -max(s.semi or 0 for s in p.surfaces) * scale - 16 - 14 * fi),
            f"{ang:g}°",
            size=11.5,
            fill=FIELD_ROLES[fi % len(FIELD_ROLES)],
            anchor="start",
        )
    views = [v for v in header.show if v != "diagram"] or ["layout"]
    info = []
    if math.isfinite(efl):
        info.append(
            f"EFL = {efl * 1000:.4g} mm,  f/# = {abs(efl) / p.epd:.3g},  BFD = {bfd * 1000:.4g} mm"
        )
    if "layout" in views and info and (header.solve or "layout" in header.show):
        x0, y0, x1, y1 = sc.bbox()
        sc.text(((x0 + x1) / 2, y1 + 26), info[0], size=12.5)
    diagram.summary += info
    diagram.results["efl_mm"] = efl * 1000 if math.isfinite(efl) else None
    diagram.results["bfd_mm"] = bfd * 1000 if math.isfinite(bfd) else None
    if "spot" in views:
        _spot(diagram, p, z_img, wl)
    for i, s in enumerate(p.surfaces, 1):
        radius = "flat" if s.r is None else f"r = {s.r * 1000:.4g} mm"
        diagram.summary.append(
            f"surface {i}: {radius}, t = {(s.t or 0) * 1000:.4g} mm, {s.glass}"
            + (", stop" if s.stop else "")
        )
    sc.title = header.label or "Lens layout"
    sc.desc = "; ".join(diagram.summary[:8])
    return diagram


def _draw_lenses(sc: Scene, p: Prescription, X, Y) -> None:
    for a, b in zip(p.surfaces, p.surfaces[1:], strict=False):
        if a.nd == 1.0:
            continue  # the gap after this surface is air
        h = min(a.semi or 0, b.semi or 0)
        ys = [h * (2 * k / 24 - 1) for k in range(25)]
        left = [(X(a.z + _sag(a, y)), Y(y)) for y in ys]
        right = [(X(b.z + _sag(b, y)), Y(y)) for y in reversed(ys)]
        sc.poly(left + right, fill="faint", width=1.8, opacity=0.9)
    for s in p.surfaces:  # a lone surface into air (a mirror-less singlet face) is drawn as a curve
        if s.nd == 1.0 and (
            p.surfaces.index(s) == 0 or p.surfaces[p.surfaces.index(s) - 1].nd == 1.0
        ):
            h = s.semi or 0
            sc.line(
                *[(X(s.z + _sag(s, y)), Y(y)) for y in (h * (2 * k / 24 - 1) for k in range(25))],
                width=1.8,
            )
        if s.stop:
            h = s.semi or 0
            sc.line((X(s.z), Y(h)), (X(s.z), Y(h * 1.35)), width=3.0)
            sc.line((X(s.z), Y(-h)), (X(s.z), Y(-h * 1.35)), width=3.0)


def _spot(diagram: Diagram, p: Prescription, z_img: float, ref_wl: float) -> None:
    sc = diagram.scene
    rings = 5
    grid = [(0.0, 0.0)]
    for ring in range(1, rings + 1):
        for k in range(6 * ring):
            a = 2 * math.pi * k / (6 * ring)
            grid.append((ring / rings * math.cos(a), ring / rings * math.sin(a)))
    x0, y0, x1, y1 = sc.bbox()
    top = y1 + 70
    results = []
    clouds: list[tuple[float, list[tuple[float, float, float]]]] = []
    for ang in p.fields:
        t = math.tan(math.radians(ang))
        d = (0.0, math.sin(math.radians(ang)), math.cos(math.radians(ang)))
        z_start = -max(0.25 * z_img, 0.5 * p.epd)
        chief = _trace(p, ref_wl, (0.0, t * z_start, z_start), d, z_img)
        if chief is None:
            diagram.notes.append(f"spot: the chief ray at {ang:g}° is lost")
            continue
        cx, cy = chief[-1][0], chief[-1][1]
        hits: list[tuple[float, float, float]] = []
        for wl in p.wavelengths:
            for gx, gy in grid:
                px, py = gx * p.epd / 2, gy * p.epd / 2
                pts = _trace(p, wl, (px + 0.0, py + t * z_start, z_start), d, z_img)
                if pts is not None:
                    hits.append((pts[-1][0] - cx, pts[-1][1] - cy, wl))
        clouds.append((ang, hits))
    extent = (
        max((max(abs(h[0]), abs(h[1])) for _, hits in clouds for h in hits), default=1e-6) or 1e-6
    )
    ticks = nice_ticks(0, extent * 1.2, 3)
    box = 120.0
    scale = box / (2 * max(extent * 1.15, 1e-9))
    colours = {
        w: c
        for w, c in zip(
            sorted(p.wavelengths),
            ("accent", "reaction", "load", "signal", "ray", "warn"),
            strict=False,
        )
    }
    x = x0
    for ang, hits in clouds:
        sc.rect(x, top, box, box, stroke="muted", width=1.2)
        sc.line((x, top + box / 2), (x + box, top + box / 2), stroke="faint", width=0.8)
        sc.line((x + box / 2, top), (x + box / 2, top + box), stroke="faint", width=0.8)
        for hx, hy, wl in hits:
            sc.circle(
                (x + box / 2 + hx * scale, top + box / 2 - hy * scale),
                1.5,
                stroke=None,
                fill=colours[wl],
                opacity=0.85,
            )
        rms = math.sqrt(sum(h[0] ** 2 + h[1] ** 2 for h in hits) / len(hits)) if hits else 0.0
        sc.text((x + box / 2, top - 10), f"field {ang:g}°", size=11.5, bold=True)
        sc.text((x + box / 2, top + box + 14), f"RMS radius {rms * 1e6:.3g} µm", size=11)
        results.append({"field_deg": ang, "rms_radius_um": rms * 1e6})
        x += box + 24
    bar = ticks[-1] if ticks else extent
    sc.line((x0, top + box + 36), (x0 + bar * scale, top + box + 36), width=2.0)
    sc.text((x0, top + box + 50), f"{bar * 1e6:.3g} µm", size=10.5, fill="muted", anchor="start")
    diagram.results["spot"] = results
    for r in results:
        diagram.summary.append(
            f"spot at {r['field_deg']:g}°: RMS radius {r['rms_radius_um']:.3g} µm"
        )
