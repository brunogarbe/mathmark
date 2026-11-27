"""``eng-fbd``: free-body and kinetic diagrams for particles, rigid bodies and beams (2-D).

The statements follow the five steps of drawing a free-body diagram: isolate the body (``body``),
choose a frame (``frame`` in the header), add the loads (``force``, ``weight``, ``couple``,
``load``), replace every support with its reactions (``support``, ``cable``, ``on``) and label
everything (done for you)::

    title: Boom held by a pin and a cable
    analysis: static
    solve: true
    ---
    body    AB rigid bar L=4m m=50kg
    support A pin
    cable   BC from B toward (0, 3m)
    force   P 2kN gravity at B
    weight

With ``solve: true`` the equilibrium (``analysis: static``) or Newton (``dynamic``) equations are
solved for every unknown (``?`` forces, reactions, tensions, friction, accelerations) and the answer
is written on the drawing. Ropes over pulleys are handled by ``fbd_rope``.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field

from .envelope import EngDiagError, Header
from .model import Diagram, cap, keyword_args, point_arg, statements, words
from .scene import Point, lerp, vadd, vlen, vmul, vsub, vunit
from .units import UnitError, parse_quantity, quantity

KEYS = ("analysis", "dims", "frame")
SHOWS = None  # views are named after the things in the block (a pulley, a body)
G = 9.80665
MAX_FORCES = 80
ARROW_MIN, ARROW_MAX, ARROW_UNKNOWN = 48.0, 104.0, 78.0
CORNERS = (
    "center",
    "top_left",
    "top_right",
    "bottom_left",
    "bottom_right",
    "top",
    "bottom",
    "left",
    "right",
    "mid",
    "start",
    "end",
)
SUPPORT_UNKNOWNS = {
    "pin": 2,
    "hinge": 2,
    "roller": 1,
    "rocker": 1,
    "smooth": 1,
    "slot": 1,
    "fixed": 3,
}
UNSUPPORTED_3D = ("ball", "bearing", "thrust", "collar")


# --- small helpers ----------------------------------------------------------------------------


def wdir(deg: float) -> Point:
    """Unit vector of a mathematical angle (counter-clockwise from +x, y up)."""
    return (math.cos(math.radians(deg)), math.sin(math.radians(deg)))


def wangle(v: Point) -> float:
    return math.degrees(math.atan2(v[1], v[0]))


def cross(a: Point, b: Point) -> float:
    return a[0] * b[1] - a[1] * b[0]


def fmt(v: float, unit: str = "N") -> str:
    """``625 N``, ``6.667 kN``, ``2.18 m/s²``: three or four significant digits."""
    if unit == "N" and abs(v) >= 1000:
        v, unit = v / 1000, "kN"
    elif unit == "N·m" and abs(v) >= 1000:
        v, unit = v / 1000, "kN·m"
    elif unit == "N/m" and abs(v) >= 1000:
        v, unit = v / 1000, "kN/m"
    text = f"{v:.4g}".replace("e+0", "e").replace("e-0", "e-")
    if text in ("-0", "-0.0"):
        text = "0"
    return f"{text} {unit}".strip()


def sub_label(text: str) -> str:
    """``T_OA`` -> ``$T_{OA}$``, ``Ax`` -> ``$A_x$`` for the labels of unknowns."""
    if "$" in text:
        return text
    if "_" in text:
        base, _, rest = text.partition("_")
        return f"${base}_{{{rest}}}$"
    return text


@dataclass
class Lin:
    """A linear expression ``const + sum(coeff * unknown)``."""

    const: float = 0.0
    terms: dict[int, float] = field(default_factory=dict)

    def scaled(self, k: float) -> Lin:
        return Lin(self.const * k, {i: c * k for i, c in self.terms.items()})

    def plus(self, other: Lin) -> Lin:
        terms = dict(self.terms)
        for i, c in other.terms.items():
            terms[i] = terms.get(i, 0.0) + c
        return Lin(self.const + other.const, terms)

    @property
    def known(self) -> bool:
        return not self.terms

    def value(self, sol: dict[int, float]) -> float | None:
        if any(i not in sol for i in self.terms):
            return None
        return self.const + sum(c * sol[i] for i, c in self.terms.items())


# --- the model --------------------------------------------------------------------------------


@dataclass
class Body:
    name: str
    model: str  # particle | rigid | deformable | pulley
    shape: str = "point"  # point | rect | circle | bar
    w: float = 0.0
    h: float = 0.0
    r: float = 0.0
    length: float = 0.0
    mass: float | None = None
    mass_text: str = ""
    angle: float = 0.0
    origin: Point = (0.0, 0.0)  # centre, or the start of a bar
    line: int = 0

    @property
    def centre(self) -> Point:
        if self.shape == "bar":
            return vadd(self.origin, vmul(wdir(self.angle), self.length / 2))
        return self.origin

    def point(self, ref: str) -> Point | None:
        """A named point of the body in world coordinates."""
        c = self.centre
        ax, ay = wdir(self.angle), wdir(self.angle + 90)
        if ref == "center" or ref == "mid":
            return c
        if self.shape == "bar":
            if ref == "start":
                return self.origin
            if ref == "end":
                return vadd(self.origin, vmul(wdir(self.angle), self.length))
            return None
        half_w = self.w / 2 if self.shape == "rect" else self.r
        half_h = self.h / 2 if self.shape == "rect" else self.r
        grid = {
            "top_left": (-half_w, half_h),
            "top_right": (half_w, half_h),
            "bottom_left": (-half_w, -half_h),
            "bottom_right": (half_w, -half_h),
            "top": (0, half_h),
            "bottom": (0, -half_h),
            "left": (-half_w, 0),
            "right": (half_w, 0),
        }
        if ref not in grid:
            return None
        dx, dy = grid[ref]
        return vadd(c, vadd(vmul(ax, dx), vmul(ay, dy)))

    def outline(self) -> list[Point]:
        c = self.centre
        ax, ay = wdir(self.angle), wdir(self.angle + 90)
        if self.shape == "rect":
            pts = [
                (-self.w / 2, -self.h / 2),
                (self.w / 2, -self.h / 2),
                (self.w / 2, self.h / 2),
                (-self.w / 2, self.h / 2),
            ]
        elif self.shape == "bar":
            t = max(self.length * 0.05, 1e-6)
            pts = [
                (-self.length / 2, -t),
                (self.length / 2, -t),
                (self.length / 2, t),
                (-self.length / 2, t),
            ]
        elif self.shape == "circle":
            pts = [
                (self.r * math.cos(2 * math.pi * k / 48), self.r * math.sin(2 * math.pi * k / 48))
                for k in range(48)
            ]
        else:
            return []
        return [vadd(c, vadd(vmul(ax, x), vmul(ay, y))) for x, y in pts]


@dataclass
class Force:
    label: str
    kind: str  # applied | weight | reaction | tension | normal | friction | spring
    point: Point
    direction: Point  # unit vector, world
    mag: Lin
    unit: str = "N"
    dashed: bool = False
    spread: tuple[Point, Point] | None = None  # distributed load: its two end points
    angle_text: str = ""  # the `@30deg` the user wrote, drawn as an angle mark


@dataclass
class Couple:
    label: str
    value: Lin  # counter-clockwise positive
    point: Point | None = None


@dataclass
class Spec:
    """Raw statements collected before the model is built."""

    bodies: list[Body] = field(default_factory=list)
    supports: list[tuple[str, str, str | None, dict[str, str], int]] = field(default_factory=list)
    cables: list[tuple[str, str, str | None, str, dict[str, str], int]] = field(
        default_factory=list
    )
    forces: list[tuple[str, list[str], int]] = field(default_factory=list)
    weights: list[tuple[str | None, int]] = field(default_factory=list)
    couples: list[tuple[str, str, str, int]] = field(default_factory=list)
    loads: list[tuple[dict[str, str], list[str], int]] = field(default_factory=list)
    surface: dict[str, str] | None = None
    surface_line: int = 0
    components: list[str] = field(default_factory=list)
    accels: list[tuple[str, list[str], int]] = field(default_factory=list)
    path: dict[str, str] | None = None
    points: dict[str, Point] = field(default_factory=dict)
    ropes: list[tuple[list[str], dict[str, str], int]] = field(default_factory=list)
    pulleys: list[tuple[str, list[str], dict[str, str], int]] = field(default_factory=list)
    cuts: list[tuple[str, list[str], int]] = field(default_factory=list)
    states: list[list[str]] = field(default_factory=list)


def _q(text: str, expect: str, what: str, line: int, default: str | None = None):
    try:
        return quantity(text, expect, default)
    except UnitError as exc:
        raise EngDiagError(f"{what}: {exc}", line) from None


def _point_xy(text: str, what: str, line: int) -> Point:
    try:
        a, b = point_arg(text)
    except EngDiagError as exc:
        raise EngDiagError(f"{what}: {exc.message}", line) from None
    return (_q(a, "length", what, line).value, _q(b, "length", what, line).value)


NOT_YET = {
    "hang": "a movable pulley with a hanging load",
    "tackle": "a block and tackle",
    "movable": "movable pulleys",
}


def parse(body: str) -> Spec:
    spec = Spec()
    for line, text in statements(body, split_semicolons=True):
        tokens = words(text)
        head = tokens[0].lower()
        rest, named = keyword_args(tokens[1:])
        if head == "body":
            spec.bodies.append(_parse_body(rest, named, line))
            cap(len(spec.bodies), 12, "bodies", line)
        elif head == "point":
            if len(rest) < 2:
                raise EngDiagError("write `point A (x, y)`", line)
            spec.points[rest[0]] = _point_xy(" ".join(rest[1:]), f"point {rest[0]}", line)
        elif head == "support":
            if len(rest) < 2:
                raise EngDiagError("write `support A pin` (pin, roller, fixed, ...)", line)
            at = (
                rest[rest.index("at") + 1]
                if "at" in rest and rest.index("at") + 1 < len(rest)
                else None
            )
            if "at" in rest and at is None:
                raise EngDiagError("`at` needs a point such as (0, 0)", line)
            spec.supports.append((rest[0], rest[1].lower(), at, named, line))
        elif head in ("cable", "link", "spring"):
            _parse_cable(spec, head, rest, named, line)
        elif head == "force":
            if len(rest) < 3:
                raise EngDiagError("write `force P 10N gravity at B` or `force R ? @30deg`", line)
            spec.forces.append((rest[0], rest[1:], line))
            cap(len(spec.forces), MAX_FORCES, "forces", line)
        elif head == "weight":
            spec.weights.append((rest[0] if rest else None, line))
        elif head == "couple":
            if len(rest) < 3:
                raise EngDiagError("write `couple M 20N*m ccw`", line)
            spec.couples.append((rest[0], rest[1], rest[2].lower(), line))
        elif head == "load":
            spec.loads.append((named, rest, line))
        elif head == "on":
            if not rest:
                raise EngDiagError(
                    "write `on ground rough mu_s=0.4` or `on incline 30deg smooth`", line
                )
            opts = dict(named)
            opts["kind"] = rest[0].lower()
            opts["flags"] = " ".join(r.lower() for r in rest[1:])
            spec.surface, spec.surface_line = opts, line
        elif head == "components":
            spec.components += rest
        elif head == "accel":
            if len(rest) < 2:
                raise EngDiagError(
                    "write `accel A up a` or `accel B tangential L*theta_dd normal ...`", line
                )
            spec.accels.append(
                (rest[0], [*rest[1:], *(f"{k}={v}" for k, v in named.items())], line)
            )
        elif head == "path":
            if not rest or rest[0] != "circle":
                raise EngDiagError("write `path circle r=50m center=left v=?`", line)
            spec.path = named
            spec.path["_line"] = str(line)
        elif head == "pulley":
            if len(rest) < 2:
                raise EngDiagError("write `pulley P fixed at (0, 0) r=0.1m`", line)
            if "movable" in [r.lower() for r in rest[1:]]:
                raise EngDiagError(
                    "movable pulleys and block-and-tackle rigs are not drawn by this version", line
                )
            spec.pulleys.append((rest[0], rest[1:], named, line))
        elif head == "rope":
            tokens_ = list(rest)
            if "from" in tokens_:  # `rope O -- bob L=1m angle=30deg from down`
                i = tokens_.index("from")
                named["from"] = tokens_[i + 1] if i + 1 < len(tokens_) else ""
                tokens_ = tokens_[:i]
            spec.ropes.append(([t for t in tokens_ if t != "--"], named, line))
        elif head == "cut":
            spec.cuts.append((head, rest, line))
        elif head == "state":
            spec.states.append(rest)
        elif head in NOT_YET:
            raise EngDiagError(f"`{head}` ({NOT_YET[head]}) is not drawn by this version", line)
        else:
            raise EngDiagError(
                f"unknown statement `{head}` (use body, point, support, cable, force, weight, "
                "couple, load, on, components, accel, path, pulley, rope, cut)",
                line,
            )
    if not spec.bodies and not spec.pulleys:
        raise EngDiagError("add a `body`, for example `body B particle m=2kg`")
    return spec


def _parse_body(rest: list[str], named: dict[str, str], line: int) -> Body:
    if len(rest) < 2 or rest[1].lower() not in ("particle", "rigid", "deformable"):
        raise EngDiagError(
            "write `body NAME particle|rigid|deformable [rect 1m x 0.5m | bar L=2m | "
            "circle r=0.3m] m=2kg`",
            line,
        )
    name, model = rest[0], rest[1].lower()
    shape_words = [w for w in rest[2:]]
    b = Body(name, model, line=line)
    shape = shape_words[0].lower() if shape_words else ""
    if model == "particle":
        b.shape = "point"
    elif shape in ("rect", "rectangle", "box"):
        dims = [w for w in shape_words[1:] if w.lower() != "x"]
        if len(dims) < 2:
            raise EngDiagError(
                f"`rect` needs a width and a height: `rect 1m x 0.5m` (body {name})", line
            )
        b.shape, b.w, b.h = (
            "rect",
            _q(dims[0], "length", name, line).value,
            _q(dims[1], "length", name, line).value,
        )
    elif shape in ("circle", "disk"):
        b.shape = "circle"
        raw = named.pop("r", named.pop("R", None))
        if raw is None and len(shape_words) > 1:
            raw = shape_words[1]
        if raw is None:
            raise EngDiagError(f"`circle` needs a radius: `circle r=0.3m` (body {name})", line)
        b.r = _q(raw, "length", name, line).value
    elif shape == "bar" or model == "deformable":
        b.shape = "bar"
        raw = named.pop("L", named.pop("length", None))
        if raw is None and len(shape_words) > 1:
            raw = shape_words[1]
        if raw is None:
            raise EngDiagError(f"`bar` needs a length: `bar L=4m` (body {name})", line)
        b.length = _q(raw, "length", name, line).value
    elif not shape:
        b.shape, b.w, b.h = "rect", 0.8, 0.5
    else:
        raise EngDiagError(f"unknown shape `{shape}` (use rect, circle or bar)", line)
    raw_m = named.pop("m", named.pop("mass", None))
    if raw_m is not None:
        q = _q(raw_m, "mass", name, line)
        b.mass, b.mass_text = q.value, q.text
    raw_angle = named.pop("angle", None)
    if raw_angle is not None:
        b.angle = _q(raw_angle, "angle", name, line).to("deg")
    if named:
        raise EngDiagError(f"unknown option `{next(iter(named))}` for body {name}", line)
    if (
        b.shape in ("rect", "circle", "bar")
        and not (b.w or b.r or b.length)
        and model != "particle"
    ):
        raise EngDiagError(f"body {name} has no size", line)
    return b


def _parse_cable(spec: Spec, head: str, rest: list[str], named: dict[str, str], line: int) -> None:
    if len(rest) < 2 or "toward" not in rest:
        raise EngDiagError(f"write `{head} NAME [from POINT] toward POINT`", line)
    ti = rest.index("toward")
    if ti + 1 >= len(rest):
        raise EngDiagError("`toward` needs a point", line)
    start = (
        rest[rest.index("from") + 1]
        if "from" in rest and rest.index("from") + 1 < len(rest)
        else None
    )
    spec.cables.append((head, rest[0], start, rest[ti + 1], named, line))


# --- building the force list ------------------------------------------------------------------


@dataclass
class Model:
    spec: Spec
    header: Header
    dynamic: bool
    body: Body
    forces: list[Force] = field(default_factory=list)
    couples: list[Couple] = field(default_factory=list)
    unknowns: list[str] = field(default_factory=list)
    unit_of: list[str] = field(default_factory=list)
    frame_deg: float = 0.0
    surface_angle: float = 0.0
    points: dict[str, Point] = field(default_factory=dict)
    accel: tuple[Lin, Lin] = field(default_factory=lambda: (Lin(), Lin()))
    accel_parts: list[tuple[str, Point, str, bool]] = field(
        default_factory=list
    )  # label, dir, text, solved?
    symbolic_accel: bool = False
    contact_moment: int | None = None
    normal_var: int | None = None
    friction: dict[str, object] | None = None
    notes: list[str] = field(default_factory=list)
    shared: dict[str, int] = field(default_factory=dict)
    path_speed_var: int | None = None

    def new_unknown(self, label: str, unit: str = "N") -> int:
        self.unknowns.append(label)
        self.unit_of.append(unit)
        return len(self.unknowns) - 1


def _frame(spec: Spec, header: Header) -> float:
    surface = spec.surface
    kind = str(header.extra.get("frame", "xy")).strip().lower()
    if kind == "xy":
        return 0.0
    if kind == "incline":
        if not surface or surface.get("kind") != "incline":
            raise EngDiagError("`frame: incline` needs an `on incline 30deg` statement")
        return _surface_angle(spec)
    try:
        return float(kind.replace("deg", ""))
    except ValueError:
        raise EngDiagError("`frame` must be xy, incline or an angle in degrees") from None


def _surface_angle(spec: Spec) -> float:
    s = spec.surface
    if not s or s["kind"] == "ground":
        return 0.0
    flags = s["flags"].split()
    if not flags:
        raise EngDiagError("`on incline` needs an angle: `on incline 30deg`", spec.surface_line)
    return _q(flags[0], "angle", "incline", spec.surface_line).to("deg")


def build_model(spec: Spec, header: Header) -> Model:
    if str(header.extra.get("dims", "2d")).lower() not in ("2d", "2"):
        raise EngDiagError("3-D free-body diagrams are not drawn by this version; use `dims: 2d`")
    analysis = str(header.extra.get("analysis", "static")).lower()
    if analysis not in ("static", "dynamic"):
        raise EngDiagError("`analysis` must be static or dynamic")
    bodies = [b for b in spec.bodies if b.model != "pulley"]
    if len(bodies) != 1:
        raise EngDiagError(
            "a free-body diagram isolates one body: describe one `body`, or tie several bodies "
            "together with `rope`s over a `pulley`"
        )
    body = bodies[0]
    m = Model(spec, header, analysis == "dynamic", body)
    m.surface_angle = _surface_angle(spec) if spec.surface else 0.0
    m.frame_deg = _frame(spec, header)
    if spec.surface and spec.surface["kind"] == "incline" and abs(m.surface_angle) > 1e-9:
        if body.shape in ("rect", "circle") and abs(body.angle) < 1e-9:
            body.angle = m.surface_angle  # the body sits on the slope
    rope = _hang_by_rope(spec, body)
    _register_points(m, spec, body)
    for sname, kind, at, opts, line in spec.supports:
        if rope is not None and sname == rope[0]:
            continue  # the rope's anchor holds the rope, not the body: no reactions on the body
        _add_support(m, sname, kind, at, opts, line)
    if rope is not None:
        anchor, base = rope
        m.points[anchor] = base
        m.forces.append(
            Force(
                "T",
                "tension",
                body.centre,
                vunit(vsub(base, body.centre)),
                Lin(0.0, {m.new_unknown("T"): 1.0}),
            )
        )
    for kind, name, start, target, opts, line in spec.cables:
        _add_cable(m, kind, name, start, target, opts, line)
    for name, rest, line in spec.forces:
        _add_force(m, name, rest, line)
    for who, line in spec.weights:
        _add_weight(m, who, line)
    for name, value, sense, line in spec.couples:
        _add_couple(m, name, value, sense, line)
    for opts, rest, line in spec.loads:
        _add_distributed(m, opts, rest, line)
    if spec.surface:
        _add_surface(m)
    _add_motion(m)
    return m


def _hang_by_rope(spec: Spec, body: Body) -> tuple[str, Point] | None:
    """A rope from a fixed point to the body (a pendulum): place it; return (anchor, point)."""
    for chain, opts, line in spec.ropes:
        if len(chain) != 2 or body.name not in chain:
            continue
        anchor = chain[0] if chain[1] == body.name else chain[1]
        place = next((a for n, _, a, _, _ in spec.supports if n == anchor and a), None)
        base = _point_xy(place, f"rope {anchor}", line) if place else spec.points.get(anchor)
        if base is None:
            raise EngDiagError(
                f"rope end `{anchor}` needs a place: `support {anchor} pin at (0, 0)`", line
            )
        length = _q(opts["L"], "length", "rope", line).value if "L" in opts else None
        if length is None:
            raise EngDiagError(
                "a rope to a body needs its length: `rope O -- bob L=1m angle=30deg from down`",
                line,
            )
        theta = _q(opts.get("angle", "0"), "angle", "rope", line, "deg").to("deg")
        ref = opts.get("from", "down").lower()
        base_dir = {"down": 270.0, "up": 90.0, "right": 0.0, "left": 180.0}.get(ref)
        if base_dir is None:
            raise EngDiagError("`from` is down, up, left or right", line)
        # the angle opens toward +x for down/up and toward +y for left/right
        sign = {"down": 1.0, "up": -1.0, "right": 1.0, "left": -1.0}[ref]
        body.origin = vadd(base, vmul(wdir(base_dir + sign * theta), length))
        return anchor, base
    return None


def _register_points(m: Model, spec: Spec, body: Body) -> None:
    pts = m.points
    pts[body.name] = body.centre
    if body.shape == "bar":
        start, end = body.point("start"), body.point("end")
        assert start and end
        pts[f"{body.name}.start"], pts[f"{body.name}.end"] = start, end
        if len(body.name) == 2 and body.name.isalpha() and body.name.isupper():
            pts[body.name[0]], pts[body.name[1]] = start, end
    for corner in CORNERS:
        p = body.point(corner)
        if p is not None:
            pts[f"{body.name}.{corner}"] = p
    for name, p in spec.points.items():
        pts[name] = p


def resolve(m: Model, text: str, line: int) -> Point:
    t = text.strip()
    if t.startswith("("):
        return _point_xy(t, "point", line)
    if t in m.points:
        return m.points[t]
    body = m.body
    if body.shape == "bar" and re.fullmatch(r"[-+]?[\d.]+\s*[A-Za-zµ]*", t):
        x = _q(t, "length", "position", line).value
        return vadd(body.origin, vmul(wdir(body.angle), x))
    near = ", ".join(sorted(m.points))
    raise EngDiagError(
        f"unknown point `{t}` (known: {near}); use a name, `(x, y)`, or `Body.corner`", line
    )


def _direction(m: Model, tokens: list[str], origin: Point, line: int) -> tuple[Point, list[str]]:
    """Read a direction from the front of *tokens*; returns it with the unread tokens."""
    if not tokens:
        raise EngDiagError(
            "a force needs a direction: gravity, @30deg, toward POINT, normal, up ...", line
        )
    t = tokens[0]
    low = t.lower()
    if t.startswith("@"):
        deg = _q(t[1:], "angle", "direction", line).to("deg")
        return wdir(deg + m.frame_deg), tokens[1:]
    if low in ("gravity", "down", "weight"):
        return (0.0, -1.0), tokens[1:]
    if low == "up":
        return (0.0, 1.0), tokens[1:]
    if low == "left":
        return (-1.0, 0.0), tokens[1:]
    if low == "right":
        return (1.0, 0.0), tokens[1:]
    if low == "normal":
        a = m.surface_angle
        return (-math.sin(math.radians(a)), math.cos(math.radians(a))), tokens[1:]
    if low in ("toward", "along") and len(tokens) > 1:
        target = resolve(m, tokens[1], line)
        if low == "along":
            return vunit(
                vsub(m.body.point("end") or target, m.body.point("start") or origin)
            ), tokens[2:]
        d = vsub(target, origin)
        if vlen(d) < 1e-12:
            raise EngDiagError(f"`toward {tokens[1]}` points at the force's own point", line)
        return vunit(d), tokens[2:]
    raise EngDiagError(
        f"cannot read the direction `{t}` "
        "(use gravity, up, left, right, @30deg, normal, toward POINT)",
        line,
    )


def _magnitude(m: Model, text: str, label: str, kind: str, line: int) -> Lin:
    if text == "?":
        return Lin(0.0, {m.new_unknown(label): 1.0})
    return Lin(_q(text, "force", label, line).value)


def _add_force(m: Model, name: str, rest: list[str], line: int) -> None:
    mag_text, tokens = rest[0], rest[1:]
    at = m.body.centre
    if "at" in tokens:
        i = tokens.index("at")
        if i + 1 >= len(tokens):
            raise EngDiagError("`at` needs a point", line)
        at = resolve(m, tokens[i + 1], line)
        tokens = tokens[:i] + tokens[i + 2 :]
    direction, extra = _direction(m, tokens, at, line)
    if extra:
        raise EngDiagError(f"unexpected `{extra[0]}` in the force `{name}`", line)
    mag = _magnitude(m, mag_text, name, "applied", line)
    angle = tokens[0][1:] if tokens and tokens[0].startswith("@") else ""
    m.forces.append(Force(name, "applied", at, direction, mag, angle_text=angle))


def _add_weight(m: Model, who: str | None, line: int) -> None:
    body = m.body
    if who not in (None, body.name):
        raise EngDiagError(f"`weight {who}`: the body is `{body.name}`", line)
    label = "W"
    if body.mass is not None:
        mag = Lin(body.mass * G)
    else:
        mag = Lin(0.0, {m.new_unknown(label): 1.0})
        m.notes.append("the body has no mass `m=`, so its weight W is left as an unknown")
    m.forces.append(Force(label, "weight", body.centre, (0.0, -1.0), mag))


def _add_couple(m: Model, name: str, value: str, sense: str, line: int) -> None:
    if sense not in ("cw", "ccw"):
        raise EngDiagError("a couple is `cw` or `ccw`", line)
    sign = 1.0 if sense == "ccw" else -1.0
    if value == "?":
        lin = Lin(0.0, {m.new_unknown(name, "N·m"): sign})
    else:
        lin = Lin(sign * _q(value, "torque", name, line, "N*m").value)
    m.couples.append(Couple(name, lin))


def _reaction_label(name: str, comp: str) -> str:
    return f"{name}_{comp}"


def _add_support(
    m: Model, name: str, kind: str, at: str | None, opts: dict[str, str], line: int
) -> None:
    if kind in UNSUPPORTED_3D:
        raise EngDiagError(f"`{kind}` is a 3-D support; this version draws 2-D diagrams", line)
    if kind not in SUPPORT_UNKNOWNS:
        raise EngDiagError(
            f"unknown support `{kind}` (use pin, hinge, roller, rocker, smooth, slot, fixed)", line
        )
    if at is not None:
        p = _point_xy(at, f"support {name}", line)
        m.points[name] = p
    elif name in m.points:
        p = m.points[name]
    else:
        raise EngDiagError(
            f"support `{name}` needs a place: `support {name} {kind} at (x, y)`", line
        )
    count = SUPPORT_UNKNOWNS[kind]
    if count == 1:
        normal = opts.get("normal", "up").lower()
        d = {"up": (0.0, 1.0), "down": (0.0, -1.0), "left": (-1.0, 0.0), "right": (1.0, 0.0)}.get(
            normal
        )
        if d is None:
            try:
                d = wdir(_q(normal.lstrip("@"), "angle", "normal", line).to("deg"))
            except EngDiagError:
                raise EngDiagError("`normal=` is up, down, left, right or @angle", line) from None
        m.forces.append(Force(name, "reaction", p, d, Lin(0.0, {m.new_unknown(name): 1.0})))
        return
    for comp, d in (("x", (1.0, 0.0)), ("y", (0.0, 1.0))):
        label = _reaction_label(name, comp)
        m.forces.append(Force(label, "reaction", p, d, Lin(0.0, {m.new_unknown(label): 1.0})))
    if count == 3:
        m.couples.append(Couple(f"M_{name}", Lin(0.0, {m.new_unknown(f"M_{name}", "N·m"): 1.0}), p))


def _add_cable(
    m: Model, kind: str, name: str, start: str | None, target: str, opts: dict[str, str], line: int
) -> None:
    origin = resolve(m, start, line) if start else m.body.centre
    goal = resolve(m, target, line)
    d = vsub(goal, origin)
    if vlen(d) < 1e-12:
        raise EngDiagError(f"`{name}` starts and ends at the same point", line)
    label = f"T_{name}" if kind == "cable" else (f"F_{name}" if kind == "link" else f"F_{name}")
    force_kind = "spring" if kind == "spring" else "tension"
    m.forces.append(
        Force(label, force_kind, origin, vunit(d), Lin(0.0, {m.new_unknown(label): 1.0}))
    )


def _add_distributed(m: Model, opts: dict[str, str], rest: list[str], line: int) -> None:
    raw = opts.get("w")
    if raw is None or "over" not in rest or rest.index("over") + 1 >= len(rest):
        raise EngDiagError("write `load w=2kN/m over A..B`", line)
    span = rest[rest.index("over") + 1]
    if ".." not in span:
        raise EngDiagError("`over` needs a span such as A..B or 1m..3m", line)
    a_text, b_text = span.split("..", 1)
    a, b = resolve(m, a_text, line), resolve(m, b_text, line)
    w = _q(raw, "line load", "load", line).value
    length = vlen(vsub(b, a))
    direction = (0.0, -1.0) if w >= 0 else (0.0, 1.0)
    m.forces.append(
        Force("w", "applied", lerp(a, b, 0.5), direction, Lin(abs(w) * length), spread=(a, b))
    )
    # (the equations use the resultant, abs(w) * length at the middle of the span; documented)


def _add_surface(m: Model) -> None:
    spec = m.spec
    s = spec.surface
    assert s is not None
    line = spec.surface_line
    kind = s["kind"]
    if kind not in ("ground", "incline"):
        raise EngDiagError("`on` takes ground or incline", line)
    flags = s["flags"].split()
    if kind == "incline" and flags:
        flags = flags[1:]
    rough = "rough" in flags
    body = m.body
    a = m.surface_angle
    n = (-math.sin(math.radians(a)), math.cos(math.radians(a)))
    t = (math.cos(math.radians(a)), math.sin(math.radians(a)))
    half = {"rect": body.h / 2, "circle": body.r}.get(body.shape, 0.0)
    contact = vsub(body.centre, vmul(n, half))
    nv = m.new_unknown("N")
    m.normal_var = nv
    m.forces.append(Force("N", "normal", contact, n, Lin(0.0, {nv: 1.0})))
    if body.model != "particle":
        m.contact_moment = m.new_unknown("M_N", "N·m")
    if not rough:
        return
    mu_s = _q(s["mu_s"], "number", "mu_s", line).value if "mu_s" in s else None
    mu_k = _q(s["mu_k"], "number", "mu_k", line).value if "mu_k" in s else None
    if "mu" in s:
        mu_s = mu_k = _q(s["mu"], "number", "mu", line).value
    state = s.get("state", "static").lower()
    for words_ in spec.states:  # `state impending L down`: a state word may also stand alone
        if words_ and words_[0] in ("static", "impending", "sliding"):
            state = words_[0]
    if state not in ("static", "impending", "sliding"):
        raise EngDiagError("`state` is static, impending or sliding", line)
    mu_used = mu_s if state in ("static", "impending") else mu_k
    if state != "static" and mu_used is None:
        raise EngDiagError(
            f"state={state} needs {'mu_s' if state == 'impending' else 'mu_k'}", line
        )
    m.friction = {"state": state, "mu_s": mu_s, "mu_k": mu_k, "tangent": t}
    if state == "static":
        fv = m.new_unknown("F")
        m.forces.append(Force("F", "friction", contact, t, Lin(0.0, {fv: 1.0})))
        m.friction["var"] = fv
    else:
        motion = s.get("motion", "").lower()
        sign = _motion_sign(m, t, motion)
        m.forces.append(
            Force("F", "friction", contact, vmul(t, -sign), Lin(0.0, {nv: float(mu_used)}))
        )


def _motion_sign(m: Model, t: Point, motion: str) -> float:
    """+1 when the (impending) motion is along the slope tangent *t*, -1 when against it."""
    if motion in ("up", "right"):
        return 1.0
    if motion in ("down", "left"):
        return -1.0
    drive = 0.0
    for f in m.forces:
        if f.kind in ("applied", "weight"):
            along = f.direction[0] * t[0] + f.direction[1] * t[1]
            drive += along * (f.mag.const if f.mag.known else 1.0)
    return 1.0 if drive >= 0 else -1.0


def _accel_value(m: Model, text: str, line: int) -> tuple[Lin, bool]:
    """An acceleration magnitude: a number, a name (one unknown shared by every use) or a formula.

    Returns the expression and whether it is only symbolic (drawn, never solved).
    """
    if re.fullmatch(r"[A-Za-z_]\w*", text):
        index = m.shared.get(text)
        if index is None:
            index = m.shared[text] = m.new_unknown(text, "m/s²")
        return Lin(0.0, {index: 1.0}), False
    try:
        return Lin(parse_quantity(text, "m/s^2").value), False
    except UnitError:
        if re.fullmatch(r"[\w*/^+\-. ()]+", text):
            return Lin(), True
        raise EngDiagError(f"cannot read the acceleration `{text}`", line) from None


def _add_motion(m: Model) -> None:
    """Accelerations of a dynamic analysis, as linear expressions in the unknowns."""
    spec = m.spec
    ax, ay = Lin(), Lin()
    body = m.body
    for who, tokens, line in spec.accels:
        if who != body.name:
            raise EngDiagError(f"`accel {who}`: the body is `{body.name}`", line)
        i = 0
        while i < len(tokens):
            key = tokens[i].lower()
            if key in ("up", "down", "left", "right"):
                d = {
                    "up": (0.0, 1.0),
                    "down": (0.0, -1.0),
                    "left": (-1.0, 0.0),
                    "right": (1.0, 0.0),
                }[key]
                if i + 1 >= len(tokens):
                    raise EngDiagError(
                        f"`accel {who} {key}` needs a value or a name such as `a`", line
                    )
                value = tokens[i + 1]
                lin, symbolic = _accel_value(m, value, line)
                ax, ay = ax.plus(lin.scaled(d[0])), ay.plus(lin.scaled(d[1]))
                m.accel_parts.append(("a", d, value, not symbolic))
                m.symbolic_accel = m.symbolic_accel or symbolic
                i += 2
            elif key in ("tangential", "normal"):
                if i + 1 >= len(tokens):
                    raise EngDiagError(f"`accel {who} {key}` needs an expression", line)
                expr = tokens[i + 1]
                toward = None
                if i + 3 < len(tokens) + 0 and tokens[i + 2].lower() == "toward":
                    toward = tokens[i + 3]
                    i += 2
                m.symbolic_accel = True
                m.accel_parts.append(
                    (key, (0.0, 0.0), expr + (f"|{toward}" if toward else ""), False)
                )
                i += 2
            else:
                raise EngDiagError(
                    f"cannot read `{tokens[i]}` in `accel` "
                    "(use up, down, left, right, tangential, normal)",
                    line,
                )
    if spec.path is not None:
        p = spec.path
        line = int(p.get("_line", 0))
        r = _q(p["r"], "length", "path", line).value if "r" in p else None
        if r is None or r <= 0:
            raise EngDiagError("`path circle` needs r=", line)
        side = p.get("center", "").lower()
        d = {"up": (0.0, 1.0), "down": (0.0, -1.0), "left": (-1.0, 0.0), "right": (1.0, 0.0)}.get(
            side
        )
        if d is None:
            raise EngDiagError("`path circle` needs center=left|right|up|down", line)
        v = p.get("v", "?")
        if v == "?":
            w = m.new_unknown("v²", "m²/s²")
            m.path_speed_var = w
            lin = Lin(0.0, {w: 1.0 / r})
        else:
            lin = Lin(_q(v, "number", "v", line, "m/s").value ** 2 / r)
        ax, ay = ax.plus(lin.scaled(d[0])), ay.plus(lin.scaled(d[1]))
        m.accel_parts.append(("normal", d, "v²/r", True))
    m.accel = (ax, ay)


# --- solving ----------------------------------------------------------------------------------


def equations(m: Model) -> list[tuple[Lin, str]]:
    """Equilibrium (or Newton) equations: each is a ``Lin`` that must equal zero."""
    body = m.body
    mass = body.mass if body.mass is not None else 0.0
    rows: list[tuple[Lin, str]] = []
    fx, fy, mo = Lin(), Lin(), Lin()
    centre = body.centre
    for f in m.forces:
        fx = fx.plus(f.mag.scaled(f.direction[0]))
        fy = fy.plus(f.mag.scaled(f.direction[1]))
        arm = vsub(f.point, centre)
        mo = mo.plus(f.mag.scaled(cross(arm, f.direction)))
    for c in m.couples:
        mo = mo.plus(c.value)
    if m.contact_moment is not None:
        mo = mo.plus(Lin(0.0, {m.contact_moment: 1.0}))
    if m.dynamic:
        if body.mass is None:
            raise EngDiagError("a dynamic analysis needs the mass: `body ... m=2kg`")
        fx = fx.plus(m.accel[0].scaled(-mass))
        fy = fy.plus(m.accel[1].scaled(-mass))
    rows.append((fx, "ΣFx"))
    rows.append((fy, "ΣFy"))
    if body.model != "particle":
        rows.append((mo, "ΣM"))
    return rows


def solve(m: Model) -> tuple[dict[int, float], str]:
    """Solve the equations; returns the values found and a determinacy message."""
    rows = equations(m)
    n = len(m.unknowns)
    matrix = [[r.terms.get(i, 0.0) for i in range(n)] + [-r.const] for r, _ in rows]
    pivots: list[int] = []
    r = 0
    for c in range(n):
        p = max(range(r, len(matrix)), key=lambda i: abs(matrix[i][c]), default=None)
        if p is None or abs(matrix[p][c]) < 1e-9 * max(
            1.0, max(abs(v) for row in matrix for v in row)
        ):
            continue
        matrix[r], matrix[p] = matrix[p], matrix[r]
        pv = matrix[r][c]
        matrix[r] = [v / pv for v in matrix[r]]
        for i in range(len(matrix)):
            if i != r and abs(matrix[i][c]) > 0:
                k = matrix[i][c]
                matrix[i] = [a - k * b for a, b in zip(matrix[i], matrix[r], strict=False)]
        pivots.append(c)
        r += 1
        if r == len(matrix):
            break
    scale = max(1.0, max((abs(v) for row in matrix for v in row), default=1.0))
    for row in matrix[r:]:
        if abs(row[-1]) > 1e-7 * scale and all(abs(v) < 1e-9 * scale for v in row[:-1]):
            return (
                {},
                "the equations are inconsistent: no value of the unknowns balances these loads",
            )
    sol: dict[int, float] = {}
    for k, c in enumerate(pivots):  # a pivot unknown is determined when no free unknown enters
        if not any(abs(matrix[k][j]) > 1e-9 for j in range(n) if j != c):
            sol[c] = matrix[k][-1]
    eq = len(rows)
    if n == 0:
        return sol, "no unknowns: the loads are fully described"
    if len(pivots) == n:
        status = (
            f"{n} unknown{'s' if n != 1 else ''}, {eq} equation{'s' if eq != 1 else ''}: "
            "determinate"
        )
    else:
        status = (
            f"{n} unknowns, {eq} equations: indeterminate "
            f"({n - len(pivots)} more equation{'s' if n - len(pivots) != 1 else ''} needed, "
            "e.g. from deformation)"
        )
    return sol, status


def build(header: Header, body: str) -> Diagram:
    """Entry point: parse the block and draw its diagrams (see ``fbd_draw``)."""
    from .fbd_draw import build as _build

    return _build(header, body)
