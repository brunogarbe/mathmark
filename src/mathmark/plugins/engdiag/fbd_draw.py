"""Drawing for ``eng-fbd``: bodies, force arrows, couples, kinetic diagrams and beam cuts."""

from __future__ import annotations

import math
import re
from dataclasses import replace

from .envelope import EngDiagError, Header
from .fbd import (
    Body,
    Couple,
    Force,
    Lin,
    Model,
    build_model,
    cross,
    fmt,
    parse,
    solve,
    sub_label,
    wdir,
)
from .model import Diagram
from .scene import Point, Scene, lerp, polar, vadd, vlen, vmul, vperp, vsub, vunit

ARROW_MIN, ARROW_MAX, ARROW_UNKNOWN = 50.0, 106.0, 78.0
ROLE = {
    "applied": "load",
    "weight": "load",
    "reaction": "reaction",
    "tension": "reaction",
    "normal": "reaction",
    "friction": "reaction",
    "spring": "reaction",
}


class Frame:
    """World (metres, y up) to screen (pixels, y down), with the frame rotated by *rot* degrees."""

    def __init__(self, scale: float, rot: float) -> None:
        self.s, self.rot = scale, rot

    def dir(self, d: Point) -> Point:
        r = math.radians(self.rot)
        c, s = math.cos(r), math.sin(r)
        return (d[0] * c + d[1] * s, -(-d[0] * s + d[1] * c))

    def pt(self, p: Point) -> Point:
        d = self.dir(p)
        return (d[0] * self.s, d[1] * self.s)


def scale_for(body: Body) -> float:
    dim = max(body.w, body.h, 2 * body.r, body.length)
    if dim <= 0:
        return 100.0
    return max(10.0, min(2000.0, (260.0 if body.shape == "bar" else 170.0) / dim))


# --- one body with its loads ------------------------------------------------------------------


def draw_body(sc: Scene, body: Body, fr: Frame, outline: list[Point] | None = None) -> None:
    if body.shape == "point":
        sc.dot(fr.pt(body.centre), 6.5)
        return
    pts = [fr.pt(p) for p in (outline if outline is not None else body.outline())]
    if body.shape == "circle":
        sc.circle(fr.pt(body.centre), body.r * fr.s, fill="faint", width=2.0)
    else:
        sc.poly(pts, fill="faint", width=2.0)
    if body.shape == "bar" and len(body.name) == 2 and body.name.isalpha():
        for ch, ref in ((body.name[0], "start"), (body.name[1], "end")):
            p = body.point(ref)
            if p is not None:
                sc.text(vadd(fr.pt(p), (0, 20)), ch, size=12, fill="muted", bold=True)
    elif body.shape in ("rect", "circle"):
        sc.text(fr.pt(body.centre), body.name, size=13, fill="muted")


class LabelBook:
    """Keeps force labels from landing on top of each other."""

    def __init__(self) -> None:
        self.placed: list[Point] = []

    def place(self, p: Point, outward: Point) -> Point:
        q = p
        for _ in range(6):
            if all(abs(q[0] - o[0]) > 34 or abs(q[1] - o[1]) > 14 for o in self.placed):
                break
            q = vadd(q, (outward[0] * 4 + 2, outward[1] * 12 + 2 * (1 if outward[1] >= 0 else -1)))
        self.placed.append(q)
        return q


def _value_text(f: Force, v: float | None) -> str:
    name = sub_label(f.label)
    if v is None:
        return name
    return f"{name} = {fmt(v, f.unit)}"


def draw_force(
    sc: Scene,
    f: Force,
    value: float | None,
    fr: Frame,
    body: Body,
    fmax: float,
    book: LabelBook,
    role: str | None = None,
    hollow: bool = False,
    dashed: bool = False,
    text: str | None = None,
) -> tuple[Point, Point]:
    """Draw force *f*; returns the screen start and end of its arrow."""
    role = role or ROLE.get(f.kind, "load")
    p = fr.pt(f.point)
    d = fr.dir(f.direction)
    if f.spread is not None:
        return _draw_distributed(sc, f, value, fr, role, book)
    if value is not None and f.mag.terms and abs(value) <= 1e-9 * max(fmax, 1.0):
        # a solved component that came out zero: no arrow, only the label
        at = book.place(vadd(p, (0, -16)), (0.0, -1.0))
        sc.text(at, f"{sub_label(f.label)} = 0", size=12.5, fill=role)
        return p, p
    if value is not None and fmax > 0:
        length = ARROW_MIN + (ARROW_MAX - ARROW_MIN) * min(abs(value) / fmax, 1.0)
    else:
        length = ARROW_UNKNOWN
    to_centre = vsub(body.centre, f.point)
    push = (
        body.shape != "point"
        and vlen(to_centre) > 1e-9
        and (to_centre[0] * f.direction[0] + to_centre[1] * f.direction[1]) > 1e-9
    )
    if push:
        start, end = vsub(p, vmul(d, length)), p
        outward = vmul(d, -1.0)
        outer = start
    else:
        start, end = p, vadd(p, vmul(d, length))
        outward = d
        outer = end
    sc.arrow(
        start, end, role=role, width=2.2, head=10, hollow=hollow, dash="dash" if dashed else ""
    )
    label = text if text is not None else _value_text(f, value)
    at = book.place(vadd(outer, vmul(outward, 12)), outward)
    anchor = "start" if outward[0] > 0.35 else ("end" if outward[0] < -0.35 else "middle")
    dy = 0.0 if abs(outward[0]) > 0.35 else (8.0 if outward[1] > 0 else -8.0)
    sc.text((at[0], at[1] + dy), label, size=12.5, fill=role, anchor=anchor)
    if f.angle_text:
        _angle_mark(sc, p, d, f.angle_text, fr)
    return start, end


def _angle_mark(sc: Scene, origin: Point, d: Point, text: str, fr: Frame) -> None:
    ang = math.degrees(math.atan2(d[1], d[0]))
    if abs(ang) < 1 or abs(abs(ang) - 180) < 1:
        return
    ref = 0.0 if abs(ang) < 90 else 180.0
    r = 30.0
    sc.arc(origin, r, ref, ang, stroke="muted", width=1.2)
    mid = (ref + ang) / 2
    sc.text(polar(origin, r + 13, mid), text.replace("deg", "°"), size=11, fill="muted")


def _draw_distributed(
    sc: Scene, f: Force, value: float | None, fr: Frame, role: str, book: LabelBook
) -> tuple[Point, Point]:
    assert f.spread is not None
    a, b = fr.pt(f.spread[0]), fr.pt(f.spread[1])
    d = fr.dir(f.direction)
    n = max(4, min(10, int(vlen(vsub(b, a)) // 26)))
    rise = vmul(d, -34.0)  # the arrows start one arrow length "upstream"
    pts = [lerp(a, b, k / n) for k in range(n + 1)]
    for p in pts:
        sc.arrow(vadd(p, rise), p, role=role, width=1.6, head=7)
    sc.line(vadd(a, rise), vadd(b, rise), stroke=role, width=1.6)
    mid = vadd(lerp(a, b, 0.5), vmul(rise, 1.35))
    sc.text(mid, sub_label(f.label), size=12.5, fill=role)
    return vadd(a, rise), a


def draw_couple(
    sc: Scene, c: Couple, centre: Point, radius: float, value: float | None, fr: Frame
) -> None:
    coeff = c.value.const if c.value.known else next(iter(c.value.terms.values()))
    ccw = coeff >= 0
    r = radius
    start, sweep = (30.0, -250.0) if ccw else (150.0, 250.0)
    sc.arc(
        centre, r, start, start + sweep, stroke="load" if c.value.known else "reaction", width=2.2
    )
    end = start + sweep
    th = math.radians(end)
    s = 1.0 if sweep > 0 else -1.0
    tangent = vunit((-math.sin(th) * s, math.cos(th) * s))
    tip = polar(centre, r, end)
    role = "load" if c.value.known else "reaction"
    sc.arrow(vsub(tip, vmul(tangent, 8)), vadd(tip, vmul(tangent, 2)), role=role, width=2.2, head=9)
    text = (
        sub_label(c.label) if value is None else f"{sub_label(c.label)} = {fmt(abs(value), 'N·m')}"
    )
    sc.text((centre[0], centre[1] - r - 11), text, size=12.5, fill=role)


def triad(sc: Scene, rot: float) -> None:
    x0, y0, x1, y1 = sc.bbox()
    o = (x0 + 12, y1 + 44)
    sc.arrow(o, (o[0] + 36, o[1]), width=1.5, head=7)
    sc.arrow(o, (o[0], o[1] - 36), width=1.5, head=7)
    prime = "'" if abs(rot) > 1e-9 else ""
    sc.text((o[0] + 44, o[1]), f"x{prime}", size=12, anchor="start")
    sc.text((o[0], o[1] - 46), f"y{prime}", size=12)
    if abs(rot) > 1e-9:
        sc.text(
            (o[0] + 62, o[1] + 14), f"incline {rot:.4g}°", size=11, fill="muted", anchor="start"
        )


# --- panels -----------------------------------------------------------------------------------


def values_of(m: Model, sol: dict[int, float]) -> list[float | None]:
    return [f.mag.value(sol) for f in m.forces]


def fbd_panel(m: Model, sol: dict[int, float], fr: Frame, context: bool = False) -> Scene:
    sc = Scene()
    body = m.body
    if context:
        _draw_context(sc, m, fr)
    draw_body(sc, body, fr)
    vals = values_of(m, sol)
    shown = [
        abs(v) for v, f in zip(vals, m.forces, strict=False) if v is not None and f.spread is None
    ]
    fmax = max(shown, default=0.0)
    book = LabelBook()
    spans = {id(f): v for f, v in zip(m.forces, vals, strict=False)}
    shift = _normal_offset(m, sol)
    for f, v in zip(m.forces, vals, strict=False):
        if f.kind == "normal" and shift:
            f = replace(f, point=vadd(f.point, shift))  # N acts where the moment equation puts it
        draw_force(sc, f, v, fr, body, fmax, book)
    for c in m.couples:
        centre = fr.pt(c.point) if c.point is not None else fr.pt(body.centre)
        radius = (
            (max(body.w, body.h, 2 * body.r, body.length * 0.3) * fr.s / 2 + 24)
            if c.point is None
            else 26
        )
        draw_couple(sc, c, centre, max(radius, 34.0), c.value.value(sol), fr)
    for name in m.spec.components:
        f = next((x for x in m.forces if x.label == name), None)
        if f is None:
            raise EngDiagError(f"`components {name}`: there is no force called `{name}`")
        _draw_components(sc, f, spans[id(f)], fr, fmax)
    return sc


def _normal_offset(m: Model, sol: dict[int, float]) -> Point | None:
    """How far along the surface the normal force acts from the base centre (rigid bodies)."""
    cm, nv = m.contact_moment, m.normal_var
    if cm is None or nv is None or cm not in sol or nv not in sol or abs(sol[nv]) < 1e-9:
        return None
    a = math.radians(m.surface_angle)
    return vmul((math.cos(a), math.sin(a)), sol[cm] / sol[nv])


def _draw_components(sc: Scene, f: Force, value: float | None, fr: Frame, fmax: float) -> None:
    length = ARROW_MIN + (ARROW_MAX - ARROW_MIN) * (
        min(abs(value) / fmax, 1.0) if value is not None and fmax else 0.5
    )
    d = fr.dir(f.direction)
    p = fr.pt(f.point)
    prime = "'" if abs(fr.rot) > 1e-9 else ""
    for axis, name in (((1.0, 0.0), f"x{prime}"), ((0.0, 1.0), f"y{prime}")):
        part = d[0] * axis[0] + d[1] * axis[1]
        if abs(part) < 1e-6:
            continue
        end = vadd(p, vmul(axis, part * length))
        sc.arrow(p, end, role="muted", width=1.4, head=7, dash="dash")
        at = vadd(end, vmul(axis, 12 * (1 if part > 0 else -1))) if axis[0] else vadd(end, (14, 0))
        sc.text(at, sub_label(f"{f.label}_{name}"), size=11, fill="muted")


def _draw_context(sc: Scene, m: Model, fr: Frame) -> None:
    s = m.spec.surface
    if s:
        c = fr.pt(next((f.point for f in m.forces if f.kind == "normal"), m.body.centre))
        t = vunit(
            fr.dir(
                (math.cos(math.radians(m.surface_angle)), math.sin(math.radians(m.surface_angle)))
            )
        )
        a, b = vadd(c, vmul(t, -140)), vadd(c, vmul(t, 140))
        sc.line(a, b, stroke="muted", width=1.6)
        for k in range(15):
            q = lerp(a, b, k / 14)
            sc.line(q, vadd(vadd(q, vmul(vperp(t), -9)), vmul(t, -6)), stroke="faint", width=1.2)
    for f in m.forces:
        if f.kind == "reaction":
            p = fr.pt(f.point)
            sc.poly(
                [p, (p[0] - 9, p[1] + 16), (p[0] + 9, p[1] + 16)],
                stroke="muted",
                width=1.2,
                fill="bg",
            )
            break


def kinetic_panel(m: Model, sol: dict[int, float], fr: Frame) -> Scene:
    sc = Scene()
    body = m.body
    draw_body(sc, body, fr)
    centre = body.centre
    if m.symbolic_accel:
        normal_dir = _normal_direction(m)
        for kind, d, text, _ in m.accel_parts:
            expr = _expression_label(text.partition("|")[0])
            if kind == "tangential" and normal_dir is not None:
                direction = vperp(normal_dir)
                if direction[1] > 0:  # toward the lowest point
                    direction = vmul(direction, -1.0)
                _kinetic_arrow(sc, centre, direction, expr, fr)
            elif kind == "normal" and normal_dir is not None:
                _kinetic_arrow(sc, centre, normal_dir, expr, fr)
            elif kind == "a":
                _kinetic_arrow(sc, centre, d, expr, fr)
        return sc
    ax, ay = m.accel[0].value(sol), m.accel[1].value(sol)
    if ax is not None and ay is not None and body.mass is not None:
        mag = math.hypot(ax, ay) * body.mass
        if mag > 1e-9:
            _kinetic_arrow(sc, centre, vunit((ax, ay)), f"m a = {fmt(mag)}", fr)
        else:
            sc.text(vadd(fr.pt(centre), (0, -22)), "m a = 0", size=12.5, fill="signal")
        return sc
    for _, d, _, _ in m.accel_parts:
        if vlen(d) > 0:
            _kinetic_arrow(sc, centre, d, "m a", fr)
    return sc


def _expression_label(expr: str) -> str:
    """``L*theta_dd`` -> the math label ``m L θ̈``."""
    names = {"theta_dd": r"\ddot{\theta}", "theta_d": r"\dot{\theta}", "theta": r"\theta"}
    text = re.sub(r"theta_dd|theta_d|theta", lambda m: names[m.group(0)], expr).replace("*", r"\,")
    return f"$m\\,{text}$"


def _normal_direction(m: Model) -> Point | None:
    for _, _, text, _ in m.accel_parts:
        _, _, toward = text.partition("|")
        if toward and toward in m.points:
            return vunit(vsub(m.points[toward], m.body.centre))
    t = next((f for f in m.forces if f.kind == "tension"), None)
    return t.direction if t else None


def _kinetic_arrow(sc: Scene, centre: Point, d: Point, text: str, fr: Frame) -> None:
    p = fr.pt(centre)
    sd = fr.dir(d)
    end = vadd(p, vmul(sd, 74))
    sc.arrow(p, end, role="signal", width=2.2, head=10, hollow=True)
    anchor = "start" if sd[0] > 0.35 else ("end" if sd[0] < -0.35 else "middle")
    sc.text(
        vadd(end, vmul(sd, 12))
        if abs(sd[0]) > 0.35
        else vadd(end, (0, 12 * (1 if sd[1] > 0 else -1))),
        text,
        size=12.5,
        fill="signal",
        anchor=anchor,
    )


# --- beams: cutting for internal forces ----------------------------------------------------------


def cut_panels(
    m: Model, sol: dict[int, float], fr: Frame, position: float, lines: list[str]
) -> list[tuple[str, Scene]]:
    body = m.body
    if body.shape != "bar":
        raise EngDiagError("`cut` needs a `deformable bar` (or a rigid bar) body")
    t = wdir(body.angle)
    n = (-t[1], t[0])  # the bar's normal, counter-clockwise from its axis
    origin = body.origin
    cut_pt = vadd(origin, vmul(t, position))
    vals = values_of(m, sol)
    left: list[tuple[Force, float | None]] = []
    right: list[tuple[Force, float | None]] = []
    for f, v in zip(m.forces, vals, strict=False):
        s = (f.point[0] - origin[0]) * t[0] + (f.point[1] - origin[1]) * t[1]
        if f.spread is not None:
            a = (f.spread[0][0] - origin[0]) * t[0] + (f.spread[0][1] - origin[1]) * t[1]
            b = (f.spread[1][0] - origin[0]) * t[0] + (f.spread[1][1] - origin[1]) * t[1]
            frac = max(0.0, min(1.0, (position - a) / (b - a))) if b > a else 0.0
            for share, lo, hi in ((frac, 0.0, frac), (1 - frac, frac, 1.0)):
                if share <= 1e-12 or v is None:
                    continue
                pa, pb = lerp(f.spread[0], f.spread[1], lo), lerp(f.spread[0], f.spread[1], hi)
                part = Force(
                    f.label,
                    f.kind,
                    lerp(pa, pb, 0.5),
                    f.direction,
                    Lin(f.mag.const * share),
                    spread=(pa, pb),
                )
                (left if lo == 0.0 else right).append((part, part.mag.const))
        elif s <= position + 1e-9:
            left.append((f, v))
        else:
            right.append((f, v))
    if any(v is None for _, v in left + right):
        raise EngDiagError(
            "the internal forces need every external load and reaction to be known: "
            "add `solve: true` and enough supports"
        )
    fx = sum(v * f.direction[0] for f, v in left)  # type: ignore[operator]
    fy = sum(v * f.direction[1] for f, v in left)  # type: ignore[operator]
    mom = sum(v * cross(vsub(f.point, cut_pt), f.direction) for f, v in left)  # type: ignore[operator]
    for c in m.couples:
        cv = c.value.value(sol)
        if (
            cv is not None
            and c.point is not None
            and (c.point[0] - origin[0]) * t[0] + (c.point[1] - origin[1]) * t[1] <= position + 1e-9
        ):
            mom += cv
    internal = (-fx, -fy)  # what the right piece does to the left piece
    big_n = internal[0] * t[0] + internal[1] * t[1]
    big_v = internal[0] * n[0] + internal[1] * n[1]
    big_m = -mom
    lines.append(
        f"at x = {position:.4g} m:  N = {fmt(big_n)},  V = {fmt(big_v)},  M = {fmt(big_m, 'N·m')}"
    )
    out: list[tuple[str, Scene]] = []
    for title, side, sign in (("left piece", left, 1.0), ("right piece", right, -1.0)):
        sc = Scene()
        lo, hi = (0.0, position) if sign > 0 else (position, body.length)
        piece = Body(
            body.name,
            "deformable",
            "bar",
            length=hi - lo,
            angle=body.angle,
            origin=vadd(origin, vmul(t, lo)),
        )
        draw_body(sc, piece, fr)
        book = LabelBook()
        known = [abs(v) for _, v in side if v is not None]
        fmax = max(known + [abs(big_n), abs(big_v)], default=1.0)
        for f, v in side:
            draw_force(sc, f, v, fr, piece, fmax, book)
        face = vadd(origin, vmul(t, position))
        for label, vec, val in (("N", t, big_n), ("V", n, big_v)):
            # on the left piece the right piece pulls along +vec for a positive value; the right
            # piece feels the opposite (Newton's third law)
            direction = vmul(vec, (1.0 if val >= 0 else -1.0) * sign)
            f = Force(label, "reaction", face, direction, Lin(abs(val)))
            draw_force(sc, f, abs(val), fr, piece, fmax, book, text=f"{label} = {fmt(val)}")
        mval = big_m * sign
        mc = Couple("M", Lin(1.0 if mval >= 0 else -1.0), face)
        draw_couple(sc, mc, fr.pt(face), 30.0, abs(big_m), fr)
        out.append((title, sc))
    return out


# --- assembling -------------------------------------------------------------------------------


def compose(panels: list[tuple[str, Scene]], joiner: str = "") -> Scene:
    out = Scene()
    x = 0.0
    for k, (title, panel) in enumerate(panels):
        x0, y0, x1, y1 = panel.bbox()
        out.extend(panel, x - x0, 0.0)
        out.text((x + (x1 - x0) / 2, y0 - 26), title, size=11.5, fill="muted", bold=True)
        x += (x1 - x0) + 70
        if joiner and k < len(panels) - 1:
            out.text((x - 35, (y0 + y1) / 2), joiner, size=26)
    return out


def build(header: Header, body: str) -> Diagram:
    spec = parse(body)
    if spec.pulleys:
        from .fbd_rope import build as build_rope

        return build_rope(header, spec)
    m = build_model(spec, header)
    diagram = Diagram(Scene())
    dynamic = m.dynamic
    views = list(header.show) or (["fbd", "kinetic"] if dynamic else ["fbd"])
    allowed = {"fbd", "kinetic", "context", "system", m.body.name.lower()}
    for v in views:
        if v not in allowed:
            raise EngDiagError(
                f"unknown view `{v}` in `show` (this block offers: fbd, kinetic, context)"
            )
    sol: dict[int, float] = {}
    status = ""
    if header.solve:
        sol, status = solve(m)
    fr = Frame(scale_for(m.body), m.frame_deg)
    panels: list[tuple[str, Scene]] = []
    lines: list[str] = []
    joiner = ""
    show_context = "context" in views
    if (
        "fbd" in views
        or "system" in views
        or m.body.name.lower() in views
        or not (set(views) - {"context"})
    ):
        p = fbd_panel(m, sol, fr, context=show_context)
        triad(p, m.frame_deg)
        panels.append(("free-body diagram", p))
    if "kinetic" in views:
        if not dynamic:
            raise EngDiagError("`show: [kinetic]` needs `analysis: dynamic`")
        k = kinetic_panel(m, sol, fr)
        panels.append(("kinetic diagram", k))
        joiner = "="
    for _, rest, line in spec.cuts:
        if m.body.model != "deformable" and m.body.shape != "bar":
            raise EngDiagError("`cut` needs a bar or beam body", line)
        try:
            at_i = rest.index("at")
            pos_text = rest[at_i + 1]
        except (ValueError, IndexError):
            raise EngDiagError("write `cut at 4m show N, V, M`", line) from None
        from .units import quantity

        position = quantity(pos_text, "length").value
        if not 0 < position < m.body.length:
            raise EngDiagError("the cut must lie inside the beam", line)
        if not header.solve:
            raise EngDiagError("`cut` needs `solve: true` to find the internal forces", line)
        panels += cut_panels(m, sol, fr, position, lines)
    scene = compose(panels, joiner if len(panels) == 2 and joiner else "")
    diagram.scene = scene
    _report(m, sol, status, lines, diagram)
    if lines:
        x0, y0, x1, y1 = scene.bbox()
        y = y1 + 26
        for text in lines:
            scene.text(((x0 + x1) / 2, y), text, size=12.5)
            y += 19
    scene.title = header.label or "Free-body diagram"
    diagram.summary = (
        [f"body {m.body.name}: {m.body.model}"]
        + [
            f"{f.label}: {f.kind}"
            + ("" if (v := f.mag.value(sol)) is None else f" = {fmt(v, f.unit)}")
            for f in m.forces
        ]
        + lines
    )
    scene.desc = "; ".join(diagram.summary[:12])
    diagram.notes += m.notes
    return diagram


def _report(
    m: Model, sol: dict[int, float], status: str, lines: list[str], diagram: Diagram
) -> None:
    if not status:
        return
    out: list[str] = []
    results: dict[str, float] = {}
    for i, label in enumerate(m.unknowns):
        if i in sol:
            if label == "v²":
                v2 = sol[i]
                if v2 >= 0:
                    out.append(f"v = {fmt(math.sqrt(v2), 'm/s')}")
                    results["v"] = math.sqrt(v2)
                else:
                    out.append(f"v² = {v2:.4g}: no real speed balances these forces")
                continue
            if label == "M_N":
                continue
            out.append(f"{sub_label(label)} = {fmt(sol[i], m.unit_of[i])}")
            results[label] = sol[i]
    diagram.results.update(results)
    if (
        m.contact_moment is not None
        and m.contact_moment in sol
        and m.normal_var in sol
        and abs(sol[m.normal_var]) > 1e-9
    ):
        d = sol[m.contact_moment] / sol[m.normal_var]
        half = m.body.w / 2 if m.body.shape == "rect" else m.body.r
        out.append(
            f"N acts {abs(d):.3g} m from the centre of the base"
            + ("" if abs(d) <= half + 1e-9 else ": it would tip")
        )
    if m.normal_var is not None and m.normal_var in sol and sol[m.normal_var] < -1e-9:
        out.append("N < 0: the body would lift off the surface")
    fr_info = m.friction
    if (
        fr_info
        and fr_info["state"] == "static"
        and "var" in fr_info
        and fr_info["var"] in sol
        and m.normal_var in sol
        and fr_info["mu_s"] is not None
    ):
        f_val, n_val = abs(sol[fr_info["var"]]), sol[m.normal_var]  # type: ignore[index]
        limit = fr_info["mu_s"] * n_val  # type: ignore[operator]
        out.append(
            f"F = {fmt(f_val)} {'≤' if f_val <= limit + 1e-9 else '>'} μs·N = {fmt(limit)}: "
            + ("no slip" if f_val <= limit + 1e-9 else "it slips")
        )
    out.append(status)
    lines.extend(out)
    diagram.results["status"] = status
