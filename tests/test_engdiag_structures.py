"""EngDiag: `eng-beam` (beams, frames, trusses) and `eng-plot` (response and signal plots)."""

from __future__ import annotations

import math
from xml.etree import ElementTree as ET

import pytest

from mathmark.plugins.engdiag import EngDiagError, draw
from mathmark.plugins.engdiag.ratfun import parse_rat

SVG = "{http://www.w3.org/2000/svg}"


def run(dialect: str, body: str):
    return draw(dialect, body, {})


def results(dialect: str, body: str) -> dict:
    return run(dialect, body).diagram.results


# --- beams: closed-form checks --------------------------------------------------------------------

SIMPLE = """\
solve: true
show: [diagram, shear, moment, deflection]
---
beam AB  L=6m  E=200GPa  I=8e-6m^4
support pin     @0
support roller  @6m
load point  -10kN    @2m
load udl    -5kN/m   @2m..6m
moment       3kN*m   @4m  ccw
"""


def test_simply_supported_beam_matches_statics():
    r = results("beam", SIMPLE)
    # moments about A: 6 R_B - 10*2 - 20*4 + 3 = 0
    assert r["reactions"]["B_y"] == pytest.approx(97e3 / 6)
    assert r["reactions"]["A_y"] == pytest.approx(30e3 - 97e3 / 6)
    assert "A_x" not in r["reactions"]  # no horizontal load, no horizontal reaction
    # the largest moment is where the shear changes sign, 2.7667 m from A
    x = 2 + (13833.33 - 10000) / 5000
    expected = 13833.333 * x - 10000 * (x - 2) - 5000 * (x - 2) ** 2 / 2
    assert r["max_moment_Nm"] == pytest.approx(expected, rel=1e-3)
    assert r["status"] == "statically determinate"


def test_uniform_load_deflection_and_cantilever_formulas():
    udl = results(
        "beam",
        "show: [deflection]\n---\nbeam AB L=4m E=200GPa I=8e-6m^4\nsupport pin @0\n"
        "support roller @4m\nload udl -6kN/m @0..4m",
    )
    ei = 200e9 * 8e-6
    assert udl["max_deflection_mm"] == pytest.approx(-5 * 6e3 * 4**4 / (384 * ei) * 1000, rel=1e-6)
    cant = results(
        "beam",
        "show: [deflection]\n---\nbeam C L=3m E=200GPa I=8e-6m^4\nsupport fixed @0\n"
        "load point -5kN @3m\nload udl -2kN/m @0..3m",
    )
    tip = 5e3 * 3**3 / (3 * ei) + 2e3 * 3**4 / (8 * ei)
    assert cant["max_deflection_mm"] == pytest.approx(-tip * 1000, rel=1e-6)
    assert cant["reactions"]["M_A"] == pytest.approx(5e3 * 3 + 2e3 * 3 * 1.5)


def test_indeterminate_beams_follow_the_textbook_values():
    propped = results(
        "beam",
        "solve: true\n---\nbeam AB L=4m\nsupport fixed @0\nsupport roller @4m\n"
        "load udl -10kN/m @0..4m",
    )
    w, length = 10e3, 4.0
    assert propped["reactions"]["B_y"] == pytest.approx(3 * w * length / 8)
    assert propped["reactions"]["A_y"] == pytest.approx(5 * w * length / 8)
    assert propped["reactions"]["M_A"] == pytest.approx(w * length**2 / 8)
    assert "1st degree" in propped["status"]
    three = results(
        "beam",
        "solve: true\n---\nbeam AB L=8m\nsupport pin @0\nsupport roller @4m\nsupport roller @8m\n"
        "load udl -10kN/m @0..8m",
    )  # two equal spans: the middle support carries 10 wL/8
    assert three["reactions"]["B_y"] == pytest.approx(10 * 10e3 * 4 / 8)
    assert sum(three["reactions"].values()) == pytest.approx(80e3)


def test_a_beam_fixed_at_both_ends_has_no_free_node_and_still_solves():
    # Both end nodes are restrained, so there is nothing to solve for: the reactions are the
    # fixed-end forces wL/2 and wL^2/12 and every displacement is zero except along the beam.
    r = results(
        "beam",
        "solve: true\nshow: [deflection]\n---\nbeam AB L=6m E=200GPa I=8e-6m^4\n"
        "support fixed @0\nsupport fixed @6m\nload udl -8kN/m @0..6m",
    )
    w, length, ei = 8e3, 6.0, 200e9 * 8e-6
    assert r["reactions"]["A_y"] == pytest.approx(w * length / 2)
    assert r["reactions"]["B_y"] == pytest.approx(w * length / 2)
    assert r["reactions"]["M_A"] == pytest.approx(w * length**2 / 12)
    assert r["reactions"]["M_B"] == pytest.approx(-w * length**2 / 12)
    assert r["max_moment_Nm"] == pytest.approx(-w * length**2 / 12)  # hogging at the walls
    assert r["max_deflection_mm"] == pytest.approx(-w * length**4 / (384 * ei) * 1000, rel=1e-6)
    assert "2nd degree" in r["status"]


def test_ramp_loads_and_horizontal_loads():
    ramp = results(
        "beam",
        "solve: true\n---\nbeam AB L=6m\nsupport pin @0\nsupport roller @6m\n"
        "load ramp -0kN/m -6kN/m @0..6m",
    )  # a triangle growing to the right: R_A = wL/6, R_B = wL/3
    assert ramp["reactions"]["A_y"] == pytest.approx(6e3 * 6 / 6)
    assert ramp["reactions"]["B_y"] == pytest.approx(6e3 * 6 / 3)
    axial = results(
        "beam",
        "solve: true\n---\nbeam AB L=4m\nsupport pin @0\nsupport roller @4m\n"
        "load point 8kN @2m right",
    )
    assert axial["reactions"]["A_x"] == pytest.approx(-8e3)
    with pytest.raises(EngDiagError, match="holds the beam horizontally"):
        run(
            "beam",
            "solve: true\n---\nbeam AB L=4m\nsupport roller @0\nsupport roller @4m\n"
            "load point 8kN @2m right",
        )


# --- frames and trusses ----------------------------------------------------------------------

PORTAL = """\
show: [diagram, moment, displaced]
---
node A (0,0);  node B (0,4m);  node C (6m,4m);  node D (6m,0)
member AB E=200GPa I=8e-5m^4;  member BC E=200GPa I=8e-5m^4;  member CD E=200GPa I=8e-5m^4
support fixed A;  support fixed D
load point  -20kN @BC.mid
load point   5kN  @B  right
"""

TRUSS = """\
show: [diagram, axial]
---
node A (0,0); node B (4m,0); node C (8m,0); node D (2m,3m); node E (6m,3m)
member AB truss; member BC truss; member AD truss; member DB truss
member BE truss; member EC truss; member DE truss
support pin A; support roller C
load point -30kN @D
load point -30kN @E
"""


def test_portal_frame_is_in_equilibrium_and_indeterminate():
    r = results("beam", PORTAL)
    reactions = r["reactions"]
    assert reactions["A_x"] + reactions["D_x"] + 5e3 == pytest.approx(0, abs=1e-6)
    assert reactions["A_y"] + reactions["D_y"] == pytest.approx(20e3)
    # moments about A: D_y*6 + D_x*0 + M_A + M_D - 20e3*3 - 5e3*4 (the sway load acts at height 4)
    balance = reactions["M_A"] + reactions["M_D"] + 6 * reactions["D_y"] - 20e3 * 3 - 5e3 * 4
    assert balance == pytest.approx(0, abs=1e-3)
    assert "3rd degree" in r["status"]
    assert r["displacement_scale"] > 1


def test_truss_member_forces():
    r = results("beam", TRUSS)
    n = r["axial_forces_N"]
    assert r["reactions"]["A_y"] == pytest.approx(30e3) and r["reactions"]["C_y"] == pytest.approx(
        30e3
    )
    end_diagonal = 30e3 * math.sqrt(13) / 3  # sin(angle) = 3 / sqrt(13)
    assert n["AD"] == pytest.approx(-end_diagonal) and n["EC"] == pytest.approx(-end_diagonal)
    assert n["DB"] == pytest.approx(0, abs=1e-6) and n["BE"] == pytest.approx(0, abs=1e-6)
    assert n["AB"] == pytest.approx(20e3) and n["DE"] == pytest.approx(
        -20e3
    )  # tension, compression
    assert results("beam", TRUSS.replace("support roller C", "support pin C"))["status"] != ""


def test_beam_drawings_are_valid_and_aligned():
    d = run("beam", SIMPLE)
    root = ET.fromstring(d.svg)
    assert root.tag == SVG + "svg"
    assert "Shear force V" in d.svg and "Bending moment M" in d.svg and "Deflection" in d.svg
    assert d.tikz.startswith(r"\begin{tikzpicture}")
    frame = run("beam", PORTAL)
    assert frame.svg.count("<path") > 100 and "Displaced shape" in frame.svg
    assert "kN" in "".join(frame.diagram.summary)


@pytest.mark.parametrize(
    "body, message",
    [
        ("beam AB L=4m\nsupport roller @2m", "unstable"),
        ("beam AB L=4m\nsupport pin @0\nsupport roller @4m\nshow", "unknown statement"),
        ("beam AB L=4m\nnode A (0,0)", "either `beam` or"),
        ("beam AB L=4m\nsupport fixed @2m", "at one end"),
        ("beam AB L=4m\nsupport pin @0\nsupport pin @0m", "two supports"),
        ("beam AB L=4m\nload point -1kN @5m", "outside the beam"),
        ("beam AB L=4m\nload point -1kN", "write `load point"),
        ("beam AB L=4m\nload udl -1kN/m @3m..1m", "left to right"),
        ("beam AB L=4m\nload point 1m @1m", "expected a force"),
        ("beam AB L=4m E=3m", "expected a pressure"),
        ("node A (0,0)\nnode B (1m,0)\nmember AC", "two defined nodes"),
        ("node A (0,0)\nnode B (1m,0)\nmember AB\nmember AB", "defined twice"),
        ("node A (0,0)\nnode B (1m,0)\nmember AB truss\nmember BA", "all `truss`"),
        ("node A (0,0)\nnode B (1m,0)\nmember AB truss\nsupport fixed A", "pin and roller"),
        ("node A (0,0)\nnode B (1m,0)\nmember AB\nload udl -1kN/m @XY", "name of a member"),
        ("hello", "describe a `beam"),
    ],
)
def test_beam_errors(body, message):
    solve = "solve: true\n---\n" if "unstable" in message else ""
    with pytest.raises(EngDiagError, match=message):
        run("beam", solve + body)


def test_beam_view_rules():
    with pytest.raises(EngDiagError, match="needs the section properties"):
        run("beam", "show: [deflection]\n---\nbeam AB L=4m\nsupport pin @0\nsupport roller @4m")
    with pytest.raises(EngDiagError, match="`displaced` draws a frame"):
        run("beam", "show: [displaced]\n---\nbeam AB L=4m E=200GPa I=1e-5m^4\nsupport fixed @0")
    with pytest.raises(EngDiagError, match="no bending moment"):
        run("beam", TRUSS.replace("axial", "moment"))
    plain = run("beam", "beam AB L=4m\nsupport pin @0\nsupport roller @4m\nload point -1kN @2m")
    assert plain.diagram.results == {}  # no solve requested, nothing computed


# --- plots ----------------------------------------------------------------------------------


def test_system_expressions_use_names_and_feedback():
    d = run(
        "plot",
        "sys G = 10/(s (s + 2)(s + 5))\nsys T = feedback(G, 1)\npzmap T\nstep series(G, 1/(s + 1))",
    )
    poles = d.diagram.results["pzmap"][0]["poles"]
    assert len(poles) == 3
    # the closed loop of G is 10/(s^3 + 7 s^2 + 10 s + 10), so its poles are those roots
    expected = parse_rat("10/(s^3 + 7 s^2 + 10 s + 10)").poles()
    reals = sorted(round(float(p.split(" ")[0]), 3) for p in poles)
    assert reals == sorted(round(z.real, 3) for z in expected)
    assert sum(float(p.split(" ")[0]) for p in poles) == pytest.approx(-7.0, abs=1e-3)


def test_bode_margins_of_a_type_one_plant():
    r = results("plot", "sys G = 10/(s (s + 2)(s + 5))\nbode G w=0.1..100rad/s margins")["bode"][0]
    assert r["pc"] == pytest.approx(math.sqrt(10), rel=0.01)  # the phase crosses -180 at sqrt(10)
    assert r["gm"] == pytest.approx(20 * math.log10(7), abs=0.01)  # K may grow 7 times
    assert r["pm"] == pytest.approx(55.6, abs=0.5)
    hz = results("plot", "sys G = 1/(s + 1)\nbode G w=0.01..10Hz")["bode"][0]
    assert hz["omega_range"][1] == pytest.approx(20 * math.pi)


def test_step_metrics_match_second_order_theory():
    first = results("plot", "sys G = 1/(s + 1)\nstep G t=0..10s")["step"][0]
    assert first["rise_time"] == pytest.approx(math.log(9), rel=0.03)
    assert first["settling_time"] == pytest.approx(-math.log(0.02), rel=0.03)
    assert first["overshoot_percent"] == pytest.approx(0, abs=1e-6)
    zeta = 0.5
    second = results("plot", "sys G = 1/(s^2 + s + 1)\nstep G")["step"][0]
    assert second["overshoot_percent"] == pytest.approx(
        100 * math.exp(-math.pi * zeta / math.sqrt(1 - zeta**2)), abs=0.7
    )
    unstable = results("plot", "sys G = 1/(s - 1)\nstep G t=0..2s")["step"][0]
    assert unstable["final_value"] is None and "unstable" in unstable["text"]


def test_root_locus_finds_the_stability_limit():
    r = results("plot", "sys G = 10/(s (s + 2)(s + 5))\nrlocus G")["rlocus"][0]
    crossing = r["imaginary_axis_crossing"]
    assert crossing["omega"] == pytest.approx(math.sqrt(10), rel=0.02)
    assert crossing["k"] == pytest.approx(7.0, rel=0.03)  # G already contains the gain 10
    assert sorted(r["poles"]) == sorted(["0", "-2", "-5"])


def test_communications_plots_are_deterministic_and_match_theory():
    body = (
        "constellation qam16 snr=18dB n=3000\neye rrc rolloff=0.35 sps=8 span=2\n"
        "ber [bpsk, qam16] ebn0=0..12dB"
    )
    a, b = run("plot", body), run("plot", body)
    assert a.svg == b.svg  # a fixed seed: the picture never changes
    c = a.diagram.results
    assert c["constellation"][0]["evm_percent"] == pytest.approx(100 * 10 ** (-18 / 20), rel=0.05)
    assert c["ber"][0]["ebn0_db_for_ber_1e-3"]["bpsk"] == pytest.approx(6.79, abs=0.02)
    assert c["ber"][0]["ebn0_db_for_ber_1e-3"]["qam16"] == pytest.approx(10.52, abs=0.05)
    rect = results("plot", "eye rect sps=8")["eye"][0]
    assert rect["eye_opening_percent"] == pytest.approx(
        100, abs=1e-6
    )  # no intersymbol interference
    assert c["eye"][0]["eye_opening_percent"] < 100
    other = run("plot", body.replace("n=3000", "n=3001"))
    assert other.svg != a.svg  # a different block draws different noise


@pytest.mark.parametrize(
    "body, message",
    [
        ("bode", "needs a system"),
        ("sys G = K/(s + 1)\nbode G", "unknown name"),
        ("sys s = 1/(s + 1)", "write `sys G ="),
        ("sys G = 1/(s + 1)\nstep H", "unknown name"),
        ("sys G = 1/(s + 1)\nstep G t=1..5s", "runs from 0"),
        ("sys G = 1/(s + 1)\nbode G w=10..1", "increasing range"),
        ("sys G = 1/(s + 1)\nbode G w=1..10kg", "rad/s or Hz"),
        ("sys G = s^2/(s + 1)\nstep G", "improper"),
        ("sys G = 1\nrlocus G", "at least one pole"),
        ("sys G = 1/(s+1)\nwobble G", "unknown plot"),
        ("constellation qam7", "choose bpsk"),
        ("constellation qpsk snr=loud", "level in dB"),
        ("eye rrc rolloff=2", "between 0 and 1"),
        ("eye cosine", "choose a pulse shape"),
        ("ber [bpsk, foo]", "unknown modulation"),
        ("ber ebn0=0..12dB", "list the modulations"),
        ("", "add a plot"),
    ],
)
def test_plot_errors(body, message):
    with pytest.raises(EngDiagError, match=message):
        run("plot", body)


def test_plot_header_keys_and_layout():
    one = draw("plot", "columns: 1\n---\nsys G = 1/(s + 1)\nbode G\nstep G", {})
    two = draw("plot", "sys G = 1/(s + 1)\nbode G\nstep G", {})
    width = lambda d: float(ET.fromstring(d.svg).get("viewBox").split()[2])  # noqa: E731
    assert width(one) < width(two)
    with pytest.raises(EngDiagError, match="columns"):
        draw("plot", "columns: 5\n---\nsys G = 1/(s + 1)\nbode G", {})
    with pytest.raises(EngDiagError, match="unknown header key `of`"):
        draw("plot", "of: fig-pi\n---\nbode G", {})
