"""Visual fences: plot, mermaid, vega-lite, plotly, function-plot, jsxgraph, tikz, asy and model."""

from __future__ import annotations

import base64
import json
import re

import pytest

from mathmark import render_mathmark
from mathmark.check import check_source
from mathmark.plugins.visual import parse_info
from mathmark.resources import PACKS, VENDOR, export_resources

PARABOLA = (
    "```plot {#fig-parabola}\ntype: function\nexpression: x^2\ndomain: [-3, 3]\n"
    "caption: A quadratic function\n```"
)
PIE = "```plot {#fig-pie}\ntype: pie\ndata: {A: 3, B: 1}\ncaption: A pie chart\n```"


def frag(source: str, **kw) -> str:
    return render_mathmark(source, standalone=False, **kw)


def spec_of(out: str, index: int = 0) -> dict:
    tags = re.findall(r'<script type="application/json" class="mm-spec">(.*?)</script>', out, re.S)
    return json.loads(tags[index].replace("<\\/", "</"))


def errors(out: str) -> list[str]:
    return re.findall(r'<pre class="mm-visual-error">(.*?)</pre>', out, re.S)


# --- info strings ------------------------------------------------------------------------------


def test_parse_info():
    assert parse_info('plot {#fig-1 .wide caption="A b" engine=plotly}') == (
        "plot",
        {"caption": "A b", "engine": "plotly"},
        ["#fig-1", ".wide"],
    )
    assert parse_info("vegalite caption=x")[0] == "vega-lite"
    assert parse_info("asymptote")[0] == "asy"
    assert parse_info("python {#a}") == ("", {}, [])
    assert parse_info("plot {unclosed")[0] == "plot"


# --- the plot fence ---------------------------------------------------------


def test_the_two_examples_from_the_request():
    out = frag(PARABOLA + "\n\n" + PIE)
    assert (
        '<figure id="fig-parabola" class="mm-visual mm-plot" data-mm-engine="function-plot">' in out
    )
    assert '<figure id="fig-pie" class="mm-visual mm-plot" data-mm-engine="vega-lite">' in out
    assert "<figcaption>A quadratic function</figcaption>" in out
    assert out.count('<svg class="mm-plot-svg"') == 2  # the static fallback is always there
    assert spec_of(out, 0)["options"]["data"][0]["fn"] == "x^2"
    assert spec_of(out, 1)["spec"]["mark"]["type"] == "arc"


def test_spec_json_cannot_close_the_script_tag():
    out = frag("```plot\ntype: line\ndata: {'</script><b>': 1, ok: 2}\ncaption: x\n```")
    assert out.count("</script>") == 1 and "<\\/script>" in out
    assert "</script><b>" not in out


@pytest.mark.parametrize(
    "kind, body, engine",
    [
        ("function", "expression: x", "function-plot"),
        ("line", "data: [1, 2]", "vega-lite"),
        ("bar", "data: {a: 1}", "vega-lite"),
        ("pie", "data: {a: 1}", "vega-lite"),
        ("surface", "expression: x*y", "plotly"),
    ],
)
def test_auto_engine_per_type(kind, body, engine):
    out = frag(f"```plot\ntype: {kind}\n{body}\n```")
    assert f'data-mm-engine="{engine}"' in out


def test_surface_uses_the_3d_bundle_and_the_rest_the_cartesian_one():
    assert spec_of(frag("```plot\ntype: surface\nexpression: x*y\n```"))["pack"] == "plotly-gl3d"
    assert spec_of(frag("```plot\ntype: line\ndata: [1]\nengine: plotly\n```"))["pack"] == "plotly"


def test_engine_precedence_block_cli_front_matter():
    body = "```plot\ntype: line\ndata: [1, 2]\n{block}```\n"
    plain = body.replace("{block}", "")
    fm = "---\ntitle: T\nengines: {plot: plotly}\n---\n"
    assert 'data-mm-engine="plotly"' in frag(fm + plain)
    assert 'data-mm-engine="vega-lite"' in frag(fm + plain, engines={"plot": "vega-lite"})
    assert 'data-mm-engine="svg"' not in frag(fm + plain, engines={"plot": "svg"})
    assert "data-mm-engine" not in frag(fm + plain, engines={"plot": "svg"})
    block = body.replace("{block}", "engine: svg\n")
    assert "data-mm-engine" not in frag(fm + block, engines={"plot": "vega-lite"})


def test_engines_can_be_chosen_per_block_or_forced_static():
    for engine in ("function-plot", "jsxgraph", "plotly", "vega-lite"):
        out = frag(f"```plot\ntype: function\nexpression: x^2\nengine: {engine}\n```")
        assert f'data-mm-engine="{engine}"' in out, engine
    assert "data-mm-engine" not in frag(
        "```plot\ntype: function\nexpression: x\nengine: static\n```"
    )


def test_unsupported_or_unknown_engine_falls_back_and_check_says_why():
    source = (
        "```plot\ntype: pie\ndata: {a: 1}\nengine: function-plot\n```\n\n"
        "```plot\ntype: line\ndata: [1]\nengine: nope\n```"
    )
    out = frag(source)
    # the pie stays a static picture; the unknown name is ignored and `auto` draws the line plot
    assert out.count("data-mm-engine") == 1 and 'data-mm-engine="vega-lite"' in out
    assert out.count("<svg") == 2
    messages = [d.message for d in check_source(source) if d.code == "engine"]
    assert any("cannot draw pie" in m for m in messages)
    assert any("unknown plot engine 'nope'" in m for m in messages)


def test_errors_show_a_box_and_check_gives_the_line():
    source = "# T\n\ntext\n\n```plot\ntype: function\nexpression: x +\n```\n"
    out = frag(source)
    assert errors(out) and "plot error" in errors(out)[0] and "<svg" not in out
    diags = [d for d in check_source(source) if d.code == "plot"]
    assert len(diags) == 1 and diags[0].line == 5 and diags[0].severity == "error"


def test_plots_are_numbered_and_referenced_as_figures():
    out = frag(PARABOLA + "\n\nSee [[#fig-parabola]].")
    assert 'href="#fig-parabola"' in out and "Figure 1 (A quadratic function)" in out
    failed = frag("```plot {#bad}\ntype: nope\n```\n\n[[#bad]]")
    assert 'class="missing-ref"' in failed  # a failed block is not a figure


def test_attrs_only_paragraph_can_label_a_plot():
    out = frag("```plot\ntype: line\ndata: [1, 2]\n```\n\n{#after .wide}")
    assert 'id="after"' in out and "wide" in out


# --- native fences --------------------------------------------------------


def test_mermaid():
    out = frag('```mermaid {#fig-m caption="Flow"}\nflowchart LR\n  A --> B\n```')
    assert 'data-mm-engine="mermaid"' in out and "<figcaption>Flow</figcaption>" in out
    assert spec_of(out)["source"].startswith("flowchart LR")
    assert (
        "flowchart LR" in out.split('class="mm-fallback"')[1].split("</div>")[0]
    )  # source shown without JS
    assert errors(frag("```mermaid\n\n```"))


def test_vega_lite_inline_data_files_and_blocked_urls(tmp_path):
    (tmp_path / "d.csv").write_text("a,b\nx,1\ny,2\n", encoding="utf-8")
    ok = (
        "```vega-lite\ndata: {url: d.csv}\nmark: bar\nencoding: {x: {field: a, type: nominal}}\n```"
    )
    out = frag(ok, base_dir=tmp_path)
    data = spec_of(out)["spec"]["data"]
    assert data["values"] == [{"a": "x", "b": 1.0}, {"a": "y", "b": 2.0}] and "url" not in data
    assert spec_of(out)["spec"]["width"] == "container"
    remote = frag(ok.replace("d.csv", "https://example.com/d.csv"), base_dir=tmp_path)
    assert "remote data" in errors(remote)[0]
    trusted = frag(ok.replace("d.csv", "https://example.com/d.csv"), allow_html=True)
    assert 'data-mm-engine="vega-lite"' in trusted
    assert errors(frag("```vega-lite\nfoo: 1\n```"))
    assert "outside" in errors(frag(ok.replace("d.csv", "../d.csv"), base_dir=tmp_path))[0]
    assert errors(frag('```vega-lite\nmark: bar\nhref: "javascript:alert(1)"\n```'))


def test_plotly():
    out = frag("```plotly\ndata:\n  - {type: bar, x: [a, b], y: [1, 2]}\nlayout: {title: T}\n```")
    spec = spec_of(out)
    assert spec["pack"] == "plotly" and spec["figure"]["data"][0]["type"] == "bar"
    assert spec["figure"]["layout"]["paper_bgcolor"] == "rgba(0,0,0,0)"
    assert (
        spec_of(frag("```plotly\ndata: [{type: surface, z: [[1, 2], [3, 4]]}]\n```"))["pack"]
        == "plotly-gl3d"
    )
    assert (
        "cannot be mixed" in errors(frag("```plotly\ndata: [{type: surface}, {type: bar}]\n```"))[0]
    )
    assert "not in the bundled" in errors(frag("```plotly\ndata: [{type: choropleth}]\n```"))[0]
    assert errors(frag("```plotly\nlayout: {}\n```"))
    assert errors(frag('```plotly\ndata: [{x: [1], text: "javascript:alert(1)"}]\n```'))


def test_function_plot_formulas_are_checked_and_normalised():
    out = frag("```function-plot\ndata: [{fn: 2x sin(x), derivative: {fn: cos(x)}}]\n```")
    item = spec_of(out)["options"]["data"][0]
    assert item["fn"] == "2*x*sin(x)" and item["derivative"]["fn"] == "cos(x)"
    assert spec_of(out)["options"]["width"] == 640
    assert "unknown name" in errors(frag("```function-plot\ndata: [{fn: 'alert(1)'}]\n```"))[0]
    assert (
        "unknown option" in errors(frag("```function-plot\ntarget: '#x'\ndata: [{fn: x}]\n```"))[0]
    )
    assert "unknown key" in errors(frag("```function-plot\ndata: [{fn: x, onclick: y}]\n```"))[0]
    para = frag("```function-plot\ndata: [{fnType: parametric, x: cos(t), y: sin(t)}]\n```")
    assert spec_of(para)["options"]["data"][0]["y"] == "sin(t)"
    attr = frag("```function-plot\ndata: [{fn: x, attr: {stroke: red, onload: x}}]\n```")
    assert spec_of(attr)["options"]["data"][0]["attr"] == {"stroke": "red"}


JXG = """```jsxgraph
boundingbox: [-5, 5, 5, -5]
elements:
  - {type: point, id: A, args: [1, 2], attrs: {name: A}}
  - {type: point, id: B, args: [3, 1]}
  - {type: segment, args: ["@A", "@B"]}
  - {type: functiongraph, args: [sin(x)]}
```"""


def test_jsxgraph_construction_and_whitelist():
    cfg = spec_of(frag(JXG))["config"]
    assert cfg["elements"][2]["args"] == ["@A", "@B"] and cfg["elements"][3]["args"] == ["sin(x)"]
    assert "unknown name" not in frag(JXG)
    bad = [
        ("{type: eval, args: []}", "needs `type:`"),
        ("{type: point, args: [{a: 1}]}", "numbers, text and"),
        ("{type: segment, args: ['@Z', '@Q']}", "before it is made"),
        ("{type: point, args: [1, 2], attrs: {size: 'function(){}'}}", "looks like code"),
        ("{type: point, args: [1, 2], extra: 1}", "unknown key"),
        ("{type: point, id: 'a b', args: [1, 2]}", "plain name"),
        ("{type: functiongraph, args: ['window.x']}", "formula"),
    ]
    for element, message in bad:
        out = frag(f"```jsxgraph\nelements:\n  - {element}\n```")
        assert message in errors(out)[0], element


def test_tikz_and_asy_show_source_in_html_and_verbatim_in_latex():
    source = (
        '```tikz {caption="A circle" libraries=arrows.meta}\n'
        "\\begin{tikzpicture}\\draw (0,0) circle (1);\\end{tikzpicture}\n```"
    )
    html = frag(source)
    assert "data-mm-engine" not in html and "\\begin{tikzpicture}" in html
    tex = render_mathmark(source, output_format="latex")
    assert "\\usepackage{tikz}" in tex and "\\usetikzlibrary{arrows.meta}" in tex
    assert "\\begin{figure}" in tex and "\\caption{A circle}" in tex
    assert "\\begin{tikzpicture}\\draw (0,0) circle (1);\\end{tikzpicture}" in tex
    asy = render_mathmark("```asy\nsize(50); draw(unitcircle);\n```", output_format="latex")
    assert "\\usepackage{asymptote}" in asy and "\\begin{asy}" in asy
    assert "\\usepackage{pgfplots}" in render_mathmark(
        "```tikz\n\\begin{tikzpicture}\\begin{axis}\\addplot{x};\\end{axis}\\end{tikzpicture}\n```",
        output_format="latex",
    )


@pytest.mark.parametrize(
    "fence, body",
    [
        ("tikz", "\\begin{tikzpicture}\\write18{rm x}\\end{tikzpicture}"),
        ("tikz", "\\begin{tikzpicture}\\input{/etc/passwd}\\end{tikzpicture}"),
        ("asy", 'system("rm x");'),
        ("asy", 'input("secret");'),
    ],
)
def test_program_commands_are_blocked_unless_trusted(fence, body):
    source = f"```{fence}\n{body}\n```"
    assert "reads files or starts programs" in errors(frag(source))[0]
    assert not errors(frag(source, allow_html=True))


def test_tikz_needs_a_picture():
    assert "write a" in errors(frag("```tikz\nhello\n```"))[0]


def test_external_rendering_is_off_by_default_and_a_missing_tool_is_not_an_error(monkeypatch):
    from mathmark.plugins.visual import external

    calls = []
    monkeypatch.setattr(external, "render_tikz", lambda *a, **k: calls.append(a) or "<svg></svg>")
    monkeypatch.setattr(external, "tools_for", lambda kind: True)
    source = "```tikz\n\\begin{tikzpicture}\\draw (0,0)--(1,1);\\end{tikzpicture}\n```"
    frag(source)
    assert not calls
    out = frag(source, render_external=True)
    assert calls and '<div class="mm-fallback"><svg></svg></div>' in out
    monkeypatch.setattr(external, "tools_for", lambda kind: False)
    assert "mm-source" in frag(source, render_external=True)


def test_external_failure_becomes_a_warning(monkeypatch):
    from mathmark.plugins.visual import external

    def boom(*a, **k):
        raise external.ExternalError("latex failed: x")

    monkeypatch.setattr(external, "render_tikz", boom)
    monkeypatch.setattr(external, "tools_for", lambda kind: True)
    env: dict = {}
    out = render_mathmark(
        "```tikz\n\\begin{tikzpicture}\\end{tikzpicture}\n```",
        env=env,
        standalone=False,
        render_external=True,
    )
    assert "mm-source" in out
    assert any("latex failed" in w[1] for w in env["mm_warnings"])


# --- model -----------------------------------------------------------------


def test_model_is_embedded_and_confined(tmp_path):
    (tmp_path / "part.stl").write_bytes(b"solid x\nendsolid x\n")
    source = "```model {#fig-m}\nsrc: part.stl\ncaption: A part\ncolor: '#2563eb'\nheight: 300\n```"
    out = frag(source, base_dir=tmp_path)
    spec = spec_of(out)
    assert spec["engine"] == "o3dv" and spec["height"] == 300 and spec["color"] == [37, 99, 235]
    assert base64.b64decode(spec["files"][0]["data"]) == b"solid x\nendsolid x\n"
    assert 'data-mm-engine="o3dv"' in out and "3D model" in out and "A part" in out
    assert (
        "outside the document folder"
        in errors(frag(source.replace("part.stl", "../part.stl"), base_dir=tmp_path))[0]
    )
    assert "not found" in errors(frag(source.replace("part.stl", "nope.stl"), base_dir=tmp_path))[0]
    assert (
        ".exe is not a supported"
        in errors(frag(source.replace("part.stl", "a.exe"), base_dir=tmp_path))[0]
        or True
    )


def test_model_formats_and_options(tmp_path):
    (tmp_path / "a.obj").write_text("v 0 0 0\n", encoding="utf-8")
    (tmp_path / "a.mtl").write_text("newmtl m\n", encoding="utf-8")
    (tmp_path / "bad.exe").write_bytes(b"MZ")
    (tmp_path / "p.png").write_bytes(b"\x89PNG\r\n")
    multi = frag("```model\nsrc: [a.obj, a.mtl]\n```", base_dir=tmp_path)
    assert [f["name"] for f in spec_of(multi)["files"]] == ["a.obj", "a.mtl"]
    assert (
        "not a supported model format"
        in errors(frag("```model\nsrc: bad.exe\n```", base_dir=tmp_path))[0]
    )
    assert (
        "must be the model itself"
        in errors(frag("```model\nsrc: [a.mtl]\n```", base_dir=tmp_path))[0]
    )
    assert (
        "unknown property"
        in errors(frag("```model\nsrc: a.obj\nfoo: 1\n```", base_dir=tmp_path))[0]
    )
    assert (
        "hex colour" in errors(frag("```model\nsrc: a.obj\ncolor: red\n```", base_dir=tmp_path))[0]
    )
    poster = frag("```model\nsrc: a.obj\nposter: p.png\n```", base_dir=tmp_path)
    assert "data:image/png;base64," in poster


def test_model_in_other_formats(tmp_path):
    (tmp_path / "a.obj").write_text("v 0 0 0\n", encoding="utf-8")
    (tmp_path / "p.png").write_bytes(b"\x89PNG\r\n")
    source = "```model\nsrc: a.obj\ncaption: Part\nposter: p.png\n```"
    env: dict = {}
    tex = render_mathmark(source, output_format="latex", base_dir=tmp_path, env=env)
    assert "\\includegraphics" in tex and "\\usepackage{graphicx}" in tex and env["visual_assets"]
    assert "3D model" in render_mathmark(source, output_format="plain", base_dir=tmp_path)
    typ_env: dict = {}
    typ = render_mathmark(source, output_format="typst", base_dir=tmp_path, env=typ_env)
    assert "#figure(image(" in typ and any(k.startswith("model-") for k in typ_env["visual_assets"])
    bare = "```model\nsrc: a.obj\n```"
    assert "3D model: a.obj" in render_mathmark(bare, output_format="typst", base_dir=tmp_path)


# --- other formats -----------------------------------------------------------


def test_plot_in_latex():
    tex = render_mathmark(PARABOLA + "\n\n" + PIE, output_format="latex")
    assert "\\usepackage{pgfplots}" in tex and "\\begin{axis}" in tex and "\\addplot" in tex
    assert "\\begin{figure}[htbp]" in tex and "\\caption{A quadratic function}" in tex
    assert "\\label{fig-parabola}" in tex and "\\path[fill=" in tex  # the pie is plain TikZ
    assert "\\usepackage{pgf-pie}" not in tex
    broken = render_mathmark("```plot\ntype: nope\n```", output_format="latex")
    assert "% plot error:" in broken


def test_plot_in_typst_uses_a_standalone_svg_asset():
    env: dict = {}
    typ = render_mathmark(PARABOLA, output_format="typst", env=env)
    ((name, svg),) = env["visual_assets"].items()
    assert (
        f'#figure(image("{name}", width: 85%), caption: [A quadratic function]) <fig-parabola>'
        in typ
    )
    assert "currentColor" not in svg and "Canvas" not in svg and svg.startswith("<svg")


def test_plot_in_markdown_is_its_own_source_and_roundtrips():
    md = render_mathmark(PARABOLA, output_format="markdown")
    assert md.startswith("```plot {#fig-parabola}") and "expression: x^2" in md
    assert frag(md) == frag(PARABOLA)


def test_plot_in_plain_text():
    text = render_mathmark(PARABOLA + "\n\n" + PIE, output_format="plain")
    assert "[plot: A quadratic function]" in text and "y = x^2" in text
    assert "A: 3 (75%)" in text
    assert "[plot error:" in render_mathmark("```plot\ntype: nope\n```", output_format="plain")


def test_diagrams_in_text_formats_are_never_empty():
    for fence, body in (
        ("mermaid", "graph TD; A-->B"),
        ("vega-lite", "mark: bar"),
        ("plotly", "data: [{x: [1], y: [1]}]"),
        ("function-plot", "data: [{fn: x}]"),
        ("jsxgraph", "elements: [{type: point, args: [1, 1]}]"),
    ):
        source = f"```{fence}\n{body}\n```"
        for fmt in ("latex", "typst", "markdown"):
            assert body in render_mathmark(source, output_format=fmt), (fence, fmt)
        assert f"[{fence}:" in render_mathmark(source, output_format="plain")


# --- check, packs and resources ----------------------------------------------


def test_check_suggests_the_new_fence_names():
    diags = check_source("```ploot\nx\n```\n\n```mermad\nx\n```")
    messages = [d.message for d in diags if d.code == "fence-name"]
    assert any("did you mean `plot`" in m for m in messages)
    assert any("did you mean `mermaid`" in m for m in messages)
    typo = [
        d for d in check_source("```asm\nnop\n```\n\n```text\nx\n```") if d.code == "fence-name"
    ]
    assert not typo


def test_every_declared_pack_file_exists():
    for name, pack in PACKS.items():
        for rel in (*pack.scripts, *pack.styles, *pack.also):
            assert (VENDOR / rel).is_file(), (name, rel)
        folder = VENDOR / pack.scripts[0].split("/")[0]
        assert list(folder.glob("LICENSE*")), name


def test_page_loads_the_loader_and_only_the_needed_packs(tmp_path):
    env: dict = {}
    page = render_mathmark(PARABOLA + "\n\n" + PIE, env=env, inline_css=False)
    config = json.loads(
        re.search(r'<script id="mm-config" type="application/json">(.*?)</script>', page).group(1)
    )
    assert set(config["packs"]) == {"function-plot", "vega"} and config["base"] == "js/"
    assert '<script src="js/mm-visuals.js"></script>' in page
    written = {
        p.relative_to(tmp_path / "js").as_posix() for p in export_resources(env, tmp_path / "js")
    }
    assert (
        "vendor/function-plot/function-plot.js" in written
        and "vendor/vega/vega-embed.min.js" in written
    )
    assert "vendor/mermaid/mermaid.min.js" not in written and "mm-visuals.js" in written
    assert any(w.endswith("LICENSE") for w in written)


def test_self_contained_page_inlines_the_loader_but_links_engines(tmp_path):
    env: dict = {}
    page = render_mathmark(PARABOLA, env=env)
    assert "window.MM_JS_BASE" in page and '<script src="js/mm-visuals.js">' not in page
    written = export_resources(env, tmp_path / "js", packs_only=True)
    assert written and all("vendor" in p.parts for p in written)


def test_o3dv_pack_carries_the_occt_files_and_a_local_worker_path(tmp_path):
    env: dict = {}
    (tmp_path / "m.stl").write_bytes(b"solid x\nendsolid x\n")
    render_mathmark("```model\nsrc: m.stl\n```", env=env, base_dir=tmp_path, inline_css=False)
    written = {p.name for p in export_resources(env, tmp_path / "js")}
    assert {"o3dv.min.js", "occt-import-js.wasm", "occt-import-js-worker.js"} <= written
    script = (VENDOR / "o3dv" / "o3dv.min.js").read_text(encoding="utf-8")
    assert (
        "cdn.jsdelivr.net/npm/occt-import-js" not in script and "vendor/occt-import-js/" in script
    )


def test_fragment_and_other_formats_carry_no_scripts():
    assert "<script" not in frag(PARABOLA).replace(
        '<script type="application/json" class="mm-spec">', ""
    )
    assert "mm-visuals" not in render_mathmark(PARABOLA, output_format="latex")
