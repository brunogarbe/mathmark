"""The MathMark ``plot`` language (provisional): YAML properties -> a checked ``PlotSpec``.

````markdown
```plot {#fig-parabola}
type: function
expression: x^2
domain: [-3, 3]
caption: A quadratic function
```
````

Types: ``function``, ``parametric``, ``polar``, ``implicit`` (curves from formulas) and ``line``,
``scatter``, ``bar``, ``area``, ``pie``, ``surface`` (data and charts). Every formula goes through
`mathmark.plugins.plot.expr`; nothing is evaluated as code.
"""

from __future__ import annotations

import csv
import math
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from .expr import ExprError, Node, compile_expr, evaluate, parse_expr, strip_lhs, to_text

CURVE_TYPES = ("function", "parametric", "polar", "implicit")
CHART_TYPES = ("line", "scatter", "bar", "area", "pie")
PLOT_TYPES = (*CURVE_TYPES, *CHART_TYPES, "surface")
LINE_STYLES = ("solid", "dashed", "dotted")

#: Colours used when the author gives none (readable on light and dark pages).
PALETTE = ("#2563eb", "#dc2626", "#16a34a", "#d97706", "#7c3aed", "#0891b2", "#be185d", "#4d7c0f")

_KEYS = {
    "type",
    "title",
    "caption",
    "alt",
    "expression",
    "expressions",
    "x",
    "y",
    "z",
    "t",
    "theta",
    "domain",
    "range",
    "xdomain",
    "ydomain",
    "zrange",
    "samples",
    "xlabel",
    "ylabel",
    "zlabel",
    "label",
    "labels",
    "color",
    "colors",
    "style",
    "grid",
    "legend",
    "width",
    "height",
    "engine",
    "data",
    "series",
    "file",
    "stacked",
    "horizontal",
    "donut",
    "values",
    "markers",
    "xscale",
    "yscale",
}
_COLOR_RE = re.compile(r"^(#[0-9a-fA-F]{3}|#[0-9a-fA-F]{6}|[A-Za-z]{3,20})$")


class PlotError(ValueError):
    """A ``plot`` block that cannot be understood; the message says what to fix."""


@dataclass
class Curve:
    kind: str  # function | parametric | polar | implicit
    sources: list[str]
    nodes: list[Node]
    label: str = ""
    color: str = ""
    style: str = "solid"


@dataclass
class DataSeries:
    label: str
    x: list[Any]  # floats, or strings for categorical data
    y: list[float]
    color: str = ""


@dataclass
class Surface:
    source: str
    node: Node
    xdomain: tuple[float, float]
    ydomain: tuple[float, float]
    zrange: tuple[float, float] | None = None


@dataclass
class PlotSpec:
    type: str
    title: str = ""
    caption: str = ""
    alt: str = ""
    xlabel: str = ""
    ylabel: str = ""
    zlabel: str = ""
    width: int = 640
    height: int = 400
    domain: tuple[float, float] | None = None
    range: tuple[float, float] | None = None
    samples: int = 300
    grid: bool = True
    legend: bool | None = None
    markers: bool | None = None
    engine: str = ""
    curves: list[Curve] = field(default_factory=list)
    series: list[DataSeries] = field(default_factory=list)
    categories: list[str] | None = None
    slices: list[tuple[str, float]] = field(default_factory=list)
    surface: Surface | None = None
    stacked: bool = False
    horizontal: bool = False
    donut: bool = False
    colors: list[str] = field(default_factory=list)
    xscale: str = "linear"
    yscale: str = "linear"

    @property
    def is_curve(self) -> bool:
        return self.type in CURVE_TYPES

    def color(self, index: int, own: str = "") -> str:
        if own:
            return own
        palette = self.colors or list(PALETTE)
        return palette[index % len(palette)]

    @property
    def description(self) -> str:
        if self.alt:
            return self.alt
        if self.caption or self.title:
            return self.caption or self.title
        return f"{self.type} plot"


# --- small value parsers ------------------------------------------------------------------------


def number(value: Any, what: str) -> float:
    """A number, or a constant formula such as ``2pi`` or ``-pi/2``."""
    if isinstance(value, bool):
        raise PlotError(f"{what}: expected a number, got {value!r}")
    if isinstance(value, (int, float)):
        out = float(value)
    else:
        try:
            out = evaluate(parse_expr(str(value), ()), {})
        except ExprError as exc:
            raise PlotError(f"{what}: {exc}") from None
    if not math.isfinite(out):
        raise PlotError(f"{what}: {value!r} is not a finite number")
    return out


def pair(value: Any, what: str) -> tuple[float, float]:
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        raise PlotError(f"{what}: expected two numbers like [-3, 3], got {value!r}")
    low, high = number(value[0], what), number(value[1], what)
    if not low < high:
        raise PlotError(f"{what}: {low:g} must be smaller than {high:g}")
    return low, high


def colour(value: Any, what: str = "color") -> str:
    text = str(value).strip()
    if not _COLOR_RE.match(text):
        raise PlotError(f"{what}: {text!r} is not a colour (use a name like red or #1a2b3c)")
    return text


def boolean(value: Any, what: str) -> bool:
    if isinstance(value, bool):
        return value
    low = str(value).strip().lower()
    if low in ("true", "yes", "on", "1"):
        return True
    if low in ("false", "no", "off", "0"):
        return False
    raise PlotError(f"{what}: expected true or false, got {value!r}")


def integer(value: Any, what: str, low: int, high: int) -> int:
    try:
        out = int(number(value, what))
    except PlotError:
        raise
    if not low <= out <= high:
        raise PlotError(f"{what}: must be between {low} and {high}, got {out}")
    return out


def _text(value: Any) -> str:
    return "" if value is None else str(value).strip()


# --- curves ---------------------------------------------------------------------------------------


def _compile(text: str, variables: tuple[str, ...], what: str) -> Node:
    try:
        return compile_expr(strip_lhs(str(text)), variables).node  # type: ignore[attr-defined]
    except ExprError as exc:
        raise PlotError(f"{what}: {exc}") from None


def _curves(raw: dict[str, Any], spec: PlotSpec) -> None:
    kind = spec.type
    entries: list[Any]
    if kind == "parametric" and "expression" not in raw and "expressions" not in raw:
        if "x" not in raw or "y" not in raw:
            raise PlotError("parametric plots need `x: cos(t)` and `y: sin(t)` (or `expression`)")
        entries = [[raw["x"], raw["y"]]]
    else:
        value = raw.get("expressions", raw.get("expression"))
        if value is None:
            what = {"polar": "r(theta)", "implicit": "an equation like x^2 + y^2 = 1"}.get(
                kind, "a formula such as x^2"
            )
            raise PlotError(f"{kind} plots need `expression:` with {what}")
        entries = value if isinstance(value, list) and kind != "parametric" else [value]
        if kind == "parametric":
            entries = (
                value
                if isinstance(value, list) and value and isinstance(value[0], (list, dict))
                else [value]
            )
    labels = raw.get("labels") or ([raw["label"]] if "label" in raw else [])
    colors = raw.get("colors") or ([raw["color"]] if "color" in raw else [])
    variable = {
        "function": ("x",),
        "parametric": ("t",),
        "polar": ("theta",),
        "implicit": ("x", "y"),
    }[kind]
    for index, entry in enumerate(entries):
        label = _text(labels[index]) if index < len(labels) else ""
        own_color = colour(colors[index]) if index < len(colors) else ""
        style = _text(raw.get("style", "solid")) or "solid"
        if isinstance(entry, dict):
            label = _text(entry.get("label", label))
            own_color = colour(entry["color"]) if entry.get("color") else own_color
            style = _text(entry.get("style", style)) or style
            entry = entry.get("expression", entry.get("expr", entry.get("y", entry.get("r"))))
            if entry is None:
                raise PlotError("each curve needs an `expression`")
        if style not in LINE_STYLES:
            raise PlotError(f"style: {style!r} must be one of {', '.join(LINE_STYLES)}")
        if kind == "parametric":
            if not isinstance(entry, list) or len(entry) != 2:
                raise PlotError("parametric: give two formulas, `x: cos(t)` and `y: sin(t)`")
            sources = [str(entry[0]), str(entry[1])]
            nodes = [_compile(s, ("t",), "parametric") for s in sources]
        elif kind == "implicit":
            text = str(entry)
            lhs, eq, rhs = text.partition("=")
            sources = [text]
            if eq:
                node = (
                    "bin",
                    "-",
                    _compile(lhs, variable, "implicit"),
                    _compile(rhs, variable, "implicit"),
                )
            else:
                node = _compile(text, variable, "implicit")
            nodes = [node]
        elif kind == "polar":
            sources = [str(entry)]
            nodes = [_compile(sources[0], ("theta", "t"), "polar")]
            nodes = [_rename_var(nodes[0], "t", "theta")]
        else:
            sources = [str(entry)]
            nodes = [_compile(sources[0], ("x",), "function")]
        spec.curves.append(Curve(kind, sources, nodes, label, own_color, style))
    if kind == "parametric" and spec.domain is None:
        spec.domain = (0.0, math.tau)
    if kind == "polar" and spec.domain is None:
        spec.domain = (0.0, math.tau)
    if spec.domain is None:
        spec.domain = (-10.0, 10.0)


def _rename_var(node: Node, old: str, new: str) -> Node:
    kind = node[0]
    if kind == "var":
        return ("var", new) if node[1] == old else node
    if kind == "neg":
        return ("neg", _rename_var(node[1], old, new))
    if kind == "bin":
        return ("bin", node[1], _rename_var(node[2], old, new), _rename_var(node[3], old, new))
    if kind == "call":
        return ("call", node[1], [_rename_var(a, old, new) for a in node[2]])
    return node


# --- data -----------------------------------------------------------------------------------------


def _coerce(value: Any) -> Any:
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip()
    try:
        return float(text)
    except ValueError:
        return text


def _read_csv(name: str, base_dir: Path | None) -> list[dict[str, Any]]:
    base = (base_dir or Path.cwd()).resolve()
    path = (base / name).resolve()
    if not path.is_relative_to(base):
        raise PlotError(f"file: {name!r} is outside the document folder")
    if not path.is_file():
        raise PlotError(f"file: {name!r} was not found")
    if path.stat().st_size > 5_000_000:
        raise PlotError(f"file: {name!r} is larger than 5 MB")
    with path.open(newline="", encoding="utf-8-sig") as handle:
        sample = handle.read(4096)
        handle.seek(0)
        delimiter = "\t" if sample.count("\t") > sample.count(",") else ","
        return [
            {k.strip(): _coerce(v) for k, v in row.items() if k is not None}
            for row in csv.DictReader(handle, delimiter=delimiter)
        ]


def _pick(row: dict[str, Any], names: tuple[str, ...]) -> Any:
    for name in names:
        if name in row:
            return row[name]
    raise PlotError(f"data row {row!r} has none of the fields {', '.join(names)}")


def _points(data: Any, xname: str, yname: str, what: str) -> tuple[list[Any], list[float]]:
    """Normalise one series: numbers, pairs, records, a label -> value mapping, or columns."""
    xs: list[Any] = []
    ys: list[float] = []
    if isinstance(data, dict):
        if "x" in data and "y" in data and isinstance(data["y"], list):
            xs = [_coerce(v) for v in data["x"]]
            ys = [number(v, what) for v in data["y"]]
            if len(xs) != len(ys):
                raise PlotError(f"{what}: x has {len(xs)} values but y has {len(ys)}")
            return xs, ys
        for key, value in data.items():
            xs.append(_coerce(key) if not isinstance(key, str) else key)
            ys.append(number(value, f"{what} {key}"))
        return xs, ys
    if not isinstance(data, list):
        raise PlotError(f"{what}: expected a list or mapping, got {data!r}")
    for index, item in enumerate(data):
        if isinstance(item, dict):
            xs.append(_coerce(_pick(item, (xname, "x", "label", "category", "name"))))
            ys.append(number(_pick(item, (yname, "y", "value")), what))
        elif isinstance(item, (list, tuple)) and len(item) == 2:
            xs.append(_coerce(item[0]))
            ys.append(number(item[1], what))
        else:
            xs.append(float(index + 1))
            ys.append(number(item, what))
    return xs, ys


def _series_list(raw: dict[str, Any], spec: PlotSpec, base_dir: Path | None) -> None:
    xname = _text(raw.get("x", "x")) if isinstance(raw.get("x"), (str, type(None))) else "x"
    yname_raw = raw.get("y", "y")
    sources: list[tuple[str, Any]] = []  # (label, data)
    colors: list[str] = []
    if "file" in raw:
        rows = _read_csv(str(raw["file"]), base_dir)
        if not rows:
            raise PlotError(f"file: {raw['file']!r} has no rows")
        ycols = yname_raw if isinstance(yname_raw, list) else [yname_raw]
        if "y" not in raw:
            ycols = [c for c in rows[0] if c != xname][:1]
        for col in ycols:
            sources.append((str(col), [{xname: r.get(xname), "y": r.get(col)} for r in rows]))
    elif "series" in raw:
        if not isinstance(raw["series"], list) or not raw["series"]:
            raise PlotError("series: expected a list of {name, data}")
        for index, item in enumerate(raw["series"]):
            if not isinstance(item, dict):
                raise PlotError("series: each entry needs `name:` and `data:`")
            body = item.get("data", item.get("values"))
            if body is None and "y" in item:
                body = {"x": item.get("x", list(range(1, len(item["y"]) + 1))), "y": item["y"]}
            if body is None:
                raise PlotError(f"series {index + 1}: add `data:` (or `x:` and `y:`)")
            sources.append((_text(item.get("name", item.get("label", ""))), body))
            colors.append(colour(item["color"]) if item.get("color") else "")
    elif "data" in raw or "values" in raw:
        sources.append((_text(raw.get("label", "")), raw.get("data", raw.get("values"))))
    elif isinstance(raw.get("y"), list):
        xs = raw.get("x")
        if not isinstance(xs, list):
            xs = list(range(1, len(raw["y"]) + 1))
        sources.append((_text(raw.get("label", "")), {"x": xs, "y": raw["y"]}))
    else:
        raise PlotError(f"{spec.type} plots need `data:` (or `file:`, `series:`, or `x:` and `y:`)")
    if not colors:
        colors = [""] * len(sources)
    parsed = [(label, *_points(body, xname, "y", f"{spec.type} data")) for label, body in sources]
    categorical = any(isinstance(x, str) for _, xs, _ in parsed for x in xs)
    if categorical:
        order: list[str] = []
        for _, xs, _ in parsed:
            for x in xs:
                name = str(x if not isinstance(x, float) or x != int(x) else int(x))
                if name not in order:
                    order.append(name)
        spec.categories = order
    for (label, xs, ys), own in zip(parsed, colors, strict=True):
        if categorical:
            lookup = {
                str(x if not isinstance(x, float) or x != int(x) else int(x)): y
                for x, y in zip(xs, ys, strict=True)
            }
            xs = list(spec.categories or [])
            ys = [lookup.get(c, math.nan) for c in xs]
        spec.series.append(DataSeries(label, xs, ys, own))
    if spec.type == "bar" and spec.categories is None:
        spec.categories = [
            str(int(x)) if isinstance(x, float) and x == int(x) else str(x)
            for x in spec.series[0].x
        ]
    if not any(s.y for s in spec.series):
        raise PlotError("the data is empty")
    if len(spec.series) > 1 and spec.series[0].label == "":
        for index, item in enumerate(spec.series):
            item.label = item.label or f"series {index + 1}"


def _slices(raw: dict[str, Any], spec: PlotSpec, base_dir: Path | None) -> None:
    labels = raw.get("labels")
    if "file" in raw:
        rows = _read_csv(str(raw["file"]), base_dir)
        lab = _text(raw.get("x", "label")) or "label"
        val = _text(raw.get("y", "value")) or "value"
        data: Any = [{"label": r.get(lab), "value": r.get(val)} for r in rows]
    else:
        data = raw.get("data", raw.get("values"))
    if data is None:
        raise PlotError("pie plots need `data:` such as {Apples: 30, Pears: 20} (or `file:`)")
    if isinstance(data, list) and data and not isinstance(data[0], (dict, list, tuple)):
        if not isinstance(labels, list) or len(labels) != len(data):
            raise PlotError("pie: a list of numbers needs a `labels:` list of the same length")
        data = dict(zip((str(x) for x in labels), data, strict=True))
    xs, ys = _points(data, "label", "value", "pie data")
    for x, y in zip(xs, ys, strict=True):
        if y < 0:
            raise PlotError(f"pie: value {y:g} for {x!r} is negative")
        spec.slices.append((str(int(x)) if isinstance(x, float) and x == int(x) else str(x), y))
    if not spec.slices or sum(v for _, v in spec.slices) <= 0:
        raise PlotError("pie: the values must add up to more than zero")


def _surface(raw: dict[str, Any], spec: PlotSpec) -> None:
    text = raw.get("expression", raw.get("z"))
    if text is None:
        raise PlotError("surface plots need `expression:` such as sin(x) * cos(y)")
    node = _compile(str(text), ("x", "y"), "surface")
    domain = raw.get("domain")
    xdomain = raw.get("xdomain")
    ydomain = raw.get("ydomain")
    if (
        domain is not None
        and isinstance(domain, list)
        and len(domain) == 2
        and isinstance(domain[0], (list, tuple))
    ):
        xdomain, ydomain = domain
    elif domain is not None:
        xdomain = ydomain = domain
    xd = pair(xdomain if xdomain is not None else [-3, 3], "xdomain")
    yd = pair(ydomain if ydomain is not None else [-3, 3], "ydomain")
    zr = pair(raw["zrange"], "zrange") if "zrange" in raw else None
    spec.surface = Surface(str(text), node, xd, yd, zr)
    spec.samples = min(spec.samples, 60) if "samples" in raw else 32


# --- entry point ----------------------------------------------------------------------------------


def parse_plot(
    text: str,
    options: dict[str, str] | None = None,
    base_dir: Path | None = None,
) -> PlotSpec:
    """Parse the body of a ``plot`` fence (and its ``key=value`` info options)."""
    try:
        raw = yaml.safe_load(text) if text.strip() else {}
    except yaml.YAMLError as exc:
        detail = str(getattr(exc, "problem", "") or exc).splitlines()[0]
        mark = getattr(exc, "problem_mark", None)
        where = f" (line {mark.line + 1})" if mark is not None else ""
        raise PlotError(
            f"the block is not valid `name: value` text{where}: {detail}. "
            'Quote formulas that start with a symbol, e.g. expression: "|x|"'
        ) from None
    if raw is None:
        raw = {}
    if not isinstance(raw, dict):
        raise PlotError("write the plot as `name: value` lines, starting with `type:`")
    raw = {
        **{k.lower(): v for k, v in (options or {}).items()},
        **{str(k).lower(): v for k, v in raw.items()},
    }
    unknown = sorted(set(raw) - _KEYS)
    if unknown:
        raise PlotError(f"unknown property {unknown[0]!r}; known: {', '.join(sorted(_KEYS))}")
    kind = _text(raw.get("type", ""))
    if not kind:
        kind = "function" if ("expression" in raw or "expressions" in raw) else ""
    kind = {"curve": "function", "bars": "bar", "donut": "pie", "xy": "line"}.get(kind, kind)
    if kind not in PLOT_TYPES:
        raise PlotError(f"type: {kind!r} is not one of {', '.join(PLOT_TYPES)}")

    spec = PlotSpec(type=kind)
    spec.title = _text(raw.get("title"))
    spec.caption = _text(raw.get("caption"))
    spec.alt = _text(raw.get("alt"))
    spec.xlabel = _text(raw.get("xlabel"))
    spec.ylabel = _text(raw.get("ylabel"))
    spec.zlabel = _text(raw.get("zlabel"))
    spec.engine = _text(raw.get("engine")).lower()
    if "width" in raw:
        spec.width = integer(raw["width"], "width", 200, 1600)
    if "height" in raw:
        spec.height = integer(raw["height"], "height", 150, 1200)
    if "samples" in raw:
        spec.samples = integer(raw["samples"], "samples", 2, 5000)
    if "grid" in raw:
        spec.grid = boolean(raw["grid"], "grid")
    if "legend" in raw:
        spec.legend = boolean(raw["legend"], "legend")
    if "markers" in raw:
        spec.markers = boolean(raw["markers"], "markers")
    for key in ("stacked", "horizontal", "donut"):
        if key in raw:
            setattr(spec, key, boolean(raw[key], key))
    if kind == "pie" and _text(raw.get("type")) == "donut":
        spec.donut = True
    for key in ("xscale", "yscale"):
        if key in raw:
            value = _text(raw[key])
            if value not in ("linear", "log"):
                raise PlotError(f"{key}: must be linear or log")
            setattr(spec, key, value)
    if "colors" in raw:
        if not isinstance(raw["colors"], list):
            raise PlotError("colors: expected a list like [red, '#2563eb']")
        spec.colors = [colour(c) for c in raw["colors"]]
    if "domain" in raw and kind != "surface":
        spec.domain = pair(raw["domain"], "domain")
    if "range" in raw:
        spec.range = pair(raw["range"], "range")

    if kind in CURVE_TYPES:
        _curves(raw, spec)
    elif kind == "surface":
        _surface(raw, spec)
    elif kind == "pie":
        _slices(raw, spec, base_dir)
    else:
        _series_list(raw, spec, base_dir)
    return spec


# --- sampling (shared by every static backend) ---------------------------------------------------

Polyline = list[tuple[float, float] | None]


def _finite(v: float) -> bool:
    return math.isfinite(v)


def sample_curve(curve: Curve, spec: PlotSpec) -> list[Polyline]:
    """Sample *curve* into polylines; ``None`` marks a gap (undefined or off-scale value)."""
    n = max(2, spec.samples)
    low, high = spec.domain or (-10.0, 10.0)
    out: Polyline = []
    if curve.kind == "function":
        node = curve.nodes[0]
        for i in range(n + 1):
            x = low + (high - low) * i / n
            y = evaluate(node, {"x": x})
            out.append((x, y) if _finite(y) else None)
    elif curve.kind == "parametric":
        for i in range(n + 1):
            t = low + (high - low) * i / n
            x, y = (evaluate(node, {"t": t}) for node in curve.nodes)
            out.append((x, y) if _finite(x) and _finite(y) else None)
    elif curve.kind == "polar":
        for i in range(n + 1):
            th = low + (high - low) * i / n
            r = evaluate(curve.nodes[0], {"theta": th, "t": th})
            out.append((r * math.cos(th), r * math.sin(th)) if _finite(r) else None)
    else:
        return _implicit(curve, spec)
    return _split_jumps(out, spec)


def _split_jumps(points: Polyline, spec: PlotSpec) -> list[Polyline]:
    """Cut lines at gaps and at asymptotes (a jump larger than the visible range)."""
    finite = [p[1] for p in points if p is not None]
    if not finite:
        return []
    low, high = spec.range if spec.range else auto_range(finite)
    span = (high - low) or 1.0
    lines: list[Polyline] = []
    current: Polyline = []
    prev: tuple[float, float] | None = None
    for p in points:
        if p is None:
            if current:
                lines.append(current)
            current, prev = [], None
            continue
        if prev is not None and abs(p[1] - prev[1]) > 4 * span:
            lines.append(current)
            current = []
        current.append(p)
        prev = p
    if current:
        lines.append(current)
    return [line for line in lines if len(line) > 1]


def auto_range(values: list[float], pad: float = 0.08) -> tuple[float, float]:
    """A y-range that ignores extreme outliers (``tan``, ``1/x``) and adds a margin."""
    vals = sorted(v for v in values if _finite(v))
    if not vals:
        return (-1.0, 1.0)
    lo_i, hi_i = int(0.01 * (len(vals) - 1)), int(math.ceil(0.99 * (len(vals) - 1)))
    low, high = vals[lo_i], vals[hi_i]
    if len(vals) > 20 and (vals[-1] - vals[0]) > 20 * max(high - low, 1e-12):
        pass  # keep the trimmed range: the full one is dominated by a pole
    elif low > vals[0] and high < vals[-1]:
        low, high = vals[0], vals[-1]
    if high - low < 1e-12:
        low, high = low - 1, high + 1
    margin = (high - low) * pad
    return (low - margin, high + margin)


def curve_extent(
    spec: PlotSpec, lines: list[list[Polyline]]
) -> tuple[tuple[float, float], tuple[float, float]]:
    """Visible (x, y) ranges for the sampled curves of *spec*."""
    xs = [p[0] for group in lines for line in group for p in line if p]
    ys = [p[1] for group in lines for line in group for p in line if p]
    if spec.type == "function" and spec.domain:
        xr = spec.domain
    elif xs:
        xr = (min(xs), max(xs))
    else:
        xr = spec.domain or (-1.0, 1.0)
    if spec.type in ("parametric", "polar", "implicit") and xs:
        pad = (xr[1] - xr[0]) * 0.08 or 1.0
        xr = (xr[0] - pad, xr[1] + pad)
    yr = spec.range or (auto_range(ys) if ys else (-1.0, 1.0))
    if spec.type in ("parametric", "polar", "implicit") and not spec.range:
        yr = (yr[0], yr[1])
    return xr, yr


def _implicit(curve: Curve, spec: PlotSpec) -> list[Polyline]:
    """Zero set of f(x, y) by marching squares, chained into polylines."""
    low, high = spec.domain or (-10.0, 10.0)
    ylow, yhigh = spec.range or (low, high)
    n = max(24, min(spec.samples, 160))
    node = curve.nodes[0]
    xs = [low + (high - low) * i / n for i in range(n + 1)]
    ys = [ylow + (yhigh - ylow) * j / n for j in range(n + 1)]
    grid = [[evaluate(node, {"x": x, "y": y}) for x in xs] for y in ys]

    def cross(p: tuple[float, float], q: tuple[float, float], a: float, b: float):
        t = a / (a - b) if a != b else 0.5
        return (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)

    segments: list[tuple[tuple[float, float], tuple[float, float]]] = []
    for j in range(n):
        for i in range(n):
            v = (grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i])
            if not all(_finite(c) for c in v):
                continue
            pts = ((xs[i], ys[j]), (xs[i + 1], ys[j]), (xs[i + 1], ys[j + 1]), (xs[i], ys[j + 1]))
            found = []
            for k in range(4):
                a, b = v[k], v[(k + 1) % 4]
                if (a < 0) != (b < 0):
                    found.append(cross(pts[k], pts[(k + 1) % 4], a, b))
            if len(found) == 2:
                segments.append((found[0], found[1]))
            elif len(found) == 4:
                segments.append((found[0], found[1]))
                segments.append((found[2], found[3]))
    return _chain(segments)


def _chain(segments: list[tuple[tuple[float, float], tuple[float, float]]]) -> list[Polyline]:
    def key(p: tuple[float, float]) -> tuple[int, int]:
        return (round(p[0] * 1e7), round(p[1] * 1e7))

    ends: dict[tuple[int, int], list[int]] = {}
    for idx, (a, b) in enumerate(segments):
        ends.setdefault(key(a), []).append(idx)
        ends.setdefault(key(b), []).append(idx)
    used = [False] * len(segments)
    lines: list[Polyline] = []
    for start in range(len(segments)):
        if used[start]:
            continue
        used[start] = True
        line: list[tuple[float, float]] = [segments[start][0], segments[start][1]]
        for forward in (True, False):
            while True:
                tip = line[-1] if forward else line[0]
                nxt = next((i for i in ends.get(key(tip), []) if not used[i]), None)
                if nxt is None:
                    break
                used[nxt] = True
                a, b = segments[nxt]
                other = b if key(a) == key(tip) else a
                if forward:
                    line.append(other)
                else:
                    line.insert(0, other)
        lines.append(list(line))
    return lines


def surface_grid(spec: PlotSpec) -> tuple[list[float], list[float], list[list[float]]]:
    """Sample a surface on a regular grid: x values, y values, z[row][col]."""
    s = spec.surface
    assert s is not None
    n = max(4, spec.samples)
    xs = [s.xdomain[0] + (s.xdomain[1] - s.xdomain[0]) * i / n for i in range(n + 1)]
    ys = [s.ydomain[0] + (s.ydomain[1] - s.ydomain[0]) * j / n for j in range(n + 1)]
    z = [[evaluate(s.node, {"x": x, "y": y}) for x in xs] for y in ys]
    return xs, ys, z


def formula_text(spec: PlotSpec) -> str:
    """A one-line readable description of the plotted formulas (for plain-text output)."""
    if spec.surface:
        return f"z = {to_text(spec.surface.node)}"
    parts = []
    for c in spec.curves:
        if c.kind == "function":
            parts.append(f"y = {to_text(c.nodes[0])}")
        elif c.kind == "parametric":
            parts.append(f"x = {to_text(c.nodes[0])}, y = {to_text(c.nodes[1])}")
        elif c.kind == "polar":
            parts.append(f"r = {to_text(c.nodes[0])}")
        else:
            parts.append(f"{c.sources[0]}")
    return "; ".join(parts)
