"""The drawing every EngDiag dialect produces, and its two serialisations: SVG and TikZ.

A :class:`Scene` is a list of simple primitives in *screen* coordinates (x to the right, y down,
angles in degrees measured clockwise on screen). Each dialect builds one; ``to_svg`` and ``to_tikz``
turn it into the HTML/Typst/Markdown picture and the LaTeX picture, so all formats show the same
drawing. Colours are *roles* (``fg``, ``load``, ``ray`` ...), so a page can follow light and dark
mode, and a fixed theme can be chosen with the ``theme`` header key.
"""

from __future__ import annotations

import dataclasses
import html
import math
import re
from collections.abc import Iterable
from dataclasses import dataclass, field

from . import textfmt

Point = tuple[float, float]

# --- geometry ---------------------------------------------------------------------------------


def vadd(a: Point, b: Point) -> Point:
    return (a[0] + b[0], a[1] + b[1])


def vsub(a: Point, b: Point) -> Point:
    return (a[0] - b[0], a[1] - b[1])


def vmul(a: Point, k: float) -> Point:
    return (a[0] * k, a[1] * k)


def vlen(a: Point) -> float:
    return math.hypot(a[0], a[1])


def vunit(a: Point) -> Point:
    n = vlen(a)
    return (a[0] / n, a[1] / n) if n > 1e-12 else (1.0, 0.0)


def vperp(a: Point) -> Point:
    """Rotate a screen vector 90 degrees counter-clockwise on screen (y is down)."""
    return (a[1], -a[0])


def vrot(a: Point, deg: float) -> Point:
    """Rotate clockwise on screen by *deg* degrees."""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return (a[0] * c - a[1] * s, a[0] * s + a[1] * c)


def lerp(a: Point, b: Point, t: float) -> Point:
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def polar(c: Point, r: float, deg: float) -> Point:
    return (c[0] + r * math.cos(math.radians(deg)), c[1] + r * math.sin(math.radians(deg)))


def angle_of(a: Point) -> float:
    return math.degrees(math.atan2(a[1], a[0]))


def math_dir(deg: float) -> Point:
    """Unit vector for a *mathematical* angle (counter-clockwise from +x, y up) in screen axes."""
    return (math.cos(math.radians(deg)), -math.sin(math.radians(deg)))


def screen_deg(math_deg: float) -> float:
    """Screen angle (clockwise, y down) of a mathematical angle."""
    return -math_deg


# --- colour roles -----------------------------------------------------------------------------

ROLES = ("fg", "bg", "muted", "faint", "accent", "load", "reaction", "ray", "signal", "warn")
_PALETTES: dict[str, dict[str, str]] = {
    "light": {
        "fg": "#1f2328",
        "bg": "#ffffff",
        "muted": "#8a94a0",
        "faint": "#dfe3e8",
        "accent": "#2563eb",
        "load": "#d62839",
        "reaction": "#16895a",
        "ray": "#d9730d",
        "signal": "#7c3aed",
        "warn": "#b45309",
    },
    "dark": {
        "fg": "#e6edf3",
        "bg": "#0d1117",
        "muted": "#8b949e",
        "faint": "#2d333b",
        "accent": "#58a6ff",
        "load": "#ff7b72",
        "reaction": "#3fb950",
        "ray": "#f0883e",
        "signal": "#bc8cff",
        "warn": "#d29922",
    },
    "print": {
        "fg": "#000000",
        "bg": "#ffffff",
        "muted": "#666666",
        "faint": "#e4e4e4",
        "accent": "#000000",
        "load": "#000000",
        "reaction": "#444444",
        "ray": "#333333",
        "signal": "#222222",
        "warn": "#444444",
    },
}
THEMES = ("auto", "light", "dark", "print")
_HEX = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")


def valid_color(value: str) -> bool:
    return value in ROLES or bool(_HEX.match(value))


def _hex6(value: str) -> str:
    if len(value) == 4:
        return "#" + "".join(c * 2 for c in value[1:])
    return value.lower()


# --- primitives -------------------------------------------------------------------------------


@dataclass(kw_only=True)
class Item:
    stroke: str | None = "fg"
    fill: str | None = None
    width: float = 1.6
    dash: str = ""  # "", "dash" or "dot"
    opacity: float = 1.0


@dataclass(kw_only=True)
class Path(Item):
    pts: list[Point] = field(default_factory=list)
    closed: bool = False


@dataclass(kw_only=True)
class Circle(Item):
    c: Point = (0.0, 0.0)
    r: float = 1.0


@dataclass(kw_only=True)
class Arc(Item):
    c: Point = (0.0, 0.0)
    r: float = 1.0
    a0: float = 0.0
    a1: float = 90.0


@dataclass(kw_only=True)
class Rect(Item):
    x: float = 0.0
    y: float = 0.0
    w: float = 1.0
    h: float = 1.0
    rx: float = 0.0


@dataclass(kw_only=True)
class Text:
    p: Point = (0.0, 0.0)
    text: str = ""
    size: float = 12.0
    anchor: str = "middle"  # start | middle | end
    baseline: str = "middle"  # middle | alphabetic | hanging
    rotate: float = 0.0
    fill: str = "fg"
    bold: bool = False
    opacity: float = 1.0


Primitive = Path | Circle | Arc | Rect | Text


def _moved(item: Primitive, dx: float, dy: float) -> Primitive:
    if isinstance(item, Path):
        return dataclasses.replace(item, pts=[(x + dx, y + dy) for x, y in item.pts])
    if isinstance(item, (Circle, Arc)):
        return dataclasses.replace(item, c=(item.c[0] + dx, item.c[1] + dy))
    if isinstance(item, Rect):
        return dataclasses.replace(item, x=item.x + dx, y=item.y + dy)
    return dataclasses.replace(item, p=(item.p[0] + dx, item.p[1] + dy))


MAX_ITEMS = 40_000


class DiagramTooLarge(ValueError):
    """The drawing would have more primitives than the safety limit."""


class Scene:
    """A drawing: primitives plus a title and description for accessibility."""

    def __init__(self) -> None:
        self.items: list[Primitive] = []
        self.title = ""
        self.desc = ""
        self.min_width = 0.0

    # -- building -------------------------------------------------------------------------------
    def add(self, *items: Primitive | Iterable[Primitive]) -> None:
        for it in items:
            if isinstance(it, (Path, Circle, Arc, Rect, Text)):
                self.items.append(it)
            else:
                self.add(*it)
        if len(self.items) > MAX_ITEMS:
            raise DiagramTooLarge(f"the drawing has more than {MAX_ITEMS} elements")

    def line(self, *pts: Point, **kw) -> Path:
        p = Path(pts=list(pts), **kw)
        self.add(p)
        return p

    def poly(self, pts: list[Point], **kw) -> Path:
        p = Path(pts=list(pts), closed=True, **kw)
        self.add(p)
        return p

    def circle(self, c: Point, r: float, **kw) -> Circle:
        it = Circle(c=c, r=r, **kw)
        self.add(it)
        return it

    def arc(self, c: Point, r: float, a0: float, a1: float, **kw) -> Arc:
        it = Arc(c=c, r=r, a0=a0, a1=a1, **kw)
        self.add(it)
        return it

    def rect(self, x: float, y: float, w: float, h: float, **kw) -> Rect:
        it = Rect(x=x, y=y, w=w, h=h, **kw)
        self.add(it)
        return it

    def text(self, p: Point, text: str, **kw) -> Text:
        it = Text(p=p, text=text, **kw)
        self.add(it)
        return it

    def dot(self, c: Point, r: float = 3.0, role: str = "fg") -> Circle:
        return self.circle(c, r, stroke=role, fill=role, width=1.0)

    def arrow(
        self,
        a: Point,
        b: Point,
        *,
        role: str = "fg",
        width: float = 1.8,
        head: float = 9.0,
        hollow: bool = False,
        dash: str = "",
        both: bool = False,
    ) -> None:
        """A line from *a* to *b* with an arrowhead at *b* (and at *a* when *both*)."""
        d = vsub(b, a)
        n = vlen(d)
        if n < 1e-9:
            return
        u = vunit(d)
        head = min(head, n * (0.45 if both else 0.7))
        base_b = vsub(b, vmul(u, head * 0.9))
        base_a = vadd(a, vmul(u, head * 0.9)) if both else a
        self.line(base_a, base_b, stroke=role, width=width, dash=dash)
        self.add(_head(b, u, head, role, hollow, width))
        if both:
            self.add(_head(a, vmul(u, -1), head, role, hollow, width))

    def extend(self, other: Scene, dx: float = 0.0, dy: float = 0.0) -> None:
        self.add(*(_moved(it, dx, dy) for it in other.items))

    # -- measuring ------------------------------------------------------------------------------
    def bbox(self) -> tuple[float, float, float, float]:
        xs: list[float] = []
        ys: list[float] = []

        def add(x: float, y: float) -> None:
            xs.append(x)
            ys.append(y)

        for it in self.items:
            pad = (it.width / 2) if not isinstance(it, Text) and it.stroke else 0.0
            if isinstance(it, Path):
                for x, y in it.pts:
                    add(x - pad, y - pad)
                    add(x + pad, y + pad)
            elif isinstance(it, Circle):
                add(it.c[0] - it.r - pad, it.c[1] - it.r - pad)
                add(it.c[0] + it.r + pad, it.c[1] + it.r + pad)
            elif isinstance(it, Arc):
                steps = max(2, int(abs(it.a1 - it.a0) // 15) + 1)
                for k in range(steps + 1):
                    x, y = polar(it.c, it.r, it.a0 + (it.a1 - it.a0) * k / steps)
                    add(x - pad, y - pad)
                    add(x + pad, y + pad)
            elif isinstance(it, Rect):
                add(it.x - pad, it.y - pad)
                add(it.x + it.w + pad, it.y + it.h + pad)
            else:
                w = textfmt.text_width(it.text, it.size)
                h = it.size * 1.15
                x, y = it.p
                x0 = x - (w / 2 if it.anchor == "middle" else w if it.anchor == "end" else 0)
                y0 = y - (
                    h / 2
                    if it.baseline == "middle"
                    else h * 0.8
                    if it.baseline == "alphabetic"
                    else 0
                )
                corners = [(x0, y0), (x0 + w, y0), (x0, y0 + h), (x0 + w, y0 + h)]
                if it.rotate:
                    corners = [vadd(it.p, vrot(vsub(c, it.p), it.rotate)) for c in corners]
                for cx, cy in corners:
                    add(cx, cy)
        if not xs:
            return (0.0, 0.0, 10.0, 10.0)
        return (min(xs), min(ys), max(xs), max(ys))

    def normalize(self, margin: float = 14.0) -> tuple[float, float]:
        """Move the drawing so it starts at (margin, margin); returns the resulting size."""
        x0, y0, x1, y1 = self.bbox()
        self.items = [_moved(it, margin - x0, margin - y0) for it in self.items]
        width = x1 - x0 + 2 * margin
        height = y1 - y0 + 2 * margin
        return (max(width, self.min_width), height)


def _head(tip: Point, u: Point, size: float, role: str, hollow: bool, width: float) -> Path:
    base = vsub(tip, vmul(u, size))
    side = vmul(vperp(u), size * 0.36)
    pts = [tip, vadd(base, side), vsub(base, side)]
    return Path(
        pts=pts,
        closed=True,
        stroke=role,
        fill="bg" if hollow else role,
        width=max(1.0, width * 0.6),
    )


def text_block(
    scene: Scene,
    p: Point,
    lines: Iterable[str],
    *,
    size: float = 12.0,
    anchor: str = "middle",
    lead: float = 1.25,
    fill: str = "fg",
    bold: bool = False,
    valign: str = "middle",
) -> None:
    """Several lines of text stacked downwards; *valign* ``middle`` centres the block on *p*."""
    rows = list(lines)
    step = size * lead
    top = p[1] - (len(rows) - 1) * step / 2 if valign == "middle" else p[1]
    if valign == "bottom":
        top = p[1] - (len(rows) - 1) * step
    for k, row in enumerate(rows):
        scene.text((p[0], top + k * step), row, size=size, anchor=anchor, fill=fill, bold=bold)


# --- SVG --------------------------------------------------------------------------------------

#: Labels are 12 px in the drawing; shown at this scale they match 15 px body text.
DISPLAY_ZOOM = 1.25
_FONT = "system-ui, -apple-system, 'Segoe UI', Roboto, Arial, sans-serif"
_DASH = {"dash": "6 4", "dot": "1.6 3.6"}


def _num(v: float) -> str:
    text = f"{v:.2f}".rstrip("0").rstrip(".")
    return "0" if text in ("-0", "") else text


class _Paint:
    """Colour role -> SVG paint for one rendering (CSS variables, or a fixed palette)."""

    def __init__(self, theme: str, standalone: bool) -> None:
        self.theme = theme if theme in _PALETTES else "light"
        self.fixed = standalone or theme in ("light", "dark", "print")
        self.pal = _PALETTES[self.theme]

    def __call__(self, role: str | None) -> str:
        if role is None:
            return "none"
        if role.startswith("#"):
            return _hex6(role)
        if self.fixed:
            return self.pal.get(role, self.pal["fg"])
        if role == "fg":
            return "currentColor"
        if role == "bg":
            return "var(--eng-bg, var(--mm-bg, Canvas))"
        if role == "faint":
            return "var(--eng-faint, color-mix(in srgb, currentColor 14%, transparent))"
        return f"var(--eng-{role}, {self.pal[role]})"


def _runs_svg(text: str, size: float) -> str:
    out: list[str] = []
    shift = 0.0
    for run in textfmt.parse_rich(text):
        target = {"sub": size * 0.26, "sup": -size * 0.42}.get(run.pos, 0.0)
        attrs = ""
        if target != shift:
            attrs += f' dy="{_num(target - shift)}"'
            shift = target
        if run.pos:
            attrs += ' font-size="70%"'
        if run.italic:
            attrs += ' font-style="italic"'
        out.append(f"<tspan{attrs}>{html.escape(run.text)}</tspan>")
    return "".join(out)


def _arc_path(it: Arc) -> str:
    sweep = it.a1 - it.a0
    if abs(sweep) >= 359.99:
        sweep = 359.99 if sweep > 0 else -359.99
    x0, y0 = polar(it.c, it.r, it.a0)
    x1, y1 = polar(it.c, it.r, it.a0 + sweep)
    large = 1 if abs(sweep) > 180 else 0
    flag = 1 if sweep > 0 else 0
    return (
        f"M{_num(x0)} {_num(y0)}A{_num(it.r)} {_num(it.r)} 0 {large} {flag} {_num(x1)} {_num(y1)}"
    )


def _style(it: Item, paint: _Paint) -> str:
    parts = [f"fill:{paint(it.fill)}"]
    if it.stroke:
        parts.append(f"stroke:{paint(it.stroke)};stroke-width:{_num(it.width)}")
        if it.dash:
            parts.append(f"stroke-dasharray:{_DASH[it.dash]}")
    else:
        parts.append("stroke:none")
    if it.opacity < 1:
        parts.append(f"opacity:{_num(it.opacity)}")
    return ";".join(parts)


def to_svg(
    scene: Scene,
    *,
    uid: str = "eng",
    theme: str = "auto",
    standalone: bool = False,
    width: float | None = None,
    height: float | None = None,
    margin: float = 14.0,
) -> str:
    """The scene as an ``<svg>`` element (a whole file when *standalone*)."""
    work = Scene()
    work.items = list(scene.items)
    work.min_width = scene.min_width
    w, h = work.normalize(margin)
    paint = _Paint(theme, standalone)
    out_w, out_h = w * DISPLAY_ZOOM, h * DISPLAY_ZOOM  # drawn a little larger than the viewBox
    if width and not height:
        out_w, out_h = width, h * width / w
    elif height and not width:
        out_w, out_h = w * height / h, height
    elif width and height:
        out_w, out_h = width, height
    title = html.escape(scene.title or "Engineering diagram")
    desc = html.escape(scene.desc)
    xmlns = ' xmlns="http://www.w3.org/2000/svg"'
    head = (
        f'<svg class="engdiag-svg"{xmlns} role="img" viewBox="0 0 {_num(w)} {_num(h)}" '
        f'width="{_num(out_w)}" height="{_num(out_h)}" aria-labelledby="{uid}-t {uid}-d" '
        f'font-family="{_FONT}" font-size="12" stroke-linecap="round" '
        f'stroke-linejoin="round">\n<title id="{uid}-t">{title}</title>'
        f'<desc id="{uid}-d">{desc}</desc>\n'
    )
    body: list[str] = []
    if standalone or theme in ("light", "dark", "print"):
        body.append(f'<rect width="{_num(w)}" height="{_num(h)}" style="fill:{paint("bg")}"/>')
    for it in work.items:
        body.append(_svg_item(it, paint))
    return head + "\n".join(body) + "\n</svg>"


def _svg_item(it: Primitive, paint: _Paint) -> str:
    if isinstance(it, Path):
        if len(it.pts) < 2:
            return ""
        d = "M" + "L".join(f"{_num(x)} {_num(y)}" for x, y in it.pts) + ("Z" if it.closed else "")
        return f'<path d="{d}" style="{_style(it, paint)}"/>'
    if isinstance(it, Circle):
        return (
            f'<circle cx="{_num(it.c[0])}" cy="{_num(it.c[1])}" r="{_num(it.r)}" '
            f'style="{_style(it, paint)}"/>'
        )
    if isinstance(it, Arc):
        return f'<path d="{_arc_path(it)}" style="{_style(it, paint)}"/>'
    if isinstance(it, Rect):
        rx = f' rx="{_num(it.rx)}"' if it.rx else ""
        return (
            f'<rect x="{_num(it.x)}" y="{_num(it.y)}" width="{_num(it.w)}" '
            f'height="{_num(it.h)}"{rx} style="{_style(it, paint)}"/>'
        )
    y = it.p[1] + it.size * {"middle": 0.34, "alphabetic": 0.0, "hanging": 0.8}[it.baseline]
    rot = (
        f' transform="rotate({_num(it.rotate)} {_num(it.p[0])} {_num(it.p[1])})"'
        if it.rotate
        else ""
    )
    weight = ' font-weight="bold"' if it.bold else ""
    opacity = f' opacity="{_num(it.opacity)}"' if it.opacity < 1 else ""
    return (
        f'<text x="{_num(it.p[0])}" y="{_num(y)}" font-size="{_num(it.size)}" '
        f'text-anchor="{it.anchor}"{weight}{opacity}{rot} style="fill:{paint(it.fill)}">'
        f"{_runs_svg(it.text, it.size)}</text>"
    )


def standalone_svg(svg_markup: str) -> str:
    """Prefix an XML declaration so the element can be saved as a ``.svg`` file."""
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + svg_markup + "\n"


# --- TikZ -------------------------------------------------------------------------------------

_FONT_MACROS = ((5.5, r"\tiny"), (7.6, r"\scriptsize"), (8.8, r"\footnotesize"), (10.0, r"\small"))


def _pt(v: float) -> str:
    return _num(v)


def to_tikz(scene: Scene, *, theme: str = "auto", max_width_pt: float = 400.0) -> str:
    """The scene as a ``tikzpicture`` (needs only the ``tikz`` package)."""
    work = Scene()
    work.items = list(scene.items)
    work.min_width = scene.min_width
    w, h = work.normalize(4.0)
    sc = min(0.62, max_width_pt / w)
    pal = _PALETTES[theme if theme in _PALETTES else "light"]
    used: dict[str, str] = {}

    def color(role: str | None) -> str:
        if role is None:
            return "none"
        hexv = _hex6(role) if role.startswith("#") else pal.get(role, pal["fg"])
        name = "eng" + hexv[1:].lower()
        used[name] = hexv[1:].upper()
        return name

    def xy(p: Point) -> str:
        return f"({_pt(p[0] * sc)},{_pt((h - p[1]) * sc)})"

    body: list[str] = []
    if theme == "dark":
        body.append(f"\\fill[{color('bg')}] (0,0) rectangle ({_pt(w * sc)},{_pt(h * sc)});")
    for it in work.items:
        if isinstance(it, Text):
            body.append(_tikz_text(it, xy, color, sc))
            continue
        opts = _tikz_opts(it, color, sc)
        if isinstance(it, Path):
            if len(it.pts) < 2:
                continue
            path = " -- ".join(xy(p) for p in it.pts) + (" -- cycle" if it.closed else "")
            body.append(f"\\path[{opts}] {path};")
        elif isinstance(it, Circle):
            body.append(f"\\path[{opts}] {xy(it.c)} circle[radius={_pt(it.r * sc)}pt];")
        elif isinstance(it, Arc):
            start = xy(polar(it.c, it.r, it.a0))
            body.append(
                f"\\path[{opts}] {start} arc[start angle={_pt(-it.a0)}, end angle={_pt(-it.a1)}, "
                f"radius={_pt(it.r * sc)}pt];"
            )
        else:
            rounded = f", rounded corners={_pt(it.rx * sc)}pt" if it.rx else ""
            body.append(
                f"\\path[{opts}{rounded}] {xy((it.x, it.y))} "
                f"rectangle {xy((it.x + it.w, it.y + it.h))};"
            )
    defs = "\n".join(f"\\definecolor{{{n}}}{{HTML}}{{{v}}}" for n, v in sorted(used.items()))
    return (
        "\\begin{tikzpicture}[x=1pt,y=1pt,line cap=round,line join=round]\n"
        + defs
        + "\n"
        + "\n".join(body)
        + "\n\\end{tikzpicture}"
    )


def _tikz_opts(it: Item, color, sc: float) -> str:
    opts: list[str] = []
    if it.fill:
        opts.append(f"fill={color(it.fill)}")
    if it.stroke:
        opts.append(f"draw={color(it.stroke)}")
        opts.append(f"line width={_pt(it.width * sc)}pt")
        if it.dash == "dash":
            opts.append(f"dash pattern=on {_pt(5 * sc)}pt off {_pt(3.5 * sc)}pt")
        elif it.dash == "dot":
            opts.append(f"dash pattern=on {_pt(1.2 * sc)}pt off {_pt(3 * sc)}pt")
    if it.opacity < 1:
        opts.append(f"opacity={_pt(it.opacity)}")
    return ", ".join(opts) or "draw=none"


def _tikz_text(it: Text, xy, color, sc: float) -> str:
    horizontal = {"start": "west", "middle": "", "end": "east"}[it.anchor]
    vertical = {"middle": "", "alphabetic": "base", "hanging": "north"}[it.baseline]
    anchor = " ".join(p for p in (vertical, horizontal) if p) or "center"
    pts = it.size * sc
    macro = next((m for limit, m in _FONT_MACROS if pts <= limit), r"\normalsize")
    opts = [f"anchor={anchor}", "inner sep=0pt", f"text={color(it.fill)}", "align=center"]
    if it.rotate:
        opts.append(f"rotate={_pt(-it.rotate)}")
    if it.opacity < 1:
        opts.append(f"text opacity={_pt(it.opacity)}")
    bold = r"\bfseries " if it.bold else ""
    return f"\\node[{', '.join(opts)}] at {xy(it.p)} {{{macro}{bold} {textfmt.tex(it.text)}}};"
