"""``eng-fbd`` with a ``pulley``: ropes over a fixed pulley (Atwood machines, a pull on a load).

::

    pulley P fixed at (0,0) r=0.1m m=2kg shape=disk
    body   A particle m=3kg
    body   B particle m=5kg
    rope   A -- P:over -- B
    weight A;  weight B

A rope is ideal (massless, inextensible) and carries one tension along its length. Over an ideal
pulley the tension is the same on both sides; a pulley with mass (``m=`` and ``shape=disk``, or
``I=``) makes the two tensions differ and takes up ``I*alpha``. Statics gives the tension from the
load; ``analysis: dynamic`` solves Newton's second law for the accelerations as well. The views are
``system`` and one per pulley or body, plus ``kinetic``.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass

from .envelope import EngDiagError, Header
from .fbd import Body, Force, G, Lin, Spec, fmt, wdir
from .fbd_draw import Frame, LabelBook, compose, draw_force, triad
from .model import Diagram
from .scene import Point, Scene, polar, vadd, vmul, vsub, vunit
from .units import UnitError, quantity


@dataclass
class Pulley:
    name: str
    centre: Point
    r: float
    mass: float | None
    inertia: float | None
    line: int


@dataclass
class Load:
    name: str
    mass: float | None
    weight: float | None  # newtons when the weight is given as a force
    mass_text: str


def _q(text: str, expect: str, what: str, line: int, default: str | None = None):
    try:
        return quantity(text, expect, default)
    except UnitError as exc:
        raise EngDiagError(f"{what}: {exc}", line) from None


def _pulley(spec: Spec) -> Pulley:
    if len(spec.pulleys) != 1:
        raise EngDiagError(
            "this version draws one pulley per diagram",
            spec.pulleys[1][3] if len(spec.pulleys) > 1 else None,
        )
    name, words_, named, line = spec.pulleys[0]
    low = [w.lower() for w in words_]
    if "rough" in low or "locked" in low or "mu" in named:
        raise EngDiagError("a rough drum (capstan) is not drawn by this version", line)
    centre: Point = (0.0, 0.0)
    if "at" in words_:
        i = words_.index("at")
        if i + 1 >= len(words_):
            raise EngDiagError("`at` needs a point such as (0, 0)", line)
        from .fbd import _point_xy

        centre = _point_xy(words_[i + 1], f"pulley {name}", line)
    r = _q(named.pop("r", "0.1m"), "length", name, line).value
    mass = _q(named.pop("m"), "mass", name, line).value if "m" in named else None
    inertia = _q(named.pop("I"), "inertia", name, line).value if "I" in named else None
    shape = named.pop("shape", "").lower()
    if inertia is None and mass is not None:
        if shape not in ("disk", "ring", "hoop", ""):
            raise EngDiagError("`shape` is disk or ring", line)
        inertia = mass * r * r * (1.0 if shape in ("ring", "hoop") else 0.5)
    named.pop("support", None)
    named.pop("axle", None)
    if named:
        raise EngDiagError(f"unknown option `{next(iter(named))}` for pulley {name}", line)
    return Pulley(name, centre, r, mass, inertia, line)


def _end_direction(spec: Spec, end: str, line: int) -> tuple[Point, str, bool, float | None]:
    """Direction (world) of the rope toward *end*, its label, whether it is ``?`` and its value."""
    forces = {name: rest for name, rest, _ in spec.forces}
    if end in forces:
        rest = forces[end]
        mag, tokens = rest[0], rest[1:]
        if not tokens:
            raise EngDiagError(f"`force {end} ...` needs a direction such as @-60deg", line)
        t = tokens[0]
        if t.startswith("@"):
            deg = _q(t[1:], "angle", end, line).to("deg")
            d = wdir(deg)
        else:
            table = {
                "gravity": (0.0, -1.0),
                "down": (0.0, -1.0),
                "up": (0.0, 1.0),
                "left": (-1.0, 0.0),
                "right": (1.0, 0.0),
            }
            if t.lower() not in table:
                raise EngDiagError(f"cannot read the direction `{t}` of `{end}`", line)
            d = table[t.lower()]
        value = None if mag == "?" else _q(mag, "force", end, line).value
        return d, end, mag == "?", value
    if end == "hand":
        raise EngDiagError("the free end `hand` needs a force: `force hand ? @-60deg`", line)
    raise EngDiagError(f"rope end `{end}` is not a body", line)


def build(header: Header, spec: Spec) -> Diagram:
    if str(header.extra.get("dims", "2d")).lower() not in ("2d", "2"):
        raise EngDiagError("3-D free-body diagrams are not drawn by this version; use `dims: 2d`")
    dynamic = str(header.extra.get("analysis", "static")).lower() == "dynamic"
    pulley = _pulley(spec)
    if len(spec.ropes) != 1:
        raise EngDiagError("a pulley needs one `rope`: `rope A -- P:over -- B`")
    chain, _, rline = spec.ropes[0]
    names = [c.split(":")[0] for c in chain]
    if len(chain) != 3 or names[1] != pulley.name:
        raise EngDiagError(f"the rope must run end -- {pulley.name} -- end", rline)
    bodies = {b.name: b for b in spec.bodies}
    ends = [names[0], names[2]]
    loads: dict[str, Load] = {}
    for e in ends:
        if e in bodies:
            b = bodies[e]
            if b.model != "particle":
                raise EngDiagError(f"`{e}` hangs from the rope: make it a `particle`", b.line)
            loads[e] = Load(e, b.mass, None, b.mass_text)
    for name, rest, line in spec.forces:  # `force W 400N gravity at L`
        if "at" in rest and rest[rest.index("at") + 1] in loads and "gravity" in rest:
            target = loads[rest[rest.index("at") + 1]]
            target.weight = _q(rest[0], "force", name, line).value
            if target.mass is None:
                target.mass = target.weight / G
    for who, line in spec.weights:
        for name in [who] if who else list(loads):
            if name not in loads:
                raise EngDiagError(f"`weight {name}`: not a body hanging from the rope", line)
    diagram = Diagram(Scene())
    lines: list[str] = []
    results: dict[str, float] = {}
    for e in ends:
        if e in loads and loads[e].mass is None:
            raise EngDiagError(
                f"`{e}` needs a mass: `body {e} particle m=3kg` (or `force W 400N gravity at {e}`)",
                pulley.line,
            )
    # ----- the physics --------------------------------------------------------------------
    two_bodies = all(e in loads for e in ends)
    accel: float | None = None
    tension: dict[str, float] = {}
    hand_dir: Point | None = None
    if two_bodies:
        a_name, b_name = ends
        ma, mb = loads[a_name].mass, loads[b_name].mass
        assert ma is not None and mb is not None
        inertia = pulley.inertia or 0.0
        if dynamic:
            accel = (mb - ma) * G / (ma + mb + inertia / pulley.r**2)  # B moves down when positive
            tension[a_name], tension[b_name] = ma * (G + accel), mb * (G - accel)
        else:
            if abs(ma - mb) > 1e-9 * max(ma, mb):
                raise EngDiagError(
                    f"{a_name} and {b_name} are not in equilibrium "
                    f"(m = {ma:.4g} kg and {mb:.4g} kg): "
                    "use `analysis: dynamic`",
                    rline,
                )
            tension[a_name] = tension[b_name] = ma * G
    else:
        load_name = ends[0] if ends[0] in loads else ends[1]
        hand = ends[1] if load_name == ends[0] else ends[0]
        hand_dir, _, hand_unknown, hand_value = _end_direction(spec, hand, rline)
        w = loads[load_name].mass * G  # type: ignore[operator]
        if dynamic:
            raise EngDiagError(
                "a dynamic analysis of a pull on a load is not drawn; "
                "give two bodies or use `static`",
                rline,
            )
        t = w
        if hand_value is not None and abs(hand_value - t) > 1e-6 * max(t, 1.0):
            raise EngDiagError(
                f"the pull {fmt(hand_value)} does not balance the load ({fmt(t)}): "
                "it would accelerate; "
                "use `?` for the pull",
                rline,
            )
        tension[load_name] = tension[hand] = t
    # ----- forces for the pulley -------------------------------------------------------------
    first_dir = (0.0, -1.0)
    second_dir = (0.0, -1.0) if hand_dir is None else hand_dir
    tangent1 = vadd(pulley.centre, (-pulley.r, 0.0))
    perp = (
        -second_dir[1],
        second_dir[0],
    )  # the rope wraps over the top: +90 degrees from its direction
    tangent2 = vadd(pulley.centre, vmul(perp, pulley.r))
    t1, t2 = tension[ends[0]], tension[ends[1]]
    pforces = [
        Force(f"T_{ends[0]}", "tension", tangent1, first_dir, Lin(t1)),
        Force(f"T_{ends[1]}", "tension", tangent2, second_dir, Lin(t2)),
    ]
    wp = (pulley.mass * G) if pulley.mass else 0.0
    if wp:
        pforces.append(Force("W_P", "weight", pulley.centre, (0.0, -1.0), Lin(wp)))
    rx = -(t1 * first_dir[0] + t2 * second_dir[0])
    ry = -(t1 * first_dir[1] + t2 * second_dir[1] - wp)
    pforces.append(
        Force(
            "R",
            "reaction",
            pulley.centre,
            vunit((rx, ry)) if math.hypot(rx, ry) > 1e-12 else (0.0, 1.0),
            Lin(math.hypot(rx, ry)),
        )
    )
    # ----- the answer ---------------------------------------------------------------------------
    for e in ends:
        lines.append(f"T_{e} = {fmt(tension[e])}")
        results[f"T_{e}"] = tension[e]
    lines.append(
        f"R = {fmt(math.hypot(rx, ry))}"
        + (
            f", {math.degrees(math.atan2(abs(rx), abs(ry))):.1f}° from the vertical"
            if abs(rx) > 1e-9
            else ""
        )
    )
    results["R"] = math.hypot(rx, ry)
    if accel is not None:
        a_name, b_name = ends
        heavier = b_name if accel > 0 else a_name
        lines.insert(0, f"a = {fmt(abs(accel), 'm/s²')} ({heavier} goes down)")
        results["a"] = abs(accel)
        if pulley.inertia:
            alpha = abs(accel) / pulley.r
            lines.append(
                f"α = {fmt(alpha, 'rad/s²')},  "
                f"(T₂ − T₁)·r = I·α = {fmt(abs(t2 - t1) * pulley.r, 'N·m')}"
            )
            results["alpha"] = alpha
    diagram.results.update(results)
    # ----- views --------------------------------------------------------------------------------
    default = ["system", pulley.name, *ends] if not header.show else list(header.show)
    allowed = {"system", "kinetic", pulley.name.lower(), *[e.lower() for e in ends]}
    for v in default:
        if v.lower() not in allowed:
            raise EngDiagError(
                f"unknown view `{v}` in `show` "
                f"(this block offers: system, {pulley.name}, {', '.join(ends)}, kinetic)"
            )
    scale = 52.0 / pulley.r
    fr = Frame(scale, 0.0)
    panels: list[tuple[str, Scene]] = []
    for view in default:
        v = view.lower()
        if v == "system":
            panels.append(
                ("system", _system(pulley, ends, loads, accel, second_dir, hand_dir is not None))
            )
        elif v == pulley.name.lower():
            panels.append((f"pulley {pulley.name}", _pulley_fbd(pulley, pforces, fr)))
        elif v == "kinetic":
            if not dynamic:
                raise EngDiagError("`show: [kinetic]` needs `analysis: dynamic`")
            panels.append(("kinetic diagrams", _kinetic(pulley, ends, loads, accel)))
        else:
            name = next(e for e in ends if e.lower() == v)
            panels.append((f"body {name}", _body_fbd(name, loads[name], tension[name], fr)))
    scene = compose(panels)
    x0, y0, x1, y1 = scene.bbox()
    y = y1 + 28
    for text in lines:
        scene.text(((x0 + x1) / 2, y), text, size=12.5)
        y += 19
    scene.title = header.label or "Free-body diagram with a pulley"
    diagram.scene = scene
    diagram.summary = [f"pulley {pulley.name}: r = {pulley.r:g} m"] + lines
    scene.desc = "; ".join(diagram.summary[:10])
    return diagram


def _pulley_fbd(p: Pulley, forces: list[Force], fr: Frame) -> Scene:
    sc = Scene()
    body = Body(p.name, "rigid", "circle", r=p.r, origin=p.centre)
    sc.circle(fr.pt(p.centre), p.r * fr.s, fill="faint", width=2.0)
    sc.dot(fr.pt(p.centre), 2.6, "muted")
    sc.text(vadd(fr.pt(p.centre), (0, -p.r * fr.s * 0.45)), p.name, size=13, fill="muted")
    fmax = max(f.mag.const for f in forces)
    book = LabelBook()
    for f in forces:
        draw_force(sc, f, f.mag.const, fr, body, fmax, book)
    triad(sc, 0.0)
    return sc


def _body_fbd(name: str, load: Load, t: float, fr: Frame) -> Scene:
    sc = Scene()
    body = Body(name, "particle")
    sc.dot((0.0, 0.0), 6.5)
    w = (load.mass or 0.0) * G
    fmax = max(t, w)
    book = LabelBook()
    draw_force(
        sc, Force(f"T_{name}", "tension", (0.0, 0.0), (0.0, 1.0), Lin(t)), t, fr, body, fmax, book
    )
    draw_force(
        sc, Force(f"W_{name}", "weight", (0.0, 0.0), (0.0, -1.0), Lin(w)), w, fr, body, fmax, book
    )
    triad(sc, 0.0)
    return sc


def _kinetic(p: Pulley, ends: list[str], loads: dict[str, Load], accel: float | None) -> Scene:
    sc = Scene()
    x = 0.0
    for e in ends:
        load = loads.get(e)
        if load is None or accel is None:
            continue
        up = (accel > 0) == (e == ends[0])  # the first end rises when the second end falls
        sc.dot((x, 0.0), 6.5)
        sc.text((x, 22), e, size=12, fill="muted", bold=True)
        sc.arrow(
            (x, 0.0), (x, -64.0 if up else 64.0), role="signal", width=2.2, head=10, hollow=True
        )
        sc.text(
            (x + 12, (-72.0 if up else 72.0)),
            f"m_{e}·a = {fmt(abs(accel) * (load.mass or 0), 'N')}".replace("m_", "m"),
            size=12,
            fill="signal",
            anchor="start",
        )
        x += 150.0
    if p.inertia and accel is not None:
        cx = x + 30
        sc.circle((cx, 0.0), 30.0, fill="faint", width=2.0)
        clockwise = accel > 0
        start, sweep = (150.0, 250.0) if clockwise else (30.0, -250.0)
        sc.arc((cx, 0.0), 46.0, start, start + sweep, stroke="signal", width=2.2)
        end = start + sweep
        th = math.radians(end)
        s = 1.0 if sweep > 0 else -1.0
        tangent = vunit((-math.sin(th) * s, math.cos(th) * s))
        tip = polar((cx, 0.0), 46.0, end)
        sc.arrow(
            vsub(tip, vmul(tangent, 8)),
            vadd(tip, vmul(tangent, 2)),
            role="signal",
            width=2.2,
            head=9,
            hollow=True,
        )
        sc.text(
            (cx, -64.0), f"I·α = {fmt(p.inertia * abs(accel) / p.r, 'N·m')}", size=12, fill="signal"
        )
        sc.text((cx, 0.0), p.name, size=13, fill="muted")
    return sc


def _system(
    p: Pulley,
    ends: list[str],
    loads: dict[str, Load],
    accel: float | None,
    second_dir: Point,
    has_hand: bool,
) -> Scene:
    """A schematic of the rig: the pulley on its support, the rope and what hangs from it."""
    sc = Scene()
    R = 34.0
    # ceiling and hanger
    sc.line((-120, -R - 30), (120, -R - 30), width=2.2)
    for k in range(-10, 11):
        x = k * 12
        sc.line((x, -R - 30), (x - 7, -R - 39), stroke="muted", width=1.2)
    sc.line((0, -R - 30), (0, 0), width=1.6)
    sc.circle((0, 0), R, fill="faint", width=2.0)
    sc.dot((0, 0), 2.6, "muted")
    sc.text((0, 0), p.name, size=12, fill="muted")

    def mass_label(n: str) -> str:
        load = loads[n]
        return f"{n} ({load.mass_text or fmt(load.mass, 'kg')})" if load.mass else n

    first, second = ends
    # lengths of rope hanging on each side: the lower body is the heavier one that moves down
    la, lb = 100.0, 100.0
    if accel is not None and abs(accel) > 1e-12:
        if accel > 0:
            lb += 24
            la -= 24
        else:
            la += 24
            lb -= 24
    sc.line((-R, 0), (-R, la), width=1.8)
    _block(sc, (-R, la), mass_label(first) if first in loads else first)
    if not has_hand:
        sc.line((R, 0), (R, lb), width=1.8)
        _block(sc, (R, lb), mass_label(second))
    else:
        d = (second_dir[0], -second_dir[1])  # the rope's direction on screen (y down)
        perp = (-second_dir[1], second_dir[0])  # world direction 90 degrees from the rope
        start = (perp[0] * R, -perp[1] * R)  # where it leaves the pulley, over the top
        end = vadd(start, vmul(d, 120.0))
        sc.line(start, end, width=1.8)
        sc.arrow(end, vadd(end, vmul(d, 36.0)), role="load", width=2.2, head=10)
        sc.circle(end, 5, fill="bg", width=1.6)
        sc.text(vadd(end, vmul(d, 50.0)), "hand", size=12, fill="load")
    if accel is not None:
        arrow_up_first = accel > 0
        sc.arrow(
            (-R - 30, la / 2 + (14 if arrow_up_first else -14)),
            (-R - 30, la / 2 + (-14 if arrow_up_first else 14)),
            role="signal",
            width=1.8,
            head=8,
        )
        sc.text((-R - 38, la / 2), "a", size=12.5, fill="signal", anchor="end")
        if not has_hand:
            sc.arrow(
                (R + 30, lb / 2 + (-14 if arrow_up_first else 14)),
                (R + 30, lb / 2 + (14 if arrow_up_first else -14)),
                role="signal",
                width=1.8,
                head=8,
            )
            sc.text((R + 38, lb / 2), "a", size=12.5, fill="signal", anchor="start")
    return sc


def _block(sc: Scene, top: Point, label: str) -> None:
    w = max(42.0, 9.0 * len(re.sub(r"[$]", "", label)) * 0.62 + 16)
    sc.rect(top[0] - w / 2, top[1], w, 34, fill="faint", width=1.8, rx=2)
    sc.text((top[0], top[1] + 17), label, size=11.5)
