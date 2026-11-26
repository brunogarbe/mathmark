"""The MathMark ``plot`` language: function curves, data series, charts and surfaces."""

from .engines import ALL_ENGINES, ENGINES_FOR, EngineUnsupported
from .expr import ExprError, compile_expr, parse_expr
from .spec import PLOT_TYPES, PlotError, PlotSpec, parse_plot
from .svg import render_svg

__all__ = [
    "ALL_ENGINES",
    "ENGINES_FOR",
    "PLOT_TYPES",
    "EngineUnsupported",
    "ExprError",
    "PlotError",
    "PlotSpec",
    "compile_expr",
    "parse_expr",
    "parse_plot",
    "render_svg",
]
