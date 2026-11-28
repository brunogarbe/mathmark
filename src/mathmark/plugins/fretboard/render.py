"""SVG and native TikZ renderers sharing the same coordinate transform."""

from __future__ import annotations

import hashlib
import html
import math
import re
from dataclasses import dataclass

from .model import Background, Dot, Fretboard, Layer

DOT_RADIUS = 10  # note circles, in SVG user units
BARRE_WIDTH = 18
#: One SVG user unit in TikZ is 0.018 cm; sizes drawn in points are converted with this factor.
TIKZ_UNIT_CM = 0.018
_PT_PER_UNIT = TIKZ_UNIT_CM / 2.54 * 72.27


def _pt(units: float) -> str:
    """Length in TikZ points equal to *units* SVG user units."""
    return f"{units * _PT_PER_UNIT:.2f}pt"


def _model_digest(fb: Fretboard) -> str:
    return hashlib.sha256(repr(fb).encode("utf-8")).hexdigest()[:12]


def svg_filename(fb: Fretboard, svg: str | None = None) -> str:
    """Return a deterministic content-addressed asset name.

    The name hashes the rendered SVG, so it changes whenever the drawing changes, including after
    a renderer update; pass an already rendered *svg* to avoid rendering twice.
    """
    content = to_svg(fb) if svg is None else svg
    return f"fretboard-{hashlib.sha256(content.encode('utf-8')).hexdigest()[:12]}.svg"


def _luminance(color: str) -> float:
    """WCAG relative luminance of a `#RGB` / `#RRGGBB` colour."""
    digits = color.lstrip("#")
    if len(digits) == 3:
        digits = "".join(c * 2 for c in digits)
    channels = []
    for i in (0, 2, 4):
        value = int(digits[i : i + 2], 16) / 255
        channels.append(value / 12.92 if value <= 0.03928 else ((value + 0.055) / 1.055) ** 2.4)
    return 0.2126 * channels[0] + 0.7152 * channels[1] + 0.0722 * channels[2]


def _label_is_dark(fill: str) -> bool:
    """Whether a dot label on *fill* should be dark: pick the colour with the better contrast."""
    lum = _luminance(fill)
    return (lum + 0.05) / 0.05 > 1.05 / (lum + 0.05)


def md_alt(text: str) -> str:
    """Escape *text* for use as Markdown image alt text."""
    return re.sub(r"([\\\[\]])", r"\\\1", text)


@dataclass
class _Layout:
    fb: Fretboard

    @property
    def vertical(self) -> bool:
        return self.fb.orientation == "vertical"

    @property
    def top(self) -> float:
        return 56 if self.fb.title else 36

    @property
    def count(self) -> int:
        return self.fb.frets[1] - self.fb.frets[0] + 1

    @property
    def grid_width(self) -> float:
        return (self.fb.strings - 1) * 28 if self.vertical else self.count * 56

    @property
    def grid_height(self) -> float:
        return self.count * 56 if self.vertical else (self.fb.strings - 1) * 28

    @property
    def width(self) -> float:
        return max(44 + self.grid_width + 36, len(self.fb.title or "") * 8 + 24)

    @property
    def height(self) -> float:
        return self.top + self.grid_height + 32

    def at(self, string: float, wire: float) -> tuple[float, float]:
        if self.vertical:
            return 44 + (self.fb.strings - string) * 28, self.top + wire * 56
        return 44 + wire * 56, self.top + (string - 1) * 28

    def note(self, point: tuple[int, int]) -> tuple[float, float]:
        s, f = point
        return self.at(s, f - self.fb.frets[0] + 0.5)

    def visible(self, fret: int) -> bool:
        return self.fb.frets[0] <= fret <= self.fb.frets[1]


def _scopes(fb: Fretboard) -> list[Fretboard | Layer]:
    return [fb, *(layer for layer in fb.layers if layer.visible)]


def _backgrounds(fb: Fretboard) -> list[Background]:
    scopes = [fb, *fb.layers]
    if not fb.background_order:
        return [bg for scope in _scopes(fb) for bg in scope.backgrounds]
    return [
        scopes[s].backgrounds[i]
        for s, i in fb.background_order
        if s == 0 or fb.layers[s - 1].visible
    ]


# Neutral colours of the drawing. In a dark colour scheme they are swapped through the classes
# below (see `_DARK_STYLE`); colours chosen by the author are never touched.
_INK, _STRING, _FRET, _ROOT, _SCALE_ROOT = "#111827", "#374151", "#9ca3af", "#a53c16", "#294b72"
_STROKE_CLASS = {_INK: "fb-s-ink", _STRING: "fb-s-string", _FRET: "fb-s-fret"}
_FILL_CLASS = {_INK: "fb-f-ink", _ROOT: "fb-f-root", _SCALE_ROOT: "fb-f-sroot"}
_DARK_STYLE = (
    "<style>@media (prefers-color-scheme: dark){"
    ".fretboard-svg .fb-s-ink{stroke:#e6edf3}.fretboard-svg .fb-s-string{stroke:#8b949e}"
    ".fretboard-svg .fb-s-fret{stroke:#4b5563}.fretboard-svg .fb-f-ink{fill:#e6edf3}"
    ".fretboard-svg .fb-f-root{fill:#d9532a}.fretboard-svg .fb-f-sroot{fill:#4f86c6}"
    ".fretboard-svg .fb-f-label-inv{fill:#0d1117}}</style>"
)


def _cls(color: str, table: dict[str, str]) -> str:
    return f' class="{table[color]}"' if color in table else ""


def _dot_color(dot: Dot, scope: Fretboard | Layer, fb: Fretboard) -> str:
    colors = dict(scope.colors)
    if dot.label in colors:
        return colors[dot.label]
    if isinstance(scope, Layer) and scope.color:
        return scope.color
    if "notes" in colors:
        return colors["notes"]
    return _ROOT if dot.is_root else (_SCALE_ROOT if scope.root or fb.root else _INK)


def _points(points: list[tuple[float, float]]) -> str:
    return " ".join(f"{x:.1f},{y:.1f}" for x, y in points)


def _arrow_head(a: tuple[float, float], b: tuple[float, float]) -> list[tuple[float, float]]:
    angle = math.atan2(b[1] - a[1], b[0] - a[0])
    return [
        b,
        (
            b[0] - 9 * math.cos(angle) + 4 * math.sin(angle),
            b[1] - 9 * math.sin(angle) - 4 * math.cos(angle),
        ),
        (
            b[0] - 9 * math.cos(angle) - 4 * math.sin(angle),
            b[1] - 9 * math.sin(angle) + 4 * math.cos(angle),
        ),
    ]


def _trim_arrow(
    a: tuple[float, float], b: tuple[float, float]
) -> tuple[tuple[float, float], tuple[float, float]]:
    """Pull both ends of an arrow out of the note circles they connect.

    The head would otherwise sit entirely inside the end note's circle (the head is shorter than
    the dot radius) and be painted over. Arrows too short to trim keep their endpoints.
    """
    length = math.dist(a, b)
    gap = DOT_RADIUS + 1
    if length <= 2 * gap + 6:
        return a, b
    ux, uy = (b[0] - a[0]) / length, (b[1] - a[1]) / length
    return (a[0] + ux * gap, a[1] + uy * gap), (b[0] - ux * gap, b[1] - uy * gap)


def describe(fb: Fretboard, limit: int = 40) -> str:
    """Plain-text summary of the drawn diagram, used as the SVG description for screen readers."""
    low, high = fb.frets
    parts = [f"{fb.strings}-string fretboard, frets {low} to {high}."]
    if fb.mute_strings:
        parts.append("Muted strings: " + ", ".join(map(str, sorted(fb.mute_strings))) + ".")
    if fb.open_strings:
        parts.append("Open strings: " + ", ".join(map(str, sorted(fb.open_strings))) + ".")
    notes = []
    for scope in _scopes(fb):
        prefix = f"layer {scope.name}: " if isinstance(scope, Layer) else ""
        for dot in scope.dots:
            if low <= dot.fret <= high:
                label = f" {dot.label}" if dot.label else ""
                notes.append(f"{prefix}string {dot.string} fret {dot.fret}{label}")
    if notes:
        shown = "; ".join(notes[:limit])
        more = f"; and {len(notes) - limit} more" if len(notes) > limit else ""
        parts.append(f"Notes: {shown}{more}.")
    return " ".join(parts)


def to_svg(fb: Fretboard) -> str:
    """Render an accessible SVG; background coordinates refer to note centers."""
    layout = _Layout(fb)
    scopes = _scopes(fb)
    digest = _model_digest(fb)
    clip_id = f"fretboard-{digest}-clip"
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" class="fretboard-svg" '
        f'viewBox="0 0 {layout.width} {layout.height}" width="{layout.width}" '
        f'height="{layout.height}" role="img" '
        f'aria-labelledby="fretboard-{digest}-title fretboard-{digest}-desc">',
        _DARK_STYLE,
        f'<title id="fretboard-{digest}-title">{html.escape(fb.title or "Fretboard diagram")}'
        "</title>",
        f'<desc id="fretboard-{digest}-desc">{html.escape(describe(fb))}</desc>',
    ]

    def line(
        a: tuple[float, float],
        b: tuple[float, float],
        color: str,
        width: float = 1,
        extra: str = "",
    ) -> None:
        out.append(
            f'<line x1="{a[0]:.1f}" y1="{a[1]:.1f}" x2="{b[0]:.1f}" '
            f'y2="{b[1]:.1f}" stroke="{color}" stroke-width="{width}"'
            f"{_cls(color, _STROKE_CLASS)}{extra}/>"
        )

    def text(
        x: float, y: float, label: str, color: str = _INK, size: int = 11, cls: str | None = None
    ) -> None:
        klass = _cls(color, _FILL_CLASS) if cls is None else (f' class="{cls}"' if cls else "")
        out.append(
            f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="middle" '
            f'font-family="sans-serif" font-size="{size}"{klass} fill="{color}">'
            f"{html.escape(label)}</text>"
        )

    if fb.title:
        text(layout.width / 2, 22, fb.title, size=15)
    if any(scope.backgrounds for scope in scopes):
        out.append(
            f'<defs><clipPath id="{clip_id}"><rect x="44" y="{layout.top}" '
            f'width="{layout.grid_width}" height="{layout.grid_height}"/>'
            "</clipPath></defs>"
        )
        out.append(f'<g class="fretboard-backgrounds" clip-path="url(#{clip_id})">')
        for bg in _backgrounds(fb):
            dash = ' stroke-dasharray="5 3"' if bg.dash else ""
            out.append(
                f'<polygon points="{_points([layout.note(p) for p in bg.points])}" '
                f'fill="{bg.color}" fill-opacity="{bg.opacity}" '
                f'stroke="{bg.stroke or "none"}" stroke-width="{bg.width}"{dash}/>'
            )
        out.append("</g>")
    out.append('<g class="fretboard-grid">')
    for wire in range(layout.count + 1):
        nut = wire == 0 and fb.frets[0] == 1
        line(
            layout.at(1, wire),
            layout.at(fb.strings, wire),
            "#111827" if nut else "#9ca3af",
            5 if nut else 1.5,
        )
    for s in range(1, fb.strings + 1):
        line(layout.at(s, 0), layout.at(s, layout.count), "#374151", 1 + (s - 1) * 0.35)
    out.append("</g>")
    if fb.frets[0] > 1:
        if layout.vertical:
            text(22, layout.top + 32, f"{fb.frets[0]}fr")
        else:
            text(72, layout.top + layout.grid_height + 22, f"{fb.frets[0]}fr")
    for s in sorted(fb.open_strings):
        x, y = layout.at(s, -0.32)
        out.append(
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="none" '
            f'stroke="{_INK}" stroke-width="1.8" class="fb-s-ink"/>'
        )
    for s in sorted(fb.mute_strings):
        x, y = layout.at(s, -0.32)
        line((x - 5, y - 5), (x + 5, y + 5), "#111827", 1.8)
        line((x + 5, y - 5), (x - 5, y + 5), "#111827", 1.8)
    for scope in scopes:
        for barre in scope.barres:
            if layout.visible(barre.fret):
                line(
                    layout.note((barre.from_string, barre.fret)),
                    layout.note((barre.to_string, barre.fret)),
                    "#111827",
                    BARRE_WIDTH,
                    ' stroke-linecap="round"',
                )
    for scope in scopes:
        for arrow in scope.arrows:
            if not (layout.visible(arrow.start[1]) and layout.visible(arrow.end[1])):
                continue
            a, b = _trim_arrow(layout.note(arrow.start), layout.note(arrow.end))
            line(a, b, arrow.color, arrow.width, ' stroke-dasharray="5 3"' if arrow.dash else "")
            out.append(f'<polygon points="{_points(_arrow_head(a, b))}" fill="{arrow.color}"/>')
    for scope in scopes:
        if isinstance(scope, Layer):
            out.append(f'<g data-layer="{html.escape(scope.name)}">')
        for dot in scope.dots:
            if not layout.visible(dot.fret):
                continue
            x, y = layout.note((dot.string, dot.fret))
            fill = _dot_color(dot, scope, fb)
            out.append(
                f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{DOT_RADIUS}" fill="{fill}"'
                f"{_cls(fill, _FILL_CLASS)}/>"
            )
            if dot.label:
                # Pick the label colour with the better contrast against the fill.
                if _label_is_dark(fill):
                    text(x, y + 4, dot.label, _INK, cls="")
                else:
                    text(
                        x,
                        y + 4,
                        dot.label,
                        "#ffffff",
                        cls="fb-f-label-inv" if fill == _INK else "",
                    )
        if isinstance(scope, Layer):
            out.append("</g>")
    out.append("</svg>")
    return "\n".join(out)


def _tex(text: str) -> str:
    escapes = {
        "\\": r"\textbackslash{}",
        "{": r"\{",
        "}": r"\}",
        "#": r"\#",
        "$": r"\$",
        "%": r"\%",
        "&": r"\&",
        "_": r"\_",
        "^": r"\textasciicircum{}",
        "~": r"\textasciitilde{}",
    }
    return "".join(escapes.get(c, c) for c in text)


def _tikz_color(color: str) -> str:
    hex_color = color.lstrip("#")
    if len(hex_color) == 3:
        hex_color = "".join(c * 2 for c in hex_color)
    r, g, b = (int(hex_color[i : i + 2], 16) for i in (0, 2, 4))
    return f"{{rgb,255:red,{r};green,{g};blue,{b}}}"


def to_tikz(fb: Fretboard) -> str:
    """Render native TikZ using the same positions, visibility and paint order as SVG."""
    layout = _Layout(fb)
    scopes = _scopes(fb)
    lines = [
        rf"\begin{{tikzpicture}}[x={TIKZ_UNIT_CM}cm,y=-{TIKZ_UNIT_CM}cm,"
        "baseline=(current bounding box.center)]"
    ]

    def pos(point: tuple[float, float]) -> str:
        return f"({point[0]:.1f},{point[1]:.1f})"

    def draw(a: tuple[float, float], b: tuple[float, float], style: str) -> None:
        lines.append(rf"  \draw[{style}] {pos(a)} -- {pos(b)};")

    def label(x: float, y: float, text: str, style: str = "font=\\scriptsize") -> None:
        lines.append(rf"  \node[{style}] at ({x:.1f},{y:.1f}) {{{_tex(text)}}};")

    if fb.title:
        label(layout.width / 2, 22, fb.title, r"font=\bfseries")
    if any(scope.backgrounds for scope in scopes):
        lines.append(r"  \begin{scope}")
        lines.append(
            rf"  \clip (44,{layout.top}) rectangle "
            rf"({44 + layout.grid_width},{layout.top + layout.grid_height});"
        )
        for bg in _backgrounds(fb):
            style = (
                f"fill={_tikz_color(bg.color)},fill opacity={bg.opacity},"
                f"draw={_tikz_color(bg.stroke) if bg.stroke else 'none'},"
                f"line width={bg.width}pt" + (",dashed" if bg.dash else "")
            )
            vertices = " -- ".join(pos(layout.note(p)) for p in bg.points)
            lines.append(rf"  \path[{style}] {vertices} -- cycle;")
        lines.append(r"  \end{scope}")
    for wire in range(layout.count + 1):
        style = "line width=2.2pt" if wire == 0 and fb.frets[0] == 1 else "thin,gray!80"
        draw(layout.at(1, wire), layout.at(fb.strings, wire), style)
    for s in range(1, fb.strings + 1):
        draw(layout.at(s, 0), layout.at(s, layout.count), "black!80")
    if fb.frets[0] > 1:
        x, y = (
            (22, layout.top + 28) if layout.vertical else (72, layout.top + layout.grid_height + 22)
        )
        label(x, y, f"{fb.frets[0]}fr")
    for s in sorted(fb.open_strings):
        lines.append(rf"  \draw[thick] {pos(layout.at(s, -0.32))} circle ({_pt(5)});")
    for s in sorted(fb.mute_strings):
        lines.append(rf"  \node at {pos(layout.at(s, -0.32))} {{$\times$}};")
    for scope in scopes:
        for barre in scope.barres:
            if layout.visible(barre.fret):
                draw(
                    layout.note((barre.from_string, barre.fret)),
                    layout.note((barre.to_string, barre.fret)),
                    f"line width={_pt(BARRE_WIDTH)},line cap=round",
                )
    for scope in scopes:
        for arrow in scope.arrows:
            if layout.visible(arrow.start[1]) and layout.visible(arrow.end[1]):
                style = f"->,draw={_tikz_color(arrow.color)},line width={arrow.width}pt"
                start, end = _trim_arrow(layout.note(arrow.start), layout.note(arrow.end))
                draw(start, end, style + (",dashed" if arrow.dash else ""))
    for scope in scopes:
        for dot in scope.dots:
            if not layout.visible(dot.fret):
                continue
            x, y = layout.note((dot.string, dot.fret))
            fill = _dot_color(dot, scope, fb)
            lines.append(
                rf"  \fill[fill={_tikz_color(fill)}] ({x:.1f},{y:.1f}) circle ({_pt(DOT_RADIUS)});"
            )
            if dot.label:
                color = "black" if _label_is_dark(fill) else "white"
                label(x, y, dot.label, rf"{color},font=\tiny\bfseries")
    lines.append(r"\end{tikzpicture}")
    return "\n".join(lines)
