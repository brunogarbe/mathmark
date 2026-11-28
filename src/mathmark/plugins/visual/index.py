"""Visual fences: the ``plot`` language, native engine fences and 3D models.

``plot``         the MathMark plot language (function curves, data series, charts, surfaces)
``vega-lite``    a Vega-Lite specification (JSON or YAML), drawn by Vega-Lite
``plotly``       a Plotly figure (``data`` / ``layout`` / ``config``), drawn by plotly.js
``function-plot``  function-plot options (``data: [{fn: x^2}]``)
``jsxgraph``     a JSXGraph construction (``elements: [{type: point, args: [1, 2]}]``)
``mermaid``      a Mermaid diagram
``tikz``         a ``tikzpicture`` / PGFPlots ``axis`` (verbatim in LaTeX output)
``asy``          an Asymptote program (``asy`` environment in LaTeX output)
``model``        a 3D model file shown with Online3DViewer
``map``          a Leaflet or Google map (see ``maps.py``)
``video``        a YouTube video: privacy-enhanced iframe in HTML, a link elsewhere (``video.py``)

Each block is promoted from a ``fence`` token to one ``mm_visual`` token whose ``meta["visual"]``
holds everything the renderers need. HTML always contains a complete static fallback (an SVG for
plots, the source for the rest); the interactive engine, when its files are present, replaces it in
the browser. Other formats get TikZ/PGFPlots, an image asset, a code block or a placeholder.
"""

from __future__ import annotations

import base64
import csv
import hashlib
import html
import io
import json
import math
import os
import re
import shlex
from collections.abc import MutableMapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml
from markdown_it import MarkdownIt
from markdown_it.rules_block import StateBlock
from markdown_it.rules_core import StateCore
from markdown_it.token import Token

from ... import settings
from ...resources import PACKS, VENDOR, use_pack, use_visual
from ..plot.engines import (
    ALL_ENGINES,
    ENGINES_FOR,
    EngineUnsupported,
    function_plot_options,
    jsxgraph_config,
    pgfplots_code,
    pgfplots_packages,
    plotly_figure,
    text_summary,
    vega_lite_spec,
)
from ..plot.expr import ExprError, parse_expr, to_text
from ..plot.spec import PlotError, PlotSpec, parse_plot
from ..plot.svg import esc, render_svg
from . import external
from . import maps as map_support
from . import media as media_support
from . import video as video_support

#: Fence names -> canonical name.
FENCE_NAMES: dict[str, str] = {
    "plot": "plot",
    "vega-lite": "vega-lite",
    "vegalite": "vega-lite",
    "plotly": "plotly",
    "function-plot": "function-plot",
    "functionplot": "function-plot",
    "jsxgraph": "jsxgraph",
    "mermaid": "mermaid",
    "tikz": "tikz",
    "asy": "asy",
    "asymptote": "asy",
    "model": "model",
    "map": "map",
    "video": "video",
    "audio": "audio",
    "tab": "tab",
    "alphatex": "alphatex",
}
KINDS = {"plot": "plot", "model": "model", "map": "map", "video": "video"}  # others: diagram
NATIVE_ENGINE = {
    "vega-lite": "vega-lite",
    "plotly": "plotly",
    "function-plot": "function-plot",
    "jsxgraph": "jsxgraph",
    "mermaid": "mermaid",
    "model": "o3dv",
}
ENGINE_PACKS = {
    "function-plot": ["function-plot"],
    "vega-lite": ["vega"],
    "plotly": ["plotly"],
    "jsxgraph": ["jsxgraph"],
    "mermaid": ["mermaid"],
    "o3dv": ["o3dv"],
    "leaflet": ["leaflet"],
}
LANG_OF = {
    "vega-lite": "json",
    "plotly": "json",
    "function-plot": "json",
    "jsxgraph": "json",
    "mermaid": "mermaid",
    "tikz": "latex",
    "asy": "text",
    "plot": "yaml",
    "model": "yaml",
    "map": "yaml",
    "video": "yaml",
}
MODEL_EXTENSIONS = {
    "stl",
    "obj",
    "ply",
    "3mf",
    "off",
    "glb",
    "gltf",
    "3ds",
    "fbx",
    "step",
    "stp",
    "iges",
    "igs",
    "brep",
    "brp",
    "3dm",
    "dae",
    "wrl",
    "amf",
    "bim",
    "ifc",
    "fcstd",
    "mtl",
    "bin",
    "png",
    "jpg",
    "jpeg",
    "gif",
    "webp",
}
MODEL_BUDGET = 40_000_000
_TRAILING_ATTR_RE = re.compile(r"\{([^{}]*)\}\s*$")
_COLOR_RE = re.compile(r"^#?([0-9a-fA-F]{6}|[0-9a-fA-F]{3})$")
_ID_RE = re.compile(r"^[A-Za-z_][\w\-:.]*$")
_NAME_LIST = re.compile(r"^[A-Za-z0-9._,\- ]+$")


class VisualError(ValueError):
    """A visual block that cannot be understood; the message says what to fix."""


@dataclass
class Visual:
    name: str  # canonical fence name
    kind: str  # plot | diagram | model
    source: str
    options: dict[str, str]
    caption: str = ""
    title: str = ""
    error: str = ""
    spec: PlotSpec | None = None
    data: Any = None  # parsed native specification
    svg: str = ""  # static picture (plots; TikZ/Asymptote when rendered)
    files: list[tuple[str, bytes]] = field(default_factory=list)
    poster: tuple[str, bytes] | None = None
    warnings: list[str] = field(default_factory=list)
    uid: str = ""
    libraries: list[str] = field(default_factory=list)
    packages: list[str] = field(default_factory=list)
    extra: dict[str, Any] = field(default_factory=dict)
    map_spec: map_support.MapSpec | None = None
    video_spec: video_support.VideoSpec | None = None
    media_spec: media_support.MediaSpec | None = None

    @property
    def label(self) -> str:
        return self.caption or self.title

    @property
    def lang(self) -> str:
        return LANG_OF.get(self.name, "text")


# --- info string ------------------------------------------------------------------------------


def _words(text: str) -> list[str]:
    try:
        return shlex.split(text)
    except ValueError:
        return text.split()


def parse_info(info: str) -> tuple[str, dict[str, str], list[str]]:
    """Split ``name key=value ... {#id .class key="value"}``.

    Returns the canonical fence name, the ``key=value`` options (from the info string and from the
    braces) and the ``#id`` / ``.class`` words of the braces.
    """
    stripped = info.strip()
    inside: list[str] = []
    m = _TRAILING_ATTR_RE.search(stripped)
    if m:
        inside = _words(m.group(1))
        if any(w.startswith(("#", ".")) or "=" in w for w in inside):
            stripped = stripped[: m.start()].strip()
        else:
            inside = []
    parts = _words(stripped)
    if not parts or parts[0].lower() not in FENCE_NAMES:
        return "", {}, []
    options: dict[str, str] = {}
    marks: list[str] = []
    for part in [*parts[1:], *inside]:
        if part.startswith(("#", ".")):
            marks.append(part)
        elif "=" in part:
            key, value = part.split("=", 1)
            options[key.strip().lower()] = value.strip()
    return FENCE_NAMES[parts[0].lower()], options, marks


# --- helpers ----------------------------------------------------------------------------------


def _load(source: str, what: str) -> Any:
    if len(source) > 2_000_000:
        raise VisualError(f"{what}: the block is larger than 2 MB")
    try:
        value = yaml.safe_load(source)
    except yaml.YAMLError as exc:
        mark = getattr(exc, "problem_mark", None)
        where = f" (line {mark.line + 1})" if mark is not None else ""
        problem = str(getattr(exc, "problem", "") or exc).splitlines()[0]
        raise VisualError(f"{what}: not valid JSON or YAML{where}: {problem}") from None
    if value is None:
        raise VisualError(f"{what}: the block is empty")
    return value


def _clean(value: Any) -> Any:
    """Make *value* JSON-safe (no NaN/Infinity, only plain types)."""
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    if isinstance(value, dict):
        return {str(k): _clean(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_clean(v) for v in value]
    if isinstance(value, (str, int, bool)) or value is None:
        return value
    return str(value)


def _walk(value: Any):
    yield value
    if isinstance(value, dict):
        for item in value.values():
            yield from _walk(item)
    elif isinstance(value, list):
        for item in value:
            yield from _walk(item)


def _confined(base_dir: Path | None, name: str, what: str) -> Path:
    base = (base_dir or Path.cwd()).resolve()
    path = (base / name).resolve()
    if not path.is_relative_to(base):
        raise VisualError(f"{what}: {name!r} is outside the document folder")
    if not path.is_file():
        raise VisualError(f"{what}: file {name!r} was not found")
    return path


def _inline_data_file(base_dir: Path | None, name: str, what: str) -> list[dict[str, Any]]:
    path = _confined(base_dir, name, what)
    if path.stat().st_size > 5_000_000:
        raise VisualError(f"{what}: {name!r} is larger than 5 MB")
    text = path.read_text(encoding="utf-8-sig")
    if path.suffix.lower() == ".json":
        data = json.loads(text)
        if not isinstance(data, list):
            raise VisualError(f"{what}: {name!r} must contain a JSON list of records")
        return data
    dialect = "\t" if path.suffix.lower() == ".tsv" else ","
    rows = []
    for row in csv.DictReader(io.StringIO(text), delimiter=dialect):
        item: dict[str, Any] = {}
        for key, value in row.items():
            if key is None:
                continue
            try:
                item[key.strip()] = float(value)
            except (TypeError, ValueError):
                item[key.strip()] = value
        rows.append(item)
    return rows


def _check_links(value: Any, what: str) -> None:
    for item in _walk(value):
        if isinstance(item, str) and re.match(r"^\s*(javascript|vbscript|data):", item, re.I):
            raise VisualError(f"{what}: links that run script are not allowed ({item[:30]!r})")


def _color_triplet(text: str, what: str) -> list[int]:
    m = _COLOR_RE.match(str(text).strip())
    if not m:
        raise VisualError(f"{what}: {text!r} is not a hex colour like #2563eb")
    digits = m.group(1)
    if len(digits) == 3:
        digits = "".join(c * 2 for c in digits)
    return [int(digits[i : i + 2], 16) for i in (0, 2, 4)]


# --- parsers ----------------------------------------------------------------------------------


class _Context:
    def __init__(self, env: MutableMapping[str, Any], base_dir: Path | None, trusted: bool):
        self.env, self.base_dir, self.trusted = env, base_dir, trusted
        self.root_dir = base_dir
        self.front: dict[str, Any] = {}


def _parse_plot(v: Visual, ctx: _Context) -> None:
    try:
        spec = parse_plot(v.source, v.options, ctx.base_dir)
    except PlotError as exc:
        raise VisualError(str(exc)) from None
    v.spec = spec
    v.caption = spec.caption
    v.title = spec.title
    v.svg = render_svg(spec, v.uid)


def _parse_vega_lite(v: Visual, ctx: _Context) -> None:
    spec = _load(v.source, "vega-lite")
    if not isinstance(spec, dict):
        raise VisualError("vega-lite: the specification must be an object with `mark` or `layer`")
    if not any(
        k in spec
        for k in ("mark", "layer", "hconcat", "vconcat", "concat", "facet", "repeat", "spec")
    ):
        raise VisualError("vega-lite: no `mark`, `layer`, `concat` or `facet` found")
    for item in _walk(spec):
        if isinstance(item, dict) and isinstance(item.get("url"), str):
            url = item["url"]
            if re.match(r"^[A-Za-z][A-Za-z0-9+.\-]*:|^//", url):
                if not ctx.trusted:
                    raise VisualError(
                        f"vega-lite: remote data {url!r} is blocked; put the numbers in "
                        "`data: {values: [...]}` or use a file next to the document"
                    )
                continue
            item["values"] = _inline_data_file(ctx.base_dir, url, "vega-lite")
            del item["url"]
            item.pop("format", None)
    _check_links(spec, "vega-lite")
    if "mark" in spec or "layer" in spec:  # fill the figure unless the author chose a size
        spec.setdefault("width", "container")
        spec.setdefault("autosize", {"type": "fit-x", "contains": "padding"})
    v.data = _clean(spec)
    v.title = str(spec.get("title", "") if isinstance(spec.get("title"), str) else "")


_PLOTLY_2D = {
    "scatter",
    "bar",
    "pie",
    "box",
    "violin",
    "histogram",
    "histogram2d",
    "histogram2dcontour",
    "heatmap",
    "contour",
    "image",
    "table",
    "indicator",
    "carpet",
    "contourcarpet",
    "scattercarpet",
    "splom",
    "parcoords",
}
_PLOTLY_3D = {"scatter3d", "surface", "mesh3d", "cone", "streamtube", "volume", "isosurface"}


def _parse_plotly(v: Visual, ctx: _Context) -> None:
    fig = _load(v.source, "plotly")
    if isinstance(fig, list):
        fig = {"data": fig}
    if not isinstance(fig, dict) or not isinstance(fig.get("data"), list) or not fig["data"]:
        raise VisualError(
            "plotly: write `data:` with at least one trace, e.g. data: [{x: [1, 2], y: [3, 4]}]"
        )
    types = {str(t.get("type", "scatter")) for t in fig["data"] if isinstance(t, dict)}
    three = types & _PLOTLY_3D
    other = types - _PLOTLY_3D - {"scatter"}
    if three and other:
        raise VisualError("plotly: 3D traces cannot be mixed with " + ", ".join(sorted(other)))
    unknown = types - _PLOTLY_2D - _PLOTLY_3D
    if unknown:
        raise VisualError(
            f"plotly: trace type {sorted(unknown)[0]!r} is not in the bundled plotly.js "
            "(2D charts and 3D scatter/surface/mesh are)"
        )
    _check_links(fig, "plotly")
    layout = dict(fig.get("layout") or {})
    layout.setdefault("paper_bgcolor", "rgba(0,0,0,0)")
    layout.setdefault("plot_bgcolor", "rgba(0,0,0,0)")
    config = {"displaylogo": False, "responsive": True, **(fig.get("config") or {})}
    v.data = _clean(
        {
            "figure": {"data": fig["data"], "layout": layout, "config": config},
            "pack": "plotly-gl3d" if three else "plotly",
        }
    )
    title = layout.get("title")
    v.title = (
        title
        if isinstance(title, str)
        else str((title or {}).get("text", ""))
        if isinstance(title, dict)
        else ""
    )


_FP_KEYS = {
    "data",
    "width",
    "height",
    "title",
    "grid",
    "xAxis",
    "yAxis",
    "disableZoom",
    "tip",
    "annotations",
}
_FP_DATUM = {
    "fn",
    "x",
    "y",
    "r",
    "fnType",
    "graphType",
    "range",
    "color",
    "nSamples",
    "skipTip",
    "closed",
    "derivative",
    "secants",
    "vector",
    "offset",
    "attr",
    "points",
    "text",
    "location",
}


def _fp_formula(text: Any, variables: tuple[str, ...], what: str) -> str:
    try:
        return to_text(parse_expr(str(text), variables), "js")
    except ExprError as exc:
        raise VisualError(f"function-plot {what}: {exc}") from None


def _parse_function_plot(v: Visual, ctx: _Context) -> None:
    opts = _load(v.source, "function-plot")
    if not isinstance(opts, dict) or not isinstance(opts.get("data"), list) or not opts["data"]:
        raise VisualError("function-plot: write `data: [{fn: x^2}]`")
    bad = set(opts) - _FP_KEYS
    if bad:
        raise VisualError(f"function-plot: unknown option {sorted(bad)[0]!r}")
    for index, item in enumerate(opts["data"]):
        if not isinstance(item, dict):
            raise VisualError(f"function-plot: data[{index}] must be an object like {{fn: x^2}}")
        bad = set(item) - _FP_DATUM
        if bad:
            raise VisualError(f"function-plot: data[{index}] has unknown key {sorted(bad)[0]!r}")
        kind = item.get("fnType", "linear")
        if kind == "implicit":
            item["fn"] = _fp_formula(item.get("fn"), ("x", "y"), "fn")
        elif kind == "parametric":
            item["x"] = _fp_formula(item.get("x"), ("t",), "x")
            item["y"] = _fp_formula(item.get("y"), ("t",), "y")
        elif kind == "polar":
            item["r"] = _fp_formula(item.get("r"), ("theta",), "r")
        elif kind in ("linear", None):
            item["fn"] = _fp_formula(item.get("fn"), ("x",), "fn")
            if isinstance(item.get("derivative"), dict) and "fn" in item["derivative"]:
                item["derivative"]["fn"] = _fp_formula(
                    item["derivative"]["fn"], ("x",), "derivative"
                )
        elif kind not in ("points", "vector", "text"):
            raise VisualError(f"function-plot: unknown fnType {kind!r}")
        if isinstance(item.get("attr"), dict):
            item["attr"] = {
                k: val
                for k, val in item["attr"].items()
                if k in ("stroke-dasharray", "stroke-width", "stroke", "opacity", "fill")
            }
    _check_links(opts, "function-plot")
    opts.setdefault("width", 640)
    opts.setdefault("height", 400)
    v.data = _clean(opts)
    v.title = str(opts.get("title", "")) if isinstance(opts.get("title"), str) else ""


_JXG_TYPES = {
    "point",
    "glider",
    "line",
    "segment",
    "ray",
    "arrow",
    "vector",
    "circle",
    "arc",
    "sector",
    "angle",
    "polygon",
    "regularpolygon",
    "intersection",
    "midpoint",
    "perpendicular",
    "parallel",
    "slider",
    "text",
    "functiongraph",
    "curve",
    "conic",
    "ellipse",
    "tangent",
    "normal",
    "bisector",
    "integral",
    "riemannsum",
    "grid",
    "axis",
    "tick",
    "ticks",
    "image",
    "reflection",
}
_JXG_SCALAR = (str, int, float, bool, type(None))


def _parse_jsxgraph(v: Visual, ctx: _Context) -> None:
    cfg = _load(v.source, "jsxgraph")
    if not isinstance(cfg, dict) or not isinstance(cfg.get("elements"), list):
        raise VisualError(
            "jsxgraph: write `boundingbox: [-5, 5, 5, -5]` and "
            "`elements: [{type: point, args: [1, 2]}]`"
        )
    bbox = cfg.get("boundingbox", [-8, 6, 8, -6])
    if not (
        isinstance(bbox, list) and len(bbox) == 4 and all(isinstance(n, (int, float)) for n in bbox)
    ):
        raise VisualError("jsxgraph: boundingbox must be four numbers [left, top, right, bottom]")
    names: set[str] = set()
    for index, el in enumerate(cfg["elements"]):
        if not isinstance(el, dict) or el.get("type") not in _JXG_TYPES:
            known = ", ".join(sorted(_JXG_TYPES))
            raise VisualError(
                f"jsxgraph: elements[{index}] needs `type:` from {known}"
                if isinstance(el, dict)
                else f"jsxgraph: elements[{index}] must be an object"
            )
        el.setdefault("args", [])
        el.setdefault("attrs", {})
        if not isinstance(el["args"], list) or not isinstance(el["attrs"], dict):
            raise VisualError(
                f"jsxgraph: elements[{index}] args must be a list and attrs an object"
            )
        bad = set(el) - {"type", "args", "attrs", "id"}
        if bad:
            raise VisualError(f"jsxgraph: elements[{index}] has unknown key {sorted(bad)[0]!r}")
        flat = [a for arg in el["args"] for a in (arg if isinstance(arg, list) else [arg])]
        for arg in flat:
            if not isinstance(arg, _JXG_SCALAR):
                raise VisualError(
                    f"jsxgraph: elements[{index}] args can hold numbers, text and [x, y] pairs only"
                )
            if isinstance(arg, str) and arg.startswith("@") and arg[1:] not in names:
                raise VisualError(
                    f"jsxgraph: elements[{index}] refers to {arg!r} before it is made"
                )
        if el["type"] in ("functiongraph", "curve"):  # strings here become formulas in the browser
            variables = ("t",) if el["type"] == "curve" else ("x",)
            for pos, arg in enumerate(el["args"]):
                if isinstance(arg, str) and not arg.startswith("@"):
                    el["args"][pos] = _fp_formula(arg, variables, "formula")
        for key, val in el["attrs"].items():
            if not isinstance(val, _JXG_SCALAR) and not (
                isinstance(val, list) and all(isinstance(x, _JXG_SCALAR) for x in val)
            ):
                raise VisualError(f"jsxgraph: attribute {key!r} must be text, a number or a list")
            if isinstance(val, str) and re.match(r"^\s*(function|\(|=>)|=>", val):
                raise VisualError(
                    f"jsxgraph: attribute {key!r} looks like code, which is not allowed"
                )
        if el.get("id") is not None:
            if not (isinstance(el["id"], str) and _ID_RE.match(el["id"])):
                raise VisualError(f"jsxgraph: elements[{index}] id must be a plain name")
            names.add(el["id"])
    _check_links(cfg, "jsxgraph")
    cfg["boundingbox"] = bbox
    cfg.setdefault("height", 360)
    v.data = _clean(cfg)


def _parse_mermaid(v: Visual, ctx: _Context) -> None:
    if not v.source.strip():
        raise VisualError("mermaid: the diagram is empty")
    if len(v.source) > 100_000:
        raise VisualError("mermaid: the diagram is larger than 100 KB")
    v.data = {"source": v.source}


def _list_option(v: Visual, key: str) -> list[str]:
    value = v.options.get(key, "")
    if not value:
        return []
    if not _NAME_LIST.match(value):
        raise VisualError(f"{key}: {value!r} is not a comma-separated list of names")
    return [p.strip() for p in value.split(",") if p.strip()]


def _external_wanted(ctx: _Context) -> bool:
    return bool((ctx.env.get("mm_settings") or {}).get("render_external"))


def _parse_tikz(v: Visual, ctx: _Context) -> None:
    source = v.source.strip()
    if not source:
        raise VisualError("tikz: the block is empty")
    if (
        r"\begin{tikzpicture}" not in source
        and r"\begin{axis}" not in source
        and not source.startswith(r"\tikz")
    ):
        raise VisualError(r"tikz: write a \begin{tikzpicture} ... \end{tikzpicture} (or an axis)")
    bad = external.tex_unsafe(source)
    if bad and not ctx.trusted:
        raise VisualError(
            f"tikz: {bad} reads files or starts programs; it is blocked unless the "
            "input is trusted (--allow-html)"
        )
    v.libraries = _list_option(v, "libraries")
    v.packages = _list_option(v, "packages")
    v.data = {"source": source}
    if _external_wanted(ctx) and external.tools_for("tikz"):
        try:
            v.svg = external.render_tikz(source, v.libraries, v.packages)
        except external.ExternalError as exc:
            v.warnings.append(f"tikz: {exc}")


def _parse_asy(v: Visual, ctx: _Context) -> None:
    source = v.source.strip()
    if not source:
        raise VisualError("asy: the block is empty")
    bad = external.asy_unsafe(source)
    if bad and not ctx.trusted:
        raise VisualError(
            f"asy: {bad} reads files or starts programs; it is blocked unless the "
            "input is trusted (--allow-html)"
        )
    v.data = {"source": source}
    if _external_wanted(ctx) and external.tools_for("asy"):
        try:
            v.svg = external.render_asy(source)
        except external.ExternalError as exc:
            v.warnings.append(f"asy: {exc}")


def _parse_model(v: Visual, ctx: _Context) -> None:
    raw = _load(v.source, "model")
    if isinstance(raw, str):
        raw = {"src": raw}
    if not isinstance(raw, dict):
        raise VisualError("model: write `src: path/to/model.stl`")
    raw = {
        **{k: val for k, val in v.options.items()},
        **{str(k).lower(): val for k, val in raw.items()},
    }
    unknown = set(raw) - {
        "src",
        "caption",
        "title",
        "height",
        "color",
        "background",
        "poster",
        "engine",
        "alt",
    }
    if unknown:
        raise VisualError(f"model: unknown property {sorted(unknown)[0]!r}")
    src = raw.get("src")
    names = src if isinstance(src, list) else [src]
    if not names or not all(isinstance(n, str) and n.strip() for n in names):
        raise VisualError(
            "model: `src:` needs a file name or a list (model first, then .mtl/.bin/textures)"
        )
    total = 0
    for name in names:
        path = _confined(ctx.base_dir, name, "model")
        ext = path.suffix.lower().lstrip(".")
        if ext not in MODEL_EXTENSIONS:
            raise VisualError(f"model: .{ext} is not a supported model format")
        total += path.stat().st_size
        if total > MODEL_BUDGET:
            raise VisualError("model: the files are larger than 40 MB together")
        v.files.append((path.name, path.read_bytes()))
    main_ext = Path(names[0]).suffix.lower().lstrip(".")
    if main_ext in {"mtl", "bin", "png", "jpg", "jpeg", "gif", "webp"}:
        raise VisualError("model: the first file must be the model itself (.stl, .obj, .glb, ...)")
    v.caption = str(raw.get("caption") or raw.get("title") or "")
    v.extra = {"height": int(raw.get("height", 420)), "alt": str(raw.get("alt", ""))}
    if raw.get("color"):
        v.extra["color"] = _color_triplet(raw["color"], "color")
    if raw.get("background"):
        v.extra["background"] = [*_color_triplet(raw["background"], "background"), 255]
    if raw.get("poster"):
        path = _confined(ctx.base_dir, str(raw["poster"]), "poster")
        if path.suffix.lower() not in (".png", ".jpg", ".jpeg", ".gif", ".webp"):
            raise VisualError("poster: use a .png, .jpg, .gif or .webp image")
        v.poster = (path.name, path.read_bytes())
    v.data = {"files": [n for n, _ in v.files]}


def _parse_map(v: Visual, ctx: _Context) -> None:
    raw = _load(v.source, "map")
    if isinstance(raw, dict):
        raw = {**v.options, **raw}
    block = raw.get("engine") if isinstance(raw, dict) else None
    if block is not None and not isinstance(block, str):
        raise map_support.MapError("map: engine must be a name")
    env = {**ctx.env, "front_matter": ctx.front}
    spec = map_support.parse_map(raw, ctx.base_dir, settings.engine(env, "map", block))
    v.map_spec = spec
    v.caption, v.poster = spec.caption, spec.poster
    v.extra["alt"] = spec.alt
    if not v.poster:
        v.svg = map_support.schematic(spec)
    v.data = spec.data


def _parse_video(v: Visual, ctx: _Context) -> None:
    raw = _load(v.source, "video")
    if isinstance(raw, dict):
        raw = {**v.options, **raw}
    env = {**ctx.env, "front_matter": ctx.front}
    if isinstance(raw, dict) and ("src" in raw or "sources" in raw):
        _parse_media(v, ctx, raw)
        return
    spec = video_support.parse_video(raw, settings.engine(env, "video"))
    v.video_spec = spec
    v.caption = spec.caption or v.caption
    v.title = spec.title


def _parse_media(v: Visual, ctx: _Context, raw: Any = None) -> None:
    if raw is None:
        raw = _load(v.source, v.name)
    if isinstance(raw, dict):
        raw = {**v.options, **raw}
    env = {**ctx.env, "front_matter": ctx.front}
    spec = media_support.parse_media(
        raw, v.name, ctx.base_dir, ctx.root_dir, settings.engine(env, v.name)
    )
    v.media_spec, v.caption, v.title = spec, spec.caption, spec.title


def _parse_score(v: Visual, ctx: _Context) -> None:
    if v.name == "alphatex":
        if not v.source.strip():
            raise media_support.MediaError("alphaTex notation is empty")
        raw, source = dict(v.options), v.source
    else:
        raw, source = _load(v.source, "tab"), ""
        if isinstance(raw, dict):
            raw = {**v.options, **raw}
    env = {**ctx.env, "front_matter": ctx.front}
    spec = media_support.parse_score(
        raw, ctx.base_dir, ctx.root_dir, source=source, engine=settings.engine(env, "tab")
    )
    v.media_spec, v.caption, v.title = spec, spec.caption, spec.title


HANDLERS = {
    "plot": _parse_plot,
    "vega-lite": _parse_vega_lite,
    "plotly": _parse_plotly,
    "function-plot": _parse_function_plot,
    "jsxgraph": _parse_jsxgraph,
    "mermaid": _parse_mermaid,
    "tikz": _parse_tikz,
    "asy": _parse_asy,
    "model": _parse_model,
    "map": _parse_map,
    "video": _parse_video,
    "audio": _parse_media,
    "tab": _parse_score,
    "alphatex": _parse_score,
}


# --- engine choice and HTML ---------------------------------------------------------------------


def _pack_ready(pack: str) -> bool:
    return (VENDOR / PACKS[pack].scripts[0]).is_file()


def _plot_payload(v: Visual, engine: str) -> dict[str, Any]:
    spec = v.spec
    assert spec is not None
    if engine == "function-plot":
        return {"options": function_plot_options(spec)}
    if engine == "jsxgraph":
        return {"config": jsxgraph_config(spec)}
    if engine == "vega-lite":
        return {"spec": vega_lite_spec(spec)}
    fig = plotly_figure(spec)
    return {"figure": fig, "pack": "plotly-gl3d" if spec.type == "surface" else "plotly"}


def choose_engine(
    v: Visual, env: MutableMapping[str, Any], line: int | None
) -> tuple[str, dict[str, Any]]:
    """``(engine, payload)`` for HTML; ``("", {})`` keeps the figure static."""
    block = v.options.get("engine") or (v.spec.engine if v.spec else "")
    if v.name == "map":
        assert v.map_spec is not None
        if v.map_spec.engine == "leaflet" and _pack_ready("leaflet"):
            return "leaflet", {"config": v.map_spec.data}
        return "", {}
    if block in ("static", "none", "off"):
        return "", {}
    if v.name == "plot":
        assert v.spec is not None
        wanted = settings.engine(env, "plot", block or None)
        candidates = ENGINES_FOR[v.spec.type]
        if wanted not in ("auto", "") and wanted not in ALL_ENGINES:
            settings.warn(
                env,
                "engine",
                f"unknown plot engine {wanted!r}; choose from {', '.join(ALL_ENGINES)} or auto",
                line,
            )
            wanted = "auto"
        order = candidates if wanted in ("auto", "") else [wanted]
        if wanted not in ("auto", "") and wanted not in candidates:
            settings.warn(
                env,
                "engine",
                f"engine {wanted!r} cannot draw {v.spec.type} plots (try {', '.join(candidates)})",
                line,
            )
            return "", {}
        for engine in order:
            if engine == "svg":
                return "", {}
            payload = None
            try:
                payload = _plot_payload(v, engine)
            except EngineUnsupported as exc:
                if wanted not in ("auto", ""):
                    settings.warn(env, "engine", f"{engine}: {exc}", line)
                continue
            need = [payload.get("pack", ENGINE_PACKS[engine][0])]
            if all(_pack_ready(p) for p in need):
                return engine, payload
            if wanted not in ("auto", ""):
                settings.warn(env, "engine", f"engine files for {engine} are not installed", line)
        return "", {}
    engine = NATIVE_ENGINE.get(v.name, "")
    if not engine:
        return "", {}
    if v.name == "model":
        wanted = settings.engine(env, "model", block or None)
        if wanted not in ("auto", "", "o3dv", "online3dviewer"):
            settings.warn(
                env,
                "engine",
                f"model engine {wanted!r} is not available; only Online3DViewer (o3dv) is",
                line,
            )
        payload = {
            "files": [{"name": n, "data": base64.b64encode(b).decode("ascii")} for n, b in v.files],
            **{k: v.extra[k] for k in ("height", "color", "background") if k in v.extra},
        }
    elif v.name == "mermaid":
        payload = {"source": v.source}
    elif v.name == "vega-lite":
        payload = {"spec": v.data}
    elif v.name == "plotly":
        payload = dict(v.data)
        if not _pack_ready(payload["pack"]):
            return "", {}
        return "plotly", payload
    elif v.name == "function-plot":
        payload = {"options": v.data}
    else:
        payload = {"config": v.data}
    if not all(_pack_ready(p) for p in ENGINE_PACKS[engine]):
        return "", {}
    return engine, payload


def _json_script(payload: dict[str, Any]) -> str:
    text = json.dumps(_clean(payload), ensure_ascii=True, allow_nan=False, separators=(",", ":"))
    text = text.replace("</", "<\\/").replace("<!--", "<\\!--")
    return f'<script type="application/json" class="mm-spec">{text}</script>'


def _source_listing(v: Visual) -> str:
    return (
        f'<pre class="mm-source"><code class="language-{html.escape(v.lang)}">'
        f"{html.escape(v.source.rstrip())}</code></pre>"
    )


def figure_attrs(self: Any, tok: Token, classes: list[str], extra: dict[str, str]) -> str:
    fig = Token("figure", "figure", 0)
    for key, value in tok.attrs.items():
        fig.attrs[key] = value
    for cls in classes:
        if cls not in str(fig.attrs.get("class", "")).split():
            fig.attrJoin("class", cls)
    for key, value in extra.items():
        fig.attrSet(key, value)
    return self.renderAttrs(fig)


def _video_html(self: Any, tok: Token, v: Visual, env: MutableMapping[str, Any]) -> str:
    """A YouTube video: a privacy-enhanced iframe, with a plain link as the static fallback."""
    spec = v.video_spec
    assert spec is not None
    use_visual(env)
    label = esc(spec.alt or spec.label)
    link = esc(video_support.watch_url(spec))
    where = f" from {video_support.clock(spec.start)}" if spec.start else ""
    classes = ["mm-visual", "mm-video"]
    fallback = (
        f'<p class="mm-video-card"><a href="{link}">&#9654; {label}</a><br>'
        f'<span class="mm-video-note">Watch on YouTube{where}</span></p>'
    )
    frame = after = ""
    if spec.engine == "iframe":
        classes.append("mm-video-embedded")
        frame = (
            '<div class="mm-video-frame">'
            f'<iframe src="{esc(video_support.embed_url(spec))}" title="{label}" '
            'loading="lazy" allowfullscreen '
            'allow="encrypted-media; picture-in-picture; web-share" '
            'referrerpolicy="strict-origin-when-cross-origin"></iframe></div>\n'
        )
        after = f'<p class="mm-video-link"><a href="{link}">Watch on YouTube{where}</a></p>\n'
    caption = f"<figcaption>{html.escape(v.caption)}</figcaption>\n" if v.caption else ""
    return (
        f"<figure{figure_attrs(self, tok, classes, {})}>\n"
        f'<div class="mm-fallback">{fallback}</div>\n{frame}{caption}{after}</figure>\n'
    )


def _media_html(self: Any, tok: Token, v: Visual, env: MutableMapping[str, Any]) -> str:
    spec = v.media_spec
    assert spec is not None
    data = spec.data
    _assets(env).update(spec.assets)
    use_visual(env)
    env["mm_page"]["media"] = True
    label = esc(data.get("alt") or spec.title)
    poster = f'<img src="{data["poster"]}" alt="{label}">' if data.get("poster") else ""
    caption = f"<figcaption>{esc(v.caption)}</figcaption>" if v.caption else ""
    if spec.kind == "tab":
        active = data["engine"] in {"auto", "alphatab"}
        if active:
            use_pack(env, "alphatab")
            offline = env["mm_page"].setdefault("score", {"files": {}, "synth": False})
            if "source" not in data and "src" in data:
                offline["files"][data["src"]] = base64.b64encode(spec.assets[data["src"]]).decode(
                    "ascii"
                )
            offline["synth"] |= data["playback"] == "synth"
        fallback = poster
        if not poster and "source" in data:
            fallback = "<pre><code>" + html.escape(data["source"]) + "</code></pre>"
        if "src" in data:
            fallback += f'<p><a href="{data["src"]}">Download {esc(spec.title)}</a></p>'
        attrs = figure_attrs(
            self, tok, ["mm-visual", "mm-tab"], {"data-mm-score": "true"} if active else {}
        )
        return (
            f'<figure{attrs}>\n<div class="mm-score-fallback">{fallback}</div>\n'
            f'<div class="mm-score-host" aria-label="{label}"></div>\n'
            f"{_json_script(data)}{caption}</figure>\n"
        )
    attrs = figure_attrs(self, tok, ["mm-visual", "mm-media", f"mm-{spec.kind}"], {})
    link = data["sources"][0]["src"]
    fallback = f'<p class="mm-media-link"><a href="{link}">{esc(spec.title)}</a></p>'
    element = ""
    if data["engine"] != "link":
        if data["engine"] in {"auto", "videojs"}:
            use_pack(env, "videojs")
        props = (
            f' controls preload="{data["preload"]}" aria-label="{label}"'
            + (" muted" if data["muted"] else "")
            + (" loop" if data["loop"] and "end" not in data else "")
        )
        if spec.kind == "video":
            props += " playsinline"
            if data.get("poster"):
                props += f' poster="{data["poster"]}"'
        sources = "".join(f'<source src="{s["src"]}" type="{s["type"]}">' for s in data["sources"])
        tracks = "".join(
            f'<track src="{t["src"]}" kind="{t["kind"]}" srclang="{esc(t["lang"])}" '
            f'label="{esc(t["label"])}"' + (" default" if t["default"] else "") + ">"
            for t in data["text_tracks"]
        )
        element = f"<{spec.kind}{props}>{sources}{tracks}</{spec.kind}>"
    return (
        f"<figure{attrs}>\n{element}{_json_script(data)}"
        f'<div class="mm-media-print">{poster}</div>{fallback}{caption}</figure>\n'
    )


def render_html(
    self: Any, tokens: Sequence[Token], idx: int, options: Any, env: MutableMapping[str, Any]
) -> str:
    tok = tokens[idx]
    v: Visual = tok.meta["visual"]
    line = tok.map[0] + 1 if tok.map else None
    if v.error:
        return f'<pre class="mm-visual-error">{html.escape(f"{v.name} error: {v.error}")}</pre>\n'
    if v.media_spec is not None:
        return _media_html(self, tok, v, env)
    if v.name == "video":
        return _video_html(self, tok, v, env)
    engine, payload = choose_engine(v, env, line)
    for note in v.warnings:
        settings.warn(env, v.name, note, line)
    classes = ["mm-visual", f"mm-{v.name}", f"mm-{v.kind}"]
    extra: dict[str, str] = {}
    spec_tag = host = ""
    if engine:
        for pack in [payload["pack"]] if "pack" in payload else ENGINE_PACKS[engine]:
            use_pack(env, pack)
        extra["data-mm-engine"] = engine
        label = esc(v.extra.get("alt") or v.label or (v.spec.description if v.spec else v.name))
        role = "region" if engine == "leaflet" else "img"
        host = f'<div class="mm-host" role="{role}" aria-label="{label}"></div>'
        spec_tag = _json_script({"engine": engine, **payload})
    if v.name == "map":
        use_visual(env)
        assert v.map_spec is not None
        _assets(env).update(v.map_spec.assets)
        if v.poster:
            mime = "image/" + {"jpg": "jpeg"}.get(
                Path(v.poster[0]).suffix[1:].lower(), Path(v.poster[0]).suffix[1:].lower()
            )
            data = base64.b64encode(v.poster[1]).decode("ascii")
            fallback = (
                f'<img src="data:{mime};base64,{data}" alt="{esc(v.map_spec.alt or v.label)}">'
            )
        else:
            fallback = v.svg
        details = html.escape(map_support.summary(v.map_spec))
        fallback += f'<pre class="mm-map-summary">{details}</pre>'
        if v.map_spec.engine == "google-embed":
            key = (env.get("mm_settings") or {}).get("google_maps_api_key")
            if key is None:
                key = os.environ.get("MATHMARK_GOOGLE_MAPS_API_KEY")
            if key:
                classes.append("mm-google-map")
                url = esc(map_support.google_url(v.map_spec, str(key)))
                title = esc(v.map_spec.alt or v.label or "Map")
                host = (
                    f'<iframe class="mm-map-embed" title="{title}" '
                    f'width="100%" height="{v.map_spec.data["height"]}" style="border:0" '
                    'loading="lazy" allowfullscreen '
                    'referrerpolicy="strict-origin-when-cross-origin" '
                    f'src="{url}"></iframe>'
                )
            else:
                settings.warn(
                    env,
                    "map-key",
                    "Google Embed needs MATHMARK_GOOGLE_MAPS_API_KEY or the "
                    "google_maps_api_key Python argument; showing the map fallback",
                    line,
                )
        # The public location link contains no API key and stays available with either engine.
        caption_link = (
            f'<p class="mm-map-link"><a href="{esc(map_support.public_url(v.map_spec))}">'
            "Open location in Google Maps</a></p>"
        )
    elif v.name == "plot" or v.svg:
        fallback = v.svg
    elif v.name == "model":
        if v.poster:
            mime = "image/" + {"jpg": "jpeg"}.get(
                v.poster[0].rsplit(".", 1)[-1].lower(), v.poster[0].rsplit(".", 1)[-1].lower()
            )
            data = base64.b64encode(v.poster[1]).decode("ascii")
            alt = esc(v.extra.get("alt") or v.caption or "3D model")
            fallback = f'<img src="data:{mime};base64,{data}" alt="{alt}" style="max-width:100%">'
        else:
            names = ", ".join(n for n, _ in v.files[:3])
            fallback = (
                f"<div>3D model <strong>{html.escape(names)}</strong><br>"
                '<span class="mm-model-note">Open this page with JavaScript enabled to turn '
                "and zoom the model.</span></div>"
            )
    else:
        fallback = _source_listing(v)
    caption = f"<figcaption>{html.escape(v.caption)}</figcaption>\n" if v.caption else ""
    if v.name == "map":
        caption += caption_link
    return (
        f"<figure{figure_attrs(self, tok, classes, extra)}>\n"
        f'<div class="mm-fallback">{fallback}</div>\n{host}{spec_tag}\n{caption}</figure>\n'
    )


# --- other formats ------------------------------------------------------------------------------


def svg_for_file(svg: str) -> str:
    """The SVG as a stand-alone file: concrete colours instead of ``currentColor``/``Canvas``."""
    return (
        svg.replace("currentColor", "#222222")
        .replace('"Canvas"', '"#ffffff"')
        .replace('class="mm-plot-svg" ', 'class="mm-plot-svg" style="background:#ffffff" ')
    )


def asset_name(v: Visual, ext: str = "svg") -> str:
    digest = hashlib.sha1((v.source + v.name).encode()).hexdigest()[:10]
    return f"{v.name}-{digest}.{ext}"


def _assets(env: MutableMapping[str, Any]) -> dict[str, Any]:
    return env.setdefault("visual_assets", {})


def _tex(text: str) -> str:
    table = {
        "&": r"\&",
        "%": r"\%",
        "$": r"\$",
        "#": r"\#",
        "_": r"\_",
        "{": r"\{",
        "}": r"\}",
        "\\": r"\textbackslash{}",
        "~": r"\textasciitilde{}",
        "^": r"\textasciicircum{}",
    }
    return "".join(table.get(c, c) for c in text)


def _figure_tex(body: str, caption: str, ident: str | None) -> str:
    if not caption and not ident:
        return "\\begin{center}\n" + body + "\n\\end{center}"
    lines = ["\\begin{figure}[htbp]", "\\centering", body]
    if caption:
        lines.append(f"\\caption{{{_tex(caption)}}}")
    elif ident:
        lines.append("\\refstepcounter{figure}")
    if ident:
        lines.append(f"\\label{{{ident}}}")
    lines.append("\\end{figure}")
    return "\n".join(lines)


def render_other(fmt: str, tok: Token, env: MutableMapping[str, Any]) -> str:
    """Text for *fmt* (``plain``, ``markdown``, ``latex`` or ``typst``) without trailing newline."""
    v: Visual = tok.meta["visual"]
    ident = tok.attrGet("id")
    if fmt == "markdown":
        info = tok.info.strip()
        return f"{tok.markup}{info}\n{tok.content.rstrip(chr(10))}\n{tok.markup}"
    if v.error:
        message = " ".join(v.error.split())
        return {
            "plain": f"[{v.name} error: {message}]",
            "latex": f"% {v.name} error: {message}",
            "typst": f"// {v.name} error: {message}",
        }[fmt]
    label = v.label or v.name
    if fmt == "plain":
        lines = [f"[{'3D model' if v.name == 'model' else v.name}: {label}]"]
        if v.media_spec is not None:
            _assets(env).update(v.media_spec.assets)
            lines += media_support.summary(v.media_spec).splitlines()[1:]
        elif v.map_spec is not None:
            lines += map_support.summary(v.map_spec).splitlines()
        elif v.video_spec is not None:
            lines += ["  " + ln for ln in video_support.summary(v.video_spec).splitlines()[1:]]
        elif v.spec is not None:
            lines += ["  " + ln for ln in text_summary(v.spec)]
        elif v.name in ("mermaid", "tikz", "asy"):
            lines += ["  " + ln for ln in v.source.strip().splitlines()]
        elif v.name == "model":
            lines.append("  " + ", ".join(n for n, _ in v.files))
        return "\n".join(lines)
    if fmt == "latex":
        return _latex(v, ident, env)
    return _typst(v, ident, env)


def _latex(v: Visual, ident: str | None, env: MutableMapping[str, Any]) -> str:
    if v.media_spec is not None:
        spec = v.media_spec
        _assets(env).update(spec.assets)
        data = spec.data
        lines = []
        if data.get("poster"):
            lines.append(f"\\includegraphics[width=0.8\\linewidth]{{{data['poster']}}}")
        link = data.get("src") if spec.kind == "tab" else data["sources"][0]["src"]
        if link:
            lines.append(f"\\href{{{link}}}{{{_tex(spec.title)}}}")
        if spec.kind == "tab" and data.get("source") and not data.get("poster"):
            # A literal listing, with no user-controlled TeX commands.
            lines.append(
                "\\begin{verbatim}\n"
                + data["source"].replace("\\end{verbatim}", "[end verbatim]").strip()
                + "\n\\end{verbatim}"
            )
        if not lines:
            lines.append(_tex(spec.title))
        return _figure_tex("\n".join(lines), v.caption, ident)
    if v.video_spec is not None:
        spec = v.video_spec
        url = video_support.watch_url(spec)  # only [A-Za-z0-9_-], digits and URL punctuation
        lines = [
            f"\\href{{{url}}}{{\\textbf{{Video:}} {_tex(spec.label)}}}",
            f"\\small\\url{{{url}}}",
        ]
        if spec.start or spec.end:
            lines.append("\\small " + _tex(video_support.summary(spec).splitlines()[-1]))
        body = "\\begin{minipage}{0.9\\linewidth}\\centering\n" + "\\par\n".join(lines)
        return _figure_tex(body + "\n\\end{minipage}", v.caption, ident)
    if v.map_spec is not None:
        if v.poster:
            digest = hashlib.sha1(v.poster[1]).hexdigest()[:10]
            name = f"map-{digest}{Path(v.poster[0]).suffix.lower()}"
            _assets(env)[name] = v.poster[1]
            body = f"\\includegraphics[width=0.8\\linewidth]{{{name}}}"
        else:
            lines = [_tex(line) for line in map_support.summary(v.map_spec).splitlines()]
            body = "\\begin{minipage}{0.9\\linewidth}\\raggedright\n"
            body += "\\par\n".join(lines) + "\n\\end{minipage}"
        return _figure_tex(body, v.caption, ident)
    if v.spec is not None:
        return _figure_tex(pgfplots_code(v.spec), v.caption, ident)
    if v.name == "tikz":
        return _figure_tex(v.source.strip(), v.caption, ident)
    if v.name == "asy":
        return _figure_tex("\\begin{asy}\n" + v.source.strip() + "\n\\end{asy}", v.caption, ident)
    if v.name == "model" and v.poster:
        name = f"model-{hashlib.sha1(v.poster[1]).hexdigest()[:10]}{Path(v.poster[0]).suffix}"
        _assets(env)[name] = v.poster[1]
        return _figure_tex(f"\\includegraphics[width=0.8\\linewidth]{{{name}}}", v.caption, ident)
    note = (
        f"3D model: {', '.join(n for n, _ in v.files)}"
        if v.name == "model"
        else f"{v.name} diagram"
    )
    body = (
        "\\begin{verbatim}\n"
        + (v.source.strip() if v.name != "model" else note)
        + "\n\\end{verbatim}"
    )
    return _figure_tex(body, v.caption, ident)


def _typst(v: Visual, ident: str | None, env: MutableMapping[str, Any]) -> str:
    cap = f", caption: [{_typst_text(v.caption)}]" if v.caption else ""
    tag = f" <{ident}>" if ident and re.fullmatch(r"[\w.:-]+", ident) else ""
    if v.media_spec is not None:
        spec = v.media_spec
        _assets(env).update(spec.assets)
        data = spec.data
        body = ""
        if data.get("poster"):
            body += f'#image("{data["poster"]}", width: 85%)\n'
        link = data.get("src") if spec.kind == "tab" else data["sources"][0]["src"]
        if link:
            body += f'#link("{link}")[{_typst_text(spec.title)}]'
        elif spec.kind == "tab":
            literal = json.dumps(data.get("source", spec.title), ensure_ascii=False)
            body += f"#raw({literal}, block: true)"
        return f"#figure([{body}]{cap}){tag}"
    if v.video_spec is not None:
        link = video_support.watch_url(v.video_spec)
        label = _typst_text(f"Video: {v.video_spec.label}")
        return f'#figure([#link("{link}")[{label}]]{cap}){tag}'
    svg = svg_for_file(v.svg) if v.svg else ""
    if svg:
        name = asset_name(v)
        _assets(env)[name] = svg
        return f'#figure(image("{name}", width: 85%){cap}){tag}'
    if v.name in ("model", "map") and v.poster:
        name = f"{v.name}-{hashlib.sha1(v.poster[1]).hexdigest()[:10]}{Path(v.poster[0]).suffix}"
        _assets(env)[name] = v.poster[1]
        return f'#figure(image("{name}", width: 80%){cap}){tag}'
    body = (
        map_support.summary(v.map_spec)
        if v.map_spec
        else v.source.strip()
        if v.name != "model"
        else "3D model: " + ", ".join(n for n, _ in v.files)
    )
    fence = "```"
    while fence in body:
        fence += "`"
    lang = v.lang if v.name != "model" else ""
    return f"#figure([{fence}{lang}\n{body}\n{fence}]{cap}){tag}"


def _typst_text(text: str) -> str:
    return "".join("\\" + c if c in "\\#$*_`@<>~[]" else c for c in text)


def latex_packages(tokens: Sequence[Token]) -> list[str]:
    """``\\usepackage`` lines the LaTeX preamble needs for the visuals in *tokens*."""
    out: list[str] = []

    def add(*lines: str) -> None:
        for line in lines:
            if line not in out:
                out.append(line)

    for tok in tokens:
        if tok.type != "mm_visual":
            continue
        v: Visual = tok.meta["visual"]
        if v.error:
            continue
        if v.spec is not None:
            add(*pgfplots_packages(v.spec))
        elif v.name == "tikz":
            add(r"\usepackage{tikz}")
            if "axis" in v.source or "addplot" in v.source:
                add(r"\usepackage{pgfplots}", r"\pgfplotsset{compat=1.17}")
            for pkg in v.packages:
                add(rf"\usepackage{{{pkg}}}")
            if v.libraries:
                add(rf"\usetikzlibrary{{{','.join(v.libraries)}}}")
        elif v.name == "asy":
            add(r"\usepackage{asymptote}")
        elif (v.name in ("model", "map") and v.poster) or (
            v.media_spec and v.media_spec.data.get("poster")
        ):
            add(r"\usepackage{graphicx}")
    return out


# --- plugin -----------------------------------------------------------------------------------


def _media_shorthand(state: StateBlock, start: int, end: int, silent: bool) -> bool:
    """Typed standalone image references become fences without shifting source lines."""
    if state.sCount[start] - state.blkIndent >= 4:
        return False
    line = state.src[state.bMarks[start] + state.tShift[start] : state.eMarks[start]]
    match = re.fullmatch(r"!\[([^\]]*)\]\(([^)]+)\)\{([^{}]+)\}\s*", line)
    if not match:
        return False
    parts = _words(match[3])
    kind = next((part[3:] for part in parts if part.startswith("as=")), "")
    if kind not in {"tab", "audio", "video"}:
        return False
    if silent:
        return True
    attrs = " ".join(shlex.quote(part) for part in parts if not part.startswith("as="))
    token = state.push("fence", "code", 0)
    token.info = f"{kind} {{{attrs}}}" if attrs else kind
    token.content = yaml.safe_dump(
        {"src": match[2].strip().strip("<>"), "caption": match[1]},
        allow_unicode=True,
        sort_keys=False,
    )
    token.markup = "`" * 3
    token.block = True
    token.map = [start, start + 1]
    state.line = start + 1
    return True


def visual_plugin(
    md: MarkdownIt, *, base_dir: str | Path | None = None, trusted: bool = False
) -> None:
    """Register the visual fences (``plot``, ``mermaid``, ``vega-lite``, ... ``model``) on *md*.

    *trusted* lets TikZ and Asymptote sources use file and program commands, and lets Vega-Lite
    load remote data; leave it off for documents from other people.
    """
    fixed_base = Path(base_dir).resolve() if base_dir is not None else None

    def _promote(state: StateCore) -> None:
        env = state.env
        base = fixed_base or (Path(env["base_dir"]) if env.get("base_dir") else None)
        ctx = _Context(env, base, trusted)
        # The visual core rule runs before front-matter extraction on a composed parser.
        # Read only the settings needed for maps, without changing the shared environment.
        front = env.get("front_matter")
        ctx.front = front if isinstance(front, dict) else {}
        for item in state.tokens:
            if item.type == "front_matter":
                try:
                    front = yaml.safe_load(item.content)
                    ctx.front = front if isinstance(front, dict) else {}
                except yaml.YAMLError:
                    pass  # The front-matter plugin reports malformed YAML.
                break
        for token in state.tokens:
            if token.type != "fence":
                continue
            name, options, marks = parse_info(token.info)
            if not name:
                continue
            token.type = "mm_visual"
            token.tag = "figure"
            for part in marks:
                if part.startswith("#") and len(part) > 1:
                    token.attrSet("id", part[1:])
                elif part.startswith(".") and len(part) > 1:
                    token.attrJoin("class", part[1:])
            count = env["mm_visual_count"] = env.get("mm_visual_count", 0) + 1
            digest = hashlib.sha1(token.content.encode()).hexdigest()[:6]
            visual = Visual(
                name,
                KINDS.get(name, "diagram"),
                token.content,
                options,
                caption=options.get("caption", ""),
                uid=f"mmp{count}{digest}",
            )
            try:
                dirs = env.get("source_line_dirs", [])
                ctx.base_dir = (
                    dirs[token.map[0]] if token.map and token.map[0] < len(dirs) else base
                )
                HANDLERS[name](visual, ctx)
            except (
                VisualError,
                PlotError,
                ExprError,
                map_support.MapError,
                video_support.VideoError,
                media_support.MediaError,
            ) as exc:
                visual.error = str(exc)
            except OSError as exc:
                visual.error = f"cannot read a file: {exc}"
            except UnicodeError:
                visual.error = "the text file is not valid UTF-8"
            if not visual.caption:
                visual.caption = options.get("caption", "")
            token.meta["visual"] = visual

        # References may point forwards, but must name a playable local media figure.
        media = {
            t.attrGet("id"): t.meta["visual"]
            for t in state.tokens
            if t.type == "mm_visual" and t.attrGet("id")
        }
        for token in state.tokens:
            if token.type != "mm_visual":
                continue
            visual = token.meta["visual"]
            spec = visual.media_spec
            if not spec or spec.kind != "tab" or "media" not in spec.data:
                continue
            target = media.get(spec.data["media"])
            if (
                not target
                or target.error
                or not target.media_spec
                or target.media_spec.kind not in {"audio", "video"}
                or target.media_spec.data["engine"] == "link"
            ):
                visual.error = (
                    f"media reference #{spec.data['media']} needs a local audio/video block"
                )

    md.block.ruler.before(
        "paragraph",
        "mathmark_media_shorthand",
        _media_shorthand,
        {"alt": ["paragraph", "reference", "blockquote", "list"]},
    )
    md.core.ruler.after("block", "mathmark_visual", _promote)
    md.add_render_rule("mm_visual", render_html, fmt="html")
