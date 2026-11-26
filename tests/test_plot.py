"""The `plot` language: formulas, specifications, the static SVG and the engine translations."""

from __future__ import annotations

import math
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from mathmark.plugins.plot import (
    ENGINES_FOR,
    EngineUnsupported,
    ExprError,
    PlotError,
    compile_expr,
    parse_plot,
    render_svg,
)
from mathmark.plugins.plot.engines import (
    function_plot_options,
    jsxgraph_config,
    pgfplots_code,
    plotly_figure,
    text_summary,
    vega_lite_spec,
)
from mathmark.plugins.plot.expr import parse_expr, strip_lhs, to_text
from mathmark.plugins.plot.spec import sample_curve

# --- formulas -----------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "text, x, expected",
    [
        ("x^2", 3, 9),
        ("2x", 2, 4),
        ("2(x+1)", 2, 6),
        ("x sin(x)", math.pi / 2, math.pi / 2),
        ("sin(2x)", math.pi / 4, 1),
        ("-x^2", 3, -9),
        ("2^-x", 1, 0.5),
        ("(x+1)(x-1)", 3, 8),
        ("|x|", -4, 4),
        ("e^0", 0, 1),
        ("2pi", 0, 2 * math.pi),
        ("x²", 3, 9),
        ("x ** 2", 3, 9),
        ("ln(e)", 0, 1),
        ("log(100)", 0, 2),
        ("sqrt(16)", 0, 4),
        ("1/2x", 4, 2),
        ("max(x, 2)", 5, 5),
    ],
)
def test_expression_values(text, x, expected):
    assert compile_expr(text, ("x",))(x) == pytest.approx(expected)


def test_division_by_zero_and_domain_errors_are_not_exceptions():
    f = compile_expr("1/x", ("x",))
    assert math.isinf(f(0))
    assert math.isnan(compile_expr("sqrt(x)", ("x",))(-1))
    assert math.isnan(compile_expr("ln(x)", ("x",))(-1))


@pytest.mark.parametrize(
    "text",
    [
        "",
        "x +",
        "(x",
        "x )",
        "foo(x)",
        "sin x",
        "__import__('os')",
        "x.real",
        "x; y",
        "1 2",
        "sin()",
    ],
)
def test_bad_formulas_raise_expr_error(text):
    with pytest.raises(ExprError):
        compile_expr(text, ("x",))


def test_formulas_are_never_evaluated_as_code(tmp_path):
    marker = tmp_path / "pwned"
    with pytest.raises(ExprError):
        compile_expr(f"__import__('pathlib').Path({str(marker)!r}).touch()", ("x",))
    assert not marker.exists()


def test_unknown_variable_names_the_known_ones():
    with pytest.raises(ExprError, match="unknown name 'z'.*x"):
        compile_expr("z + 1", ("x",))


def test_strip_lhs():
    assert strip_lhs("y = x^2") == "x^2"
    assert strip_lhs("f(x) = x^2") == "x^2"
    assert strip_lhs("x^2") == "x^2"


def test_printing_for_each_backend():
    node = parse_expr("2x sin(x) + ln(x)", ("x",))
    assert to_text(node, "js") == "2*x*sin(x)+log(x)"
    assert "deg(x)" in to_text(parse_expr("sin(x)", ("x",)), "pgf")
    assert to_text(parse_expr("x^2 + 1", ("x",))) == "x^2 + 1"
    assert to_text(parse_expr("(x+1)^2", ("x",)), "js") == "(x+1)^2"
    assert to_text(parse_expr("-(x+1)", ("x",)), "js") == "-(x+1)"


# --- the specification ----------------------------------------------------------------------------

PARABOLA = "type: function\nexpression: x^2\ndomain: [-3, 3]\ncaption: A quadratic function"


def test_the_function_example_parses():
    spec = parse_plot(PARABOLA)
    assert spec.type == "function" and spec.domain == (-3.0, 3.0)
    assert spec.caption == "A quadratic function"
    assert len(spec.curves) == 1 and spec.curves[0].sources == ["x^2"]


def test_the_pie_example_parses():
    spec = parse_plot("type: pie\ndata: {Apples: 30, Pears: 20}\ncaption: A pie chart")
    assert spec.slices == [("Apples", 30.0), ("Pears", 20.0)]


def test_expression_alone_means_function_and_domain_may_use_constants():
    spec = parse_plot("expression: sin(x)\ndomain: [-2pi, 2pi]")
    assert spec.type == "function"
    assert spec.domain == (pytest.approx(-2 * math.pi), pytest.approx(2 * math.pi))


def test_several_curves_with_labels_and_styles():
    spec = parse_plot(
        "type: function\nexpressions:\n"
        "  - {expression: sin(x), label: sine, color: red}\n"
        "  - {expression: 'y = cos(x)', style: dashed}\n"
    )
    assert [c.label for c in spec.curves] == ["sine", ""]
    assert spec.curves[1].style == "dashed" and spec.curves[0].color == "red"
    assert spec.curves[1].sources == ["y = cos(x)"]


def test_parametric_polar_and_implicit():
    para = parse_plot("type: parametric\nx: cos(t)\ny: sin(t)")
    assert para.domain == (0.0, math.tau)
    polar = parse_plot("type: polar\nexpression: 1 + cos(theta)")
    assert polar.curves[0].kind == "polar"
    implicit = parse_plot("type: implicit\nexpression: x^2 + y^2 = 1\ndomain: [-2, 2]")
    lines = sample_curve(implicit.curves[0], implicit)
    points = [p for line in lines for p in line]
    assert points and all(abs(math.hypot(*p) - 1) < 0.03 for p in points)


def test_series_forms_agree():
    forms = [
        "data: [[1, 2], [2, 4], [3, 6]]",
        "data: [{x: 1, y: 2}, {x: 2, y: 4}, {x: 3, y: 6}]",
        "data: {x: [1, 2, 3], y: [2, 4, 6]}",
        "x: [1, 2, 3]\ny: [2, 4, 6]",
    ]
    for body in forms:
        spec = parse_plot("type: line\n" + body)
        assert spec.series[0].x == [1.0, 2.0, 3.0] and spec.series[0].y == [2.0, 4.0, 6.0], body


def test_categorical_bars_with_several_series():
    spec = parse_plot(
        "type: bar\nseries:\n"
        "  - {name: a, data: {Q1: 1, Q2: 2}}\n  - {name: b, data: {Q2: 5, Q3: 6}}\n"
    )
    assert spec.categories == ["Q1", "Q2", "Q3"]
    assert math.isnan(spec.series[1].y[0]) and spec.series[1].y[1] == 5.0


def test_csv_file_is_read_from_the_document_folder(tmp_path):
    (tmp_path / "d.csv").write_text("q,a,b\nQ1,1,2\nQ2,3,4\n", encoding="utf-8")
    spec = parse_plot("type: bar\nfile: d.csv\nx: q\ny: [a, b]", base_dir=tmp_path)
    assert spec.categories == ["Q1", "Q2"]
    assert [s.label for s in spec.series] == ["a", "b"] and spec.series[1].y == [2.0, 4.0]
    with pytest.raises(PlotError, match="not found"):
        parse_plot("type: line\nfile: nope.csv", base_dir=tmp_path)


def test_surface_defaults_and_domain_forms():
    spec = parse_plot("type: surface\nexpression: x*y\ndomain: [[-1, 1], [0, 2]]")
    assert spec.surface.xdomain == (-1.0, 1.0) and spec.surface.ydomain == (0.0, 2.0)
    spec = parse_plot("type: surface\nexpression: x+y")
    assert spec.surface.xdomain == (-3.0, 3.0)


@pytest.mark.parametrize(
    "body, message",
    [
        ("type: blob", "type: 'blob'"),
        ("type: function", "need `expression:`"),
        ("type: function\nexpression: x^2\nfoo: 1", "unknown property 'foo'"),
        ("type: function\nexpression: x^2\ndomain: [3, -3]", "must be smaller"),
        ("type: function\nexpression: x^2\ndomain: 3", "expected two numbers"),
        ("type: function\nexpression: x +", "function"),
        ("type: function\nexpression: x\ncolor: 'red; x'", "not a colour"),
        ("type: pie\ndata: {a: -1}", "negative"),
        ("type: pie\ndata: {a: 0}", "more than zero"),
        ("type: pie", "need `data:"),
        ("type: line", "need `data:"),
        ("type: line\ndata: []", "empty"),
        ("type: bar\ndata: {a: x}", "bar data"),
        ("type: function\nexpression: x\nwidth: 5", "between 200 and 1600"),
        ("type: function\nexpression: x\ngrid: maybe", "true or false"),
        ("just text", "name: value"),
        ("type: function\nexpression: |x|", "Quote formulas"),
        ("type: surface\nexpression: x\ndomain: [[1, 1], [0, 1]]", "must be smaller"),
        ("type: parametric\nx: t", "parametric plots need"),
    ],
)
def test_errors_say_what_to_fix(body, message):
    with pytest.raises(PlotError, match=message):
        parse_plot(body)


def test_info_options_are_merged_and_the_block_wins():
    spec = parse_plot(
        "type: function\nexpression: x\ntitle: In block", {"title": "In info", "grid": "false"}
    )
    assert spec.title == "In block" and spec.grid is False


# --- static SVG ---------------------------------------------------------------------------------

BODIES = {
    "function": PARABOLA,
    "parametric": "type: parametric\nx: cos(t)\ny: sin(t)",
    "polar": "type: polar\nexpression: 2 sin(3 theta)",
    "implicit": "type: implicit\nexpression: x^2 + y^2 = 1\ndomain: [-2, 2]",
    "line": "type: line\ndata: {a: 1, b: 3, c: 2}\ntitle: L\nxlabel: x\nylabel: y",
    "scatter": "type: scatter\ndata: [[1, 2], [2, 3], [4, 1]]",
    "area": "type: area\ndata: [[0, 1], [1, 3], [2, 2]]",
    "bar": (
        "type: bar\nseries:\n  - {name: a, data: {x: 1, y: 2}}\n  - {name: b, data: {x: 2, y: 3}}"
    ),
    "barh": (
        "type: bar\nhorizontal: true\nstacked: true\nseries:\n"
        "  - {name: a, data: {x: 1, y: 2}}\n  - {name: b, data: {x: 2, y: 3}}"
    ),
    "pie": "type: pie\ndata: {a: 1, b: 2, c: 3}",
    "donut": "type: pie\ndonut: true\ndata: {a: 1, b: 2}",
    "surface": "type: surface\nexpression: sin(x) cos(y)",
}


@pytest.mark.parametrize("name", sorted(BODIES))
def test_every_plot_type_renders_well_formed_svg(name):
    svg = render_svg(parse_plot(BODIES[name]), "t1")
    root = ET.fromstring(svg)
    assert root.tag.endswith("svg") and root.attrib["role"] == "img"
    assert "<title" in svg and "NaN" not in svg and "inf" not in svg.lower().replace("info", "")


def test_function_svg_has_a_path_and_pie_has_one_slice_per_value():
    assert "<path" in render_svg(parse_plot(PARABOLA), "a")
    pie = render_svg(parse_plot(BODIES["pie"]), "b")
    assert pie.count("<title>") == 3  # one tooltip per slice (the figure title has an id)


def test_poles_do_not_connect_across_the_asymptote():
    spec = parse_plot("type: function\nexpression: tan(x)\ndomain: [-4, 4]")
    lines = sample_curve(spec.curves[0], spec)
    assert len(lines) >= 3
    assert render_svg(spec, "c").count("<path") >= 3


def test_text_is_escaped_in_svg():
    spec = parse_plot("type: function\nexpression: x\ntitle: '<b>&\"x\"'\nxlabel: '<i>'")
    svg = render_svg(spec, "e")
    ET.fromstring(svg)
    assert "<b>" not in svg and "&lt;b&gt;" in svg


# --- engines --------------------------------------------------------------------------------------


def test_function_plot_options():
    opts = function_plot_options(parse_plot(PARABOLA))
    assert opts["data"][0]["fn"] == "x^2" and opts["xAxis"]["domain"] == [-3.0, 3.0]
    para = function_plot_options(parse_plot(BODIES["parametric"]))
    assert para["data"][0]["fnType"] == "parametric" and para["data"][0]["x"] == "cos(t)"
    assert function_plot_options(parse_plot(BODIES["implicit"]))["data"][0]["fnType"] == "implicit"
    with pytest.raises(EngineUnsupported):
        function_plot_options(parse_plot(BODIES["pie"]))


def test_vega_lite_specs():
    bar = vega_lite_spec(parse_plot(BODIES["bar"]))
    assert bar["mark"]["type"] == "bar" and bar["encoding"]["xOffset"]["field"] == "series"
    pie = vega_lite_spec(parse_plot(BODIES["pie"]))
    assert pie["mark"]["type"] == "arc" and len(pie["data"]["values"]) == 3
    fn = vega_lite_spec(parse_plot(PARABOLA))
    assert fn["mark"]["type"] == "line" and len(fn["data"]["values"]) > 100
    for kind in ("surface", "implicit"):
        with pytest.raises(EngineUnsupported):
            vega_lite_spec(parse_plot(BODIES[kind]))


def test_plotly_figures_are_json_safe():
    import json

    for name, body in BODIES.items():
        if name == "implicit":
            with pytest.raises(EngineUnsupported):
                plotly_figure(parse_plot(body))
            continue
        figure = plotly_figure(parse_plot(body))
        json.dumps(figure, allow_nan=False)
    assert plotly_figure(parse_plot(BODIES["surface"]))["data"][0]["type"] == "surface"
    assert plotly_figure(parse_plot(BODIES["pie"]))["data"][0]["type"] == "pie"


def test_jsxgraph_config():
    cfg = jsxgraph_config(parse_plot(PARABOLA))
    assert cfg["elements"][0]["type"] == "functiongraph" and cfg["elements"][0]["args"][0] == "x^2"
    assert jsxgraph_config(parse_plot(BODIES["polar"]))["elements"][0]["type"] == "curve"
    with pytest.raises(EngineUnsupported):
        jsxgraph_config(parse_plot(BODIES["bar"]))


def test_every_type_lists_the_svg_fallback_engine():
    assert set(ENGINES_FOR) == set(
        [
            "function",
            "parametric",
            "polar",
            "implicit",
            "line",
            "scatter",
            "area",
            "bar",
            "pie",
            "surface",
        ]
    )
    assert all(engines[-1] == "svg" for engines in ENGINES_FOR.values())


@pytest.mark.parametrize("name", sorted(BODIES))
def test_pgfplots_code_is_balanced(name):
    code = pgfplots_code(parse_plot(BODIES[name]))
    assert code.startswith("\\begin{tikzpicture}") and code.endswith("\\end{tikzpicture}")
    if name not in ("pie", "donut"):
        assert "\\begin{axis}" in code and "\\addplot" in code
    assert code.count("{") == code.count("}")


def test_pgfplots_uses_radians_for_trigonometry_and_escapes_text():
    code = pgfplots_code(parse_plot("type: function\nexpression: sin(x)\nxlabel: 'a_b & 50%'"))
    assert "sin(deg(x))" in code and "a\\_b \\& 50\\%" in code


def test_plain_text_summary():
    assert text_summary(parse_plot(PARABOLA))[0] == "y = x^2"
    assert text_summary(parse_plot(BODIES["pie"]))[0].startswith("a: 1")


def test_sampling_never_returns_nan_points():
    spec = parse_plot("type: function\nexpression: sqrt(x)/x\ndomain: [-2, 2]")
    for line in sample_curve(spec.curves[0], spec):
        assert all(math.isfinite(p[0]) and math.isfinite(p[1]) for p in line)


def test_package_data_reads_back(tmp_path: Path):
    # a file inside a sub-folder is allowed, one outside is not
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "d.csv").write_text("x,y\n1,2\n2,3\n", encoding="utf-8")
    spec = parse_plot("type: line\nfile: sub/d.csv\nx: x\ny: y", base_dir=tmp_path)
    assert spec.series[0].y == [2.0, 3.0]
    with pytest.raises(PlotError, match="outside"):
        parse_plot("type: line\nfile: ../x.csv", base_dir=tmp_path / "sub")
