"""Built-in static SVG renderer for every plot type (no dependencies).

It is the universal fallback: HTML keeps it inside the figure until an interactive engine starts,
and LaTeX-free formats (Typst, Markdown) use it as the picture. Text and axes use ``currentColor``
so the figure follows the page colours (light/dark); series use explicit colours.
"""

from __future__ import annotations

import hashlib
import html
import math

from .spec import (
    DataSeries,
    PlotSpec,
    curve_extent,
    sample_curve,
    surface_grid,
)

_FONT = 'font-family="system-ui, -apple-system, Segoe UI, Roboto, Arial, sans-serif"'
_STYLE = {"solid": "", "dashed": ' stroke-dasharray="7 5"', "dotted": ' stroke-dasharray="2 4"'}
_VIRIDIS = ((68, 1, 84), (59, 82, 139), (33, 145, 140), (94, 201, 98), (253, 231, 37))


def esc(text: object) -> str:
    return html.escape(str(text), quote=True)


def fmt(value: float) -> str:
    """Compact number text for ticks and coordinates."""
    if value == 0:
        return "0"
    if abs(value) >= 1e5 or abs(value) < 1e-3:
        text = f"{value:.3g}"
    else:
        text = f"{value:.6g}"
    return text.replace("e+0", "e").replace("e-0", "e-")


def nice_ticks(low: float, high: float, target: int = 6) -> list[float]:
    """Round tick positions (1, 2, 5 times a power of ten) covering [low, high]."""
    span = high - low
    if span <= 0 or not math.isfinite(span):
        return [low]
    raw = span / max(1, target)
    mag = 10 ** math.floor(math.log10(raw))
    step = next(m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw)
    first = math.ceil(low / step - 1e-9) * step
    ticks = []
    value = first
    while value <= high + step * 1e-9:
        ticks.append(round(value, 12))
        value += step
    return ticks


def _colormap(t: float) -> str:
    t = min(1.0, max(0.0, t)) * (len(_VIRIDIS) - 1)
    i = min(int(t), len(_VIRIDIS) - 2)
    f = t - i
    a, b = _VIRIDIS[i], _VIRIDIS[i + 1]
    return "#" + "".join(f"{round(a[k] + (b[k] - a[k]) * f):02x}" for k in range(3))


class _Frame:
    """Plot area with data -> pixel mapping."""

    def __init__(self, spec: PlotSpec, xr, yr, left=58, right=18, top=34, bottom=48):
        self.spec = spec
        self.w, self.h = spec.width, spec.height
        self.left, self.top = left, top
        self.pw = self.w - left - right
        self.ph = self.h - top - bottom
        self.xr, self.yr = xr, yr
        self.log_y = spec.yscale == "log"
        self.log_x = spec.xscale == "log"

    def _scale(self, v: float, lo: float, hi: float, log: bool) -> float:
        if log:
            v, lo, hi = (math.log10(max(c, 1e-300)) for c in (v, lo, hi))
        return (v - lo) / ((hi - lo) or 1.0)

    def x(self, v: float) -> float:
        return self.left + self.pw * self._scale(v, *self.xr, self.log_x)

    def y(self, v: float) -> float:
        return self.top + self.ph * (1 - self._scale(v, *self.yr, self.log_y))


def _wrap(spec: PlotSpec, body: str, uid: str) -> str:
    title = esc(spec.title or spec.caption or f"{spec.type} plot")
    desc = esc(spec.description)
    return (
        f'<svg class="mm-plot-svg" xmlns="http://www.w3.org/2000/svg" role="img" '
        f'viewBox="0 0 {spec.width} {spec.height}" aria-labelledby="{uid}-t {uid}-d" '
        f'{_FONT} font-size="12">\n<title id="{uid}-t">{title}</title>'
        f'<desc id="{uid}-d">{desc}</desc>\n{body}</svg>'
    )


def _axes(
    f: _Frame, uid: str, categories: list[str] | None = None, horizontal: bool = False
) -> str:
    spec = f.spec
    out = [
        f'<defs><clipPath id="{uid}-clip"><rect x="{f.left}" y="{f.top}" '
        f'width="{f.pw}" height="{f.ph}"/></clipPath></defs>'
    ]
    xt = [] if categories and not horizontal else nice_ticks(*f.xr)
    yt = nice_ticks(*f.yr) if not (categories and horizontal) else []
    if f.log_y:
        yt = [
            10**k
            for k in range(
                math.ceil(math.log10(max(f.yr[0], 1e-300))), math.floor(math.log10(f.yr[1])) + 1
            )
        ] or [f.yr[0]]
    grid = []
    labels = []
    for v in xt:
        if f.xr[0] - 1e-9 <= v <= f.xr[1] + 1e-9:
            px = f.x(v)
            if spec.grid:
                grid.append(f'<line x1="{px:.1f}" y1="{f.top}" x2="{px:.1f}" y2="{f.top + f.ph}"/>')
            labels.append(
                f'<text x="{px:.1f}" y="{f.top + f.ph + 16}" text-anchor="middle">{fmt(v)}</text>'
            )
    for v in yt:
        if f.yr[0] - 1e-9 <= v <= f.yr[1] + 1e-9:
            py = f.y(v)
            if spec.grid:
                grid.append(
                    f'<line x1="{f.left}" y1="{py:.1f}" x2="{f.left + f.pw}" y2="{py:.1f}"/>'
                )
            labels.append(
                f'<text x="{f.left - 8}" y="{py + 4:.1f}" text-anchor="end">{fmt(v)}</text>'
            )
    out.append(f'<g stroke="currentColor" stroke-opacity="0.14">{"".join(grid)}</g>')
    zero = []
    if not f.log_x and f.xr[0] < 0 < f.xr[1] and not (categories and not horizontal):
        zero.append(f'<line x1="{f.x(0):.1f}" y1="{f.top}" x2="{f.x(0):.1f}" y2="{f.top + f.ph}"/>')
    if not f.log_y and f.yr[0] < 0 < f.yr[1]:
        zero.append(
            f'<line x1="{f.left}" y1="{f.y(0):.1f}" x2="{f.left + f.pw}" y2="{f.y(0):.1f}"/>'
        )
    out.append(f'<g stroke="currentColor" stroke-opacity="0.45">{"".join(zero)}</g>')
    out.append(
        f'<rect x="{f.left}" y="{f.top}" width="{f.pw}" height="{f.ph}" fill="none" '
        f'stroke="currentColor" stroke-opacity="0.55"/>'
    )
    out.append(f'<g fill="currentColor" fill-opacity="0.85">{"".join(labels)}</g>')
    if spec.xlabel:
        out.append(
            f'<text x="{f.left + f.pw / 2:.1f}" y="{f.h - 8}" text-anchor="middle" '
            f'fill="currentColor">{esc(spec.xlabel)}</text>'
        )
    if spec.ylabel:
        out.append(
            f'<text transform="translate(14 {f.top + f.ph / 2:.1f}) rotate(-90)" '
            f'text-anchor="middle" fill="currentColor">{esc(spec.ylabel)}</text>'
        )
    if spec.title:
        out.append(
            f'<text x="{f.left + f.pw / 2:.1f}" y="20" text-anchor="middle" font-size="14" '
            f'font-weight="600" fill="currentColor">{esc(spec.title)}</text>'
        )
    return "".join(out)


def _legend(f: _Frame, entries: list[tuple[str, str, str]]) -> str:
    """entries: (label, colour, style)."""
    entries = [e for e in entries if e[0]]
    if not entries:
        return ""
    x = f.left + f.pw - 8
    y = f.top + 8
    width = max(len(e[0]) for e in entries) * 6.6 + 34
    rows = [
        f'<rect x="{x - width:.1f}" y="{y - 4}" width="{width:.1f}" '
        f'height="{len(entries) * 17 + 4}" '
        f'rx="4" fill="Canvas" fill-opacity="0.85" stroke="currentColor" stroke-opacity="0.25"/>'
    ]
    for i, (label, color, style) in enumerate(entries):
        ly = y + 8 + i * 17
        rows.append(
            f'<line x1="{x - width + 8:.1f}" y1="{ly}" x2="{x - width + 26:.1f}" y2="{ly}" '
            f'stroke="{esc(color)}" stroke-width="2.5"{_STYLE.get(style, "")}/>'
            f'<text x="{x - width + 32:.1f}" y="{ly + 4}" fill="currentColor">{esc(label)}</text>'
        )
    return "".join(rows)


def _path(points, f: _Frame) -> str:
    return "M" + " L".join(f"{f.x(px):.1f} {f.y(py):.1f}" for px, py in points)


# --- plot types -----------------------------------------------------------------------------------


def _curves(spec: PlotSpec, uid: str) -> str:
    groups = [sample_curve(c, spec) for c in spec.curves]
    xr, yr = curve_extent(spec, groups)
    f = _Frame(spec, xr, yr)
    out = [_axes(f, uid)]
    paths = []
    entries = []
    for index, (curve, lines) in enumerate(zip(spec.curves, groups, strict=True)):
        color = spec.color(index, curve.color)
        entries.append((curve.label, color, curve.style))
        for line in lines:
            paths.append(
                f'<path d="{_path(line, f)}" fill="none" stroke="{esc(color)}" stroke-width="2.2" '
                f'stroke-linejoin="round"{_STYLE.get(curve.style, "")}/>'
            )
    out.append(f'<g clip-path="url(#{uid}-clip)">{"".join(paths)}</g>')
    out.append(_legend(f, entries) if spec.legend is not False else "")
    return "".join(out)


def _numeric_extent(series: list[DataSeries]) -> tuple[float, float]:
    xs = [x for s in series for x in s.x if isinstance(x, float)]
    return (min(xs), max(xs)) if xs else (0.0, 1.0)


def _pad(lo: float, hi: float, frac: float = 0.05) -> tuple[float, float]:
    if hi - lo < 1e-12:
        return lo - 1, hi + 1
    return lo - (hi - lo) * frac, hi + (hi - lo) * frac


def _lines(spec: PlotSpec, uid: str) -> str:
    cats = spec.categories
    ys = [y for s in spec.series for y in s.y if math.isfinite(y)]
    if spec.type == "area":
        ys.append(0.0)
    ylo, yhi = spec.range or _pad(min(ys), max(ys))
    if cats:
        xr = (-0.5, len(cats) - 0.5)
    else:
        xr = _pad(*_numeric_extent(spec.series))
    f = _Frame(spec, xr, (ylo, yhi), bottom=48)
    out = [_axes(f, uid)]
    if cats:
        labels = "".join(
            f'<text x="{f.x(i):.1f}" y="{f.top + f.ph + 16}" text-anchor="middle">{esc(c)}</text>'
            for i, c in enumerate(cats)
        )
        out.append(f'<g fill="currentColor" fill-opacity="0.85">{labels}</g>')
    body = []
    entries = []
    base = f.y(max(ylo, min(0.0, yhi)))
    for index, s in enumerate(spec.series):
        color = spec.color(index, s.color)
        entries.append((s.label, color, "solid"))
        pts = []
        for i, (x, y) in enumerate(zip(s.x, s.y, strict=True)):
            if not math.isfinite(y):
                continue
            pts.append((f.x(i if cats else x), f.y(y)))
        if not pts:
            continue
        coords = " L".join(f"{px:.1f} {py:.1f}" for px, py in pts)
        if spec.type == "area":
            body.append(
                f'<path d="M{pts[0][0]:.1f} {base:.1f} L{coords} L{pts[-1][0]:.1f} {base:.1f} Z" '
                f'fill="{esc(color)}" fill-opacity="0.25" stroke="none"/>'
            )
        if spec.type != "scatter":
            body.append(
                f'<path d="M{coords}" fill="none" stroke="{esc(color)}" '
                f'stroke-width="2.2" stroke-linejoin="round"/>'
            )
        if spec.type == "scatter" or spec.markers or (spec.markers is None and len(pts) <= 40):
            body.extend(
                f'<circle cx="{px:.1f}" cy="{py:.1f}" r="3.4" fill="{esc(color)}"/>'
                for px, py in pts
            )
    out.append(f'<g clip-path="url(#{uid}-clip)">{"".join(body)}</g>')
    if spec.legend is not False and (len(spec.series) > 1 or spec.legend):
        out.append(_legend(f, entries))
    return "".join(out)


def _bars(spec: PlotSpec, uid: str) -> str:
    cats = spec.categories or []
    n = len(cats)
    k = len(spec.series)
    if spec.stacked:
        tops = [
            sum(max(0.0, s.y[i]) for s in spec.series if math.isfinite(s.y[i])) for i in range(n)
        ]
        bots = [
            sum(min(0.0, s.y[i]) for s in spec.series if math.isfinite(s.y[i])) for i in range(n)
        ]
        hi, lo = max(tops + [0.0]), min(bots + [0.0])
    else:
        vals = [y for s in spec.series for y in s.y if math.isfinite(y)]
        hi, lo = max(vals + [0.0]), min(vals + [0.0])
    lo2, hi2 = spec.range or (lo if lo < 0 else 0.0, hi + (hi - lo) * 0.06 or 1.0)
    horizontal = spec.horizontal
    long_labels = max((len(c) for c in cats), default=0)
    f = _Frame(
        spec,
        (lo2, hi2) if horizontal else (-0.5, n - 0.5),
        (-0.5, n - 0.5) if horizontal else (lo2, hi2),
        left=max(58, 10 + long_labels * 6.5) if horizontal else 58,
    )
    out = [_axes(f, uid, cats, horizontal)]
    body = []
    entries = []
    band = 0.78
    for i, c in enumerate(cats):
        pos_total = neg_total = 0.0
        for si, s in enumerate(spec.series):
            y = s.y[i]
            if not math.isfinite(y):
                continue
            color = spec.color(si, s.color)
            if spec.stacked:
                start = pos_total if y >= 0 else neg_total
                end = start + y
                if y >= 0:
                    pos_total = end
                else:
                    neg_total = end
                offset, width = i - band / 2, band
            else:
                width = band / k
                offset = i - band / 2 + si * width
                start, end = 0.0, y
            if horizontal:
                x0, x1 = f.x(start), f.x(end)
                y0, y1 = f.y(offset + width), f.y(offset)
                rect = (min(x0, x1), min(y0, y1), abs(x1 - x0), abs(y1 - y0))
            else:
                x0, x1 = f.x(offset), f.x(offset + width)
                y0, y1 = f.y(start), f.y(end)
                rect = (min(x0, x1), min(y0, y1), abs(x1 - x0), abs(y1 - y0))
            body.append(
                f'<rect x="{rect[0]:.1f}" y="{rect[1]:.1f}" width="{rect[2]:.1f}" '
                f'height="{max(rect[3], 0.5):.1f}" fill="{esc(color)}">'
                f"<title>{esc(c)}: {fmt(y)}</title></rect>"
            )
    for si, s in enumerate(spec.series):
        entries.append((s.label, spec.color(si, s.color), "solid"))
    if horizontal:
        labels = "".join(
            f'<text x="{f.left - 8}" y="{f.y(i) + 4:.1f}" text-anchor="end">{esc(c)}</text>'
            for i, c in enumerate(cats)
        )
    else:
        labels = "".join(
            f'<text x="{f.x(i):.1f}" y="{f.top + f.ph + 16}" text-anchor="middle">{esc(c)}</text>'
            for i, c in enumerate(cats)
        )
    out.append(f'<g fill="currentColor" fill-opacity="0.85">{labels}</g>')
    out.append(f'<g clip-path="url(#{uid}-clip)">{"".join(body)}</g>')
    if spec.legend is not False and (k > 1 or spec.legend):
        out.append(_legend(f, entries))
    return "".join(out)


def _pie(spec: PlotSpec, uid: str) -> str:
    total = sum(v for _, v in spec.slices)
    cx, cy = spec.width * 0.36, spec.height / 2 + (8 if spec.title else 0)
    radius = min(spec.width * 0.3, spec.height / 2 - (34 if spec.title else 14))
    inner = radius * 0.55 if spec.donut else 0.0
    out = []
    angle = -math.pi / 2
    legend = []
    for index, (label, value) in enumerate(spec.slices):
        share = value / total
        color = spec.color(index)
        sweep = share * math.tau
        if value > 0:
            a0, a1 = angle, angle + min(sweep, math.tau - 1e-6)
            x0, y0 = cx + radius * math.cos(a0), cy + radius * math.sin(a0)
            x1, y1 = cx + radius * math.cos(a1), cy + radius * math.sin(a1)
            large = 1 if sweep > math.pi else 0
            if inner:
                xi1, yi1 = cx + inner * math.cos(a1), cy + inner * math.sin(a1)
                xi0, yi0 = cx + inner * math.cos(a0), cy + inner * math.sin(a0)
                d = (
                    f"M{x0:.1f} {y0:.1f} A{radius:.1f} {radius:.1f} 0 {large} 1 {x1:.1f} {y1:.1f} "
                    f"L{xi1:.1f} {yi1:.1f} A{inner:.1f} {inner:.1f} 0 {large} 0 "
                    f"{xi0:.1f} {yi0:.1f} Z"
                )
            else:
                d = (
                    f"M{cx:.1f} {cy:.1f} L{x0:.1f} {y0:.1f} A{radius:.1f} {radius:.1f} 0 {large} 1 "
                    f"{x1:.1f} {y1:.1f} Z"
                )
            out.append(
                f'<path d="{d}" fill="{esc(color)}" stroke="Canvas" stroke-width="1.5">'
                f"<title>{esc(label)}: {fmt(value)} ({share:.1%})</title></path>"
            )
            if share >= 0.04:
                mid = angle + sweep / 2
                r = (radius + inner) / 2 if inner else radius * 0.65
                out.append(
                    f'<text x="{cx + r * math.cos(mid):.1f}" y="{cy + r * math.sin(mid) + 4:.1f}" '
                    f'text-anchor="middle" fill="#fff" font-weight="600" font-size="11" '
                    f'stroke="#000" stroke-opacity="0.35" stroke-width="2" paint-order="stroke">'
                    f"{share:.0%}</text>"
                )
        angle += sweep
        legend.append(
            f'<rect x="{spec.width * 0.7:.1f}" y="{40 + index * 20}" width="12" height="12" rx="2" '
            f'fill="{esc(color)}"/><text x="{spec.width * 0.7 + 18:.1f}" y="{50 + index * 20}" '
            f'fill="currentColor">{esc(label)} ({fmt(value)})</text>'
        )
    if spec.title:
        out.append(
            f'<text x="{spec.width / 2:.1f}" y="20" text-anchor="middle" font-size="14" '
            f'font-weight="600" fill="currentColor">{esc(spec.title)}</text>'
        )
    return "".join(out) + "".join(legend)


def _surface(spec: PlotSpec, uid: str) -> str:
    xs, ys, z = surface_grid(spec)
    s = spec.surface
    assert s is not None
    finite = [v for row in z for v in row if math.isfinite(v)]
    if not finite:
        return (
            '<text x="20" y="40" fill="currentColor">the surface is undefined on this domain</text>'
        )
    zlo, zhi = s.zrange or (min(finite), max(finite))
    if zhi - zlo < 1e-12:
        zlo, zhi = zlo - 1, zhi + 1
    az, el = math.radians(-50), math.radians(28)

    def project(x: float, y: float, zv: float):
        nx = (x - s.xdomain[0]) / (s.xdomain[1] - s.xdomain[0]) * 2 - 1
        ny = (y - s.ydomain[0]) / (s.ydomain[1] - s.ydomain[0]) * 2 - 1
        nz = (min(max(zv, zlo), zhi) - zlo) / (zhi - zlo) * 1.6 - 0.8
        rx = nx * math.cos(az) - ny * math.sin(az)
        ry = nx * math.sin(az) + ny * math.cos(az)
        sx = rx
        sy = nz * math.cos(el) - ry * math.sin(el)
        depth = ry * math.cos(el) + nz * math.sin(el)
        return sx, sy, depth

    quads = []
    for j in range(len(ys) - 1):
        for i in range(len(xs) - 1):
            zz = (z[j][i], z[j][i + 1], z[j + 1][i + 1], z[j + 1][i])
            if not all(math.isfinite(v) for v in zz):
                continue
            pts = [
                project(xs[i], ys[j], zz[0]),
                project(xs[i + 1], ys[j], zz[1]),
                project(xs[i + 1], ys[j + 1], zz[2]),
                project(xs[i], ys[j + 1], zz[3]),
            ]
            quads.append((sum(p[2] for p in pts) / 4, pts, sum(zz) / 4))
    allp = [p for _, pts, _ in quads for p in pts]
    sxmin, sxmax = min(p[0] for p in allp), max(p[0] for p in allp)
    symin, symax = min(p[1] for p in allp), max(p[1] for p in allp)
    top = 34 if spec.title else 14
    scale = min(
        (spec.width - 100) / ((sxmax - sxmin) or 1),
        (spec.height - top - 24) / ((symax - symin) or 1),
    )
    ox = spec.width / 2 - (sxmin + sxmax) / 2 * scale - 24
    oy = top + (spec.height - top - 24) / 2 + (symin + symax) / 2 * scale
    quads.sort(key=lambda q: q[0])
    out = []
    for _, pts, zmean in quads:
        d = (
            "M"
            + " L".join(f"{ox + px * scale:.1f} {oy - py * scale:.1f}" for px, py, _ in pts)
            + " Z"
        )
        color = _colormap((min(max(zmean, zlo), zhi) - zlo) / (zhi - zlo))
        out.append(
            f'<path d="{d}" fill="{color}" stroke="#000" stroke-opacity="0.25" stroke-width="0.4"/>'
        )
    # colour bar
    bx = spec.width - 40
    for k in range(40):
        t = k / 39
        out.append(
            f'<rect x="{bx}" y="{top + 10 + (39 - k) * 4}" width="12" height="4.2" '
            f'fill="{_colormap(t)}"/>'
        )
    out.append(
        f'<text x="{bx - 4}" y="{top + 18}" text-anchor="end" fill="currentColor">{fmt(zhi)}</text>'
    )
    out.append(
        f'<text x="{bx - 4}" y="{top + 10 + 40 * 4}" text-anchor="end" '
        f'fill="currentColor">{fmt(zlo)}</text>'
    )
    if spec.title:
        out.append(
            f'<text x="{spec.width / 2:.1f}" y="20" text-anchor="middle" font-size="14" '
            f'font-weight="600" fill="currentColor">{esc(spec.title)}</text>'
        )
    out.append(
        f'<text x="{spec.width / 2:.1f}" y="{spec.height - 6}" text-anchor="middle" '
        f'fill="currentColor" fill-opacity="0.8">z = {esc(spec.zlabel or "f(x, y)")}</text>'
    )
    return "".join(out)


def plot_uid(spec: PlotSpec) -> str:
    digest = hashlib.sha1(
        repr((spec.type, spec.caption, spec.title, spec.width)).encode()
    ).hexdigest()
    return "mmp" + digest[:8]


def render_svg(spec: PlotSpec, uid: str | None = None) -> str:
    """Render *spec* to a standalone SVG string."""
    uid = uid or plot_uid(spec)
    if spec.is_curve:
        body = _curves(spec, uid)
    elif spec.type in ("line", "scatter", "area"):
        body = _lines(spec, uid)
    elif spec.type == "bar":
        body = _bars(spec, uid)
    elif spec.type == "pie":
        body = _pie(spec, uid)
    else:
        body = _surface(spec, uid)
    return _wrap(spec, body, uid)
