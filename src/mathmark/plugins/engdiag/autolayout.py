"""Place a netlist that has no drawing hints: sources on the left, series parts along a top rail,
parts to ground hanging down onto one ground bus, loops closed over the top.

A SPICE file says what is connected, not where it goes. This module gives every part a direction
and a length the way a person writes an lcapy netlist, then lets :func:`circuit.place` compute the
geometry, so the result is drawn, labelled and solved like any other ``eng-circuit``:

1. The first signal source (an ``ac``, ``sin`` or ``pulse`` one, else the first source) is drawn
   downwards at the left, its other end on the ground bus.
2. Starting there, a walk over the nodes puts each part that reaches a new node *in series*, to the
   right (up from a transistor's collector, down from its emitter), a part to ground *downwards*,
   and a part between two nodes that are both placed as a *bridge* over the top (feedback around an
   op-amp, a part across another). A node that already has a part in a direction gets a second spot
   beside it, joined by a wire, so parts never sit on top of each other.
3. Transistors and op-amps keep their symbol's shape: the base or gate on the left, collector or
   drain up, emitter or source down (the other way round for pnp and pmos); op-amp inputs left,
   output right.
4. Every ground end is brought down to the lowest one and joined by a wire along the bottom.

A part that carries its own hint (``R1 in out 10k ; right``) keeps it: the layout only decides for
the parts that have none.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field

from .circuit import _HALF_HEIGHT, UNIT, El, _is_opamp, _node_nodes, place_one
from .scene import Point

GROUND = "0"
OPPOSITE = {"right": "left", "left": "right", "up": "down", "down": "up"}
SERIES = 1.5  # length of a part in the chain, in units of 80
DEVICE_ENDS = {  # which way each pin of a transistor leaves: (top pin, middle pin, bottom pin)
    False: ("collector", "base", "emitter"),
    True: ("emitter", "base", "collector"),
}


@dataclass
class Spot:
    """A place on a node where parts can attach; ``used`` are the directions already taken."""

    name: str
    used: set[str] = field(default_factory=set)
    lifted: bool = False  # raised above the node's own row for a bridge


def _toward(a: Point, b: Point) -> str:
    """The main direction from point *a* to point *b* (the way a part leaves *a*)."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    if abs(dy) >= abs(dx):
        return "down" if dy > 0 else "up"
    return "right" if dx > 0 else "left"


def _is_device(el: El) -> bool:
    return el.kind in ("Q", "M", "J") or _is_opamp(el)


def _pins(el: El) -> list[str]:
    """The nodes that a part draws a pin on (an op-amp's reference node has none)."""
    nodes = _node_nodes(el)
    return [n for i, n in enumerate(nodes) if not (_is_opamp(el) and i == 1)]


class _Layout:
    def __init__(self, parts: list[El]) -> None:
        self.parts = parts
        self.out: list[El] = []
        self.pos: dict[str, Point] = {}
        self.spots: dict[str, list[Spot]] = {}
        self.placed: set[str] = set()
        self.done: set[int] = set()
        self.queue: deque[str] = deque()
        self.role: dict[str, str] = {}
        self.ground: list[str] = []
        self.bridges: list[tuple[float, float]] = []
        self.count: dict[str, int] = {}
        self.touch: dict[str, list[El]] = {}
        for part in parts:
            for n in dict.fromkeys(_pins(part)):
                if n != GROUND:
                    self.touch.setdefault(n, []).append(part)

    # -- building blocks ------------------------------------------------------------------
    def emit(self, el: El) -> None:
        self.out.append(el)
        place_one(el, self.pos)

    def wire(self, a: str, b: str, direction: str, size: float) -> None:
        el = El("W", "W", [a, b], [], {"dir": direction, "size": f"{size:g}"}, {"auto"}, 0)
        self.emit(el)

    def new_spot(self, node: str, lifted: bool = False) -> Spot:
        k = self.count[node] = self.count.get(node, 1) + 1
        spot = Spot(f"{node}_{k}", lifted=lifted)
        self.spots[node].append(spot)
        return spot

    def ground_spot(self) -> str:
        name = f"{GROUND}_{len(self.ground) + 1}"
        self.ground.append(name)
        return name

    def mark(self, node: str, used: set[str], role: str = "") -> None:
        """A node got its position: remember what is taken and visit it later."""
        if node in self.placed:
            self.spots[node][0].used |= used
            return
        self.spots[node] = [Spot(node, set(used))]
        self.placed.add(node)
        if role:
            self.role[node] = role
        self.queue.append(node)

    def attach(self, node: str, prefs: list[str]) -> tuple[str, str]:
        """A spot of *node* with a free direction from *prefs*; adds a spot beside it if none."""
        for d in prefs:
            for spot in self.spots[node]:
                if d not in spot.used:
                    spot.used.add(d)
                    return spot.name, d
        row = [s for s in self.spots[node] if not s.lifted]  # the spots on the node's own row
        east = max(row, key=lambda s: self.pos[s.name][0])
        west = min(row, key=lambda s: self.pos[s.name][0])
        d = prefs[0]
        if d in ("up", "down"):  # beside the node, on the free side
            base, side = (east, "right") if "right" not in east.used else (west, "left")
            if side == "left" and "left" in west.used:
                base, side = east, "right"
        else:
            base, side = east, "up"
        spot = self.new_spot(node)
        self.wire(base.name, spot.name, side, 1.0)
        base.used.add(side)
        spot.used |= {OPPOSITE[side], d}
        return spot.name, d

    def lift(self, spot: str, node: str, levels: float) -> str:
        """A new spot *levels* units above *spot*, joined by a wire."""
        new = self.new_spot(node, lifted=True)
        self.wire(spot, new.name, "up", levels)
        new.used.add("down")
        return new.name

    def prefs(self, node: str, kind: str) -> list[str]:
        role = self.role.get(node, "")
        if kind == "shunt":
            return ["down"]
        if role == "top":
            return ["up", "right"]
        if role == "bottom":
            return ["down", "right"]
        return ["right", "up", "down"]

    # -- the walk -------------------------------------------------------------------------
    def run(self) -> list[El]:
        while True:
            part = self.pick_start()
            if part is None:
                break
            self.start(part)
            while self.queue:
                self.visit(self.queue.popleft())
        self.close_ground()
        return self.out

    def pick_start(self) -> El | None:
        todo = [p for p in self.parts if id(p) not in self.done]
        sources = [p for p in todo if p.kind in ("V", "I") and any(n != GROUND for n in p.nodes)]
        if not self.out:
            signal = [p for p in sources if p.sub not in ("dc", "battery")]
            if signal or sources:
                return (signal or sources)[0]
        return (sources or todo or [None])[0]

    def start(self, part: El) -> None:
        self.done.add(id(part))
        if _is_device(part):
            self.device(part)
            return
        a, b = part.nodes
        if a == GROUND and b == GROUND:
            return
        direction = part.hints.get("dir")
        if direction is None:
            if GROUND in (a, b):
                direction = "up" if a == GROUND else "down"
            else:  # a floating source is vertical too, like the others
                direction = "down" if part.kind in ("V", "I") else "right"
        part.hints["dir"] = direction
        nodes = [self.ground_spot() if n == GROUND else n for n in part.nodes]
        part.nodes = nodes
        self.emit(part)
        for n, used in ((a, direction), (b, OPPOSITE[direction])):
            if n != GROUND:
                self.mark(n, {used})

    def visit(self, node: str) -> None:
        parts = [p for p in self.touch.get(node, []) if id(p) not in self.done]
        for part in parts:
            if _is_device(part):
                self.done.add(id(part))
                self.device(part)
        two = [p for p in parts if id(p) not in self.done]
        for part in two:  # closures first: both ends are already placed
            other = self.other(part, node)
            if other != GROUND and other in self.placed:
                self.done.add(id(part))
                self.close(part, node, other)
        for part in two:  # parts to ground
            if id(part) in self.done:
                continue
            if self.other(part, node) == GROUND:
                self.done.add(id(part))
                self.shunt(part, node)
        taken: list[str] = []
        for part in two:  # new nodes in series
            if id(part) in self.done:
                continue
            new = self.other(part, node)
            if any(self.linked(new, t, part) for t in taken):
                continue  # *new* is also reached through a part placed here: close this one later
            self.done.add(id(part))
            self.series(part, node, new)
            taken.append(new)

    def linked(self, a: str, b: str, skip: El) -> bool:
        """Whether a part that is not drawn yet joins nodes *a* and *b* (other than *skip*)."""
        return any(
            p is not skip and id(p) not in self.done and not _is_device(p) and self.other(p, a) == b
            for p in self.touch.get(a, [])
        )

    @staticmethod
    def other(part: El, node: str) -> str:
        a, b = part.nodes
        return b if a == node else a

    def oriented(self, part: El, node: str, direction: str) -> str:
        """The hint (from the first node to the second) for a part leaving *node* in *direction*."""
        return direction if part.nodes[0] == node else OPPOSITE[direction]

    def leaving(self, part: El, node: str, free: list[str]) -> tuple[str, str]:
        """``(spot, direction)`` for a part that leaves *node*: its own hint, else a free side."""
        given = part.hints.get("dir")
        if given:
            d = given if part.nodes[0] == node else OPPOSITE[given]
            spot = self.spots[node][0]
            spot.used.add(d)
            return spot.name, d
        return self.attach(node, free)

    def series(self, part: El, node: str, new: str) -> None:
        spot, d = self.leaving(part, node, self.prefs(node, "series"))
        part.hints["dir"] = self.oriented(part, node, d)
        part.hints.setdefault("size", f"{SERIES:g}")
        part.nodes = [spot if n == node else n for n in part.nodes]
        self.emit(part)
        self.mark(new, {OPPOSITE[d]}, "")

    def shunt(self, part: El, node: str) -> None:
        crowded = all("down" in s.used for s in self.spots[node])
        if crowded and part.kind in ("V", "I") and not part.hints.get("dir"):
            # a supply hangs from the end of the rail, beyond every other part
            row = [s for s in self.spots[node] if not s.lifted]
            base = max(row, key=lambda s: self.pos[s.name][0])
            x_end = max(p[0] for p in self.pos.values()) + UNIT
            new = self.new_spot(node)
            reach = (x_end - self.pos[base.name][0]) / UNIT
            self.wire(base.name, new.name, "right", min(12.0, max(1.0, reach)))
            base.used.add("right")
            new.used |= {"left", "down"}
            spot, d = new.name, "down"
        else:
            spot, d = self.leaving(part, node, self.prefs(node, "shunt"))
        part.hints["dir"] = self.oriented(part, node, d)
        ground = self.ground_spot()
        part.nodes = [spot if n == node else ground for n in part.nodes]
        self.emit(part)

    def close(self, part: El, p: str, q: str) -> None:
        """A part between two placed nodes: straight if they line up, else over the top."""
        pa, pb = self.pos[self.spots[p][0].name], self.pos[self.spots[q][0].name]
        dx, dy = abs(pa[0] - pb[0]), abs(pa[1] - pb[1])
        first, second = part.nodes
        # one above the other: a straight part; on one row (or nearly): a bridge over the top
        if part.hints.get("dir") or dx < 0.5 or not (dy < 30 and dx >= 60):
            sa, sb = self.spots[first][0], self.spots[second][0]
            part.nodes = [sa.name, sb.name]
            self.emit(part)
            pf, ps = self.pos[sa.name], self.pos[sb.name]  # each end now has a part leaving it
            sa.used.add(_toward(pf, ps))
            sb.used.add(_toward(ps, pf))
            return
        x0, x1 = sorted((pa[0], pb[0]))
        level = 1 + sum(1 for a, b in self.bridges if a < x1 and x0 < b)
        self.bridges.append((x0, x1))
        tops = {}
        for n in (first, second):
            spot, _ = self.attach(n, ["up"])
            tops[n] = self.lift(spot, n, float(level))
        xs = {n: self.pos[tops[n]][0] for n in tops}
        part.hints["dir"] = "right" if xs[first] < xs[second] else "left"
        part.nodes = [tops[first], tops[second]]
        self.emit(part)

    # -- transistors and op-amps ------------------------------------------------------------
    def device(self, part: El) -> None:
        mirror = part.sub in ("pnp", "pmos")
        if mirror:
            part.flags.add("mirror")
        names = _node_nodes(part)
        mapped: list[str] = []
        anchor = next(
            (
                i
                for i, n in enumerate(names)
                if n != GROUND and n in self.placed and not (_is_opamp(part) and i == 1)
            ),
            None,
        )
        for i, n in enumerate(names):
            if n == GROUND and not (_is_opamp(part) and i == 1):
                mapped.append(self.ground_spot())
            elif i == anchor and {"up", "down"} & self.spots[n][0].used:
                # a part already hangs from this node: reach the device by a short lead instead
                base = self.spots[n][0]
                lead = self.new_spot(n)
                self.wire(base.name, lead.name, "right", 1.5)
                base.used.add("right")
                lead.used.add("left")
                mapped.append(lead.name)
            else:
                mapped.append(n)
        if _is_opamp(part):
            part.nodes = mapped[:2]
            part.ctrl = mapped[2:]
        else:
            part.nodes = mapped
        self.emit(part)
        if _is_opamp(part):
            # the two inputs are 36 apart: a part may not run straight through the other one
            roles = [
                (names[0], {"left"}, ""),
                (names[2], {"right", "up"}, ""),
                (names[3], {"right", "down"}, ""),
            ]
        else:
            top, mid, bottom = DEVICE_ENDS[mirror]
            order = {
                top: ("top", {"left", "down"}),
                mid: ("", {"right"}),
                bottom: ("bottom", {"left", "up"}),
            }
            pin_roles = ("collector", "base", "emitter")
            roles = []
            for n, pin in zip(names, pin_roles, strict=True):
                role, used = order[pin]
                roles.append((n, used, role))
        for n, used, role in roles:
            if n != GROUND:
                self.mark(n, used, role)

    # -- the ground bus ---------------------------------------------------------------------
    def close_ground(self) -> None:
        spots = [g for g in self.ground if g in self.pos]
        if not spots:
            return
        bus_y = max(self.pos[g][1] for g in spots)
        bus: list[str] = []
        for g in spots:
            drop = bus_y - self.pos[g][1]
            if drop > 1.0:
                low = self.ground_spot()
                self.wire(g, low, "down", min(12.0, drop / UNIT))
                bus.append(low)
            else:
                bus.append(g)
        bus.sort(key=lambda n: self.pos[n][0])
        for a, b in zip(bus, bus[1:], strict=False):
            gap = self.pos[b][0] - self.pos[a][0]
            if gap > 1.0:
                self.wire(a, b, "right", min(12.0, gap / UNIT))


def layout(parts: list[El]) -> list[El]:
    """The parts of a netlist in drawing order, with directions, lengths and helper wires."""
    return _Layout(parts).run()


def _box(el: El) -> tuple[float, float, float, float] | None:
    """The area a part's symbol covers, as ``(left, top, right, bottom)``, or None for a wire."""
    if el.kind in ("W", "O", "P") or "auto" in el.flags:
        return None
    if _is_device(el):  # the body of the symbol, in the part's own axes (see draw_multi_pin)
        if _is_opamp(el):
            x0, x1, h = -46.0, 0.0, 30.0
        else:
            x0, x1, h = (22.0 if el.kind in ("Q", "J") else 12.0), 46.0, 40.0
        pts = [el.P(x, sy * h) for x in (x0, x1) for sy in (-1, 1)]
    else:
        if el.length < 20:
            return None
        half_len, half_h = (6.0 if el.kind == "C" else 18.0), float(_HALF_HEIGHT.get(el.kind, 10))
        pts = [el.P(el.length / 2 + sx * half_len, sy * half_h) for sx in (-1, 1) for sy in (-1, 1)]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


def overlap_notes(elements: list[El], limit: int = 3) -> list[str]:
    """Notes naming parts the automatic layout drew on top of each other (after placement)."""
    boxes = [(el, _box(el)) for el in elements]
    boxes = [(el, b) for el, b in boxes if b is not None]
    notes: list[str] = []
    for i, (a, ba) in enumerate(boxes):
        for b, bb in boxes[i + 1 :]:
            wide = min(ba[2], bb[2]) - max(ba[0], bb[0])
            high = min(ba[3], bb[3]) - max(ba[1], bb[1])
            if wide > 8 and high > 8:
                notes.append(
                    f"layout: {a.name} and {b.name} overlap in the automatic layout; move one of "
                    f"them with a hint after `;` (for example `{b.name} ... ; up` or `right=2`)"
                )
                if len(notes) >= limit:
                    return notes
    return notes
