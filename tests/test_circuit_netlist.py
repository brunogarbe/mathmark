"""eng-circuit: ``show: netlist``, rails and net labels, and the added parts."""

from __future__ import annotations

import pytest

from mathmark import render_mathmark
from mathmark.plugins.engdiag import EngDiagError, parse_engdiag
from mathmark.plugins.engdiag.circuit import rail_of
from mathmark.plugins.engdiag.netlist_out import spice_value

FENCE = "`" * 3


def block(body: str, header: str = "", opts: str = "") -> str:
    return f"{FENCE}eng-circuit{opts}\n{header}---\n{body}\n{FENCE}\n"


def listing(body: str, header: str = "show: [diagram, netlist]\n") -> list[str]:
    d = parse_engdiag(block(body, header))
    return d.diagram.results["netlist"].splitlines()


RC = "V1 1 0 ac 1; down\nR1 1 2 10k; right\nC1 2 0_2 100n; down, v=v_o\nW 0 0_2; right"


@pytest.mark.parametrize(
    ("value", "text"),
    [
        (10000, "10k"),
        (1e-7, "100n"),
        (1.5e6, "1.5meg"),
        (2.2e-12, "2.2p"),
        (1, "1"),
        (0.5, "500m"),
        (0, "0"),
    ],
)
def test_spice_values_use_spice_suffixes(value, text):
    assert spice_value(value) == text


def test_netlist_lists_every_part_with_ground_as_zero():
    lines = listing(RC)
    assert lines[0].startswith("*")
    assert "V1 1 0 AC 1" in lines
    assert "R1 1 2 10k" in lines
    assert "C1 2 0 100n" in lines
    assert lines[-1] == ".end"


def test_netlist_is_drawn_in_the_figure():
    html = render_mathmark(block(RC, "show: [diagram, netlist]\n"), standalone=False)
    assert "R1 1 2 10k" in html


def test_netlist_round_trips_through_the_spice_importer():
    rc = block(RC, "solve: true\nshow: [diagram, netlist]\n")
    first = parse_engdiag(rc)
    text = first.diagram.results["netlist"]
    again = parse_engdiag(block(text, "netlist: spice\nsolve: true\noutput: 2\n"))
    assert first.diagram.results["transfer"]["H"] == again.diagram.results["transfer"]["H"]


def test_parts_that_need_a_model_get_one():
    lines = listing("V1 a 0 dc 5\nR1 a b 1k\nD1 b c led\nQ1 c d 0 npn\nM1 c d 0 nmos\nJ1 c d 0 njf")
    assert "D1 b c DLED" in lines
    assert "Q1 c d 0 NPN" in lines
    assert "M1 c d 0 0 NMOS" in lines
    assert "J1 c d 0 NJF" in lines
    assert any(x.startswith(".model DLED") for x in lines)
    assert ".model NJF NJF" in lines


def test_transformer_ammeter_and_fuse_become_spice_cards():
    lines = listing("TF1 1 2 3 4 1:10\nAMETER1 5 6\nFUSE1 6 7 2A")
    assert "LTF1p 1 2 1  ; nominal primary inductance" in lines
    assert "LTF1s 3 4 {((10)/(1))**2}" in lines
    assert "KTF1 LTF1p LTF1s 0.999" in lines
    assert any(x.startswith("VAMETER1 5 6 DC 0") for x in lines)
    assert any(x.startswith("RFUSE1 6 7 1m") for x in lines)


def test_parts_without_a_spice_card_are_commented_and_noted():
    lines = listing("LAMP1 1 2\nXTAL1 2 3 32k\nVMETER1 3 0")
    assert any(x.startswith("* LAMP1") for x in lines)
    assert any(x.startswith("* note: LAMP1") for x in lines)
    assert not any(x.startswith("LAMP1") for x in lines)


def test_unsupported_netlist_value_is_a_note_not_a_crash():
    lines = listing("V1 1 0 dc Vs\nR1 1 0 R_load")
    assert any("no numeric value" in x for x in lines)
    assert "R1 1 0 {R_load}" in lines


# -- rails, grounds, net labels ---------------------------------------------------------------


@pytest.mark.parametrize("name", ["vcc", "VDD", "vee", "vss", "+5v", "+12V", "-5v"])
def test_supply_rail_names_are_recognised(name):
    assert rail_of(name) is not None


@pytest.mark.parametrize("name", ["0", "1", "out", "gnd2", "mid"])
def test_ordinary_node_names_are_not_rails(name):
    assert rail_of(name) is None


def test_rails_and_grounds_are_drawn_at_their_nodes():
    src = "V1 vcc 0 dc 5; down\nR1 vcc 2 1k; right\nR2 chassis 7 1k\nR3 7 sgnd 1k\nR4 earth 9 1k"
    svg = render_mathmark(block(src), standalone=False)
    assert "CC" in svg  # the V_CC rail label


def test_a_rail_name_is_the_spice_node_name():
    lines = listing("V1 vcc 0 dc 5; down\nR1 vcc 2 1k; right\nR2 2 vee 1k")
    assert "V1 vcc 0 DC 5" in lines
    assert "R2 2 vee 1k" in lines


NET_SRC = (
    "V1 1 0 ac 1; down\nR1 1 2 1k; right\nnet 2 mid; up\n"
    "C1 5 0_2 1u; down, v=v_o\nW 0 0_2; right\nR9 7 5 1; right\nnet 7 mid"
)


def test_net_labels_with_one_name_are_one_node_in_the_solution():
    d = parse_engdiag(block(NET_SRC, "solve: true\nshow: [diagram, transfer]\n"))
    # R1 reaches the capacitor through the label alone: a divider R1 + R9 into C1
    assert "s" in d.diagram.results["transfer"]["H"]
    joined = parse_engdiag(
        block(
            "V1 1 0 ac 1; down\nR1 1 2 1k; right\nR9 2 5 1; right\n"
            "C1 5 0_2 1u; down, v=v_o\nW 0 0_2; right",
            "solve: true\n",
        )
    )
    assert d.diagram.results["transfer"]["H"] == joined.diagram.results["transfer"]["H"]


def test_net_labels_name_the_node_in_the_listing():
    lines = listing(NET_SRC)
    assert "R1 1 mid 1k" in lines
    assert "R9 mid 5 1" in lines


def test_net_label_on_an_unplaced_node_is_an_error():
    with pytest.raises(EngDiagError):
        parse_engdiag(block("net 9 lonely\nR1 1 0 1k"))


# -- the added parts --------------------------------------------------------------------------


@pytest.mark.parametrize(
    "line",
    [
        "J1 2 1 0 njf",
        "J1 2 1 0 pjf",
        "TF1 1 2 3 4 1:10",
        "FUSE1 1 0 2A",
        "LAMP1 1 0",
        "XTAL1 1 0 32.768k",
        "VMETER1 1 0",
        "AMETER1 1 0",
        "R1 1 0 1k; variable",
        "C1 1 0 1u; variable",
        "L1 1 0 1m; variable",
    ],
)
def test_new_parts_draw(line):
    html = render_mathmark(block("V1 9 0 dc 1\n" + line), standalone=False)
    assert "<svg" in html and "engdiag-error" not in html


def test_variable_flag_adds_an_arrow():
    plain = render_mathmark(block("R1 1 0 1k; right"), standalone=False)
    var = render_mathmark(block("R1 1 0 1k; right, variable"), standalone=False)
    assert len(var) > len(plain)


def test_bad_transformer_ratio_and_jfet_type_are_errors():
    with pytest.raises(EngDiagError):
        parse_engdiag(block("TF1 1 2 3 4 abc:::"))
    with pytest.raises(EngDiagError):
        parse_engdiag(block("J1 2 1 0 nmos"))


def test_jfet_in_a_spice_import_keeps_its_cards():
    src = (
        "* amp\nV1 in 0 AC 1\nR1 in g 10k\nJ1 d g 0 JMOD\nRd vdd d 2k\n"
        "Vdd vdd 0 DC 12\n.model JMOD NJF(VTO=-2)"
    )
    d = parse_engdiag(block(src, "netlist: spice\nshow: [diagram, netlist]\n"))
    text = d.diagram.results["netlist"]
    assert "J1 d g 0 JMOD" in text
    assert ".model JMOD NJF(VTO=-2)" in text


def test_unknown_show_value_is_still_rejected():
    with pytest.raises(EngDiagError):
        parse_engdiag(block(RC, "show: bogus\n"))


@pytest.mark.parametrize("labels", [("foo-bar", "foo_bar"), ("OUT", "out"), ("0", "1")])
def test_exported_labels_do_not_short_distinct_nets(labels):
    first, second = labels
    lines = listing(f"V1 1 0 dc 1\nR1 1 2 1k\nnet 2 {first}\nR2 3 0 2k\nnet 3 {second}")
    r1 = next(line.split() for line in lines if line.startswith("R1 "))
    r2 = next(line.split() for line in lines if line.startswith("R2 "))
    assert r1[2].casefold() != r2[1].casefold()
    assert r1[2].casefold() not in ("0", "1")
    assert r2[1].casefold() not in ("0", "1")


def test_export_of_partial_spice_import_keeps_omission_notes():
    lines = listing(
        "V1 in 0 AC 1\nR1 in 0 1k\nB1 in 0 V=1",
        "netlist: spice\nshow: netlist\n",
    )
    assert any(line.startswith("* note:") and "B1" in line for line in lines)
