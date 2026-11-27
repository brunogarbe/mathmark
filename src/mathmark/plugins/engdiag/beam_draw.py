"""Drawing for ``eng-beam``: the structure with its loads and reactions, and the V, M, N, deflection
diagrams (on axes under a beam, on the members of a frame)."""

from __future__ import annotations

import math

from . import textfmt
from .beam import (
    PANEL_W,
    Model,
    Result,
    analyse,
    build_model,
    parse,
)
from .envelope import EngDiagError, Header
from .fbd import fmt
from .model import Diagram
from .scene import Point, Scene, lerp, polar, vadd, vlen, vmul, vperp, vsub, vunit

ARROW = 52.0
VIEW_DEFAULT = ["diagram"]


# --- symbols ----------------------------------------------------------------------------------


def draw_support(sc: Scene, kind: str, p: Point, towards: Point) -> None:
    """A support at *p*; *towards* is the screen direction from the support into the structure."""
    back = vmul(towards, -1.0)
    side = vperp(towards)
    if kind == "fixed":
        a, b = vadd(p, vmul(side, 20)), vsub(p, vmul(side, 20))
        sc.line(a, b, width=3.0)
        for k in range(6):
            q = lerp(a, b, k / 5)
            sc.line(q, vadd(vadd(q, vmul(back, 9)), vmul(side, -6)), stroke="muted", width=1.2)
        return
    apex, base = p, vadd(p, vmul(back, 17))
    tri = [apex, vadd(base, vmul(side, 11)), vsub(base, vmul(side, 11))]
    sc.poly(tri, fill="bg", width=1.8)
    ground = base
    if kind == "roller":
        ground = vadd(base, vmul(back, 5))
        for sgn in (-5, 5):
            sc.circle(
                vadd(vadd(base, vmul(back, 2.5)), vmul(side, sgn * 1.6)), 2.5, fill="bg", width=1.4
            )
    a, b = vadd(ground, vmul(side, 20)), vsub(ground, vmul(side, 20))
    sc.line(a, b, width=2.0)
    for k in range(6):
        q = lerp(a, b, k / 5)
        sc.line(q, vadd(vadd(q, vmul(back, 7)), vmul(side, -5)), stroke="muted", width=1.1)


def _arc_arrow(
    sc: Scene, c: Point, r: float, ccw: bool, role: str, label: str, above: bool = True
) -> None:
    lo, hi = (-215.0, 35.0) if above else (-35.0, 215.0)
    start, end = (hi, lo) if ccw else (lo, hi)
    sc.arc(c, r, start, end, stroke=role, width=2.0)
    th = math.radians(end)
    s = 1.0 if end > start else -1.0
    tangent = vunit((-math.sin(th) * s, math.cos(th) * s))
    tip = polar(c, r, end)
    sc.arrow(vsub(tip, vmul(tangent, 8)), vadd(tip, vmul(tangent, 3)), role=role, width=2.0, head=9)
    sc.text((c[0], c[1] - r - 11 if above else c[1] + r + 12), label, size=12, fill=role)


def _arrow(
    sc: Scene, tail: Point, head: Point, role: str, label: str, anchor: str = "middle"
) -> None:
    sc.arrow(tail, head, role=role, width=2.2, head=10)
    d = vunit(vsub(tail, head))
    sc.text(vadd(tail, vmul(d, 12)), label, size=12, fill=role, anchor=anchor)


def _force_text(name: str, value: float, unit: str = "N") -> str:
    return f"{name} = {fmt(value, unit)}"


def reaction_lines(model: Model, result: Result) -> list[tuple[str, float, str, int]]:
    """``(label, value, unit, node)`` for every non-zero support reaction."""
    biggest = max((abs(v) for r in result.reactions.values() for v in r[:2]), default=1.0) or 1.0
    out = []
    for i in sorted(result.reactions):
        fx, fy, mz = result.reactions[i]
        name = model.names[i]
        for label, value, unit in (
            (f"{name}_x", fx, "N"),
            (f"{name}_y", fy, "N"),
            (f"M_{name}", mz, "N·m"),
        ):
            if abs(value) > max(1e-9 * biggest, 1e-9):
                out.append((label, value, unit, i))
    return out


# --- a beam -----------------------------------------------------------------------------------


def beam_diagram(model: Model, result: Result | None, sx: float) -> Scene:
    spec = model.spec
    sc = Scene()
    L = spec.length
    X = lambda x: x * sx  # noqa: E731
    sc.rect(0, -6, X(L), 12, fill="faint", width=2.0)
    ticks = {0.0, L}
    for i, kind in model.kinds.items():
        x = model.xy[i][0]
        ticks.add(x)
        towards = (
            (1.0, 0.0)
            if (kind == "fixed" and i == 0)
            else (-1.0, 0.0)
            if kind == "fixed"
            else (0.0, -1.0)
        )
        p = (X(x), 0.0) if kind == "fixed" else (X(x), 6.0)
        draw_support(sc, kind, p, towards)
        sc.text((X(x) - 14, 58), model.names[i], size=12, fill="muted", bold=True, anchor="end")
    for x, fx, fy, _ in [(float(r), a, b, ln) for r, a, b, ln in spec.forces]:
        ticks.add(x)
        if fy:
            down = fy < 0
            tail, head = (
                ((X(x), -ARROW - 10), (X(x), -8)) if down else ((X(x), ARROW + 10), (X(x), 8))
            )
            _arrow(sc, tail, head, "load", fmt(abs(fy)))
        if fx:
            sc.arrow(
                (X(x), -16), (X(x) + (44 if fx > 0 else -44), -16), role="load", width=2.2, head=10
            )
            sc.text(
                (X(x) + (50 if fx > 0 else -50), -16),
                fmt(abs(fx)),
                size=12,
                fill="load",
                anchor="start" if fx > 0 else "end",
            )
    for w1, w2, (a, b), _ in spec.udls:  # type: ignore[misc]
        ticks.update((a, b))
        wmax = max(abs(w1), abs(w2))
        n = max(4, min(14, int((b - a) * sx // 28)))
        down = (w1 + w2) < 0
        sign = -1.0 if down else 1.0
        tops = []
        for k in range(n + 1):
            x = a + (b - a) * k / n
            w = w1 + (w2 - w1) * k / n
            length = 14 + 34 * abs(w) / wmax
            tail, head = (X(x), sign * (8 + length)), (X(x), sign * 8)
            sc.arrow(tail, head, role="load", width=1.6, head=7)
            tops.append(tail)
        sc.line(*tops, stroke="load", width=1.8)
        mid = lerp(tops[0], tops[-1], 0.5)
        label = (
            fmt(abs(w1), "N/m") if w1 == w2 else f"{fmt(abs(w1), 'N/m')} → {fmt(abs(w2), 'N/m')}"
        )
        sc.text((mid[0], mid[1] + sign * 13), label, size=12, fill="load")
    for ref, m, _ in spec.moments:
        x = float(ref)
        ticks.add(x)
        _arc_arrow(sc, (X(x), 28), 17, m > 0, "load", fmt(abs(m), "N·m"), above=False)
    if result is not None:
        for label, value, unit, i in reaction_lines(model, result):
            x = X(model.xy[i][0])
            if unit == "N·m":
                _arc_arrow(
                    sc,
                    (x, 0),
                    24,
                    value > 0,
                    "reaction",
                    _force_text(label, abs(value), unit),
                    above=False,
                )
            elif label.endswith("_x"):
                tail, head = (
                    ((x - 58, -2), (x - 4, -2)) if value > 0 else ((x + 58, -2), (x + 4, -2))
                )
                _arrow(sc, tail, head, "reaction", _force_text(label, abs(value)))
            else:
                up = value > 0
                tail, head = ((x, 100), (x, 40)) if up else ((x, 40), (x, 100))
                sc.arrow(tail, head, role="reaction", width=2.2, head=10)
                sc.text(
                    (x + 8, 108 if up else 30),
                    _force_text(label, abs(value)),
                    size=12,
                    fill="reaction",
                    anchor="start",
                )
    xs = sorted(ticks)
    y = 128.0 if result is not None else 78.0
    sc.line((X(xs[0]), y), (X(xs[-1]), y), stroke="muted", width=1.0)
    for x in xs:
        sc.line((X(x), y - 5), (X(x), y + 5), stroke="muted", width=1.2)
    for a, b in zip(xs, xs[1:], strict=False):
        sc.text((X((a + b) / 2), y + 14), f"{b - a:.4g} m", size=11, fill="muted")
    return sc


def _runs(model: Model, result: Result, key: str) -> list[list[tuple[float, float]]]:
    parent = model.spec.beam_name
    return [[(p["s"], p[key]) for p in chunk["pts"]] for chunk in result.samples[parent]]  # type: ignore[index]


def _fill(
    sc: Scene, pts: list[tuple[float, float]], X, y0: float, k: float, pos: str, neg: str
) -> None:
    run: list[tuple[float, float]] = []
    sign = 0

    def flush() -> None:
        if len(run) >= 2 and sign:
            poly = [(X(run[0][0]), y0), *[(X(x), y0 - v * k) for x, v in run], (X(run[-1][0]), y0)]
            sc.poly(poly, stroke=None, fill=pos if sign > 0 else neg, opacity=0.28)

    for (x0, v0), (x1, v1) in zip(pts, pts[1:], strict=False):
        if not run:
            run = [(x0, v0)]
            sign = 1 if v0 > 0 else -1 if v0 < 0 else 0
        s1 = 1 if v1 > 0 else -1 if v1 < 0 else 0
        if sign == 0:
            sign = s1
        if s1 and sign and s1 != sign:  # crosses zero between the two samples
            xc = x0 + (x1 - x0) * v0 / (v0 - v1) if v0 != v1 else x0
            run.append((xc, 0.0))
            flush()
            run, sign = [(xc, 0.0), (x1, v1)], s1
        else:
            run.append((x1, v1))
    flush()


def _label_values(
    sc: Scene, runs: list[list[tuple[float, float]]], X, y0: float, k: float, unit: str, role: str
) -> None:
    peak = max((abs(v) for run in runs for _, v in run), default=0.0)
    if peak < 1e-12:
        return
    cand: list[tuple[float, float, str]] = []  # x, value, anchor
    previous: tuple[float, float] | None = None
    for run in runs:
        for idx, (x, v) in enumerate(run):
            continuous = (
                idx == 0
                and previous is not None
                and abs(previous[0] - x) < 1e-9
                and abs(previous[1] - v) < 1e-9 * peak
            )
            if idx in (0, len(run) - 1) and abs(v) > 1e-9 * peak and not continuous:
                cand.append((x, v, "start" if idx == 0 else "end"))
        previous = run[-1]
        for (_, v0), (x1, v1), (_, v2) in zip(run, run[1:], run[2:], strict=False):
            if (v1 - v0) * (v2 - v1) < 0 and abs(v1) > 1e-9 * peak:  # an interior extremum
                cand.append((x1, v1, "middle"))
    placed: list[tuple[float, float, float]] = []
    for x, v, anchor in sorted(cand, key=lambda c: -abs(c[1])):
        text = fmt(v, unit)
        width = textfmt.text_width(text, 11)
        px = X(x) + (4 if anchor == "start" else -4 if anchor == "end" else 0)
        py = y0 - v * k + (-9 if v > 0 else 12)
        left = px - (0 if anchor == "start" else width if anchor == "end" else width / 2)
        if any(abs(py - qy) < 12 and left < qr and left + width > ql for ql, qr, qy in placed):
            continue
        placed.append((left, left + width, py))
        sc.text((px, py), text, size=11, fill=role, anchor=anchor)


def graph_panel(
    model: Model,
    result: Result,
    key: str,
    title: str,
    unit: str,
    role: str,
    sx: float,
    scale_to: float = 52.0,
) -> Scene:
    sc = Scene()
    L = model.spec.length
    runs = _runs(model, result, key)
    peak = max((abs(v) for run in runs for _, v in run), default=0.0) or 1.0
    k = scale_to / peak
    X = lambda x: x * sx  # noqa: E731
    sc.text((0, -scale_to - 22), title, size=12, bold=True, anchor="start")
    sc.line((X(0), 0), (X(L), 0), stroke="muted", width=1.2)
    for run in runs:
        _fill(sc, run, X, 0.0, k, role, "load" if role != "load" else "accent")
        sc.line(*[(X(x), -v * k) for x, v in run], stroke=role, width=1.9)
    # vertical joins at jumps
    for a, b in zip(runs, runs[1:], strict=False):
        if abs(a[-1][1] - b[0][1]) > 1e-9 * peak:
            sc.line(
                (X(a[-1][0]), -a[-1][1] * k), (X(b[0][0]), -b[0][1] * k), stroke=role, width=1.9
            )
    _label_values(sc, runs, X, 0.0, k, unit, role)
    return sc


def deflection_panel(model: Model, result: Result, sx: float) -> tuple[Scene, dict[str, float]]:
    sc = Scene()
    L = model.spec.length
    runs = _runs(model, result, "v")
    flat = [pt for run in runs for pt in run]
    peak = max(abs(v) for _, v in flat) or 1e-12
    k = 52.0 / peak
    X = lambda x: x * sx  # noqa: E731
    sc.text((0, -76), "Deflection v (mm, up is positive)", size=12, bold=True, anchor="start")
    sc.line((X(0), 0), (X(L), 0), stroke="muted", width=1.2, dash="dash")
    sc.line(*[(X(x), -v * k) for x, v in flat], stroke="ray", width=2.2)
    for i in model.kinds:
        sc.dot((X(model.xy[i][0]), 0), 3.0)
    x_peak, v_peak = max(flat, key=lambda p: abs(p[1]))
    sc.text(
        (X(x_peak), -v_peak * k + (14 if v_peak < 0 else -10)),
        f"{v_peak * 1000:.3g} mm",
        size=11,
        fill="ray",
    )
    return sc, {"max_deflection_mm": v_peak * 1000, "at_x_m": x_peak}


# --- a frame or a truss ------------------------------------------------------------------------


class Frame:
    def __init__(self, model: Model) -> None:
        xs = [p[0] for p in model.xy]
        ys = [p[1] for p in model.xy]
        w, h = max(xs) - min(xs), max(ys) - min(ys)
        self.s = min(480.0 / w if w > 1e-9 else 1e9, 320.0 / h if h > 1e-9 else 1e9, 120.0)
        self.s = max(self.s, 8.0)
        self.x0, self.y0 = min(xs), min(ys)
        self.w, self.h = w, h

    def pt(self, p: Point) -> Point:
        return ((p[0] - self.x0) * self.s, -(p[1] - self.y0) * self.s)

    def dir(self, d: Point) -> Point:
        return (d[0], -d[1])


def _node_towards(model: Model, i: int, fr: Frame) -> Point:
    here = fr.pt(model.xy[i])
    out = (0.0, 0.0)
    for el in model.elements:
        other = el.j if el.i == i else el.i if el.j == i else None
        if other is not None:
            out = vadd(out, vunit(vsub(fr.pt(model.xy[other]), here)))
    return vunit(out) if vlen(out) > 1e-9 else (0.0, -1.0)


def frame_diagram(
    model: Model, result: Result | None, fr: Frame, structure_only: bool = False
) -> Scene:
    sc = Scene()
    truss = model.elements[0].truss
    for el in model.elements:
        a, b = fr.pt(model.xy[el.i]), fr.pt(model.xy[el.j])
        sc.line(a, b, width=3.0 if truss else 4.6, stroke="muted" if structure_only else "fg")
    if truss:
        for i in range(len(model.names)):
            if any(i in (e.i, e.j) for e in model.elements):
                sc.circle(fr.pt(model.xy[i]), 4.2, fill="bg", width=1.6)
    for i, kind in model.kinds.items():
        draw_support(sc, kind, fr.pt(model.xy[i]), _node_towards(model, i, fr))
    spec = model.spec
    for i, name in enumerate(model.names):
        if "." not in name and not structure_only:
            where = fr.pt(model.xy[i])
            away = vmul(_node_towards(model, i, fr), -1.0) if i not in model.kinds else (-0.7, -0.7)
            sc.text(vadd(where, vmul(away, 16)), name, size=12, fill="muted", bold=True)
    if structure_only:
        return sc
    for i, (fx, fy, mz) in enumerate(model.forces):
        p = fr.pt(model.xy[i])
        if fx or fy:
            d = vunit(fr.dir((fx, fy)))
            _arrow(
                sc,
                vsub(p, vmul(d, ARROW + 4)),
                vsub(p, vmul(d, 5)),
                "load",
                fmt(math.hypot(fx, fy)),
            )
        if mz:
            _arc_arrow(sc, p, 22, mz > 0, "load", fmt(abs(mz), "N·m"))
    for w1, w2, ref, _ in spec.udls:
        idx = [k for k, e in enumerate(model.elements) if e.parent == ref]
        a = fr.pt(model.xy[model.elements[idx[0]].i])
        b = fr.pt(model.xy[model.elements[idx[-1]].j])
        n = max(4, min(12, int(vlen(vsub(b, a)) // 26)))
        down = fr.dir((0.0, 1.0 if (w1 + w2) > 0 else -1.0))
        tops = []
        for k in range(n + 1):
            p = lerp(a, b, k / n)
            tail = vsub(p, vmul(down, 40))
            sc.arrow(tail, vsub(p, vmul(down, 6)), role="load", width=1.6, head=7)
            tops.append(tail)
        sc.line(*tops, stroke="load", width=1.8)
        mid = lerp(tops[0], tops[-1], 0.5)
        sc.text(vsub(mid, vmul(down, 12)), fmt(abs(w1), "N/m"), size=12, fill="load")
    if result is not None:
        for label, value, unit, i in reaction_lines(model, result):
            p = fr.pt(model.xy[i])
            if unit == "N·m":
                _arc_arrow(
                    sc,
                    p,
                    26,
                    value > 0,
                    "reaction",
                    _force_text(label, abs(value), unit),
                    above=False,
                )
                continue
            horizontal = label.endswith("_x")
            direction = vunit(fr.dir((value, 0.0) if horizontal else (0.0, value)))
            at = vadd(p, (0.0, -20.0) if horizontal else (26.0, 0.0))  # clear of the support symbol
            _arrow(
                sc,
                vsub(at, vmul(direction, ARROW + 6)),
                vsub(at, vmul(direction, 6)),
                "reaction",
                _force_text(label, abs(value)),
            )
    return sc


def _member_runs(
    model: Model, result: Result, member: str, key: str, fr: Frame, k: float, side: float
) -> list[tuple[Point, Point, float]]:
    """``(base, offset, value)`` at every sample of *member*; offset is along its normal."""
    out = []
    for chunk in result.samples[member]:
        el = model.elements[chunk["index"]]  # type: ignore[index]
        e1 = (el.c, el.s)
        e2 = (-el.s, el.c)
        n_screen = fr.dir(e2)
        for p in chunk["pts"]:  # type: ignore[index]
            world = vadd(model.xy[el.i], vmul(e1, p["x"]))
            base = fr.pt(world)
            out.append((base, vadd(base, vmul(n_screen, side * p[key] * k)), p[key]))
    return out


def force_overlay(
    model: Model,
    result: Result,
    key: str,
    fr: Frame,
    title: str,
    unit: str,
    pos_role: str,
    neg_role: str,
    side: float,
) -> Scene:
    sc = frame_diagram(model, None, fr, structure_only=True)
    peak = (
        max(
            (abs(p[key]) for ch in sum(result.samples.values(), []) for p in ch["pts"]), default=0.0
        )
        or 1.0
    )  # type: ignore[index]
    k = 54.0 / peak
    labels: list[tuple[Point, float]] = []
    for member in result.samples:
        pts = _member_runs(model, result, member, key, fr, k, side)
        per = len(result.samples[member][0]["pts"])  # type: ignore[index]
        for c in range(len(result.samples[member])):
            chunk = pts[c * per : (c + 1) * per]
            for (b0, o0, v0), (b1, o1, v1) in zip(chunk, chunk[1:], strict=False):
                mean = (v0 + v1) / 2
                if abs(mean) > 1e-9 * peak:
                    sc.poly(
                        [b0, o0, o1, b1],
                        stroke=None,
                        fill=pos_role if mean > 0 else neg_role,
                        opacity=0.28,
                    )
            sc.line(*[o for _, o, _ in chunk], stroke=pos_role, width=1.9)
            sc.line(chunk[0][0], chunk[0][1], stroke=pos_role, width=1.2)
            sc.line(chunk[-1][0], chunk[-1][1], stroke=pos_role, width=1.2)
            for idx, (_, o, v) in enumerate(chunk):
                end = idx in (0, len(chunk) - 1)
                inner = (
                    0 < idx < len(chunk) - 1
                    and (chunk[idx][2] - chunk[idx - 1][2]) * (chunk[idx + 1][2] - chunk[idx][2])
                    < 0
                )
                if (end or inner) and abs(v) > 1e-9 * peak:
                    labels.append((o, v))
    placed: list[Point] = []
    for o, v in sorted(labels, key=lambda t: -abs(t[1])):
        if any(vlen(vsub(o, q)) < 26 for q in placed):
            continue
        placed.append(o)
        sc.text(vadd(o, (0, -8 if v >= 0 else 14)), fmt(v, unit), size=11, fill=pos_role)
    x0, y0, x1, y1 = sc.bbox()
    sc.text((x0, y0 - 18), title, size=12, bold=True, anchor="start")
    return sc


def truss_axial(model: Model, result: Result, fr: Frame) -> Scene:
    """Members coloured by tension (blue) or compression (red), labelled with the force."""
    sc = Scene()
    pts = [p for ch in sum(result.samples.values(), []) for p in ch["pts"]]
    peak = max((abs(p["N"]) for p in pts), default=0.0) or 1.0
    for chunks in result.samples.values():
        el = model.elements[chunks[0]["index"]]
        n = sum(p["N"] for p in chunks[0]["pts"]) / len(chunks[0]["pts"])
        a, b = fr.pt(model.xy[el.i]), fr.pt(model.xy[el.j])
        zero = abs(n) < 1e-6 * peak
        role = "muted" if zero else "accent" if n > 0 else "load"
        width = 2.0 if zero else 3.0 + 4.0 * abs(n) / peak
        sc.line(a, b, stroke=role, width=width, dash="dash" if zero else "")
        side = vperp(vunit(vsub(b, a)))
        text = "0" if zero else f"{fmt(abs(n))} {'T' if n > 0 else 'C'}"
        sc.text(vadd(lerp(a, b, 0.5), vmul(side, 13)), text, size=11.5, fill=role)
    for i in range(len(model.names)):
        sc.circle(fr.pt(model.xy[i]), 4.2, fill="bg", width=1.6)
    for i, kind in model.kinds.items():
        draw_support(sc, kind, fr.pt(model.xy[i]), _node_towards(model, i, fr))
    x0, y0, x1, y1 = sc.bbox()
    title = "Axial force N (T = tension, C = compression)"
    sc.text((x0, y0 - 18), title, size=12, bold=True, anchor="start")
    return sc


def displaced_panel(model: Model, result: Result, fr: Frame) -> tuple[Scene, float]:
    sc = frame_diagram(model, None, fr, structure_only=True)
    biggest = max((math.hypot(u[0], u[1]) for u in result.u), default=0.0)
    biggest = max(
        biggest,
        max(
            (abs(p["v"]) for ch in sum(result.samples.values(), []) for p in ch["pts"]), default=0.0
        ),
    )  # type: ignore[index]
    factor = 0.12 * max(fr.w, fr.h, 1e-9) / biggest if biggest > 0 else 1.0
    for chunks in result.samples.values():
        pts: list[Point] = []
        for chunk in chunks:
            el = model.elements[chunk["index"]]  # type: ignore[index]
            e1, e2 = (el.c, el.s), (-el.s, el.c)
            for p in chunk["pts"]:  # type: ignore[index]
                world = vadd(
                    vadd(model.xy[el.i], vmul(e1, p["x"] + p["u"] * factor)),
                    vmul(e2, p["v"] * factor),
                )
                pts.append(fr.pt(world))
        sc.line(*pts, stroke="ray", width=2.4)
    x0, y0, x1, y1 = sc.bbox()
    sc.text(
        (x0, y0 - 18),
        f"Displaced shape (displacements ×{factor:.4g})",
        size=12,
        bold=True,
        anchor="start",
    )
    return sc, factor


# --- assembling -------------------------------------------------------------------------------


def stack(panels: list[Scene], gap: float = 46.0, align_left: bool = False) -> Scene:
    """Panels one under the other: beams keep their x so lengths line up, frames align left."""
    out = Scene()
    y = 0.0
    for p in panels:
        x0, y0, x1, y1 = p.bbox()
        out.extend(p, -x0 if align_left else 0.0, y - y0)
        y += (y1 - y0) + gap
    return out


def extremes(result: Result, key: str) -> tuple[float, float]:
    best = max(
        (
            (abs(p[key]), p[key], p["s"])
            for ch in sum(result.samples.values(), [])
            for p in ch["pts"]
        ),  # type: ignore[index]
        default=(0.0, 0.0, 0.0),
    )
    return best[1], best[2]


def build(header: Header, body: str) -> Diagram:
    spec = parse(body)
    model = build_model(spec)
    views = list(header.show)
    analysis = {"shear", "moment", "axial", "deflection", "displaced"}
    if not views:
        views = ["diagram", "shear", "moment"] if header.solve else VIEW_DEFAULT
    if (set(views) & {"deflection", "displaced"}) and not model.has_section:
        raise EngDiagError(
            "deflection needs the section properties: give `E=` and `I=` (and `A=` for a truss), "
            "for example `beam AB L=6m E=200GPa I=8e-6m^4`"
        )
    if spec.mode == "beam" and "displaced" in views:
        raise EngDiagError("`displaced` draws a frame; a beam has `deflection`")
    if spec.mode != "beam" and "deflection" in views:
        raise EngDiagError("`deflection` draws a beam; a frame or truss has `displaced`")
    truss = spec.mode == "frame" and model.elements[0].truss
    if truss and "moment" in views:
        raise EngDiagError("a truss has no bending moment; use `axial`")
    solved = header.solve or bool(set(views) & analysis)
    result = analyse(model) if solved else None
    diagram = Diagram(Scene())
    panels: list[Scene] = []
    lines: list[str] = []
    sx = PANEL_W / spec.length if spec.mode == "beam" else 1.0
    fr = Frame(model) if spec.mode != "beam" else None
    for view in views:
        if view == "diagram":
            panels.append(
                beam_diagram(model, result, sx) if fr is None else frame_diagram(model, result, fr)
            )
        elif result is None:
            continue
        elif fr is None and view == "shear":
            panels.append(graph_panel(model, result, "V", "Shear force V", "N", "accent", sx))
        elif fr is None and view == "moment":
            panels.append(
                graph_panel(
                    model, result, "M", "Bending moment M (sagging positive)", "N·m", "signal", sx
                )
            )
        elif fr is None and view == "axial":
            panels.append(
                graph_panel(
                    model, result, "N", "Axial force N (tension positive)", "N", "reaction", sx
                )
            )
        elif fr is None and view == "deflection":
            panel, info = deflection_panel(model, result, sx)
            panels.append(panel)
            diagram.results.update(info)
        elif fr is not None and view == "shear":
            panels.append(
                force_overlay(model, result, "V", fr, "Shear force V", "N", "accent", "load", 1.0)
            )
        elif fr is not None and view == "moment":  # drawn on the tension side
            panels.append(
                force_overlay(
                    model,
                    result,
                    "M",
                    fr,
                    "Bending moment M (on the tension side)",
                    "N·m",
                    "signal",
                    "load",
                    -1.0,
                )
            )
        elif fr is not None and truss and view == "axial":
            panels.append(truss_axial(model, result, fr))
        elif fr is not None and view == "axial":
            panels.append(
                force_overlay(
                    model,
                    result,
                    "N",
                    fr,
                    "Axial force N (tension positive)",
                    "N",
                    "accent",
                    "load",
                    1.0,
                )
            )
        elif fr is not None and view == "displaced":
            panel, factor = displaced_panel(model, result, fr)
            panels.append(panel)
            diagram.results["displacement_scale"] = factor
    if result is not None:
        _report(model, result, lines, diagram)
    scene = stack(panels, align_left=fr is not None)
    if lines:
        x0, y0, x1, y1 = scene.bbox()
        y = y1 + 28
        for text in lines:
            scene.text(((x0 + x1) / 2, y), text, size=12.5)
            y += 19
    scene.title = header.label or ("Beam" if fr is None else "Truss" if truss else "Frame")
    diagram.scene = scene
    diagram.summary = [
        f"{spec.mode}: {len(model.elements)} elements, {len(model.names)} nodes"
    ] + lines
    scene.desc = "; ".join(diagram.summary[:10])
    return diagram


def _report(model: Model, result: Result, lines: list[str], diagram: Diagram) -> None:
    reactions: dict[str, float] = {}
    parts = []
    for label, value, unit, _ in reaction_lines(model, result):
        reactions[label] = value
        parts.append(f"{label} = {fmt(value, unit)}")
    diagram.results["reactions"] = reactions
    if parts:
        lines.append(",  ".join(parts))
    v, xv = extremes(result, "V")
    m, xm = extremes(result, "M")
    if model.spec.mode != "frame" or not model.elements[0].truss:
        lines.append(
            f"|V|max = {fmt(abs(v))} (at {xv:.4g} m),  "
            f"|M|max = {fmt(abs(m), 'N·m')} (at {xm:.4g} m)"
        )
    else:
        n, _ = extremes(result, "N")
        diagram.results["max_axial_N"] = n
        diagram.results["axial_forces_N"] = {  # tension positive, per member
            member: sum(p["N"] for p in chunks[0]["pts"]) / len(chunks[0]["pts"])
            for member, chunks in result.samples.items()
        }
        lines.append(f"|N|max = {fmt(abs(n))}")
    if model.spec.mode != "frame" or not model.elements[0].truss:
        diagram.results.update({"max_shear_N": v, "max_moment_Nm": m})
    diagram.results["status"] = result.status
    lines.append(result.status)
