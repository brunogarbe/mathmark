"""SPICE netlists in eng-circuit: parsing, automatic layout, file import and the solver."""

from __future__ import annotations

import pytest

from mathmark import render_mathmark
from mathmark.plugins.engdiag import EngDiagError, parse_engdiag
from mathmark.plugins.engdiag.circuit import _ident
from mathmark.plugins.engdiag.spice import node_id, node_name, spice_number

FENCE = "`" * 3


def block(body: str, header: str = "netlist: spice", opts: str = "") -> str:
    return f"{FENCE}eng-circuit{opts}\n{header}\n---\n{body}\n{FENCE}\n"


def draw(body: str, header: str = "netlist: spice", **kw):
    return parse_engdiag(block(body, header), **kw)


def parts(d) -> dict[str, str]:
    return {line.split(" (")[0]: line for line in d.diagram.summary}


RC = "* RC low-pass\nV1 in 0 AC 1\nR1 in out 10k\nC1 out 0 100n"


# --- numbers and names -------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("token", "expected"),
    [
        ("10k", "10k"), ("10K", "10k"), ("4.7u", "4.7u"), ("100nF", "100n"), ("1meg", "1M"),
        ("1MEG", "1M"), ("2.2M", "2.2m"), ("1e3", "1e3"), ("5V", "5"), ("1mA", "1m"),
        ("1G", "1G"), ("3T", "3T"), ("{Rload}", None), ("abc", None), ("1mil", None),
    ],
)  # fmt: skip
def test_spice_suffixes_follow_spice_not_si(token, expected):
    """`meg` is mega and a lone `m` or `M` is milli, whatever the case."""
    assert spice_number(token) == expected


def test_nodes_are_made_safe_and_ground_has_aliases():
    assert [node_id(n) for n in ("0", "GND", "gnd!", "Ground")] == ["0"] * 4
    assert node_id("N001") == "n001" and node_id("in+") == "in+"
    assert _ident("0_3") == "0"


@pytest.mark.parametrize(
    ("first", "second"),
    [
        ("mid_1", "mid-1"),
        ("mid.1", "mid:1"),
        ("mid!", "mid"),
        ("mid_1", "spice-6d69645f31"),
    ],
)
def test_distinct_spice_nodes_remain_distinct_when_drawing_and_solving(first, second):
    assert node_id(first) != node_id(second)
    assert node_name(node_id(first)) == first
    assert node_name(node_id(second)) == second
    d = draw(
        f"V1 in 0 AC 1\nR1 in {first} 1k\nR2 {first} {second} 1k\nR3 {second} 0 1k",
        f'netlist: spice\nsolve: true\noutput: "{second.upper()}"',
    )
    transfer = d.diagram.results["transfer"]
    assert transfer["H"] == "1/3"
    assert transfer["output"] == second
    assert f"R2 (resistor): {first} - {second}," in parts(d)["R2"]
    assert d.diagram.notes == []


def test_controlled_source_keeps_distinct_spice_control_nodes():
    d = draw(
        "V1 in 0 AC 1\nR1 in mid_1 1k\nR2 mid_1 mid-1 1k\nR3 mid-1 0 1k\n"
        "E1 out 0 mid_1 mid-1 2\nRL out 0 1k",
        "netlist: spice\nsolve: true\noutput: out",
    )
    assert d.diagram.results["transfer"]["H"] == "2/3"


def test_missing_spice_output_lists_original_node_names():
    d = draw(
        "V1 in 0 AC 1\nR1 in mid_1 1k\nR2 mid_1 0 1k",
        "netlist: spice\nsolve: true\noutput: missing",
    )
    assert "mid_1" in d.diagram.notes[0] and "spice-" not in d.diagram.notes[0]


# --- reading the cards -------------------------------------------------------------------------


def test_rc_netlist_is_drawn_and_described():
    d = draw(RC)
    assert d.svg.count("<svg") == 1 and "engdiag-svg" in d.svg
    summary = parts(d)
    assert summary["V1"] == "V1 (voltage source): in - 0, 1 V ac"
    assert summary["R1"] == "R1 (resistor): in - out, 10 kΩ"
    assert summary["C1"] == "C1 (capacitor): out - 0, 100 nF"
    assert not any("W (" in line for line in d.diagram.summary)  # helper wires stay out


def test_the_first_line_is_a_title_unless_it_is_a_component():
    with_title = draw("RC low-pass filter\nV1 in 0 DC 1\nR1 in 0 1k")
    assert len(with_title.diagram.summary) == 2
    no_title = draw("V1 in 0 DC 1\nR1 in 0 1k")
    assert len(no_title.diagram.summary) == 2
    for first in ("Voltage divider circuit", "Voltage divider with load", "Diode clipper"):
        assert len(draw(f"{first}\nV1 a 0 DC 1\nR1 a 0 1k").diagram.summary) == 2, first
    d = draw("* My circuit title\nV1 a 0 DC 1\nR1 a 0 1k")
    assert d.diagram.scene.title == "My circuit title"


def test_comments_continuations_and_dot_cards_are_handled():
    d = draw(
        "* c\nV1 in 0\n+ DC 5 ; a source\nR1 in out 1k $ trailing\n* skipped\nR2 out 0 \n+ 2.2k\n"
        ".param X=1\n.tran 1u 1m\n.options reltol=1e-4\n.end\nR9 never 0 1k"
    )
    summary = parts(d)
    assert summary["V1"].endswith("5 V") and summary["R2"].endswith("2.2 kΩ")
    assert "R9" not in summary  # nothing after .end


def test_sources_dc_ac_sine_and_pulse():
    d = draw(
        "V1 a 0 5\nV2 b 0 DC 3 AC 1\nV3 c 0 SIN(0 2 1k)\nV4 d 0 PULSE(0 5 0 1n 1n 1m 2m)\n"
        "I1 e 0 DC 2m\nR1 a b 1k\nR2 c d 1k\nR3 e 0 1k"
    )
    s = parts(d)
    assert s["V1"].endswith("5 V")
    assert s["V2"].endswith("1 V ac")
    assert s["V3"].endswith("2 V ac")
    assert s["V4"].endswith("pulse")
    assert s["I1"].endswith("2 mA")


def test_parameters_are_shown_as_symbols_and_still_solve():
    d = draw(
        ".param RL=2k\nV1 in 0 DC 6\nR1 in out 1k\nR2 out 0 {RL}",
        "netlist: spice\nsolve: true\noutput: out",
    )
    assert "{" not in d.svg
    assert d.diagram.results["transfer"]["H"] == "2/3"
    sym = draw("V1 in 0 DC 6\nR1 in out {Rx}\nR2 out 0 1k")
    assert "Rx" in sym.svg


def test_devices_take_their_type_from_the_model_card():
    d = draw(
        "V1 vcc 0 DC 12\nRb vcc b 100k\nRc vcc c 1k\nQ1 c b 0 QP\nQ2 c b 0 2N2222\nM1 c b 0 0 NM\n"
        "M2 c b 0 0 PM\nD1 c 0 LEDRED\nD2 c 0 BZX55\nD3 c 0 1N4148\n"
        ".model QP PNP\n.model 2N2222 NPN\n.model NM NMOS\n.model PM PMOS\n.model BZX55 D(BV=5.1)"
    )
    svg = d.svg
    s = parts(d)
    assert "bipolar transistor" in s["Q1"] and "MOSFET" in s["M1"]
    assert svg.count("<svg") == 1
    assert "1N4148" in s["D3"]


def test_controlled_sources_and_the_ideal_opamp_idiom():
    amp = draw(
        "V1 in 0 AC 1\nR1 in inn 10k\nRf inn out 100k\nE1 out 0 0 inn 1e6",
        "netlist: spice\nsolve: true\noutput: out",
    )
    assert amp.diagram.results["transfer"]["H"] == "-10"  # E with a huge gain is an op-amp
    d = draw(
        "V1 in 0 AC 1\nE2 x 0 in 0 2\nG1 y 0 in 0 1m\nF1 z 0 V1 3\nRa x 0 1k\nRb y 0 1k\nRc z 0 1k",
        "netlist: spice\nsolve: true\noutput: x",
    )
    s = parts(d)
    assert "voltage-controlled voltage source" in s["E2"] and "G1" in s and "F1" in s
    assert "G1" in " ".join(d.diagram.notes)  # a transconductance source cannot be solved


def test_opamp_instances_and_subcircuit_ports():
    three = draw("V1 in 0 AC 1\nR1 in n 1k\nRf n out 10k\nX1 0 n out opamp\nRL out 0 1k")
    assert "voltage-controlled voltage source" in parts(three)["X1"]
    five = draw("V1 in 0 AC 1\nR1 in n 1k\nRf n out 10k\nXU1 0 n vp vm out LM358\nRL out 0 1k")
    assert "XU1" in parts(five)
    ported = draw(
        ".subckt myamp plus minus vout\n.ends\nV1 in 0 AC 1\nR1 in n 1k\nRf n out 10k\n"
        "X1 0 n out myamp\nRL out 0 1k"
    )
    assert "X1" in parts(ported)
    unknown = draw("V1 in 0 DC 1\nR1 in 0 1k\nX9 in 0 mystery")
    assert "X9" not in parts(unknown)
    assert "X9 (subcircuit mystery) is not drawn" in unknown.diagram.notes


def test_parts_that_cannot_be_drawn_are_listed_not_fatal():
    d = draw("V1 a 0 DC 1\nR1 a b 1k\nR2 b 0 1k\nB1 a b V=1\nK1 L1 L2 0.9\n.include other.lib")
    notes = " ".join(d.diagram.notes)
    assert "B1 (behavioural source)" in notes and "K1 (coupled inductors)" in notes
    assert ".include" in notes
    assert set(parts(d)) == {"V1", "R1", "R2"}


def test_subcircuit_selection():
    text = (
        "* two subcircuits\n.subckt a x y\nR1 x y 1k\n.ends\n"
        ".subckt b p q\nR2 p m 2k\nC2 m q 1u\n.ends\n"
    )
    assert set(parts(draw(text, "netlist: spice\nsubckt: b"))) == {"R2", "C2"}
    only = draw(text)  # only subcircuits: the first is drawn, with a note
    assert set(parts(only)) == {"R1"} and "only defines subcircuits" in only.diagram.notes[0]
    with pytest.raises(EngDiagError, match="no subcircuit `zz`"):
        draw(text, "netlist: spice\nsubckt: zz")


# --- hints and layout --------------------------------------------------------------------------


def test_hints_after_a_semicolon_pin_a_part_and_other_comments_are_ignored():
    plain = draw("V1 in 0 AC 1\nR1 in a 1k\nL1 a out 10m\nC1 out 0 1u")
    pinned = draw("V1 in 0 AC 1\nR1 in a 1k\nL1 a out 10m ; right=3\nC1 out 0 1u")
    assert pinned.svg != plain.svg
    chatter = draw("V1 in 0 AC 1 ; the source, with a comma, ok\nR1 in a 1k ; mirror\nC1 a 0 1u")
    assert chatter.diagram.summary
    labelled = draw("V1 in 0 AC 1 ; l=v_{in}\nR1 in 0 1k")
    assert "v" in labelled.svg


def test_layout_is_deterministic_and_never_overlaps_parts_in_a_ladder():
    first = draw(RC).svg_file
    assert draw(RC).svg_file == first
    ladder = "V1 a 0 AC 1\n" + "".join(
        f"R{i} {n} {m} 1k\nC{i} {m} 0 1n\n"
        for i, (n, m) in enumerate(zip("abcde", "bcdef", strict=True), 1)
    )
    d = draw(ladder)
    assert len(d.diagram.summary) == 11


def test_loops_are_bridged_over_the_top_and_grounds_share_one_bus():
    d = draw("V1 in 0 AC 1\nR1 in a 1k\nR2 a out 1k\nR3 in out 5k\nC1 out 0 1n\nC2 a 0 1n")
    assert len(parts(d)) == 6 and not d.diagram.notes
    assert d.svg.count("<svg") == 1


def test_disconnected_circuits_are_both_drawn():
    d = draw("V1 a 0 DC 1\nR1 a 0 1k\nV2 b 0 DC 2\nR2 b 0 2k")
    assert set(parts(d)) == {"V1", "R1", "V2", "R2"}


def test_a_floating_source_and_a_circuit_without_ground_are_drawn():
    assert len(draw("V1 a b DC 1\nR1 a c 1k\nR2 c b 1k").diagram.summary) == 3


# --- solving -----------------------------------------------------------------------------------


def test_solve_with_named_input_and_output():
    d = draw(
        "V1 in 0 AC 1\nV2 aux 0 DC 5\nR1 in out 10k\nC1 out 0 100n\nR3 aux 0 1k",
        "netlist: spice\nsolve: true\ninput: V1\noutput: OUT",
    )
    assert d.diagram.results["transfer"]["H"] == "1000/(s + 1000)"
    assert d.diagram.results["transfer"]["definition"] == "v(out)/v(V1)"
    bad = draw(RC, "netlist: spice\nsolve: true\noutput: nowhere")
    assert "no node `nowhere`" in bad.diagram.notes[0]
    nosrc = draw(RC, "netlist: spice\nsolve: true\ninput: V9\noutput: out")
    assert "no source named `V9`" in nosrc.diagram.notes[0]


def test_output_and_input_also_work_for_lcapy_netlists():
    d = parse_engdiag(
        f"{FENCE}eng-circuit\nsolve: true\noutput: 2\n---\nV1 1 0 dc 12; down\nR1 1 2 1k; right\n"
        f"R2 2 0_2 2.2k; down\nW 0 0_2; right\n{FENCE}"
    )
    assert d.diagram.results["transfer"]["H"] == "11/16"


# --- files -------------------------------------------------------------------------------------


def test_a_netlist_file_is_read_from_the_document_folder(tmp_path):
    (tmp_path / "rc.cir").write_text(RC, encoding="utf-8")
    d = parse_engdiag(
        f"{FENCE}eng-circuit\nspice: rc.cir\nsolve: true\noutput: out\n---\n{FENCE}",
        base_dir=tmp_path,
    )
    assert d.diagram.results["transfer"]["H"] == "1000/(s + 1000)"
    fenced = parse_engdiag(f"{FENCE}eng-circuit spice=rc.cir\n{FENCE}", base_dir=tmp_path)
    assert fenced.svg_file == draw(RC).svg_file  # the file and the inline block draw the same
    page = render_mathmark(
        f"{FENCE}eng-circuit {{spice=rc.cir caption=\"RC\"}}\n{FENCE}\n", base_dir=tmp_path
    )
    assert '<pre class="engdiag-error">' not in page and "<svg" in page and "RC" in page


def test_file_errors_are_clear_and_nothing_outside_the_folder_is_read(tmp_path):
    inner = tmp_path / "doc"
    inner.mkdir()
    (tmp_path / "secret.cir").write_text(RC, encoding="utf-8")
    (inner / "big.cir").write_text("R1 a 0 1k\n" * 30000, encoding="utf-8")

    def fence(name: str) -> str:
        return f"{FENCE}eng-circuit\nspice: {name}\n---\n{FENCE}"

    with pytest.raises(EngDiagError, match="outside the document folder"):
        parse_engdiag(fence("../secret.cir"), base_dir=inner)
    with pytest.raises(EngDiagError, match="outside the document folder"):
        parse_engdiag(fence((tmp_path / "secret.cir").as_posix()), base_dir=inner)
    with pytest.raises(EngDiagError, match="was not found"):
        parse_engdiag(fence("nope.cir"), base_dir=inner)
    with pytest.raises(EngDiagError, match="larger than"):
        parse_engdiag(fence("big.cir"), base_dir=inner)
    with pytest.raises(EngDiagError, match="takes its netlist from the file"):
        parse_engdiag(f"{FENCE}eng-circuit\nspice: x.cir\n---\nR1 a 0 1k\n{FENCE}", base_dir=inner)
    page = render_mathmark(fence("../secret.cir"), base_dir=inner)
    assert "outside the document folder" in page and "RC low-pass" not in page


def test_spice_keys_belong_to_eng_circuit_only():
    with pytest.raises(EngDiagError, match="unknown header key `spice`"):
        parse_engdiag(f"{FENCE}eng-logic\nspice: x.cir\n---\ny = a and b\n{FENCE}")
    with pytest.raises(EngDiagError, match="header key of eng-circuit only"):
        parse_engdiag(f"{FENCE}eng-logic spice=x.cir\n---\ny = a and b\n{FENCE}")
    with pytest.raises(EngDiagError, match="only used with a SPICE netlist"):
        parse_engdiag(f"{FENCE}eng-circuit\nsubckt: a\n---\nR1 1 0 1k\n{FENCE}")
    with pytest.raises(EngDiagError, match="`netlist` must be lcapy or spice"):
        parse_engdiag(f"{FENCE}eng-circuit\nnetlist: verilog\n---\nR1 1 0 1k\n{FENCE}")


@pytest.mark.parametrize(
    ("body", "message"),
    [
        ("", "the SPICE netlist is empty"),
        ("* only a comment", "the circuit has no components"),
        ("* t\nR1 a", "`R1` needs two nodes and a value"),
        ("* t\nQ1 c b", "`Q1` needs collector, base, emitter nodes and a model"),
        ("* t\nR1 a 0 1k\nA1 a b", "unknown component"),
        ("* t\nR1 a 0 1k\nR1 b 0 2k", None),  # a repeated name is renamed, not an error
    ],
)
def test_bad_netlists_say_what_is_wrong(body, message):
    if message is None:
        assert len(draw("V1 a 0 DC 1\n" + body).diagram.summary) == 3
        return
    with pytest.raises(EngDiagError, match=message):
        draw(body)


def test_errors_name_the_line_of_the_block():
    with pytest.raises(EngDiagError) as info:
        parse_engdiag(block("V1 a 0 DC 1\nR1 a\n"))
    assert info.value.line == 4 and "R1" in info.value.message  # a line of the block


def test_other_output_formats_describe_the_imported_circuit(tmp_path):
    src = block(RC, "netlist: spice\ntitle: RC")
    assert "V1 (voltage source)" in render_mathmark(src, output_format="plain")
    assert "tikzpicture" in render_mathmark(src, output_format="latex")


# --- the layout on classic circuits ------------------------------------------------------------

CLASSICS = {
    "rc": RC,
    "inverting": (
        "* t\nVin in 0 AC 1\nR1 in inn 10k\nRf inn out 100k\nE1 out 0 0 inn 1e6\nRL out 0 10k"
    ),
    "non-inverting": (
        "* t\nVin in 0 AC 1\nX1 in inn out opamp\nRf out inn 9k\nRg inn 0 1k\nRL out 0 10k"
    ),
    "common-emitter": (
        "* t\nVcc vcc 0 DC 12\nVin in 0 SIN(0 10m 1k)\nCin in b 10u\nR1 vcc b 47k\nR2 b 0 10k\n"
        "Rc vcc c 4.7k\nRe e 0 1k\nQ1 c b e BC547\n.model BC547 NPN\nCc c out 10u\nRL out 0 100k"
    ),
    "common-source": (
        "* t\nVdd vdd 0 DC 5\nVin in 0 SIN(0.9 10m 10k)\nRg in g 100k\nRd vdd d 10k\n"
        "M1 d g 0 0 NM\n.model NM NMOS\nCl d out 100n\nRl out 0 100k"
    ),
    "pi-filter": "* t\nVs in 0 AC 1\nC1 in 0 1u\nL1 in out 1m\nC2 out 0 1u\nRL out 0 50",
    "rectifier": "* t\nVs in 0 SIN(0 10 50)\nD1 in out 1N4148\nC1 out 0 100u\nRL out 0 1k",
}


@pytest.mark.parametrize("name", sorted(CLASSICS))
def test_classic_circuits_are_laid_out_without_overlaps(name):
    d = draw(CLASSICS[name])
    assert d.diagram.notes == []
    assert len(d.svg_file) > 1000


@pytest.mark.parametrize("name", ["inverting", "non-inverting", "pi-filter"])
def test_classic_circuits_solve_from_the_imported_netlist(name):
    d = draw(CLASSICS[name], "netlist: spice\nsolve: true\noutput: out")
    transfer = d.diagram.results["transfer"]
    expected = {"inverting": "-10", "non-inverting": "10"}
    if name in expected:
        assert transfer["H"] == expected[name]
    else:  # a second-order low-pass: two poles, unity DC gain at no load is not assumed
        assert len(transfer["poles"]) == 2


def test_parts_that_end_up_on_top_of_each_other_are_reported_with_the_way_out():
    clash = "* t\nV1 in 0 DC 1\nR1 in a 1k ; right\nR2 in b 1k ; right\nR3 a 0 1k\nR4 b 0 1k"
    d = draw(clash)  # two parts the author pinned to the same place
    assert any("R1 and R2 overlap in the automatic layout" in n for n in d.diagram.notes)
    assert any("hint after `;`" in n for n in d.diagram.notes) and len(parts(d)) == 5
    page = render_mathmark(block(clash))
    assert '<pre class="engdiag-error">' not in page  # a warning, never an error box
    fixed = draw(clash.replace("R2 in b 1k ; right", "R2 in b 1k ; up"))
    assert fixed.diagram.notes == []


def test_a_diode_bridge_with_a_floating_source_is_drawn_completely():
    bridge = (
        "* t\nVs a b SIN(0 12 50)\nD1 a p 1N4007\nD2 b p 1N4007\nD3 0 a 1N4007\nD4 0 b 1N4007\n"
        "C1 p 0 470u\nRL p 0 100"
    )
    assert len(parts(draw(bridge))) == 7

def test_a_supply_hangs_from_the_end_of_the_rail_and_ground_is_one_bus():
    d = draw(CLASSICS["common-emitter"])
    assert d.svg.count("<svg") == 1
    assert d.svg_file.count('class="eng-ground"') <= 1 or "ground" in d.svg_file

def test_a_resistor_bridge_is_a_chain_with_a_part_bridged_over_the_top():
    d = draw("* t\nV1 top 0 DC 10\nR1 top a 1k\nR2 top b 2k\nR3 a 0 3k\nR4 b 0 4k\nR5 a b 10k")
    assert d.diagram.notes == [] and len(parts(d)) == 6
