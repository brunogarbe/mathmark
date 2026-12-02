"""SPICE netlists for ``eng-circuit``: read a ``.cir`` / ``.sp`` / ``.net`` file (or a SPICE block
in the document) and draw it as a schematic.

A netlist says what is connected, not where it is drawn, so the reader turns each line into the
same components the lcapy-style dialect uses and :mod:`.autolayout` places them. Supported:

* ``R C L`` (value, or a ``{param}``), ``V I`` (``DC``, ``AC``, ``SIN(...)``, ``PULSE(...)``, ...),
  ``D`` (``led`` and ``zener`` from the model name or ``BV``), ``Q`` (``NPN`` / ``PNP``) and ``M``
  (``NMOS`` / ``PMOS``) with the type from the ``.model`` card, ``S`` switches,
  ``E F G H`` controlled sources (an ``E`` with a gain of 10^4 or more is drawn as an op-amp) and
  ``X`` op-amp instances (3 nodes: in+ in- out; 5 nodes: in+ in- V+ V- out; or a ``.subckt``
  whose ports are named like that);
* title line, ``*`` and ``;`` comments, ``+`` continuation lines, ``.model``, ``.param``,
  ``.subckt`` / ``.ends`` (draw one with the header key ``subckt``); other ``.`` cards (analyses,
  options, ``.include``) are ignored, and nothing outside the document folder is ever read;
* the SPICE suffixes (``meg`` is mega, a lone ``m`` or ``M`` is milli) and trailing units.

Parts it cannot draw (``B``, ``K``, ``T``, other subcircuits, ``POLY`` sources) are listed
in the diagram's notes. Text after ``;`` on a line may hold the usual hints
(``R1 in out 10k ; right, l=R_f``) to pin one part where the automatic layout would not put it.
"""

from __future__ import annotations

import re
from pathlib import Path

from . import autolayout
from .circuit import MAX_COMPONENTS, El, _hints, _value_text
from .envelope import MAX_BLOCK_CHARS, EngDiagError, Header
from .model import cap, words
from .units import UnitError, quantity

GROUND = "0"
_GROUND_NAMES = {"0", "gnd", "ground"}
_NODE_ESCAPE = "spice-"
_SUFFIX = {  # SPICE suffix -> this dialect's prefix (SPICE is case-blind: `m` and `M` are milli)
    "meg": "M", "t": "T", "g": "G", "k": "k", "m": "m", "u": "u", "n": "n", "p": "p", "f": "f",
}  # fmt: skip
_NUMBER = re.compile(
    r"^([+-]?(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?)(meg|mil|[tgkmunpf])?[a-z]*$", re.IGNORECASE
)
_IDENT = re.compile(r"^[A-Za-z_][\w]*$")
_TRANSIENT = ("sin", "pulse", "pwl", "exp", "sffm", "am")
OPAMP_GAIN = 1e4  # an E source with at least this gain is an ideal op-amp
_OPAMP_NAMES = (
    "opamp", "op-amp", "op_amp", "lm358", "lm324", "lm741", "ua741", "tl07", "tl08", "tl06",
    "ne5532", "ne5534", "opa", "ad8", "lt10", "lt11", "mcp60", "oa",
)  # fmt: skip
_IN_PLUS = ("inp", "in+", "plus", "pos", "noninv", "non", "ninv", "vp", "ip", "p", "+")
_IN_MINUS = ("inn", "in-", "minus", "neg", "inv", "vm", "vn", "im", "n", "-")
_OUT = ("out", "vout", "output", "o", "y")
_UNSUPPORTED = {
    "B": "behavioural source", "K": "coupled inductors", "T": "transmission line",
    "O": "lossy line", "U": "distributed RC line", "W": "current-controlled switch",
    "Y": "transmission line", "Z": "IGBT",
}  # fmt: skip


def spice_number(token: str) -> str | None:
    """A SPICE number as the dialect's quantity text (``4.7k``, ``1M``, ``100n``), else None."""
    m = _NUMBER.match(token.strip())
    if not m:
        return None
    number, suffix = m.group(1), (m.group(2) or "").lower()
    if suffix == "mil":
        return None
    return number + _SUFFIX.get(suffix, "")


def node_id(raw: str) -> str:
    """A collision-free node ID, without the underscores reserved for drawing spots."""
    low = raw.strip().lower()
    if low.rstrip("!") in _GROUND_NAMES:
        return GROUND
    if re.fullmatch(r"[a-z0-9+\-]+", low) and not low.startswith(_NODE_ESCAPE):
        return low
    # Reserve the prefix even for otherwise safe names, so a literal name cannot collide
    # with an encoded one. Keep SPICE punctuation (including a non-ground trailing '!').
    return _NODE_ESCAPE + low.encode("utf-8").hex()


def node_name(identifier: str) -> str:
    """The original, case-normalised SPICE name of a node ID (without a spot suffix)."""
    if identifier.startswith(_NODE_ESCAPE):
        return bytes.fromhex(identifier.removeprefix(_NODE_ESCAPE)).decode("utf-8")
    return identifier


class _Source:
    """The lines of a netlist, with comments and continuation lines handled."""

    def __init__(self, text: str) -> None:
        self.title = ""
        self.lines: list[tuple[int, str, str]] = []  # (line number, text, hint text)
        self._read(text)

    def _read(self, text: str) -> None:
        first = True
        for number, raw in enumerate(text.replace("\r\n", "\n").split("\n"), 1):
            line = raw.strip()
            if not line:
                continue
            if first:
                first = False
                if line.startswith("*"):
                    self.title = line.lstrip("* ").strip()
                    continue
                if not line.startswith(".") and not _is_element(line):
                    self.title = line  # the first line of a SPICE file is its title
                    continue
            if line.startswith("*"):
                continue
            if line.startswith("+") and self.lines:
                n, prev, hint = self.lines[-1]
                self.lines[-1] = (n, f"{prev} {line[1:].strip()}", hint)
                continue
            body, _, hint = line.partition(";")
            body = re.split(r"\s\$(?:\s|$)", body, maxsplit=1)[0].strip()
            if body:
                self.lines.append((number, body, hint.strip()))


def _is_element(line: str) -> bool:
    """Whether the first line of a block is already a component (so it is not a title)."""
    toks = line.split(";")[0].split()
    if len(toks) < 3 or not re.fullmatch(r"[A-Za-z][\w$.#-]*", toks[0]):
        return False
    letter = toks[0][0].upper()

    def valueish(t: str) -> bool:
        return spice_number(t) is not None or t[:1] in "{'" or "=" in t

    if letter in "RCL":
        return len(toks) >= 4 and valueish(toks[3])
    if letter in "VI":
        low = toks[3].lower() if len(toks) > 3 else ""
        return bool(low) and (valueish(low) or low in ("dc", "ac") or low.startswith(_TRANSIENT))
    need = {"D": 4, "Q": 5, "M": 6, "J": 5, "E": 6, "G": 6, "F": 5, "H": 5, "S": 6, "X": 4}
    return letter in need and len(toks) >= need[letter]


def read_file(name: str, base_dir: str | Path | None) -> str:
    """The text of a netlist file inside the document folder."""
    base = (Path(base_dir) if base_dir else Path.cwd()).resolve()
    path = (base / name).resolve()
    if not path.is_relative_to(base):
        raise EngDiagError(f"spice: {name!r} is outside the document folder")
    if not path.is_file():
        raise EngDiagError(f"spice: file {name!r} was not found")
    if path.stat().st_size > MAX_BLOCK_CHARS:
        raise EngDiagError(f"spice: {name!r} is larger than {MAX_BLOCK_CHARS // 1000} kB")
    return path.read_text(encoding="utf-8-sig", errors="replace")


def load(
    header: Header, body: str, base_dir: str | Path | None = None
) -> tuple[list[El], str, list[str]]:
    """The components of a SPICE netlist, its title and notes on what was left out."""
    elements, title, notes, _ = load_full(header, body, base_dir)
    return elements, title, notes


def load_full(
    header: Header, body: str, base_dir: str | Path | None = None
) -> tuple[list[El], str, list[str], list[str]]:
    """Like `load`, plus the ``.model`` and ``.param`` cards (an export repeats them)."""
    name = str(header.extra.get("spice") or "").strip()
    if name:
        if body.strip():
            raise EngDiagError(
                "a block with `spice:` takes its netlist from the file; remove the lines below "
                "`---`, or drop `spice:` and write the netlist in the block"
            )
        text = read_file(name, base_dir)
    else:
        text = body
        if not text.strip():
            raise EngDiagError("the SPICE netlist is empty")
    netlist = _Netlist(_Source(text), str(header.extra.get("subckt") or "").strip())
    parts = netlist.parts()
    if not parts:
        raise EngDiagError("the circuit has no components")
    cap(len(parts), MAX_COMPONENTS, "components")
    elements = autolayout.layout(parts)
    cap(len(elements), 2 * MAX_COMPONENTS, "drawn parts")
    return elements, netlist.title, netlist.notes, netlist.directives


class _Netlist:
    def __init__(self, source: _Source, subckt: str) -> None:
        self.title = source.title
        self.notes: list[str] = []
        self.models: dict[str, tuple[str, dict[str, str]]] = {}
        self.params: dict[str, str] = {}
        self.directives: list[str] = []  # the .model and .param cards, as written
        self.subckts: dict[str, tuple[list[str], list[tuple[int, str, str]]]] = {}
        self.top: list[tuple[int, str, str]] = []
        self._sort(source.lines)
        self.wanted = subckt
        self.names: set[str] = set()

    # -- reading the cards ---------------------------------------------------------------
    def _sort(self, lines: list[tuple[int, str, str]]) -> None:
        current: str | None = None
        for number, text, hint in lines:
            low = text.lower()
            if low.startswith(".subckt"):
                toks = text.split()
                if len(toks) < 2:
                    raise EngDiagError("`.subckt` needs a name", number)
                ports = [t for t in toks[2:] if "=" not in t]
                current = toks[1].lower()
                self.subckts[current] = (ports, [])
            elif low.startswith(".ends"):
                current = None
            elif low.startswith(".end"):
                break
            elif low.startswith(".model"):
                self.directives.append(text)
                self._model(text)
            elif low.startswith(".param"):
                self.directives.append(text)
                for item in re.findall(r"([A-Za-z_]\w*)\s*=\s*([^\s=]+)", text):
                    self.params.setdefault(item[0].lower(), item[1])
            elif low.startswith("."):
                if low.startswith((".include", ".inc", ".lib")):
                    self.notes.append(f"{text.split()[0]} is not followed: only this file is drawn")
            elif current is not None:
                self.subckts[current][1].append((number, text, hint))
            else:
                self.top.append((number, text, hint))

    def _model(self, text: str) -> None:
        text = re.sub(r"\s*=\s*", "=", text.replace("(", " ").replace(")", " "))
        toks = text.split()
        if len(toks) >= 3:
            params = dict(t.lower().split("=", 1) for t in toks[3:] if "=" in t)
            self.models[toks[1].lower()] = (toks[2].upper(), params)

    # -- the parts -----------------------------------------------------------------------
    def parts(self) -> list[El]:
        lines = self.top
        if self.wanted:
            if self.wanted.lower() not in self.subckts:
                known = ", ".join(sorted(self.subckts)) or "none"
                raise EngDiagError(f"the file has no subcircuit `{self.wanted}` (found: {known})")
            lines = self.subckts[self.wanted.lower()][1]
        elif not lines and self.subckts:
            first = next(iter(self.subckts))
            self.notes.append(f"the file only defines subcircuits: drawing `{first}`")
            lines = self.subckts[first][1]
        parts: list[El] = []
        for number, text, hint in lines:
            part = self._part(number, text, hint)
            if part is not None:
                part.card = text
                parts.append(part)
        return parts

    def _skip(self, name: str, why: str) -> None:
        self.notes.append(f"{name} ({why}) is not drawn")

    def _unique(self, name: str) -> str:
        name = name[:1].upper() + name[1:]
        candidate, k = name, 2
        while candidate in self.names:
            candidate, k = f"{name}-{k}", k + 1
        self.names.add(candidate)
        return candidate

    def _part(self, line: int, text: str, hint: str) -> El | None:
        text = re.sub(r"\s*=\s*", "=", re.sub(r"(\w)\s+\(", r"\1(", text))
        try:
            toks = words(text)
        except EngDiagError as exc:
            raise EngDiagError(exc.message, line) from None
        raw_name = toks[0]
        letter = raw_name[0].upper()
        positional = [t for t in toks[1:] if not _is_param(t)]
        params = {t.split("=", 1)[0].lower(): t.split("=", 1)[1] for t in toks[1:] if _is_param(t)}
        if letter in _UNSUPPORTED:
            self._skip(raw_name, _UNSUPPORTED[letter])
            return None
        two = {"R", "C", "L", "V", "I", "D"}
        if letter in two:
            return self._two_pin(letter, raw_name, positional, line, hint)
        if letter == "S":
            return self._finish(self._switch(raw_name, positional, line), hint)
        if letter == "Q":
            return self._bjt(raw_name, positional, line, hint)
        if letter == "M":
            return self._mosfet(raw_name, positional, line, hint)
        if letter == "J":
            return self._jfet(raw_name, positional, line, hint)
        if letter in "EFGH":
            return self._controlled(letter, raw_name, positional, params, line, hint)
        if letter == "X":
            return self._subckt(raw_name, positional, line, hint)
        raise EngDiagError(
            f"`{raw_name}`: unknown component (SPICE names start with R C L V I D Q M E F G H S X)",
            line,
        )

    def _need(self, name: str, pos: list[str], count: int, line: int, what: str) -> list[str]:
        if len(pos) < count:
            raise EngDiagError(f"`{name}` needs {what}", line)
        return pos

    def _finish(self, el: El | None, hint: str) -> El | None:
        """Apply the hints after ``;`` when they are hints; anything else is a comment."""
        if el is None or not hint:
            return el
        probe = El(el.name, el.kind, el.nodes, [], {}, set(), el.line)
        try:
            _hints(probe, hint)
        except EngDiagError:
            return el
        el.hints.update(probe.hints)
        el.flags |= probe.flags
        return el

    def _value(self, kind: str, token: str, line: int) -> tuple[str, str]:
        """``(display text, quantity text for the solver or '')`` of a value token."""
        bare = token.strip().strip("{}'\"")
        number = spice_number(bare)
        if number is None and bare.lower() in self.params:
            number = spice_number(self.params[bare.lower()].strip("{}'\""))
            if number is not None and _IDENT.match(bare):
                return f"${bare}$" if "_" in bare else bare, number
        if number is not None:
            try:
                return _value_text(kind, number, line), number
            except EngDiagError:
                pass
        return bare, ""

    def _two_pin(self, letter: str, name: str, pos: list[str], line: int, hint: str) -> El | None:
        need = {"R": "two nodes and a value", "D": "two nodes and a model"}.get(letter, "two nodes")
        self._need(name, pos, 2, line, need)
        nodes = [node_id(pos[0]), node_id(pos[1])]
        rest = pos[2:]
        el = El(self._unique(name), letter, nodes, [], {}, set(), line)
        if letter in "RCL":
            numeric = [t for t in rest if spice_number(t) or t[:1] in "{'"]
            token = numeric[0] if numeric else (rest[0] if rest else "")
            if token:
                el.value, number = self._value(letter, token, line)
                el.args = [number] if number else []
        elif letter in "VI":
            self._source(el, rest, line)
        else:
            self._diode(el, rest)
        return self._finish(el, hint)

    def _source(self, el: El, rest: list[str], line: int) -> None:
        dc = ac = shape = None
        i = 0
        while i < len(rest):
            tok, low = rest[i], rest[i].lower()
            if low == "dc" and i + 1 < len(rest):
                dc, i = rest[i + 1], i + 2
            elif low == "ac" and i + 1 < len(rest):
                ac, i = rest[i + 1], i + 2
            elif low.startswith(_TRANSIENT) and "(" in low:
                shape, i = tok, i + 1
            elif dc is None and (spice_number(tok) or tok[:1] in "{'"):
                dc, i = tok, i + 1
            else:
                i += 1
        kind = el.kind
        if shape and shape.lower().startswith("sin"):
            inner = re.split(r"[\s,]+", shape[shape.index("(") + 1 :].strip(") "))
            amplitude = inner[1] if len(inner) > 1 else ""
            el.sub = "ac"
            el.value = self._value(kind, amplitude, line)[0] if amplitude else ""
            el.value += " ac" if el.value else ""
        elif ac is not None:
            el.sub = "ac"
            el.value = self._value(kind, ac, line)[0] + " ac"
        elif shape:
            el.sub = "step"
            el.value = shape.split("(", 1)[0].lower()
        else:
            el.sub = "dc"
            if dc is not None:
                el.value = self._value(kind, dc, line)[0]

    def _diode(self, el: El, rest: list[str]) -> None:
        model = rest[0] if rest else ""
        low = model.lower()
        kind, params = self.models.get(low, ("D", {}))
        if "led" in low:
            el.sub = "led"
        elif "zener" in low or "bv" in params or low.startswith(("dz", "bzx", "bzt")):
            el.sub = "zener"
        el.value = "" if el.sub == "led" else model  # the symbol already says it is an LED

    def _switch(self, name: str, pos: list[str], line: int) -> El:
        self._need(name, pos, 4, line, "two nodes, two control nodes and a model")
        el = El(self._unique(name), "SW", [node_id(pos[0]), node_id(pos[1])], [], {}, set(), line)
        el.sub = "open"
        return el

    def _model_type(self, rest: list[str], default: str, kinds: tuple[str, ...]) -> tuple[str, str]:
        """``(model name, type)`` from the words after the nodes; the type is from ``.model``."""
        for token in rest:
            kind = self.models.get(token.lower(), ("", {}))[0]
            if kind in kinds:
                return token, kind
        names = [t for t in rest if not spice_number(t) and _IDENT.match(t.replace("-", "_"))]
        model = names[-1] if names else ""
        guess = model.lower()
        return model, kinds[1] if kinds[1].lower() in guess else default

    def _bjt(self, name: str, pos: list[str], line: int, hint: str) -> El:
        self._need(name, pos, 4, line, "collector, base, emitter nodes and a model")
        model, kind = self._model_type(pos[3:], "NPN", ("NPN", "PNP"))
        el = El(self._unique(name), "Q", [node_id(n) for n in pos[:3]], [], {}, set(), line)
        el.sub, el.value = kind.lower(), model
        return self._finish(el, hint)  # type: ignore[return-value]

    def _mosfet(self, name: str, pos: list[str], line: int, hint: str) -> El:
        self._need(name, pos, 4, line, "drain, gate, source, body nodes and a model")
        model, kind = self._model_type(pos[4:], "NMOS", ("NMOS", "PMOS"))
        el = El(self._unique(name), "M", [node_id(n) for n in pos[:3]], [], {}, set(), line)
        el.sub, el.value = kind.lower(), model
        return self._finish(el, hint)  # type: ignore[return-value]

    def _jfet(self, name: str, pos: list[str], line: int, hint: str) -> El:
        self._need(name, pos, 4, line, "drain, gate, source nodes and a model")
        model, kind = self._model_type(pos[3:], "NJF", ("NJF", "PJF"))
        el = El(self._unique(name), "J", [node_id(n) for n in pos[:3]], [], {}, set(), line)
        el.sub, el.value = kind.lower(), model
        return self._finish(el, hint)  # type: ignore[return-value]

    def _controlled(
        self, letter: str, name: str, pos: list[str], params: dict[str, str], line: int, hint: str
    ) -> El | None:
        if "value" in params or "poly" in " ".join(pos).lower() or "table" in params:
            self._skip(name, "behavioural source")
            return None
        count = 5 if letter in "EG" else 4
        self._need(name, pos, count, line, "two nodes, the controlling nodes or source, and a gain")
        nodes = [node_id(pos[0]), node_id(pos[1])]
        el = El(self._unique(name), letter, nodes, [], {}, set(), line)
        gain = pos[-1]
        number = spice_number(gain)
        if letter in "EG":
            el.ctrl = [node_id(pos[2]), node_id(pos[3])]
        else:
            el.ctrl = []  # the controlling source is named, not wired
        if number is not None:
            el.value = number
            el.args = [number]
        else:
            el.value = gain.strip("{}'\"")
        if letter == "E" and number is not None:
            try:
                big = quantity(number, "number").value >= OPAMP_GAIN
            except UnitError:
                big = False
            if big:
                el.sub = "opamp"
                el.value = ""
                el.args = ["opamp", *el.ctrl]
        return self._finish(el, hint)

    def _subckt(self, name: str, pos: list[str], line: int, hint: str) -> El | None:
        self._need(name, pos, 2, line, "its nodes and a subcircuit name")
        model, nodes = pos[-1], [node_id(n) for n in pos[:-1]]
        ports = self.subckts.get(model.lower(), ([], []))[0]
        roles = _roles_from_ports(ports, len(nodes))
        if roles is None and len(ports) == 0 and any(k in model.lower() for k in _OPAMP_NAMES):
            roles = {3: (0, 1, 2), 5: (0, 1, 4)}.get(len(nodes))
        if roles is None:
            self._skip(name, f"subcircuit {model}")
            return None
        plus, minus, out = roles
        el = El(self._unique(name), "E", [nodes[out], GROUND], [], {}, set(), line)
        el.sub, el.ctrl = "opamp", [nodes[plus], nodes[minus]]
        el.args = ["opamp", *el.ctrl]
        return self._finish(el, hint)


def _is_param(token: str) -> bool:
    key, eq, _ = token.partition("=")
    return bool(eq) and key.replace("_", "").isalnum() and not token.startswith(("(", "{", "'"))


def _roles_from_ports(ports: list[str], count: int) -> tuple[int, int, int] | None:
    """The positions of in+, in- and out among the ports of a subcircuit, when named so."""
    if len(ports) != count or count < 3:
        return None
    low = [p.lower() for p in ports]

    def find(names: tuple[str, ...]) -> int | None:
        for wanted in names:
            for i, port in enumerate(low):
                if port == wanted:
                    return i
        return None

    plus, minus, out = find(_IN_PLUS), find(_IN_MINUS), find(_OUT)
    if None in (plus, minus, out) or len({plus, minus, out}) < 3:
        return None
    return plus, minus, out  # type: ignore[return-value]
