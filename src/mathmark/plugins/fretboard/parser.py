"""Small indentation parser; repeated commands are deliberately not YAML mappings."""

from __future__ import annotations

import math
import re
import shlex
import textwrap
from dataclasses import dataclass, field

from .model import Arrow, Background, Barre, Dot, Fretboard, FretboardError, Layer

NOTE_TO_SEMITONE = {
    "C": 0,
    "B#": 0,
    "C#": 1,
    "Db": 1,
    "D": 2,
    "D#": 3,
    "Eb": 3,
    "E": 4,
    "Fb": 4,
    "F": 5,
    "E#": 5,
    "F#": 6,
    "Gb": 6,
    "G": 7,
    "G#": 8,
    "Ab": 8,
    "A": 9,
    "A#": 10,
    "Bb": 10,
    "B": 11,
    "Cb": 11,
}
INTERVAL_LABELS = ("R", "b2", "2", "b3", "3", "4", "b5", "5", "b6", "6", "b7", "7")
STANDARD_TUNING_6 = {6: 4, 5: 9, 4: 2, 3: 7, 2: 11, 1: 4}
STRING_NAMES = {"e": 1, "B": 2, "b": 2, "G": 3, "g": 3, "D": 4, "d": 4, "A": 5, "a": 5, "E": 6}
PALETTE = {
    "r": "#a53c16",
    "y": "#F5D547",
    "g": "#26834a",
    "b": "#294b72",
    "m": "#a83e9a",
    "c": "#168a99",
    "k": "#111827",
    "w": "#ffffff",
    "red": "#a53c16",
    "yellow": "#F5D547",
    "green": "#26834a",
    "blue": "#294b72",
    "magenta": "#a83e9a",
    "cyan": "#168a99",
    "black": "#111827",
    "white": "#ffffff",
    "gray": "#9ca3af",
    "grey": "#9ca3af",
    "orange": "#e58b28",
    "purple": "#7c3ead",
}
REPEATABLE = {"notes", "dots", "dot", "barre", "background", "open", "mute"}
DRAWING_KEYS = {
    "notes",
    "dots",
    "dot",
    "barre",
    "background",
    "arrows",
    "colors",
    "background-opacity",
    "root",
    "harmony",
}
GLOBAL_KEYS = (
    DRAWING_KEYS
    | {
        "title",
        "strings",
        "frets",
        "chord",
        "shape",
        "orientation",
        "fret-mode",
        "layers",
        "open",
        "mute",
    }
    | set(STRING_NAMES)
)
LAYER_KEYS = DRAWING_KEYS | {"color", "visible"}
#: Highest absolute fret and widest viewport accepted. Output size grows linearly with the fret
#: count, so an unbounded range would let a document exhaust memory.
MAX_FRET = 48


def option_key(key: str) -> str:
    """Normalise a property or fence-option name; string names (`e` vs `E`) keep their case."""
    return key if key in STRING_NAMES else key.lower()


@dataclass
class _Entry:
    key: str
    value: str
    line: int
    children: list[_Entry] = field(default_factory=list)
    child_indent: int | None = None


def _entries(text: str) -> list[_Entry]:
    root = _Entry("", "", 0)
    stack = [(-1, root)]
    for number, line in enumerate(textwrap.dedent(text).splitlines(), 1):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        prefix = line[: len(line) - len(line.lstrip())]
        if "\t" in prefix:
            raise FretboardError(f"Line {number}: use spaces for indentation")
        indent = len(prefix)
        while stack[-1][0] >= indent:
            stack.pop()
        parent = stack[-1][1]
        if parent.children and stack[-1][0] < indent:
            # Every sibling in a section must use the same indentation.
            if parent.child_indent != indent:
                raise FretboardError(f"Line {number}: inconsistent indentation")
        parent.child_indent = indent
        if stripped.startswith("["):
            entry = _Entry("[]", stripped, number)
        elif parent.key == "arrows":
            # Inside an arrows section every line is an arrow command, even one containing ':'
            # (legacy 6:5 positions), so errors come from the arrow grammar, not a key split.
            entry = _Entry("->", stripped, number)
        elif ":" in stripped:
            key, value = stripped.split(":", 1)
            entry = _Entry(key.strip(), value.strip(), number)
        else:
            raise FretboardError(f"Line {number}: expected 'key: value', got {stripped!r}")
        if not entry.key:
            raise FretboardError(f"Line {number}: empty key")
        parent.children.append(entry)
        stack.append((indent, entry))
    return root.children


def _scalar(value: str) -> str:
    if value.startswith(('"', "'")):
        parts = _words(value)
        if len(parts) != 1:
            raise FretboardError(f"Expected one quoted value, got {value!r}")
        return parts[0]
    return value


def _words(value: str) -> list[str]:
    try:
        return shlex.split(value)
    except ValueError as exc:
        raise FretboardError(f"Invalid quoting: {value!r}") from exc


def _group(entries: list[_Entry], allowed: set[str]) -> dict[str, list[_Entry]]:
    result: dict[str, list[_Entry]] = {}
    for entry in entries:
        key = option_key(entry.key)
        if key not in allowed:
            raise FretboardError(f"Line {entry.line}: Unknown key {entry.key!r}")
        if key in result and key not in REPEATABLE and key not in STRING_NAMES:
            raise FretboardError(f"Line {entry.line}: duplicate property {key!r}")
        if entry.children and key not in {"notes", "colors", "layers", "arrows"}:
            raise FretboardError(f"Line {entry.line}: {key!r} does not accept a section")
        result.setdefault(key, []).append(entry)
    return result


def _get(raw: dict[str, list[_Entry]], key: str, default: str = "") -> str:
    return _scalar(raw[key][-1].value) if key in raw else default


def _int(value: str, what: str) -> int:
    try:
        return int(value)
    except ValueError as exc:
        raise FretboardError(f"Invalid {what}: {value!r}") from exc


def _number(value: str, what: str, minimum: float, maximum: float = math.inf) -> float:
    try:
        result = float(value)
    except ValueError as exc:
        raise FretboardError(f"Invalid {what}: {value!r}") from exc
    if not math.isfinite(result) or not minimum <= result <= maximum:
        raise FretboardError(f"{what} must be between {minimum} and {maximum}")
    return result


def _boolean(value: str) -> bool:
    if value not in {"true", "false"}:
        raise FretboardError(f"Expected true or false, got {value!r}")
    return value == "true"


def _range(value: str, what: str, *, single: bool = False) -> tuple[int, int]:
    match = re.fullmatch(r"(\d+)\s*(?:\.\.|-)\s*(\d+)", value)
    if match:
        a, b = map(int, match.groups())
    elif single:
        a = _int(value, what)
        b = a + 3
    else:
        raise FretboardError(f"Invalid {what} range: {value!r}")
    if min(a, b) < 1:
        raise FretboardError(f"{what} must be positive")
    if max(a, b) > MAX_FRET:
        raise FretboardError(f"{what} must not exceed fret {MAX_FRET}")
    return min(a, b), max(a, b)


def _root(value: str) -> str | None:
    if not value:
        return None
    normalized = value[0].upper() + value[1:]
    if normalized not in NOTE_TO_SEMITONE:
        raise FretboardError(f"Unsupported root note: {value!r}")
    return normalized


def _color(value: str) -> str:
    if value.lower() in PALETTE:
        return PALETTE[value.lower()]
    if re.fullmatch(r"#[0-9a-fA-F]{3}(?:[0-9a-fA-F]{3})?", value):
        return value
    raise FretboardError(f"Invalid color {value!r}; use a palette name or #RGB/#RRGGBB")


def _colors(raw: dict[str, list[_Entry]], inherited: dict[str, str]) -> dict[str, str]:
    colors = dict(inherited)
    if "colors" in raw:
        section = raw["colors"][0]
        if section.value:
            raise FretboardError("colors must be an indented section")
        seen = set()
        for entry in section.children:
            if entry.key in seen or entry.children:
                raise FretboardError(f"Invalid or duplicate color key: {entry.key!r}")
            seen.add(entry.key)
            colors[entry.key] = _color(_scalar(entry.value))
    return colors


@dataclass
class _Context:
    strings: int
    frets: tuple[int, int] | None
    offset: int
    root: str | None
    colors: dict[str, str]
    opacity: float

    def point(self, string: str, fret: str) -> tuple[int, int]:
        s, f = _int(string, "string"), _int(fret, "fret")
        if not 1 <= s <= self.strings:
            raise FretboardError(f"String {s} out of range 1..{self.strings}")
        if f < 1:
            raise FretboardError(f"Fret must be >= 1, got {f}; use open for open strings")
        if f + self.offset > MAX_FRET:
            raise FretboardError(f"Fret {f + self.offset} exceeds the maximum fret {MAX_FRET}")
        return s, f + self.offset

    def dot(self, s: int, f: int, label: str | None = None) -> Dot:
        if label is None and self.root is not None and self.strings == 6:
            interval = (STANDARD_TUNING_6.get(s, 0) + f - NOTE_TO_SEMITONE[self.root]) % 12
            label = INTERVAL_LABELS[interval]
        return Dot(s, f, label, label == "R")


def _point(value: str, ctx: _Context) -> tuple[int, int]:
    match = re.fullmatch(r"(\d+)@(\d+)", value)
    if not match:
        raise FretboardError(f"Invalid position {value!r}; expected string@fret")
    return ctx.point(*match.groups())


def _command(value: str, allowed: set[str]) -> tuple[str, dict[str, str]]:
    geometry, options = [], {}
    for word in _words(value):
        if "=" in word:
            key, val = word.split("=", 1)
            if key not in allowed or key in options:
                raise FretboardError(f"Unknown or duplicate command option: {key!r}")
            options[key] = val
        elif options:
            raise FretboardError("Positions must precede command options")
        else:
            geometry.append(word)
    return " ".join(geometry), options


def _validate_polygon(points: tuple[tuple[int, int], ...]) -> None:
    if len(points) < 3 or len(set(points)) != len(points):
        raise FretboardError("A background needs at least three distinct non-collinear positions")

    def cross(a: tuple[int, int], b: tuple[int, int], c: tuple[int, int]) -> int:
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])

    if not any(cross(points[0], points[1], p) for p in points[2:]):
        raise FretboardError("Background positions must be non-collinear")
    count = len(points)
    for i in range(count):
        a, b, c = points[i], points[(i + 1) % count], points[(i + 2) % count]
        # Two consecutive edges on one line that fold back over each other make a zero-width spike.
        if not cross(a, b, c) and (b[0] - a[0]) * (c[0] - b[0]) + (b[1] - a[1]) * (c[1] - b[1]) < 0:
            raise FretboardError("Background positions must follow boundary order (no crossings)")
    edges = list(zip(points, points[1:] + points[:1], strict=True))
    for i, (a, b) in enumerate(edges):
        for j, (c, d) in enumerate(edges[i + 1 :], i + 1):
            if j == i + 1 or (i == 0 and j == len(edges) - 1):
                continue
            ab_c, ab_d, cd_a, cd_b = cross(a, b, c), cross(a, b, d), cross(c, d, a), cross(c, d, b)
            if (
                ab_c * ab_d <= 0
                and cd_a * cd_b <= 0
                and max(min(a[0], b[0]), min(c[0], d[0])) <= min(max(a[0], b[0]), max(c[0], d[0]))
                and max(min(a[1], b[1]), min(c[1], d[1])) <= min(max(a[1], b[1]), max(c[1], d[1]))
            ):
                raise FretboardError(
                    "Background positions must follow boundary order (no crossings)"
                )


def _background(value: str, ctx: _Context) -> Background:
    geometry, opts = _command(value, {"color", "opacity", "stroke", "width", "dash"})
    rect = re.fullmatch(r"(\d+)\.\.(\d+)\s*@\s*(\d+)\.\.(\d+)", geometry)
    if rect:
        s1, s2, f1, f2 = rect.groups()
        points = tuple(ctx.point(s, f) for s, f in ((s1, f1), (s1, f2), (s2, f2), (s2, f1)))
    else:
        points = tuple(_point(p, ctx) for p in geometry.split())
    _validate_polygon(points)
    return Background(
        points,
        _color(opts["color"]) if "color" in opts else ctx.colors.get("background", PALETTE["b"]),
        _number(opts.get("opacity", str(ctx.opacity)), "opacity", 0, 1),
        _color(opts["stroke"]) if "stroke" in opts else None,
        _number(opts.get("width", "1"), "width", 0),
        _boolean(opts.get("dash", "false")),
    )


def _drawing(
    raw: dict[str, list[_Entry]], ctx: _Context
) -> tuple[tuple[Dot, ...], tuple[Barre, ...], tuple[Background, ...], tuple[Arrow, ...]]:
    dots, barres, backgrounds, arrows = [], [], [], []
    # Iterate source entries, preserving command and matrix order within each kind.
    for entry in sorted((e for values in raw.values() for e in values), key=lambda e: e.line):
        key, value = entry.key.lower(), entry.value
        if key in {"dot", "dots", "notes"}:
            if entry.children:
                if key != "notes" or value:
                    raise FretboardError("Use an empty notes: header for a matrix")
                if ctx.frets is None:
                    raise FretboardError("A notes matrix requires an explicit frets range")
                if len(entry.children) != ctx.strings:
                    raise FretboardError(
                        f"A notes matrix needs {ctx.strings} rows, strings 1 through N"
                    )
                columns = ctx.frets[1] - ctx.frets[0] + 1
                for s, row in enumerate(entry.children, 1):
                    if row.key != "[]" or row.children or not row.value.endswith("]"):
                        raise FretboardError(f"Line {row.line}: expected a bracketed matrix row")
                    cells = row.value[1:-1].split()
                    if len(cells) != columns:
                        raise FretboardError(f"Line {row.line}: expected {columns} matrix columns")
                    for col, label in enumerate(cells):
                        if label != "-":
                            dots.append(
                                ctx.dot(s, ctx.frets[0] + col, None if label == "." else label)
                            )
            else:
                for item in value.split():
                    match = re.fullmatch(r"(\d+)[@:](\d+)(?::(.+))?", item)
                    if not match:
                        raise FretboardError(f"Invalid dot {item!r}; expected string@fret[:label]")
                    s, f = ctx.point(match[1], match[2])
                    dots.append(ctx.dot(s, f, match[3]))
        elif key == "background":
            backgrounds.append(_background(value, ctx))
        elif key == "barre":
            modern = re.fullmatch(r"(\d+)\.\.(\d+)\s*@\s*(\d+)", value)
            if modern:
                s1, s2, fret = modern.groups()
            else:
                legacy = re.fullmatch(r"(\d+)\s+(\d+)(?:-|\.\.)(\d+)", value)
                if not legacy:
                    raise FretboardError(f"Invalid barre {value!r}; expected 6..1 @5")
                fret, s1, s2 = legacy.groups()
            a, f = ctx.point(s1, fret)
            b, _ = ctx.point(s2, fret)
            barres.append(Barre(f, min(a, b), max(a, b)))
        elif key == "arrows":
            if value and entry.children:
                raise FretboardError("arrows accepts a value or indented commands, not both")
            if any(e.key != "->" or e.children for e in entry.children):
                raise FretboardError("arrows must contain position > position commands")
            commands = [value] if value else [e.value for e in entry.children]
            for command in commands:
                geometry, opts = _command(command, {"color", "width", "dash"})
                match = re.fullmatch(r"(\d+@\d+)\s*>\s*(\d+@\d+)", geometry)
                if not match:
                    raise FretboardError(f"Invalid arrow: {command!r}; expected 6@5 > 6@8")
                a, b = _point(match[1], ctx), _point(match[2], ctx)
                if a == b:
                    raise FretboardError("Arrow endpoints must differ")
                arrows.append(
                    Arrow(
                        a,
                        b,
                        _color(opts.get("color", "k")),
                        _number(opts.get("width", "1"), "width", 0),
                        _boolean(opts.get("dash", "false")),
                    )
                )
    return tuple(dots), tuple(barres), tuple(backgrounds), tuple(arrows)


def parse_fretboard(text: str, **options: str) -> Fretboard:
    """Parse Fretboard Markdown; scalar fence options override body properties."""
    entries = _entries(text)
    for key, value in options.items():
        key = option_key(key)
        if key not in GLOBAL_KEYS or key in REPEATABLE | {"colors", "layers", "arrows"}:
            raise FretboardError(f"Invalid fence option: {key!r}")
        entries = [e for e in entries if option_key(e.key) != key]
        entries.append(_Entry(key, str(value), 0))
    raw = _group(entries, GLOBAL_KEYS)
    chord = _get(raw, "chord")
    legacy_shape = bool(chord and re.fullmatch(r"[xX\d\s]+", chord))
    if legacy_shape and "shape" in raw:
        raise FretboardError("Use a chord name with shape, or a legacy numeric chord alone")
    shape = _get(raw, "shape", chord if legacy_shape else "")
    tokens = shape.split() if any(c.isspace() for c in shape) else list(shape)
    strings = _int(_get(raw, "strings", str(len(tokens) if tokens else 6)), "strings")
    if not 1 <= strings <= 12:
        raise FretboardError(f"strings must be between 1 and 12, got {strings}")
    if tokens and len(tokens) != strings:
        raise FretboardError(
            f"chord/shape {shape!r} has {len(tokens)} positions, expected {strings} strings"
        )
    frets = _range(_get(raw, "frets"), "frets", single=True) if "frets" in raw else None
    mode = _get(raw, "fret-mode", "absolute")
    if mode not in {"absolute", "relative"}:
        raise FretboardError("fret-mode must be absolute or relative")
    if mode == "relative" and frets is None:
        raise FretboardError("relative fret-mode requires an explicit frets range")
    orientation = _get(raw, "orientation", "horizontal")
    if orientation not in {"horizontal", "vertical"}:
        raise FretboardError("orientation must be horizontal or vertical")
    root = _root(_get(raw, "root"))
    colors = _colors(raw, {})
    opacity = _number(_get(raw, "background-opacity", "0.35"), "background-opacity", 0, 1)
    ctx = _Context(
        strings, frets, frets[0] - 1 if mode == "relative" and frets else 0, root, colors, opacity
    )
    dots, barres, backgrounds, arrows = _drawing(raw, ctx)
    extra_dots, opens, mutes = [], set(), set()
    for i, token in enumerate(tokens):
        s = strings - i
        if token.lower() == "x":
            mutes.add(s)
        elif token.isascii() and token.isdigit():
            f = int(token)
            if f == 0:
                opens.add(s)
            else:
                extra_dots.append(ctx.dot(*ctx.point(str(s), token)))
        else:
            raise FretboardError(f"Invalid character {token!r} in chord/shape {shape!r}")
    for key, values in raw.items():
        if key in STRING_NAMES:
            s = STRING_NAMES[key]
            for entry in values:
                for value in entry.value.split():
                    if value == "0":
                        if s > strings:
                            raise FretboardError(f"String {s} out of range 1..{strings}")
                        opens.add(s)
                        mutes.discard(s)  # a per-string `0` is more specific than the shape
                    else:
                        extra_dots.append(ctx.dot(*ctx.point(str(s), value)))
    # Explicit `open:` / `mute:` lists override the shape; when both name a string, mute wins.
    explicit: dict[str, set[int]] = {"open": set(), "mute": set()}
    for key in explicit:
        for entry in raw.get(key, []):
            for value in entry.value.split():
                s = _int(value, f"{key} string")
                if not 1 <= s <= strings:
                    raise FretboardError(f"{key} string {s} out of range 1..{strings}")
                explicit[key].add(s)
    opens = (opens | explicit["open"]) - explicit["mute"]
    mutes = (mutes - explicit["open"]) | explicit["mute"]
    layers = []
    background_order = [(e.line, 0, i) for i, e in enumerate(raw.get("background", []))]
    if "layers" in raw:
        section = raw["layers"][0]
        if section.value:
            raise FretboardError("layers must be an indented section")
        names = set()
        for entry in section.children:
            if entry.key in names or entry.value:
                raise FretboardError(f"Invalid or duplicate layer: {entry.key!r}")
            names.add(entry.key)
            layer_raw = _group(entry.children, LAYER_KEYS)
            layer_root = _root(_get(layer_raw, "root", root or ""))
            layer_colors = _colors(layer_raw, colors)
            color = _color(_get(layer_raw, "color")) if "color" in layer_raw else None
            # A layer's color supplies defaults; explicit colors/background options still win.
            local_background = any(
                e.key == "background"
                for section in layer_raw.get("colors", [])
                for e in section.children
            )
            if color and not local_background:
                layer_colors["background"] = color
            layer_ctx = _Context(
                strings,
                frets,
                ctx.offset,
                layer_root,
                layer_colors,
                _number(
                    _get(layer_raw, "background-opacity", str(opacity)), "background-opacity", 0, 1
                ),
            )
            ld, lb, lg, la = _drawing(layer_raw, layer_ctx)
            background_order.extend(
                (e.line, len(layers) + 1, i) for i, e in enumerate(layer_raw.get("background", []))
            )
            layers.append(
                Layer(
                    entry.key,
                    layer_root,
                    _get(layer_raw, "harmony") or None,
                    color,
                    _boolean(_get(layer_raw, "visible", "true")),
                    ld,
                    lb,
                    lg,
                    la,
                    tuple(layer_colors.items()),
                )
            )
    all_dots = tuple(extra_dots) + dots
    if frets is None:
        used = [d.fret for d in all_dots] + [b.fret for b in barres]
        used += [p[1] for bg in backgrounds for p in bg.points]
        used += [p[1] for a in arrows for p in (a.start, a.end)]
        for layer in layers:
            used += [d.fret for d in layer.dots] + [b.fret for b in layer.barres]
            used += [p[1] for bg in layer.backgrounds for p in bg.points]
            used += [p[1] for a in layer.arrows for p in (a.start, a.end)]
        frets = (1, 4) if not used or max(used) <= 4 else (min(used), max(max(used), min(used) + 3))
    return Fretboard(
        title=_get(raw, "title", chord if not legacy_shape else "") or None,
        strings=strings,
        frets=frets,
        root=root,
        dots=all_dots,
        barres=barres,
        open_strings=frozenset(opens),
        mute_strings=frozenset(mutes),
        chord=chord if not legacy_shape else None,
        harmony=_get(raw, "harmony") or None,
        orientation=orientation,
        fret_mode=mode,
        colors=tuple(colors.items()),
        backgrounds=backgrounds,
        arrows=arrows,
        layers=tuple(layers),
        background_order=tuple((scope, index) for _, scope, index in sorted(background_order)),
    )


def fretboard_warnings(fb: Fretboard) -> list[str]:
    """Describe visible diagram elements that fall outside the viewport and are not drawn.

    Parsing accepts them (an explicit viewport crops by design); this reports the cropping so a
    wrong `frets` range does not silently produce an empty or partial diagram.
    """
    low, high = fb.frets
    total = hidden = 0
    for scope in [fb, *(layer for layer in fb.layers if layer.visible)]:
        for fret in [d.fret for d in scope.dots] + [b.fret for b in scope.barres]:
            total += 1
            hidden += not low <= fret <= high
        for arrow in scope.arrows:
            total += 1
            hidden += not all(low <= p[1] <= high for p in (arrow.start, arrow.end))
        for bg in scope.backgrounds:
            total += 1
            frets = [p[1] for p in bg.points]
            hidden += max(frets) < low or min(frets) > high
    if not hidden:
        return []
    if hidden == total:
        return [f"nothing is visible: all {total} element(s) lie outside frets {low}..{high}"]
    return [f"{hidden} of {total} element(s) lie outside frets {low}..{high} and are not drawn"]
