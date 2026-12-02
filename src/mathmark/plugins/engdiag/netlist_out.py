"""``show: netlist``: the SPICE listing of an ``eng-circuit`` drawing.

The drawing is the source, so the listing is derived from it: wires, closed switches and net labels
that share a name make their nodes one, every other part becomes one SPICE card, and the models a
card needs are added at the end. A circuit read from SPICE repeats its supported component
cards and retained ``.model`` / ``.param`` lines. Import limitation notes travel with the listing;
unsupported cards and subcircuit definitions are not preserved.

Parts SPICE cannot take as they are (a lamp, a crystal, a current-controlled source whose control
is not named) become comment lines that say so, never a silently different circuit.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping

from .circuit import NET, SOURCE_TYPES, El, _ident
from .units import UnitError, quantity

_EXPECT = {"R": "resistance", "C": "capacitance", "L": "inductance", "Z": "resistance"}
_DEFAULT_UNIT = {"R": "Ω", "C": "F", "L": "H", "Z": "Ω"}
_SYMBOL = re.compile(r"^[A-Za-z_][\w{}]*$")

#: Models the listing defines for the parts that name only a type (``led``, ``npn``, ...).
_MODELS = {
    "DEFAULT": ".model DDEFAULT D",
    "LED": ".model DLED D(IS=1e-20 N=1.8 RS=5)",
    "ZENER": ".model DZENER D(BV=5.1 IBV=1m)",
    "NPN": ".model NPN NPN",
    "PNP": ".model PNP PNP",
    "NMOS": ".model NMOS NMOS",
    "PMOS": ".model PMOS PMOS",
    "NJF": ".model NJF NJF",
    "PJF": ".model PJF PJF",
}


class _Joined:
    """Union-find over node names: nodes joined by wires or by net labels are one node."""

    def __init__(self) -> None:
        self.parent: dict[str, str] = {}

    def find(self, name: str) -> str:
        self.parent.setdefault(name, name)
        while self.parent[name] != name:
            self.parent[name] = self.parent[self.parent[name]]
            name = self.parent[name]
        return name

    def join(self, a: str, b: str) -> None:
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            keep, drop = (ra, rb) if ra == "0" or (rb != "0" and ra < rb) else (rb, ra)
            self.parent[drop] = keep


def _sanitise(text: str) -> str:
    return re.sub(r"\W+", "_", text).strip("_") or "net"


_SUFFIXES = ((1e12, "t"), (1e9, "g"), (1e6, "meg"), (1e3, "k"), (1.0, ""), (1e-3, "m"),
             (1e-6, "u"), (1e-9, "n"), (1e-12, "p"), (1e-15, "f"))  # fmt: skip


def spice_value(value: float) -> str:
    """A number as SPICE writes it: ``10k``, ``100n``, ``1meg`` (``m`` is milli, not mega)."""
    if value == 0:
        return "0"
    for scale, suffix in _SUFFIXES:
        if abs(value) >= scale * 0.9999999:
            text = f"{value / scale:.6g}"
            return text + suffix if "e" not in text else f"{value:.10g}"
    return f"{value:.10g}"


def _number(kind: str, arg: str) -> tuple[str, bool]:
    """``(SPICE text, is_symbolic)`` of a value written in the dialect's own notation."""
    expect = _EXPECT.get(kind)
    try:
        if expect is not None:
            return spice_value(quantity(arg, expect, _DEFAULT_UNIT.get(kind)).value), False
        return spice_value(quantity(arg, "number").value), False
    except UnitError:
        pass
    if _SYMBOL.match(arg):
        return "{" + arg.strip("{}") + "}", True
    return arg, True


def _source(el: El, notes: list[str]) -> str:
    rest = [a for a in el.args if a.lower() not in SOURCE_TYPES]
    sub = el.sub or "dc"
    value = ""
    if rest:
        value, symbolic = _number(el.kind, rest[0])
        if symbolic:
            notes.append(f"{el.name}: `{rest[0]}` has no numeric value; define it with .param")
    if sub in ("dc", "battery"):
        return f"DC {value or '0'}"
    if sub == "ac":
        return f"AC {value or '1'}"
    if sub == "step":
        return f"PULSE(0 {value or '1'} 0 1n 1n 1 2)"
    notes.append(f"{el.name}: a {sub} source has no SPICE card here; it is written as DC 0")
    return "DC 0"


def to_spice(
    elements: Iterable[El],
    title: str = "",
    *,
    node_labels: Mapping[str, str] | None = None,
    directives: Iterable[str] = (),
    source_notes: Iterable[str] = (),
) -> str:
    """The SPICE listing of *elements*."""
    parts = list(elements)
    labels = node_labels or {}
    joined = _Joined()
    flags = [e for e in parts if e.kind == NET]
    for e in parts:
        for n in e.nodes + e.ctrl:
            joined.find(_ident(n))
    for e in parts:
        if e.kind == "W" or (e.kind == "SW" and e.sub == "closed"):
            joined.join(_ident(e.nodes[0]), _ident(e.nodes[1]))
    named: dict[str, str] = {}
    for flag in flags:
        first = named.setdefault(flag.value, _ident(flag.nodes[0]))
        joined.join(first, _ident(flag.nodes[0]))
    flag_name: dict[str, str] = {}
    for flag in flags:
        flag_name.setdefault(joined.find(_ident(flag.nodes[0])), _sanitise(flag.value))

    # SPICE names ignore case. Sanitising a label must not join otherwise distinct
    # nets, shadow an unlabelled node, or turn a label named "0" into ground.
    used = {"0"}
    used.update(
        labels.get(root, root).casefold()
        for root in {joined.find(n) for n in joined.parent}
        if root not in flag_name
    )
    for root, preferred in flag_name.items():
        name = preferred
        suffix = 2
        while name.casefold() in used:
            name = f"{preferred}_{suffix}"
            suffix += 1
        flag_name[root] = name
        used.add(name.casefold())

    def node(raw: str) -> str:
        root = joined.find(_ident(raw))
        if root == "0":
            return "0"
        return flag_name.get(root) or labels.get(root, root)

    notes: list[str] = list(source_notes)
    cards: list[str] = []
    models: dict[str, str] = {}

    def need(model: str) -> str:
        models[model] = _MODELS[model]
        return {"DEFAULT": "DDEFAULT", "LED": "DLED", "ZENER": "DZENER"}.get(model, model)

    for el in parts:
        if el.kind in ("W", "O", "P", NET) or "auto" in el.flags:
            continue
        if el.card:
            cards.append(el.card)
            continue
        a = node(el.nodes[0]) if el.nodes else ""
        b = node(el.nodes[1]) if len(el.nodes) > 1 else ""
        name, kind = el.name, el.kind
        if kind in ("R", "C", "L"):
            value, symbolic = _number(kind, el.args[0]) if el.args else ("1", False)
            if symbolic:
                notes.append(f"{name}: `{el.args[0]}` has no numeric value; define it with .param")
            cards.append(f"{name} {a} {b} {value}")
        elif kind == "Z":
            value, symbolic = _number("Z", el.args[0]) if el.args else ("1", False)
            cards.append(f"RZ_{name} {a} {b} {value}  ; impedance {name}")
        elif kind in ("V", "I"):
            cards.append(f"{name} {a} {b} {_source(el, notes)}")
        elif kind == "D":
            if el.sub in ("led", "zener"):
                model = need(el.sub.upper())
            elif el.sub:
                model = el.sub.upper()
                notes.append(f"{name}: the model {model} is not defined in this listing")
            else:
                model = need("DEFAULT")
            cards.append(f"{name} {a} {b} {model}")
        elif kind == "SW":
            cards.append(f"* {name}: an open switch is left out")
        elif kind in ("E", "G"):
            if el.sub == "opamp" or el.ctrl:
                cp, cm = (node(n) for n in el.ctrl[:2])
                gain = _number("", el.value)[0] if el.value else "1"
                cards.append(f"{name} {a} {b} {cp} {cm} {'1e6' if el.sub == 'opamp' else gain}")
            else:
                cards.append(f"* {name}: a controlled source needs its control nodes")
        elif kind in ("F", "H"):
            cards.append(f"* {name}: current-controlled sources are not written")
            notes.append(f"{name}: current-controlled sources are not part of the listing")
        elif kind == "Q":
            c, base, e_ = (node(n) for n in el.nodes[:3])
            cards.append(f"{name} {c} {base} {e_} {need(el.sub.upper())}")
        elif kind == "M":  # the body is tied to the source
            d, g, s = (node(n) for n in el.nodes[:3])
            cards.append(f"{name} {d} {g} {s} {s} {need(el.sub.upper())}")
        elif kind == "J":
            d, g, s = (node(n) for n in el.nodes[:3])
            cards.append(f"{name} {d} {g} {s} {need(el.sub.upper())}")
        elif kind == "TF":
            p1, p2, s1, s2 = (node(n) for n in el.nodes[:4])
            first, _, second = (el.value or "1:1").partition(":")
            turns = f"(({second or '1'})/({first or '1'}))**2"
            cards.append(f"L{name}p {p1} {p2} 1  ; nominal primary inductance")
            cards.append(f"L{name}s {s1} {s2} {{{turns}}}")
            cards.append(f"K{name} L{name}p L{name}s 0.999")
        elif kind == "AMETER":
            cards.append(f"V{name} {a} {b} DC 0  ; ammeter: a 0 V source")
        elif kind == "FUSE":
            cards.append(f"R{name} {a} {b} 1m  ; fuse {el.value}".rstrip())
        elif kind == "VMETER":
            cards.append(f"* {name}: a voltmeter takes no current and is left out")
        else:
            cards.append(f"* {name}: a {kind.lower()} has no SPICE card here")
            notes.append(f"{name}: a {kind.lower()} is not part of the listing")

    lines = [f"* {title or 'eng-circuit netlist'}", *directives, *cards]
    lines.extend(text for text in models.values() if text not in lines)
    lines.extend(f"* note: {text}" for text in dict.fromkeys(notes))
    lines.append(".end")
    return "\n".join(lines)
