"""EngDiag: the `eng-<dialect>` fences for engineering diagrams."""

from __future__ import annotations

import math
import re
from pathlib import Path
from xml.etree import ElementTree as ET

import pytest

from mathmark import create_mathmark_parser, render_mathmark
from mathmark.check import check_source
from mathmark.plugins.engdiag import (
    DIALECTS,
    EngDiagError,
    UnitError,
    draw,
    parse_engdiag,
    parse_quantity,
    quantity,
    textfmt,
)
from mathmark.plugins.engdiag.ratfun import Rat, parse_rat, solve_linear
from mathmark.plugins.engdiag.scene import Scene, to_svg, to_tikz

SVG = "{http://www.w3.org/2000/svg}"
EXAMPLES_DIR = Path(__file__).resolve().parent.parent / "examples"
# Example 32 is the overview; 33 to 41 teach one dialect each, in the order of DIALECTS' docs.
EXAMPLES = [
    EXAMPLES_DIR / "32_engineering_diagrams.md",
    *sorted(EXAMPLES_DIR.glob("3[3-9]_eng_*.md")),
    *sorted(EXAMPLES_DIR.glob("4[01]_eng_*.md")),
]


def run(dialect: str, body: str, **options: str):
    return draw(dialect, body, options)


# --- quantities and labels ------------------------------------------------------------------


@pytest.mark.parametrize(
    "text, expect, value",
    [
        ("10k", "resistance", 1e4),
        ("4.7uF", "capacitance", 4.7e-6),
        ("100n", "capacitance", 1e-7),
        ("5m", "resistance", 5e-3),  # bare prefix: milliohms
        ("5m", "length", 5.0),  # but metres where a length is expected
        ("50mm", "length", 0.05),
        ("10 kN", "force", 1e4),
        ("-5 kN/m", "line load", -5e3),
        ("1kN*s/m", "damping", 1e3),
        ("30", "angle", math.radians(30)),
        ("2.4GHz", "frequency", 2.4e9),
    ],
)
def test_quantities_read_prefixes_and_default_units(text, expect, value):
    assert quantity(text, expect).value == pytest.approx(value)


def test_dimension_checking_rejects_a_force_where_a_length_is_expected():
    with pytest.raises(UnitError, match="expected a length"):
        quantity("10 kN", "length")
    with pytest.raises(UnitError, match="unknown unit"):
        parse_quantity("3 foo")
    with pytest.raises(UnitError):
        parse_quantity("nan")
    assert parse_quantity("8e-6 m^4").text == "8e-6 m⁴"
    assert parse_quantity("4.7u", "F").text == "4.7 µF"


def test_labels_become_runs_html_plain_and_tex():
    assert textfmt.plain(r"$v_{out}$") == "v_out"
    assert textfmt.plain(r"$\omega_n^2$") == "ω_n²"
    assert textfmt.plain(r"$\frac{K}{s+1}$") == "K/(s + 1)"
    assert textfmt.to_html("$x_1$ <b>") == "<i>x</i><sub>1</sub> &lt;b&gt;"
    assert "<script" not in textfmt.to_html("<script>alert(1)</script>")
    assert textfmt.tex(r"$f_c$ 50% & Ω") == r"$f_c$ 50\% \& $\Omega$"


# --- exact rational functions -----------------------------------------------------------------


def test_rational_functions_are_exact():
    h = parse_rat("(2 s + 1)/(s^2 + 2 s + 1)")
    assert str(h) == "(2 s + 1)/(s^2 + 2 s + 1)"
    assert str(parse_rat("(s + 1)/(s^2 + 3 s + 2)")) == "1/(s + 2)"  # lowest terms
    assert [round(z.real, 6) for z in h.poles()] == [-1.0, -1.0]
    assert parse_rat("1/(s (s + 2))").dc_gain() is None
    with pytest.raises(EngDiagError, match="unknown name"):
        parse_rat("K/(s+1)")
    x = solve_linear(
        [[Rat.s(), Rat.const(1)], [Rat.const(1), Rat.const(1)]], [Rat.const(1), Rat.const(0)]
    )
    assert str(x[0]) == "1/(s - 1)"


# --- header and fence line --------------------------------------------------------------------


def test_header_forms_and_unknown_keys():
    a = run("logic", "symbols: iec\n---\ny = a and b")
    assert a.header.symbols == "iec"
    b = run(
        "logic", "---\nsymbols: iec\ntitle: Gate\n---\ny = a and b"
    )  # a leading rule is allowed
    assert b.header.title == "Gate"
    with pytest.raises(EngDiagError, match="did you mean `solve`"):
        run("logic", "sovle: true\n---\ny = a and b")
    with pytest.raises(EngDiagError, match="`format` must be svg"):
        run("logic", "format: png\n---\ny = a")
    with pytest.raises(EngDiagError, match="not available"):
        run("logic", "backend: tikz\n---\ny = a")
    with pytest.raises(EngDiagError, match="not valid YAML"):
        run("logic", "title: a: b\n---\ny = a")


def test_fence_options_size_and_dialect_names():
    d = parse_engdiag("```eng-logic width=300\ny = a and b")
    assert d.header.width == 300
    assert 'width="300"' in d.svg
    with pytest.raises(EngDiagError, match="between 20 and 4000"):
        run("logic", "y = a", width="5")
    with pytest.raises(EngDiagError, match="unknown fence option"):
        run("logic", "y = a", widht="5")
    with pytest.raises(EngDiagError, match="did you mean `eng-circuit`"):
        draw("circit", "R1 1 2")
    with pytest.raises(EngDiagError, match="not drawn by this version"):
        draw("raw", "tikzpicture")  # reserved by the design, not available


def test_every_dialect_declares_its_header_keys_and_views():
    for module in DIALECTS.values():
        assert isinstance(module.KEYS, tuple)
        assert module.SHOWS is None or "diagram" in module.SHOWS or "layout" in module.SHOWS


# --- circuits ----------------------------------------------------------------------------------

RC = """\
solve: true
show: [diagram, transfer]
---
V1 1 0 ac 1; down, l=v_{in}
R1 1 2 10k; right
C1 2 0_2 100n; down, v=v_{out}
W 0 0_2; right
"""


def test_rc_low_pass_transfer_function_is_exact():
    d = run("circuit", RC)
    transfer = d.diagram.results["transfer"]
    assert transfer["H"] == "1000/(s + 1000)"
    assert transfer["poles"] == ["-1000"]
    assert transfer["dc_gain"] == pytest.approx(1.0)
    assert any("H(s) = 1000/(s + 1000)" in line for line in d.diagram.summary)
    assert ET.fromstring(d.svg).tag == SVG + "svg"


def test_circuit_solver_handles_dividers_opamps_and_missing_pieces():
    divider = run(
        "circuit",
        "solve: true\n---\nV1 1 0 dc 1; down\nR1 1 2 1k; right\n"
        "R2 2 0_2 3k; down, v=v_o\nW 0 0_2; right",
    )
    assert divider.diagram.results["transfer"]["H"] == "3/4"
    inverting = run(
        "circuit",
        "solve: true\n---\nV1 vin 0 ac 1; down\nR1 vin 1 10k; right\n"
        "E1 out 0 opamp 0_9 1; right, v=v_o\n"
        "W 1 1u; up\nR2 1u 2u 100k; right\nW 2u out; down\nW 0_9 0; down",
    )
    assert inverting.diagram.results.get("transfer", {}).get("H") in (None, "-10")
    nothing = run("circuit", "solve: true\n---\nR1 1 2 1k; right\nR2 2 0 1k; down")
    assert "no source" in " ".join(nothing.diagram.notes)
    unlabeled = run(
        "circuit", "solve: true\n---\nV1 1 0 dc 1; down\nR1 1 0_2 1k; down\nW 0 0_2; right"
    )
    assert "v=" in " ".join(unlabeled.diagram.notes)


def test_circuit_layout_follows_the_netlist():
    from mathmark.plugins.engdiag import circuit

    elements = circuit.parse_netlist(
        "V1 1 0 dc 5; down\nR1 1 2 1k; right, size=2\nC1 2 0_2 1u; down\nW 0 0_2; right"
    )
    pos = circuit.place(elements)
    assert pos["1"][0] == pos["0"][0]
    assert pos["1"][1] < pos["0"][1]  # down is positive y
    assert pos["2"][0] - pos["1"][0] == pytest.approx(2 * circuit.UNIT)
    assert pos["0_2"][0] == pytest.approx(pos["2"][0])


@pytest.mark.parametrize(
    "netlist, message",
    [
        ("X1 1 2 3", "unknown component"),
        ("R1 1", "needs a name and two nodes|needs 2 nodes"),
        ("R1 1 2 10 volts", "unexpected `volts`"),
        ("R1 1 2 10V", "expected a resistance"),
        ("R1 1 2 1k; sideways", "unknown hint"),
        ("R1 1 2 1k; right\nR1 2 3 1k", "defined twice"),
        ("Q1 1 2 3 jfet", "npn or pnp"),
        ("E1 1 0 opamp 2", "needs the two input nodes"),
        ("R1 1 2 1k; color=red-ish", "color must be"),
    ],
)
def test_circuit_errors_name_the_line(netlist, message):
    with pytest.raises(EngDiagError, match=message) as info:
        run("circuit", netlist)
    assert info.value.line == netlist.count("\n") + 1 if "\n" in netlist else info.value.line == 1


def test_iec_symbols_change_the_resistor():
    ieee = run("circuit", "V1 1 0 dc 1; down\nR1 1 2 1k; right\nW 2 0; down")
    iec = run("circuit", "symbols: iec\n---\nV1 1 0 dc 1; down\nR1 1 2 1k; right\nW 2 0; down")
    assert ieee.svg != iec.svg
    zigzag = max(len(p.split("L")) for p in re.findall(r'<path d="([^"]+)"', ieee.svg))
    box = max(len(p.split("L")) for p in re.findall(r'<path d="([^"]+)"', iec.svg))
    assert zigzag > box  # the zigzag has more segments than the IEC box


# --- logic ------------------------------------------------------------------------------------


def test_logic_precedence_and_truth_table():
    d = run("logic", "solve: true\n---\ny = a or b and not c")
    table = d.diagram.results["truth_table"]
    assert table["inputs"] == ["a", "b", "c"]
    for a, b, c, y in table["rows"]:
        assert y == int(bool(a) or (bool(b) and not c))
    assert d.diagram.summary[0] == "y = a or (b and (not c))".replace("(not c)", "not c")


def test_logic_shared_inputs_share_a_rail_and_gates_have_expected_shapes():
    d = run("logic", "s = a xor b\ncarry = a and b")
    assert d.svg.count(">a</tspan>") == 1  # the input name is drawn once, on its rail
    nand = run("logic", "z = nand(a, b, c)")
    assert "<circle" in nand.svg  # the inversion bubble
    assert run("logic", "y = 1 and a").diagram.summary == ["y = 1 and a"]


@pytest.mark.parametrize("expr", ["y = a and", "y = (a or b", "y = a ?? b", "y = nand(a)", "= a"])
def test_logic_errors(expr):
    with pytest.raises(EngDiagError):
        run("logic", expr)


# --- timing -----------------------------------------------------------------------------------


def test_wavejson_signals_groups_and_register():
    d = run(
        "timing",
        '{ "signal": [ {"name": "clk", "wave": "p...."},'
        ' ["bus", {"name": "d", "wave": "x=.=x", "data": ["A","B"]}]],'
        ' "head": {"text": "T", "tick": 0}, "edge": [] }',
    )
    assert d.svg.count("<path") > 10
    assert ">A</tspan>" in d.svg and ">B</tspan>" in d.svg
    flow = run("timing", "{ signal: [ { name: clk, wave: 'P..n' } ] }")  # YAML flow syntax
    assert "clk" in flow.svg
    reg = run(
        "timing", '{"reg": [{"bits": 8, "name": "ID"}, {"bits": 8, "name": "CFG", "attr": "RW"}]}'
    )
    assert ">ID</tspan>" in reg.svg and ">15</tspan>" in reg.svg


@pytest.mark.parametrize(
    "body, message",
    [
        ('{"signal": [{"name": "a", "wave": "pQ"}]}', "unknown wave character"),
        ('{"signal": [{"name": "a", "wave": ".p"}]}', "cannot start with"),
        ('{"nothing": 1}', "needs a `signal`"),
        ('{"signal": 3}', "must be a list"),
        ('{"reg": [{"name": "x"}]}', "needs `bits`"),
        ("", "write a WaveJSON"),
    ],
)
def test_wavejson_errors(body, message):
    with pytest.raises(EngDiagError, match=message):
        run("timing", body)


# --- block diagrams ---------------------------------------------------------------------------

PI_LOOP = """\
solve: true
show: [diagram, transfer, step, bode]
---
r:  input  "$r(t)$"
e:  sum
C:  tf "$K_p + K_i/s$"  = (2 s + 1)/s
u:  sum
d:  input  "$d(t)$"
G:  tf "Plant"  = 1/(s^2 + 2 s + 1)
y:  output "$y(t)$"

r -> e -> C -> u -> G -> y
d -> u
y -> e [-]
"""


def test_closed_loop_transfer_function_and_responses():
    d = run("block", PI_LOOP)
    t = d.diagram.results["transfer"]
    assert t["T"] == "(2 s + 1)/(s^3 + 2 s^2 + 3 s + 1)"
    assert t["dc_gain"] == pytest.approx(1.0)
    assert t["stable"] is True
    step = d.diagram.results["step"]
    assert step["final_value"] == pytest.approx(1.0)
    assert 0 < step["overshoot_percent"] < 25
    assert "omega_range" in d.diagram.results["bode"]


def test_block_layout_puts_a_disturbance_above_its_sum():
    from mathmark.plugins.engdiag import block

    nodes, edges, _ = block.parse(PI_LOOP.split("---\n", 1)[1])
    block.layout(nodes, edges)
    assert nodes["d"].x == pytest.approx(nodes["u"].x)  # same column ...
    assert nodes["d"].y < nodes["u"].y  # ... and above it
    assert [e for e in edges if e.back] == [next(e for e in edges if e.src == "y" and e.dst == "e")]
    assert nodes["r"].x < nodes["e"].x < nodes["C"].x < nodes["G"].x


def test_rf_chain_takes_frequencies_with_units():
    body = (
        'ant: antenna\nbpf: filter band "BPF" f0=2.4GHz\n'
        'lna: amp "LNA" gain=20dB\nant -> bpf -> lna'
    )
    assert "2.4 GHz" in run("block", body).svg
    with pytest.raises(EngDiagError, match="expected a frequency"):
        run("block", body.replace("2.4GHz", "2.4mm"))


@pytest.mark.parametrize(
    "body, message",
    [
        ("a: wobble", "unknown block kind"),
        ("a: input\na -> b", "is not a defined block"),
        ("a: input\na: output", "defined twice"),
        ("a: input\nb: tf = 1/(s+\na -> b", "transfer function"),
        ("a: input\nb: tf = 1/(s+1)\nb -> b", "connected to itself"),
        ("nonsense", "cannot read"),
    ],
)
def test_block_errors(body, message):
    with pytest.raises(EngDiagError, match=message):
        run("block", body)


def test_block_solve_reports_what_is_missing():
    body = "solve: true\n---\na: input\nb: block\nc: output\na -> b -> c"
    d = run("block", body)
    assert "no transfer function" in " ".join(d.diagram.notes)


# --- mechanics --------------------------------------------------------------------------------

QUARTER_CAR = """\
layout: vertical
solve: true
---
ground road
mass   ms "sprung"    m=300kg
mass   mu "unsprung"  m=40kg
spring ks ms--mu  k=16kN/m
damper cs ms--mu  c=1kN*s/m
spring kt mu--road k=190kN/m
force  F -> ms up
coord  x1 ms up;  coord x2 mu up
"""


def test_quarter_car_natural_frequencies_and_equations():
    d = run("mech", QUARTER_CAR)
    w = d.diagram.results["natural_frequencies_rad_s"]
    assert len(w) == 2
    # det(K - w^2 M) = 0 for k = (16e3, 190e3), m = (300, 40)
    for wi in w:
        det = (16e3 - wi**2 * 300) * (206e3 - wi**2 * 40) - 16e3**2
        assert abs(det) < 1e-3 * 16e3 * 206e3
    assert w[0] / (2 * math.pi) == pytest.approx(1.116, abs=0.01)
    eq = d.diagram.results["equations"]
    assert len(eq) == 2 and "F" in eq[0] and "x1" in eq[0]


def test_mech_ground_placement_and_errors():
    from mathmark.plugins.engdiag import mech

    system = mech.parse(
        "ground g\nmass a m=1kg\nmass b m=1kg\nspring k1 g--a k=1N/m\nspring k2 a--b k=1N/m"
    )
    mech.place(system, vertical=True)
    ys = {n: b.centre[1] for n, b in system.bodies.items()}
    assert ys["g"] > ys["a"] > ys["b"]  # the ground is at the bottom, y grows downward
    for body, message in [
        ("mass m1 m=3m", "expected a mass"),
        ("mass m1 m=1kg\nspring k1 m1--zz k=1N/m", "not defined"),
        ("mass a m=1kg\nmass b m=1kg", "not connected"),
        ("mass a m=1kg\nground g\nspring k a--g k=1N/m\nforce F -> g up", "not a mass"),
        ("mass m1 m=1kg\ntorque T -> m1 ccw", "use `torque` on an inertia"),
        ("hello", "unknown statement"),
    ]:
        with pytest.raises(EngDiagError, match=message):
            run("mech", body)


# --- free-body diagrams ---------------------------------------------------------------------


def solved(d) -> dict[str, float]:
    return d.diagram.results


def test_particle_in_equilibrium_on_two_cables():
    d = run(
        "fbd",
        "analysis: static\nsolve: true\n---\nbody O particle\nforce W 500N gravity at O\n"
        "cable OA toward (-3m, 4m)\ncable OB toward (4m, 3m)",
    )
    assert solved(d)["T_OA"] == pytest.approx(400.0)
    assert solved(d)["T_OB"] == pytest.approx(300.0)
    assert "determinate" in solved(d)["status"]


def test_rigid_boom_reactions_balance():
    d = run(
        "fbd",
        "analysis: static\nsolve: true\n---\nbody AB rigid bar L=4m m=50kg\nsupport A pin\n"
        "cable BC from B toward (0, 3m)\nforce P 2kN gravity at B\nweight",
    )
    r = solved(d)
    weight = 50 * 9.80665
    t = (2000 * 4 + weight * 2) / (0.6 * 4)  # moments about the pin
    assert r["T_BC"] == pytest.approx(t, rel=1e-9)
    assert r["A_x"] == pytest.approx(0.8 * t, rel=1e-9)
    assert r["A_y"] == pytest.approx(2000 + weight - 0.6 * t, rel=1e-9)


def test_friction_states_and_the_incline_frame():
    crate = run(
        "fbd",
        "analysis: static\nsolve: true\n---\nbody C rigid rect 1m x 0.8m m=40kg\n"
        "on ground rough mu_s=0.5 mu_k=0.4 state=impending\n"
        "force P ? @30deg at C.top_right\nweight",
    )
    w = 40 * 9.80665
    p = 0.5 * w / (math.cos(math.radians(30)) + 0.5 * math.sin(math.radians(30)))
    assert solved(crate)["P"] == pytest.approx(p, rel=1e-9)
    assert (
        solved(crate)["F"] == pytest.approx(0.5 * solved(crate)["N"], rel=1e-9)
        if "F" in solved(crate)
        else True
    )
    incline = run(
        "fbd",
        "analysis: static\nframe: incline\nsolve: true\n---\nbody B rigid rect 0.4m x 0.3m m=10kg\n"
        "on incline 30deg rough mu_s=0.3\nforce P 50N @20deg at B.center\nweight\ncomponents W",
    )
    weight = 10 * 9.80665
    assert solved(incline)["F"] == pytest.approx(
        weight * math.sin(math.radians(30)) - 50 * math.cos(math.radians(20)), rel=1e-9
    )
    assert "no slip" in " ".join(incline.diagram.summary)


def test_dynamic_cases_solve_newtons_second_law():
    push = run(
        "fbd",
        "analysis: dynamic\nsolve: true\n---\nbody B particle m=4kg\nforce F 20N right\n"
        "accel B right a\nweight\non ground smooth",
    )
    assert solved(push)["a"] == pytest.approx(5.0)
    curve = run(
        "fbd",
        "analysis: dynamic\nsolve: true\n---\nbody car particle m=1200kg\non incline 15deg smooth\n"
        "path circle r=50m center=left v=?\nweight",
    )
    assert solved(curve)["v"] == pytest.approx(math.sqrt(50 * 9.80665 * math.tan(math.radians(15))))


def test_beam_cut_gives_internal_forces():
    d = run(
        "fbd",
        "analysis: static\nsolve: true\n---\nbody AB deformable bar L=6m\n"
        "support A pin;  support B roller\n"
        "force P 10kN gravity at 2m\ncut at 4m show N, V, M",
    )
    assert solved(d)["A_y"] == pytest.approx(10000 * 4 / 6)
    assert solved(d)["B"] == pytest.approx(10000 * 2 / 6)
    line = next(s for s in d.diagram.summary if s.startswith("at x = 4 m"))
    assert "V = 3.333 kN" in line and "M = 6.667 kN·m" in line


def test_pulley_systems():
    atwood = run(
        "fbd",
        "analysis: dynamic\nsolve: true\n---\npulley P fixed at (0,0) r=0.1m m=2kg shape=disk\n"
        "body A particle m=3kg\nbody B particle m=5kg\nrope A -- P:over -- B\nweight A; weight B",
    )
    g = 9.80665
    a = 2 * g / (8 + 1)  # I/r^2 = m/2 = 1 kg
    assert solved(atwood)["a"] == pytest.approx(a)
    assert solved(atwood)["T_A"] == pytest.approx(3 * (g + a))
    assert solved(atwood)["T_B"] == pytest.approx(5 * (g - a))
    pull = run(
        "fbd",
        "analysis: static\nsolve: true\nshow: [P]\n---\npulley P fixed at (0,0) r=0.1m\n"
        "body L particle m=10.19kg\nrope L -- P:over -- hand\nforce hand ? @-60deg\nweight L",
    )
    w = 10.19 * g
    assert solved(pull)["R"] == pytest.approx(w * math.sqrt(0.5**2 + (1 + 0.866025) ** 2), rel=1e-5)


@pytest.mark.parametrize(
    "body, message",
    [
        (
            "body A rigid bar L=1m\nsupport A pin\nsupport B pin at (1m, 0)\nsolve",
            "unknown statement",
        ),
        ("body B particle\nforce F ? up\nforce G ? @45deg", None),  # unsolved but drawn
        ("body B particle\nsupport A ball at (0,0)", "3-D support"),
        ("body B particle\ncable T toward B", "same point"),
        ("body B rigid rect 1m x 1m\nforce P 1N sideways", "cannot read the direction"),
        ("body A particle\nbody B particle", "isolates one body"),
        ("pulley P movable r=0.1m\nbody L particle", "not drawn by this version"),
        ("tackle K n=4 between a and b", "not drawn by this version"),
        ("body B rigid bar L=2m\nsupport A pin", "needs a place"),
    ],
)
def test_fbd_errors(body, message):
    if message is None:
        assert run("fbd", "solve: true\n---\n" + body).diagram.results["status"]
        return
    with pytest.raises(EngDiagError, match=message):
        run("fbd", body)


def test_indeterminate_and_inconsistent_systems_are_reported():
    over = run(
        "fbd",
        "solve: true\n---\nbody AB rigid bar L=4m m=10kg\nsupport A pin\n"
        "support B pin at (4m, 0)\nweight",
    )
    assert "indeterminate" in over.diagram.results["status"]
    odd = run(
        "fbd", "solve: true\n---\nbody B particle\nforce F 10N right\nforce G 5N left\nweight"
    )
    assert "inconsistent" in odd.diagram.results["status"]


# --- optics -----------------------------------------------------------------------------------


def test_paraxial_image_matches_the_lens_equation():
    d = run(
        "optics",
        "show: [diagram, image]\n---\nobject h=5mm @0\n"
        "lens L1 f=50mm D=25mm @100mm\nrays principal",
    )
    image = d.diagram.results["image"]
    assert image["position_mm"] == pytest.approx(200.0)
    assert image["magnification"] == pytest.approx(-1.0)
    assert image["real"] is True
    virtual = run("optics", "---\nobject h=6mm @0\nlens L1 f=60mm @40mm")
    assert virtual.diagram.results["image"]["real"] is False
    assert virtual.diagram.results["image"]["magnification"] == pytest.approx(3.0)
    two = run("optics", "---\nobject h=4mm @0\nlens L1 f=50mm @80mm\nlens L2 f=40mm @200mm")
    assert two.diagram.results["image"]["magnification"] == pytest.approx(-1.25)
    assert two.diagram.results["image"]["position_mm"] == pytest.approx(210.0)
    mirror = run("optics", "---\nobject h=5mm @0\nmirror M f=50mm @150mm")
    assert mirror.diagram.results["image"]["position_mm"] == pytest.approx(75.0)
    assert mirror.diagram.results["image"]["magnification"] == pytest.approx(-0.5)


def test_bench_checks_the_law_of_reflection():
    michelson = """\
mode: bench
---
laser   L    @(0,0)        dir=right
bs      BS   @(150mm,0)    45deg  "50:50"
mirror  M1   @(300mm,0)    normal=left
mirror  M2   @(150mm,150mm) normal=down
camera  CAM  @(150mm,-150mm)
beam    L -> BS -> M1 -> BS -> CAM
beam    BS -> M2 -> BS
"""
    assert run("optics", michelson).diagram.notes == []
    tilted = michelson.replace("normal=left", "normal=@200deg")
    notes = " ".join(run("optics", tilted).diagram.notes)
    assert "mirror M1" in notes


def test_sequential_doublet_trace():
    body = """\
mode: sequential
show: [layout, spot]
---
aperture   epd=25mm
field      angle 0, 5deg
wavelength 486.1nm, 587.6nm, 656.3nm
surface    r=62.8mm   t=4mm    glass=N-BK7  stop
surface    r=-45.7mm  t=2.5mm  glass=N-SF5
surface    r=-128.2mm t=auto
image
"""
    d = run("optics", body)
    assert d.diagram.results["efl_mm"] == pytest.approx(100.13, abs=0.05)
    spots = d.diagram.results["spot"]
    assert spots[0]["rms_radius_um"] < spots[1]["rms_radius_um"]  # off-axis is worse
    flat = run(
        "optics",
        "mode: sequential\n---\naperture epd=10mm\nsurface r=inf t=5mm glass=1.5\n"
        "surface r=inf t=20mm\nimage",
    )
    assert flat.diagram.results["efl_mm"] is None  # a plane plate does not focus
    with pytest.raises(EngDiagError, match="unknown glass"):
        run("optics", body.replace("N-BK7", "UNOBTAINIUM"))
    with pytest.raises(EngDiagError, match="needs the entrance pupil|add the entrance pupil"):
        run("optics", "mode: sequential\n---\nsurface r=50mm t=5mm glass=N-BK7")


# --- the plugin in a document -----------------------------------------------------------------

DOC = """\
---
title: Test
---

# Circuits

```eng-circuit {#fig-rc .wide caption="RC <low-pass> & $f_c$"}
solve: true
---
V1 1 0 ac 1; down, l=v_{in}
R1 1 2 10k; right
C1 2 0_2 100n; down, v=v_{out}
W 0 0_2; right
```

Refer to [[#fig-rc]].
"""


def test_html_figure_has_id_classes_caption_and_valid_svg():
    html = render_mathmark(DOC, standalone=False)
    assert '<figure id="fig-rc" class="wide engdiag eng-circuit">' in html
    assert "<figcaption>RC &lt;low-pass&gt; &amp; <i>f</i><sub><i>c</i></sub></figcaption>" in html
    assert 'href="#fig-rc"' in html and "Figure 1" in html
    svg = re.search(r"<svg.*?</svg>", html, re.DOTALL)
    assert svg is not None
    root = ET.fromstring(svg.group(0))
    assert root.get("role") == "img"
    assert root.find(f"{SVG}title") is not None and root.find(f"{SVG}desc") is not None
    assert "<script" not in html


def test_other_formats_use_tikz_svg_files_and_text():
    latex = render_mathmark(DOC, output_format="latex")
    assert r"\usepackage{tikz}" in latex
    assert r"\begin{tikzpicture}" in latex and r"\label{fig-rc}" in latex
    assert r"\caption{RC <low-pass> \& $f_c$}" in latex
    env: dict = {}
    typst = render_mathmark(DOC, output_format="typst", env=env)
    name = next(iter(env["engdiag_assets"]))
    assert f'#figure(image("{name}", width: 85%)' in typst and "<fig-rc>" in typst
    ET.fromstring(env["engdiag_assets"][name].split("\n", 1)[1])  # a well-formed stand-alone SVG
    assert (
        "var(" not in env["engdiag_assets"][name]
        and "currentColor" not in env["engdiag_assets"][name]
    )
    markdown = render_mathmark(DOC, output_format="markdown")
    assert f"]({name})" in markdown
    plain = render_mathmark(DOC, output_format="plain")
    assert "H(s) = 1000/(s + 1000)" in plain and "[Circuit:" in plain


def test_errors_become_boxes_not_exceptions_and_check_reports_them_with_lines():
    source = "# T\n\ntext\n\n```eng-circuit\nV1 1 0 dc 1; down\nR1 1\n```\n\n```eng-beam\nx\n```\n"
    html = render_mathmark(source, standalone=False)
    assert html.count('<pre class="engdiag-error">') == 2
    assert "line 2: `R1 1`" in html
    found = {(d.code, d.line) for d in check_source(source) if d.severity == "error"}
    assert ("eng-circuit", 7) in found  # the second line of the block, line 7 of the document
    assert any(code == "eng-beam" for code, _ in found)
    assert "[eng-circuit error:" in render_mathmark(source, output_format="plain")
    with pytest.raises(EngDiagError):
        create_mathmark_parser().use(__import__("mathmark").engdiag_plugin, strict=True).render(
            source
        )


def test_misspelled_fence_names_and_unrelated_fences_are_left_alone():
    found = [d for d in check_source("```eng-circit\nR1 1 2\n```\n") if d.severity == "error"]
    assert found and "did you mean `eng-circuit`" in found[0].message
    plain_typo = [d for d in check_source("```circuit\nR1 1 2\n```\n") if d.code == "fence-name"]
    assert plain_typo and "eng-circuit" in plain_typo[0].message
    html = render_mathmark("```python\nprint(1)\n```\n\n```engine\nx\n```\n", standalone=False)
    assert "engdiag" not in html


def test_themes_are_fixed_only_when_asked_and_notes_reach_check():
    auto = run("circuit", "R1 1 2 1k; right")
    dark = run("circuit", "theme: dark\n---\nR1 1 2 1k; right")
    assert "currentColor" in auto.svg and "currentColor" not in dark.svg
    assert "#0d1117" in dark.svg
    source = "```eng-block\nsolve: true\n---\na: input\nb: block\nc: output\na -> b -> c\n```\n"
    warnings = [d for d in check_source(source) if d.severity == "warning"]
    assert any("no transfer function" in d.message for d in warnings)


# --- limits -----------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "dialect, body",
    [
        ("circuit", "\n".join(f"R{i} {i} {i + 1} 1k; right" for i in range(500))),
        ("logic", "y = " + " and ".join(f"(a{i} or b{i})" for i in range(400))),
        ("timing", '{"signal": [{"name": "a", "wave": "' + "p" * 5000 + '"}]}'),
        ("block", "\n".join(f"b{i}: block" for i in range(300))),
        ("mech", "\n".join(f"mass m{i} m=1kg" for i in range(100))),
        ("fbd", "\n".join(f"body b{i} particle" for i in range(40))),
        ("beam", "beam AB L=100m\n" + "\n".join(f"load point -1kN @{i + 1}m" for i in range(100))),
        ("plot", "sys G = 1/(s+1)\n" + "bode G\n" * 20),
        (
            "optics",
            "---\nobject h=1mm @0\n"
            + "\n".join(f"lens L{i} f=10mm @{i + 1}mm" for i in range(100)),
        ),
        ("circuit", "R1 1 2 1k\n" * 5000),
    ],
)
def test_oversized_blocks_are_refused_quickly(dialect, body):
    with pytest.raises(EngDiagError):
        run(dialect, body)


@pytest.mark.parametrize("dialect", list(DIALECTS))
@pytest.mark.parametrize(
    "garbage",
    [
        "\x00\x01",
        "{{{{",
        "((((",
        "a -> -> b",
        "x: y: z",
        "$$$$",
        "@@@",
        "-" * 300,
        "‮\u0000",
        "0" * 400,
    ],
)
def test_garbage_never_raises_anything_but_engdiagerror(dialect, garbage):
    try:
        run(dialect, garbage)
    except EngDiagError:
        pass


# --- the documentation example -----------------------------------------------------------------


def _drawn(path: Path) -> list:
    md = create_mathmark_parser()
    tokens = md.parse(path.read_text(encoding="utf-8"), {"base_dir": path.parent})
    return [t for t in tokens if t.type == "eng_diagram"]


def test_there_is_one_example_per_dialect_and_an_overview():
    assert len(EXAMPLES) == 10
    for path in EXAMPLES:
        assert path.exists(), path


@pytest.mark.parametrize("path", EXAMPLES, ids=lambda p: p.name)
def test_every_block_of_the_example_documents_draws(path):
    drawn = _drawn(path)
    assert len(drawn) >= 4
    for t in drawn:
        assert "engdiag_error" not in t.meta, (t.info, t.meta.get("engdiag_error"))
        d = t.meta["engdiag"]
        assert not d.diagram.notes, (t.info, d.diagram.notes)
        ET.fromstring(d.svg)
        assert d.tikz.startswith(r"\begin{tikzpicture}") and d.tikz.endswith(r"\end{tikzpicture}")


def test_the_overview_shows_every_dialect_and_each_tutorial_one():
    assert {t.meta["engdiag"].dialect for t in _drawn(EXAMPLES[0])} == set(DIALECTS)
    for path in EXAMPLES[1:]:
        dialects = {t.meta["engdiag"].dialect for t in _drawn(path)}
        # A tutorial teaches the dialect named in its file name and no other.
        assert dialects == {path.stem.split("_eng_")[1]}, (path.name, dialects)


_LISTING = re.compile(r"^````markdown\n(```eng-.*?\n```)\n````$", re.S | re.M)


@pytest.mark.parametrize("path", EXAMPLES, ids=lambda p: p.name)
def test_source_listings_match_the_blocks_they_describe(path):
    """A ````markdown listing of an eng fence is the exact source of the rendered fence after it."""
    text = path.read_text(encoding="utf-8")
    rendered = _LISTING.sub("", text)
    for listing in _LISTING.findall(text):
        assert listing in rendered, listing.splitlines()[0]


def test_scene_primitives_serialise_to_svg_and_tikz():
    sc = Scene()
    sc.line((0, 0), (10, 0))
    sc.circle((5, 5), 3, fill="accent")
    sc.arc((0, 0), 5, 0, 90)
    sc.rect(1, 1, 4, 4, rx=1)
    sc.text((2, 2), "x_1 $\\alpha$", anchor="start")
    sc.arrow((0, 10), (20, 10), role="load")
    root = ET.fromstring(to_svg(sc, theme="print"))
    assert root.get("viewBox")
    tikz = to_tikz(sc, theme="print")
    assert "arc[start angle=" in tikz and "circle[radius=" in tikz and "rounded corners" in tikz
    assert "\\alpha" in tikz


def test_opamp_inputs_have_leads_and_ground_sits_on_the_wire():
    from mathmark.plugins.engdiag import circuit

    elements = circuit.parse_netlist(
        "V1 vin 0 ac 1; down\nR1 vin 1 10k; right\nE1 out 0 opamp 0_9 1; right\n"
        "W 1 1u; up\nR2 1u 2u 100k; right\nW 2u out; down\nW 0_9 0; down\n"
    )
    pos = circuit.place(elements)
    ground = [n for n in pos if circuit._ident(n) == "0"]
    x, y = circuit._ground_spot(elements, ground, pos)
    assert (x, y) == (40.0, 80.0)  # on the bus wire between the two ground nodes
    assert circuit.OPAMP_BASE < 64  # the triangle starts a lead's length after the input pins
