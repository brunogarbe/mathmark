"""Translate a `PlotSpec` into each backend's own language.

* function-plot options  (interactive curves)         -> `function_plot_options`
* Vega-Lite specification (charts, sampled curves)    -> `vega_lite_spec`
* Plotly figure           (charts, curves, surfaces)  -> `plotly_figure`
* JSXGraph construction   (function, parametric, polar) -> `jsxgraph_config`
* PGFPlots / pgf-pie code (LaTeX output)              -> `pgfplots_code`

Every translator either returns a plain JSON-compatible value or raises `EngineUnsupported`.
"""

from __future__ import annotations

import math
from typing import Any

from .expr import to_text
from .spec import (
    CURVE_TYPES,
    PlotSpec,
    curve_extent,
    sample_curve,
    surface_grid,
)

#: Engines that can draw each plot type, best first for interactive HTML.
ENGINES_FOR: dict[str, tuple[str, ...]] = {
    "function": ("function-plot", "jsxgraph", "plotly", "vega-lite", "svg"),
    "parametric": ("function-plot", "jsxgraph", "plotly", "vega-lite", "svg"),
    "polar": ("function-plot", "jsxgraph", "plotly", "vega-lite", "svg"),
    "implicit": ("function-plot", "svg"),
    "line": ("vega-lite", "plotly", "svg"),
    "scatter": ("vega-lite", "plotly", "svg"),
    "area": ("vega-lite", "plotly", "svg"),
    "bar": ("vega-lite", "plotly", "svg"),
    "pie": ("vega-lite", "plotly", "svg"),
    "surface": ("plotly", "svg"),
}
ALL_ENGINES = ("function-plot", "jsxgraph", "plotly", "vega-lite", "svg")


class EngineUnsupported(ValueError):
    """The engine cannot draw this plot; the message says why."""


def _clean(value: float) -> float | None:
    return value if isinstance(value, (int, float)) and math.isfinite(value) else None


def _groups(spec: PlotSpec):
    return [sample_curve(c, spec) for c in spec.curves]


# --- function-plot --------------------------------------------------------------------------------


def function_plot_options(spec: PlotSpec) -> dict[str, Any]:
    if not spec.is_curve:
        raise EngineUnsupported(
            "function-plot draws formulas only (function, parametric, polar, implicit)"
        )
    xr, yr = curve_extent(spec, _groups(spec))
    low, high = spec.domain or xr
    data: list[dict[str, Any]] = []
    for index, curve in enumerate(spec.curves):
        item: dict[str, Any] = {"color": spec.color(index, curve.color), "graphType": "polyline"}
        if curve.style != "solid":
            item["attr"] = {"stroke-dasharray": "7 5" if curve.style == "dashed" else "2 4"}
        if curve.kind == "function":
            item["fn"] = to_text(curve.nodes[0], "js")
        elif curve.kind == "parametric":
            item.update(
                fnType="parametric",
                x=to_text(curve.nodes[0], "js"),
                y=to_text(curve.nodes[1], "js"),
                range=[low, high],
            )
        elif curve.kind == "polar":
            item.update(fnType="polar", r=to_text(curve.nodes[0], "js"), range=[low, high])
        else:
            item.update(fnType="implicit", fn=to_text(curve.nodes[0], "js"))
            item.pop("graphType")
        data.append(item)
    x_domain = list(xr) if spec.type != "function" else [low, high]
    options: dict[str, Any] = {
        "width": spec.width,
        "height": spec.height,
        "grid": spec.grid,
        "xAxis": {"domain": x_domain, **({"label": spec.xlabel} if spec.xlabel else {})},
        "yAxis": {"domain": list(yr), **({"label": spec.ylabel} if spec.ylabel else {})},
        "data": data,
    }
    if spec.title:
        options["title"] = spec.title
    return options


# --- JSXGraph -------------------------------------------------------------------------------------


def jsxgraph_config(spec: PlotSpec) -> dict[str, Any]:
    if spec.type not in ("function", "parametric", "polar"):
        raise EngineUnsupported("JSXGraph draws function, parametric and polar curves here")
    xr, yr = curve_extent(spec, _groups(spec))
    low, high = spec.domain or xr
    elements = []
    for index, curve in enumerate(spec.curves):
        attrs: dict[str, Any] = {
            "strokeColor": spec.color(index, curve.color),
            "strokeWidth": 2.5,
            "name": curve.label,
            "withLabel": False,
        }
        if curve.style != "solid":
            attrs["dash"] = 2 if curve.style == "dashed" else 1
        if curve.kind == "function":
            args: list[Any] = [to_text(curve.nodes[0], "js"), low, high]
            kind = "functiongraph"
        elif curve.kind == "parametric":
            args = [to_text(curve.nodes[0], "js"), to_text(curve.nodes[1], "js"), low, high]
            kind = "curve"
        else:
            r = to_text(curve.nodes[0], "js", rename={"theta": "t"})
            args = [f"({r})*cos(t)", f"({r})*sin(t)", low, high]
            kind = "curve"
        elements.append({"type": kind, "args": args, "attrs": attrs})
    return {
        "boundingbox": [xr[0], yr[1], xr[1], yr[0]],
        "axis": True,
        "grid": spec.grid,
        "height": spec.height,
        "elements": elements,
    }


# --- Plotly ---------------------------------------------------------------------------------------


def plotly_figure(spec: PlotSpec) -> dict[str, Any]:
    if spec.type == "implicit":
        raise EngineUnsupported(
            "Plotly cannot draw implicit curves here (use function-plot or svg)"
        )
    data: list[dict[str, Any]] = []
    layout: dict[str, Any] = {
        "title": {"text": spec.title} if spec.title else None,
        "height": spec.height,
        "margin": {"l": 56, "r": 20, "t": 44 if spec.title else 16, "b": 50},
        "paper_bgcolor": "rgba(0,0,0,0)",
        "plot_bgcolor": "rgba(0,0,0,0)",
        "xaxis": {"title": spec.xlabel or None, "showgrid": spec.grid, "type": spec.xscale},
        "yaxis": {"title": spec.ylabel or None, "showgrid": spec.grid, "type": spec.yscale},
        "colorway": spec.colors or None,
    }
    if spec.is_curve:
        xr, yr = curve_extent(spec, _groups(spec))
        for index, curve in enumerate(spec.curves):
            xs: list[float | None] = []
            ys: list[float | None] = []
            for line in sample_curve(curve, spec):
                xs.extend([*(p[0] for p in line if p), None])
                ys.extend([*(p[1] for p in line if p), None])
            data.append(
                {
                    "type": "scatter",
                    "mode": "lines",
                    "x": xs,
                    "y": ys,
                    "name": curve.label or f"curve {index + 1}",
                    "showlegend": bool(curve.label),
                    "line": {
                        "color": spec.color(index, curve.color),
                        "dash": {"solid": "solid", "dashed": "dash", "dotted": "dot"}[curve.style],
                    },
                }
            )
        layout["xaxis"]["range"] = list(xr)
        layout["yaxis"]["range"] = list(yr)
        if spec.type != "function":
            layout["yaxis"]["scaleanchor"] = "x"
    elif spec.type == "pie":
        data.append(
            {
                "type": "pie",
                "labels": [label for label, _ in spec.slices],
                "values": [v for _, v in spec.slices],
                "hole": 0.5 if spec.donut else 0,
                "marker": {"colors": [spec.color(i) for i in range(len(spec.slices))]},
                "sort": False,
            }
        )
        layout.pop("xaxis")
        layout.pop("yaxis")
    elif spec.type == "surface":
        xs, ys, z = surface_grid(spec)
        data.append(
            {
                "type": "surface",
                "x": xs,
                "y": ys,
                "z": [[_clean(v) for v in row] for row in z],
                "colorscale": "Viridis",
            }
        )
        layout.pop("xaxis")
        layout.pop("yaxis")
        layout["scene"] = {
            "xaxis": {"title": spec.xlabel or "x"},
            "yaxis": {"title": spec.ylabel or "y"},
            "zaxis": {"title": spec.zlabel or "z"},
        }
    else:
        for index, s in enumerate(spec.series):
            color = spec.color(index, s.color)
            ys = [_clean(v) for v in s.y]
            if spec.type == "bar":
                trace: dict[str, Any] = {"type": "bar", "marker": {"color": color}}
                if spec.horizontal:
                    trace.update(orientation="h", x=ys, y=list(spec.categories or []))
                else:
                    trace.update(x=list(spec.categories or []), y=ys)
            else:
                trace = {
                    "type": "scatter",
                    "mode": "markers" if spec.type == "scatter" else "lines+markers",
                    "x": s.x,
                    "y": ys,
                    "line": {"color": color},
                    "marker": {"color": color},
                }
                if spec.type == "area":
                    trace["fill"] = "tozeroy" if not spec.stacked else "tonexty"
                    trace["mode"] = "lines"
                if spec.type == "line" and spec.markers is False:
                    trace["mode"] = "lines"
            trace["name"] = s.label or f"series {index + 1}"
            trace["showlegend"] = bool(s.label)
            data.append(trace)
        if spec.type == "bar":
            layout["barmode"] = "stack" if spec.stacked else "group"
        if spec.range:
            layout["yaxis"]["range"] = list(spec.range)
    if spec.legend is not None:
        layout["showlegend"] = spec.legend
    return {
        "data": data,
        "layout": _drop_none(layout),
        "config": {"displaylogo": False, "responsive": True},
    }


def _drop_none(value: Any) -> Any:
    if isinstance(value, dict):
        return {k: _drop_none(v) for k, v in value.items() if v is not None}
    if isinstance(value, list):
        return [_drop_none(v) for v in value]
    return value


# --- Vega-Lite ------------------------------------------------------------------------------------


def vega_lite_spec(spec: PlotSpec) -> dict[str, Any]:
    if spec.type in ("implicit", "surface"):
        raise EngineUnsupported(f"Vega-Lite cannot draw {spec.type} plots here")
    out: dict[str, Any] = {
        "$schema": "https://vega.github.io/schema/vega-lite/v6.json",
        "width": "container",
        "height": max(120, spec.height - 90),
        "autosize": {"type": "fit-x", "contains": "padding"},
    }
    if spec.title:
        out["title"] = spec.title
    values: list[dict[str, Any]] = []
    names: list[str] = []
    colors: list[str] = []

    def axis(title: str) -> dict[str, Any]:
        return {"title": title or None, "grid": spec.grid}

    if spec.is_curve:
        for index, curve in enumerate(spec.curves):
            name = curve.label or f"curve {index + 1}"
            names.append(name)
            colors.append(spec.color(index, curve.color))
            order = 0
            for seg, line in enumerate(sample_curve(curve, spec)):
                for x, y in (p for p in line if p):
                    values.append(
                        {"x": x, "y": y, "series": name, "seg": f"{index}-{seg}", "i": order}
                    )
                    order += 1
        xr, yr = curve_extent(spec, _groups(spec))
        out["data"] = {"values": values}
        out["mark"] = {"type": "line", "clip": True}
        out["encoding"] = {
            "x": {
                "field": "x",
                "type": "quantitative",
                "scale": {"domain": list(xr), "nice": False},
                "axis": axis(spec.xlabel),
            },
            "y": {
                "field": "y",
                "type": "quantitative",
                "scale": {"domain": list(yr), "nice": False},
                "axis": axis(spec.ylabel),
            },
            "detail": {"field": "seg"},
            "order": {"field": "i"},
            "color": {
                "field": "series",
                "type": "nominal",
                "scale": {"domain": names, "range": colors},
                "legend": None if len(names) < 2 and not spec.curves[0].label else {},
            },
        }
    elif spec.type == "pie":
        out["data"] = {"values": [{"label": a, "value": b} for a, b in spec.slices]}
        out["mark"] = {"type": "arc", "innerRadius": 70 if spec.donut else 0, "tooltip": True}
        out["encoding"] = {
            "theta": {"field": "value", "type": "quantitative", "stack": True},
            "color": {
                "field": "label",
                "type": "nominal",
                "sort": None,
                "scale": {
                    "domain": [a for a, _ in spec.slices],
                    "range": [spec.color(i) for i in range(len(spec.slices))],
                },
            },
        }
        out["width"] = "container"
        out["height"] = max(200, spec.height - 90)
    else:
        categorical = spec.categories is not None
        for index, s in enumerate(spec.series):
            name = s.label or f"series {index + 1}"
            names.append(name)
            colors.append(spec.color(index, s.color))
            for x, y in zip(spec.categories if categorical else s.x, s.y, strict=True):
                if math.isfinite(y):
                    values.append({"x": x, "y": y, "series": name})
        out["data"] = {"values": values}
        x_enc: dict[str, Any] = {
            "field": "x",
            "type": "nominal" if categorical else "quantitative",
            "axis": axis(spec.xlabel),
        }
        y_enc: dict[str, Any] = {"field": "y", "type": "quantitative", "axis": axis(spec.ylabel)}
        if categorical:
            x_enc["sort"] = None
            x_enc["axis"]["labelAngle"] = 0
        if spec.range:
            y_enc["scale"] = {"domain": list(spec.range)}
        encoding: dict[str, Any] = {
            "x": x_enc,
            "y": y_enc,
            "color": {
                "field": "series",
                "type": "nominal",
                "scale": {"domain": names, "range": colors},
                "legend": None if len(names) < 2 else {},
            },
        }
        if spec.type == "bar":
            out["mark"] = {"type": "bar", "tooltip": True}
            if len(names) > 1 and not spec.stacked:
                encoding["xOffset"] = {"field": "series"}
            y_enc["stack"] = True if spec.stacked else None
            if spec.horizontal:
                encoding["x"], encoding["y"] = {**y_enc, "stack": y_enc["stack"]}, x_enc
                if "xOffset" in encoding:
                    encoding["yOffset"] = encoding.pop("xOffset")
        elif spec.type == "scatter":
            out["mark"] = {"type": "point", "filled": True, "size": 60, "tooltip": True}
        elif spec.type == "area":
            out["mark"] = {"type": "area", "opacity": 0.4, "line": True, "tooltip": True}
            y_enc["stack"] = True if spec.stacked else None
        else:
            out["mark"] = {"type": "line", "point": spec.markers is not False, "tooltip": True}
        out["encoding"] = encoding
    return out


# --- PGFPlots -------------------------------------------------------------------------------------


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


def _tex_color(value: str) -> str:
    if value.startswith("#"):
        digits = value[1:]
        if len(digits) == 3:
            digits = "".join(c * 2 for c in digits)
        r, g, b = (int(digits[i : i + 2], 16) for i in (0, 2, 4))
        return f"{{rgb,255:red,{r};green,{g};blue,{b}}}"
    return value


def _num(v: float) -> str:
    return f"{v:.6g}"


def pgfplots_packages(spec: PlotSpec) -> list[str]:
    """Preamble lines for `pgfplots_code` (a pie needs plain TikZ only)."""
    if spec.type == "pie":
        return [r"\usepackage{tikz}"]
    return [r"\usepackage{pgfplots}", r"\pgfplotsset{compat=1.17}"]


def _pie_tikz(spec: PlotSpec) -> str:
    total = sum(v for _, v in spec.slices)
    outer, inner = 2.2, (1.2 if spec.donut else 0.0)
    lines = ["\\begin{tikzpicture}"]
    angle = 90.0
    for index, (label, value) in enumerate(spec.slices):
        color = _tex_color(spec.color(index))
        sweep = 360.0 * value / total
        if value > 0:
            a0, a1 = angle, angle - min(sweep, 359.99)
            if inner:
                lines.append(
                    f"\\path[fill={color}, draw=white] ({a0:.2f}:{inner}) "
                    f"arc[start angle={a0:.2f}, "
                    f"end angle={a1:.2f}, radius={inner}] -- ({a1:.2f}:{outer}) "
                    f"arc[start angle={a1:.2f}, "
                    f"end angle={a0:.2f}, radius={outer}] -- cycle;"
                )
            else:
                lines.append(
                    f"\\path[fill={color}, draw=white] (0,0) -- ({a0:.2f}:{outer}) arc[start angle="
                    f"{a0:.2f}, end angle={a1:.2f}, radius={outer}] -- cycle;"
                )
        angle -= sweep
        y = 1.8 - 0.5 * index
        lines.append(f"\\fill[fill={color}] (3.0,{y - 0.12:.2f}) rectangle ++(0.25,0.25);")
        lines.append(
            f"\\node[anchor=west] at (3.35,{y:.2f}) "
            f"{{{_tex(label)} ({value / total * 100:.0f}\\%)}};"
        )
    lines.append("\\end{tikzpicture}")
    return "\n".join(lines)


def pgfplots_code(spec: PlotSpec) -> str:
    """LaTeX source of a ``tikzpicture`` for *spec* (needs `pgfplots_packages`)."""
    if spec.type == "pie":
        return _pie_tikz(spec)
    opts = [
        "width=0.9\\linewidth",
        "height=" + f"{0.9 * 0.9 * spec.height / spec.width:.2f}\\linewidth",
    ]
    if spec.grid:
        opts.append("grid=major")
    if spec.title:
        opts.append(f"title={{{_tex(spec.title)}}}")
    if spec.xlabel:
        opts.append(f"xlabel={{{_tex(spec.xlabel)}}}")
    if spec.ylabel:
        opts.append(f"ylabel={{{_tex(spec.ylabel)}}}")
    body: list[str] = []
    if spec.type == "surface":
        s = spec.surface
        assert s is not None
        opts += [
            f"domain={_num(s.xdomain[0])}:{_num(s.xdomain[1])}",
            f"y domain={_num(s.ydomain[0])}:{_num(s.ydomain[1])}",
            "view={40}{30}",
            f"zlabel={{{_tex(spec.zlabel)}}}" if spec.zlabel else "colormap/viridis",
        ]
        expr = to_text(s.node, "pgf")
        body.append(f"\\addplot3[surf, samples={min(spec.samples, 30)}] {{{expr}}};")
    elif spec.is_curve:
        xr, yr = curve_extent(spec, _groups(spec))
        opts += [
            f"xmin={_num(xr[0])}",
            f"xmax={_num(xr[1])}",
            f"ymin={_num(yr[0])}",
            f"ymax={_num(yr[1])}",
            "axis lines=middle" if xr[0] < 0 < xr[1] else "axis lines=left",
        ]
        if spec.type != "function":
            opts.append("axis equal image")
        low, high = spec.domain or xr
        for index, curve in enumerate(spec.curves):
            style = [f"color={_tex_color(spec.color(index, curve.color))}", "no marks", "thick"]
            if curve.style != "solid":
                style.append(curve.style)
            if curve.kind == "function":
                style += [
                    f"domain={_num(low)}:{_num(high)}",
                    f"samples={spec.samples}",
                    "unbounded coords=jump",
                ]
                body.append(f"\\addplot[{', '.join(style)}] {{{to_text(curve.nodes[0], 'pgf')}}};")
            elif curve.kind == "parametric":
                rn = {"t": "x"}
                style += [f"domain={_num(low)}:{_num(high)}", f"samples={spec.samples}"]
                body.append(
                    f"\\addplot[{', '.join(style)}] ({{{to_text(curve.nodes[0], 'pgf', rn)}}}, "
                    f"{{{to_text(curve.nodes[1], 'pgf', rn)}}});"
                )
            elif curve.kind == "polar":
                r = to_text(curve.nodes[0], "pgf", {"theta": "x"})
                style += [f"domain={_num(low)}:{_num(high)}", f"samples={spec.samples}"]
                body.append(
                    f"\\addplot[{', '.join(style)}] ({{({r})*cos(deg(x))}}, {{({r})*sin(deg(x))}});"
                )
            else:
                for line in sample_curve(curve, spec):
                    coords = " ".join(f"({_num(a)},{_num(b)})" for a, b in line)
                    body.append(f"\\addplot[{', '.join(style)}] coordinates {{{coords}}};")
            if curve.label and spec.legend is not False:
                body.append(f"\\addlegendentry{{{_tex(curve.label)}}}")
    else:
        cats = spec.categories
        if cats:
            opts.append("symbolic x coords={" + ",".join(_tex(c) for c in cats) + "}")
            opts.append("xtick=data")
        if spec.type == "bar":
            opts.append("ybar" + (" stacked" if spec.stacked else ""))
            opts.append("bar width=" + ("0.6cm" if len(spec.series) < 2 else "0.3cm"))
            if spec.horizontal:
                opts[-2] = "xbar" + (" stacked" if spec.stacked else "")
        if spec.range:
            opts += [f"ymin={_num(spec.range[0])}", f"ymax={_num(spec.range[1])}"]
        for index, s in enumerate(spec.series):
            color = _tex_color(spec.color(index, s.color))
            style = [f"color={color}"]
            if spec.type == "bar":
                style.append(f"fill={color}")
            elif spec.type == "scatter":
                style += ["only marks"]
            elif spec.type == "area":
                style += [f"fill={color}", "fill opacity=0.25", "mark=none"]
            else:
                style += (
                    ["mark=*", "thick"] if spec.markers is not False else ["mark=none", "thick"]
                )
            pts = " ".join(
                f"({_tex(str(x)) if cats else _num(x)},{_num(y)})"
                for x, y in zip(cats or s.x, s.y, strict=True)
                if math.isfinite(y)
            )
            closed = " \\closedcycle" if spec.type == "area" else ""
            body.append(f"\\addplot[{', '.join(style)}] coordinates {{{pts}}}{closed};")
            if s.label and (len(spec.series) > 1 or spec.legend):
                body.append(f"\\addlegendentry{{{_tex(s.label)}}}")
    return (
        "\\begin{tikzpicture}\n\\begin{axis}[\n  "
        + ",\n  ".join(opts)
        + "\n]\n"
        + "\n".join(body)
        + "\n\\end{axis}\n\\end{tikzpicture}"
    )


def text_summary(spec: PlotSpec) -> list[str]:
    """Plain-text lines describing the plot (for the plain and text-only outputs)."""
    from .spec import formula_text  # local import: spec has no dependency on engines

    lines: list[str] = []
    if spec.type in CURVE_TYPES or spec.type == "surface":
        lines.append(formula_text(spec))
        if spec.domain and spec.type != "surface":
            lines.append(f"domain [{spec.domain[0]:g}, {spec.domain[1]:g}]")
    elif spec.type == "pie":
        total = sum(v for _, v in spec.slices)
        lines += [f"{label}: {v:g} ({v / total:.0%})" for label, v in spec.slices]
    else:
        for s in spec.series:
            head = f"{s.label}: " if s.label else ""
            pairs = ", ".join(
                f"{x if not isinstance(x, float) else f'{x:g}'}={y:g}"
                for x, y in zip(spec.categories or s.x, s.y, strict=True)
            )
            lines.append(head + pairs)
    return lines
