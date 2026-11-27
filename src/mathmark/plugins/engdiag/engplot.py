"""``eng-plot``: response plots of systems and signals, one panel per line.

Systems are transfer functions of ``s`` (and may use earlier names), then plot verbs follow::

    sys G = 10/(s (s + 2)(s + 5))
    bode   G  w=0.1..100rad/s  margins
    step   feedback(G, 1)  t=0..10s
    rlocus G
    nyquist G
    pzmap  feedback(G, 1)

Communications plots take no system::

    constellation qam16  snr=18dB  n=2000
    eye           rrc rolloff=0.35  sps=8  span=2
    ber           [bpsk, qpsk, qam16]  ebn0=0..12dB

``feedback(G, H)`` is negative feedback (``H`` defaults to 1), ``series`` and ``parallel`` combine
two systems. Everything is exact or plain floating point in pure Python; random signals use a fixed
seed taken from the block, so a diagram never changes between runs.
"""

from __future__ import annotations

import cmath
import hashlib
import math
import random
from dataclasses import dataclass, field

from . import miniplot
from .envelope import EngDiagError, Header
from .model import Diagram, cap, keyword_args, statements, words
from .ratfun import Rat, format_root, parse_rat
from .scene import Point, Scene
from .units import UnitError, parse_quantity

KEYS = ("columns",)
SHOWS = ("diagram",)

PW, PH = 380.0, 230.0
MAX_PANELS = 8
SYSTEM_VERBS = ("bode", "nyquist", "step", "rlocus", "pzmap")
SIGNAL_VERBS = ("constellation", "eye", "ber")
FLAGS = {"margins", "grid"}
ROLES = ("accent", "load", "reaction", "signal", "ray", "warn")
MODULATIONS = ("bpsk", "qpsk", "psk8", "qam16", "qam64")
PULSES = ("rc", "rrc", "rect")
_HZ_DIM = parse_quantity("1Hz").dim
_RADS_DIM = parse_quantity("1rad/s").dim


@dataclass
class Verb:
    name: str
    expr: str
    opts: dict[str, str]
    flags: set[str]
    args: list[str] = field(default_factory=list)
    line: int = 0
    system: Rat | None = None


def parse(body: str) -> list[Verb]:
    systems: dict[str, Rat] = {}
    verbs: list[Verb] = []
    for line, text in statements(body):
        head, _, rest_text = text.partition(" ")
        if head == "sys":
            name, eq, expr = rest_text.partition("=")
            name = name.strip()
            if not eq or not name.isidentifier() or name == "s":
                raise EngDiagError("write `sys G = 10/(s (s + 2))`", line)
            try:
                systems[name] = parse_rat(expr, names=systems)
            except EngDiagError as exc:
                raise EngDiagError(f"{name}: {exc.message}", line) from None
            continue
        verb = head.lower()
        if verb not in SYSTEM_VERBS + SIGNAL_VERBS:
            raise EngDiagError(
                f"unknown plot `{head}` (systems: {', '.join(SYSTEM_VERBS)}; signals: "
                f"{', '.join(SIGNAL_VERBS)}; define a system with `sys G = ...`)",
                line,
            )
        positional, named = keyword_args(words(rest_text))
        flags = {p.lower() for p in positional if p.lower() in FLAGS}
        positional = [p for p in positional if p.lower() not in FLAGS]
        item = Verb(verb, " ".join(positional), named, flags, positional, line)
        if verb in SYSTEM_VERBS:
            if not positional:
                raise EngDiagError(
                    f"`{verb}` needs a system: `{verb} G` or `{verb} feedback(G, 1)`", line
                )
            try:
                item.system = parse_rat(item.expr, names=systems)
            except EngDiagError as exc:
                raise EngDiagError(exc.message, line) from None
        verbs.append(item)
        cap(len(verbs), MAX_PANELS, "plots", line)
    if not verbs:
        raise EngDiagError("add a plot, for example `bode G` after `sys G = 1/(s + 1)`")
    return verbs


# --- option helpers --------------------------------------------------------------------------


def _span(text: str, what: str, line: int, unit: str) -> tuple[float, float]:
    if ".." not in text:
        raise EngDiagError(f"{what}: write a range such as 0.1..100{unit}", line)
    a, b = text.split("..", 1)
    try:
        qb = parse_quantity(b, unit)
        qa = parse_quantity(a, unit if not any(c.isalpha() for c in a) else None)
    except UnitError as exc:
        raise EngDiagError(f"{what}: {exc}", line) from None
    return qa.value, qb.value


def _omega_range(text: str, line: int) -> tuple[float, float]:
    a, b = text.split("..", 1) if ".." in text else (text, "")
    try:
        lo, hi = (parse_quantity(a, "rad/s"), parse_quantity(b, "rad/s"))
    except UnitError as exc:
        raise EngDiagError(f"w: {exc}", line) from None
    values = []
    for q in (lo, hi):
        if q.dim == _HZ_DIM:
            values.append(q.value * 2 * math.pi)
        elif q.dim == _RADS_DIM:
            values.append(q.value)
        else:
            raise EngDiagError("w: use rad/s or Hz, for example w=0.1..100rad/s", line)
    if not 0 < values[0] < values[1] or values[1] / values[0] > 1e9:
        raise EngDiagError("w must be an increasing range of positive frequencies", line)
    return values[0], values[1]


def _db(text: str, what: str, line: int) -> float:
    try:
        return float(text.lower().removesuffix("db").strip())
    except ValueError:
        raise EngDiagError(f"{what}: write a level in dB, for example 18dB", line) from None


def _count(opts: dict[str, str], key: str, default: int, lo: int, hi: int, line: int) -> int:
    try:
        value = int(float(opts.get(key, default)))
    except ValueError:
        raise EngDiagError(f"{key} must be a whole number", line) from None
    if not lo <= value <= hi:
        raise EngDiagError(f"{key} must be between {lo} and {hi}", line)
    return value


def _title(sc: Scene, text: str) -> None:
    sc.text((0, -30), text, size=12, bold=True, anchor="start")


def _note(sc: Scene, text: str) -> None:
    """A line of results (margins, overshoot, EVM) under the title."""
    sc.text((0, -14), text, size=11, anchor="start", fill="muted")


# --- frequency response ----------------------------------------------------------------------


def _response(tf: Rat, ws: list[float]) -> tuple[list[float], list[float]]:
    mag, phase = [], []
    last: float | None = None
    for w in ws:
        try:
            v = tf(1j * w)
        except ZeroDivisionError:
            mag.append(math.nan)
            phase.append(math.nan)
            continue
        ph = math.degrees(cmath.phase(v))
        if last is None:
            while ph > 0.001:
                ph -= 360
        else:
            while ph - last > 180:
                ph -= 360
            while ph - last < -180:
                ph += 360
        last = ph
        mag.append(20 * math.log10(max(abs(v), 1e-300)))
        phase.append(ph)
    return mag, phase


def _crossing(ws: list[float], ys: list[float], level: float, falling: bool) -> float | None:
    for k in range(len(ws) - 1):
        a, b = ys[k], ys[k + 1]
        if not (math.isfinite(a) and math.isfinite(b)):
            continue
        if (a > level >= b) if falling else (a < level <= b):
            t = (a - level) / (a - b) if a != b else 0.0
            return 10 ** (math.log10(ws[k]) + t * (math.log10(ws[k + 1]) - math.log10(ws[k])))
    return None


def margins(tf: Rat, ws: list[float]) -> dict[str, float | None]:
    mag, phase = _response(tf, ws)
    gc = _crossing(ws, mag, 0.0, falling=True)
    pc = _crossing(ws, phase, -180.0, falling=True)
    out: dict[str, float | None] = {"gc": gc, "pc": pc, "pm": None, "gm": None}
    if gc is not None:  # evaluated exactly at the crossover, on the branch of the sampled phase
        k = min(range(len(ws)), key=lambda i: abs(ws[i] - gc))
        exact = math.degrees(cmath.phase(tf(1j * gc)))
        exact += 360.0 * round((phase[k] - exact) / 360.0)
        out["pm"] = 180.0 + exact
    if pc is not None:
        out["gm"] = -20 * math.log10(max(abs(tf(1j * pc)), 1e-300))
    return out


def bode_panel(v: Verb) -> tuple[Scene, dict]:
    tf = v.system
    assert tf is not None
    lo, hi = _omega_range(v.opts["w"], v.line) if "w" in v.opts else miniplot.bode_range(tf)
    n = 300
    ws = [
        10 ** (math.log10(lo) + (math.log10(hi) - math.log10(lo)) * k / (n - 1)) for k in range(n)
    ]
    mag, phase = _response(tf, ws)
    sc = Scene()
    finite = [m for m in mag if math.isfinite(m)] or [0.0]
    pad = max((max(finite) - min(finite)) * 0.1, 3.0)
    fx, fy = miniplot.draw_axes(
        sc, 0, 0, PW, 105, (lo, hi), (min(finite) - pad, max(finite) + pad), ylabel="dB", log_x=True
    )
    _title(sc, f"Bode · {v.expr}")
    miniplot.curve(sc, [(fx(w), fy(m)) for w, m in zip(ws, mag, strict=False)])
    fp = [p for p in phase if math.isfinite(p)] or [0.0]
    ppad = max((max(fp) - min(fp)) * 0.1, 10.0)
    gx, gy = miniplot.draw_axes(
        sc,
        0,
        135,
        PW,
        105,
        (lo, hi),
        (min(fp) - ppad, max(fp) + ppad),
        ylabel="deg",
        xlabel="rad/s",
        log_x=True,
    )
    miniplot.curve(sc, [(gx(w), gy(p)) for w, p in zip(ws, phase, strict=False)], role="signal")
    info: dict = {"omega_range": [lo, hi]}
    if min(finite) - pad < 0 < max(finite) + pad:
        sc.line((0, fy(0.0)), (PW, fy(0.0)), stroke="muted", dash="dash", width=1.0)
    if "margins" in v.flags:
        m = margins(tf, ws)
        info.update({k: val for k, val in m.items() if val is not None})
        if min(fp) - ppad < -180 < max(fp) + ppad:
            sc.line((0, gy(-180.0)), (PW, gy(-180.0)), stroke="muted", dash="dash", width=1.0)
        lines = []
        if m["gc"] is not None:
            sc.line((fx(m["gc"]), 0), (fx(m["gc"]), 240), stroke="accent", dash="dot", width=1.2)
            lines.append(f"PM = {m['pm']:.1f}° at {m['gc']:.3g} rad/s")
        else:
            lines.append("no gain crossover")
        if m["pc"] is not None:
            sc.line((fx(m["pc"]), 0), (fx(m["pc"]), 240), stroke="load", dash="dot", width=1.2)
            lines.append(f"GM = {m['gm']:.1f} dB at {m['pc']:.3g} rad/s")
        else:
            lines.append("GM = ∞ (no phase crossover)")
        _note(sc, ",  ".join(lines))
        info["text"] = lines
    return sc, info


# --- time response ---------------------------------------------------------------------------


def step_metrics(ts: list[float], ys: list[float], final: float | None) -> dict[str, float | None]:
    out: dict[str, float | None] = {
        "final_value": final,
        "overshoot_percent": None,
        "rise_time": None,
        "settling_time": None,
        "peak_time": None,
    }
    peak = max(ys)
    out["peak_time"] = ts[ys.index(peak)]
    if final is None or abs(final) < 1e-12:
        return out
    out["overshoot_percent"] = max(0.0, (peak - final) / abs(final) * 100)
    t10 = next((t for t, y in zip(ts, ys, strict=False) if y >= 0.1 * final), None)
    t90 = next((t for t, y in zip(ts, ys, strict=False) if y >= 0.9 * final), None)
    if t10 is not None and t90 is not None:
        out["rise_time"] = t90 - t10
    outside = [k for k, y in enumerate(ys) if abs(y - final) > 0.02 * abs(final)]
    out["settling_time"] = ts[min(outside[-1] + 1, len(ts) - 1)] if outside else 0.0
    return out


def step_panel(v: Verb) -> tuple[Scene, dict]:
    tf = v.system
    assert tf is not None
    t_end = None
    if "t" in v.opts:
        a, b = _span(v.opts["t"], "t", v.line, "s")
        if abs(a) > 1e-12 or b <= 0:
            raise EngDiagError("t: a step response runs from 0, for example t=0..10s", v.line)
        t_end = b
    ts, ys = miniplot.step_response(tf, t_end)
    stable = all(z.real < -1e-9 for z in tf.poles())
    final = tf.dc_gain() if stable else None
    sc = Scene()
    ymin, ymax = min([*ys, 0.0]), max([*ys, 0.0])
    if final is not None:
        ymin, ymax = min(ymin, final), max(ymax, final)
    span = (ymax - ymin) or 1.0
    fx, fy = miniplot.draw_axes(
        sc, 0, 0, PW, PH, (0.0, ts[-1]), (ymin, ymax + span * 0.08), xlabel="t (s)"
    )
    _title(sc, f"Step · {v.expr}")
    if final is not None:
        sc.line((0, fy(final)), (PW, fy(final)), stroke="muted", dash="dash", width=1.0)
        for band in (final * 1.02, final * 0.98):
            sc.line((0, fy(band)), (PW, fy(band)), stroke="faint", width=0.8)
    miniplot.curve(sc, [(fx(t), fy(y)) for t, y in zip(ts, ys, strict=False)])
    info = step_metrics(ts, ys, final)
    parts = []
    if info["overshoot_percent"] is not None:
        parts.append(f"overshoot {info['overshoot_percent']:.3g} %")
    if info["rise_time"] is not None:
        parts.append(f"rise {info['rise_time']:.3g} s")
    if info["settling_time"] is not None:
        parts.append(f"settling (2 %) {info['settling_time']:.3g} s")
    if not stable:
        parts.append("unstable")
    if parts:
        _note(sc, ",  ".join(parts))
    info["text"] = parts  # type: ignore[assignment]
    return sc, info


# --- pole-zero, root locus, Nyquist ----------------------------------------------------------


def _equal_view(
    points: list[complex], pw: float, ph: float, pad: float = 0.25
) -> tuple[tuple[float, float], tuple[float, float]]:
    xs = [p.real for p in points] or [0.0]
    ys = [p.imag for p in points] or [0.0]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    hx, hy = (max(xs) - min(xs)) / 2, (max(ys) - min(ys)) / 2
    half = max(hx, hy * pw / ph, 1e-6)
    half = max(half * (1 + pad), 1.0 if half < 1e-3 else half)
    return (cx - half, cx + half), (cy - half * ph / pw, cy + half * ph / pw)


def _complex_axes(sc: Scene, view: tuple, xlabel: str = "Re", ylabel: str = "Im"):
    xr, yr = view
    fx, fy = miniplot.draw_axes(sc, 0, 0, PW, PH, xr, yr, xlabel=xlabel, ylabel=ylabel)
    if xr[0] < 0 < xr[1]:
        sc.line((fx(0), 0), (fx(0), PH), stroke="muted", width=1.0)
    if yr[0] < 0 < yr[1]:
        sc.line((0, fy(0)), (PW, fy(0)), stroke="muted", width=1.0)
    return fx, fy


def _markers(sc: Scene, fx, fy, poles: list[complex], zeros: list[complex]) -> None:
    for z in poles:
        c = (fx(z.real), fy(z.imag))
        sc.line((c[0] - 4.5, c[1] - 4.5), (c[0] + 4.5, c[1] + 4.5), stroke="fg", width=1.8)
        sc.line((c[0] - 4.5, c[1] + 4.5), (c[0] + 4.5, c[1] - 4.5), stroke="fg", width=1.8)
    for z in zeros:
        sc.circle((fx(z.real), fy(z.imag)), 4.5, fill="bg", width=1.8)


def pzmap_panel(v: Verb) -> tuple[Scene, dict]:
    tf = v.system
    assert tf is not None
    poles, zeros = tf.poles(), tf.zeros()
    sc = Scene()
    view = _equal_view([*poles, *zeros, 0j], PW, PH, 0.5)
    fx, fy = _complex_axes(sc, view)
    _title(sc, f"Poles and zeros · {v.expr}")
    _markers(sc, fx, fy, poles, zeros)
    return sc, {"poles": [format_root(z) for z in poles], "zeros": [format_root(z) for z in zeros]}


def _poly_roots(coeffs: list[float], guess: list[complex]) -> list[complex]:
    """Durand-Kerner started from *guess* (the roots at the previous gain)."""
    n = len(coeffs) - 1
    lead = coeffs[-1]
    mon = [c / lead for c in coeffs]
    z = [
        g + complex(0.0, 1e-5 * max(1.0, abs(g)) * (1 if i % 2 else -1))
        for i, g in enumerate(guess)
    ]
    for _ in range(80):
        moved = 0.0
        for i in range(n):
            val = sum(mon[k] * z[i] ** k for k in range(n)) + z[i] ** n
            den = 1 + 0j
            for j in range(n):
                if j != i:
                    den *= z[i] - z[j]
            if abs(den) < 1e-300:
                den = 1e-300
            step = val / den
            z[i] -= step
            moved = max(moved, abs(step))
        if moved < 1e-10 * max(1.0, max(abs(w) for w in z)):
            break
    return z


def rlocus_panel(v: Verb) -> tuple[Scene, dict]:
    tf = v.system
    assert tf is not None
    num = [float(c) for c in tf.num.c]
    den = [float(c) for c in tf.den.c]
    n, m = len(den) - 1, len(num) - 1
    if n < 1:
        raise EngDiagError("a root locus needs a system with at least one pole", v.line)
    if n > 10:
        raise EngDiagError("the root locus is limited to 10 poles", v.line)
    poles, zeros = tf.poles(), tf.zeros()
    scale = max([1.0, *map(abs, poles), *map(abs, zeros)])
    if "k" in v.opts:
        _, k_end = _span(v.opts["k"], "k", v.line, "")
    elif n > m:
        k_end = (6 * scale) ** (n - m) / abs(num[-1] / den[-1])
    else:
        k_end = 100.0
    steps = 260
    branches: list[list[complex]] = [[p] for p in poles]
    current = list(poles)
    for i in range(1, steps + 1):
        k = k_end * (i / steps) ** 3
        coeffs = [den[j] + k * (num[j] if j < len(num) else 0.0) for j in range(n + 1)]
        new = _poly_roots(coeffs, current)
        used: set[int] = set()
        for b in branches:
            prev = b[-1]
            j = min((j for j in range(n) if j not in used), key=lambda j: abs(new[j] - prev))
            used.add(j)
            b.append(new[j])
        current = [b[-1] for b in branches]
    sc = Scene()
    near = [z for b in branches for z in b if abs(z) <= 1.5 * scale]
    view = _equal_view([*poles, *zeros, 0j, *near], PW, PH, 0.1)
    fx, fy = _complex_axes(sc, view)
    _title(sc, f"Root locus · {v.expr}")
    xr, yr = view
    for idx, branch in enumerate(branches):
        pts: list[Point] = []
        for z in branch:
            inside = xr[0] <= z.real <= xr[1] and yr[0] <= z.imag <= yr[1]
            pts.append((fx(z.real), fy(z.imag)) if inside else (math.nan, math.nan))
        miniplot.curve(sc, pts, role=ROLES[idx % len(ROLES)], width=1.7)
    _markers(sc, fx, fy, poles, zeros)
    info = {
        "poles": [format_root(z) for z in poles],
        "zeros": [format_root(z) for z in zeros],
        "k_max": k_end,
    }
    crossing = _imag_crossing(branches, steps, k_end)
    if crossing is not None:
        w, k = crossing
        sc.dot((fx(0.0), fy(w)), 3.4, "load")
        sc.text(
            (fx(0.0) + 6, fy(w) - 8),
            f"K = {k:.3g}, ω = {w:.3g}",
            size=10.5,
            fill="load",
            anchor="start",
        )
        info["imaginary_axis_crossing"] = {"k": k, "omega": w}  # type: ignore[assignment]
    return sc, info


def _imag_crossing(
    branches: list[list[complex]], steps: int, k_end: float
) -> tuple[float, float] | None:
    """The first point where a branch crosses the imaginary axis (the stability limit)."""
    best: tuple[float, float] | None = None
    for b in branches:
        for i in range(len(b) - 1):
            if b[i].real < 0 <= b[i + 1].real and abs(b[i].imag) > 1e-6:
                t = -b[i].real / (b[i + 1].real - b[i].real)
                k = k_end * ((i + t) / steps) ** 3
                w = abs(b[i].imag + t * (b[i + 1].imag - b[i].imag))
                if best is None or k < best[1]:
                    best = (w, k)
    return best


def nyquist_panel(v: Verb) -> tuple[Scene, dict]:
    tf = v.system
    assert tf is not None
    lo, hi = _omega_range(v.opts["w"], v.line) if "w" in v.opts else (1e-3, 1e3)
    n = 500
    ws = [
        10 ** (math.log10(lo) + (math.log10(hi) - math.log10(lo)) * k / (n - 1)) for k in range(n)
    ]
    pts: list[complex] = []
    for w in ws:
        try:
            pts.append(tf(1j * w))
        except ZeroDivisionError:
            pts.append(complex(math.nan, math.nan))
    near = [z for z in pts if math.isfinite(z.real) and abs(z) <= 2.5]
    view = _equal_view([*near, complex(-1, 0), 0j, *(z.conjugate() for z in near)], PW, PH, 0.1)
    sc = Scene()
    fx, fy = _complex_axes(sc, view)
    _title(sc, f"Nyquist · {v.expr}")
    xr, yr = view

    def place(z: complex) -> Point:
        ok = math.isfinite(z.real) and xr[0] <= z.real <= xr[1] and yr[0] <= z.imag <= yr[1]
        return (fx(z.real), fy(z.imag)) if ok else (math.nan, math.nan)

    miniplot.curve(sc, [place(z) for z in pts])
    miniplot.curve(sc, [place(z.conjugate()) for z in pts], role="muted", width=1.4)
    c = (fx(-1.0), fy(0.0))
    sc.line((c[0] - 5, c[1] - 5), (c[0] + 5, c[1] + 5), stroke="load", width=2.0)
    sc.line((c[0] - 5, c[1] + 5), (c[0] + 5, c[1] - 5), stroke="load", width=2.0)
    sc.text((c[0], c[1] + 15), "−1", size=11, fill="load")
    return sc, {"omega_range": [lo, hi]}


# --- communications --------------------------------------------------------------------------


def _constellation_points(kind: str) -> list[complex]:
    if kind == "bpsk":
        return [complex(-1, 0), complex(1, 0)]
    if kind == "qpsk":
        return [complex(a, b) / math.sqrt(2) for a in (-1, 1) for b in (-1, 1)]
    if kind == "psk8":
        return [cmath.exp(2j * math.pi * k / 8) for k in range(8)]
    side = {"qam16": 4, "qam64": 8}[kind]
    levels = [2 * k - (side - 1) for k in range(side)]
    pts = [complex(a, b) for a in levels for b in levels]
    energy = sum(abs(p) ** 2 for p in pts) / len(pts)
    return [p / math.sqrt(energy) for p in pts]


def constellation_panel(v: Verb, rng: random.Random) -> tuple[Scene, dict]:
    kind = (v.args[0] if v.args else "").lower()
    if kind not in MODULATIONS:
        raise EngDiagError(f"constellation: choose {', '.join(MODULATIONS)}", v.line)
    snr = _db(v.opts["snr"], "snr", v.line) if "snr" in v.opts else None
    n = _count(v.opts, "n", 1000, 10, 5000, v.line)
    ideal = _constellation_points(kind)
    sigma = math.sqrt(1 / (2 * 10 ** (snr / 10))) if snr is not None else 0.0
    received = []
    err = 0.0
    for _ in range(n):
        s = rng.choice(ideal)
        r = s + complex(rng.gauss(0, sigma), rng.gauss(0, sigma))
        received.append(r)
        err += abs(r - s) ** 2
    sc = Scene()
    lim = max(max(abs(z.real) for z in received), max(abs(z.imag) for z in received), 1.0) * 1.12
    side = PH
    fx, fy = miniplot.draw_axes(
        sc, 0, 0, side, side, (-lim, lim), (-lim, lim), xlabel="In-phase", ylabel="Quadrature"
    )
    sc.line((fx(0), 0), (fx(0), side), stroke="muted", width=1.0)
    sc.line((0, fy(0)), (side, fy(0)), stroke="muted", width=1.0)
    for z in received:
        sc.circle((fx(z.real), fy(z.imag)), 1.4, stroke=None, fill="accent", opacity=0.45)
    for z in ideal:
        sc.circle((fx(z.real), fy(z.imag)), 3.6, fill="bg", stroke="load", width=1.6)
    evm = math.sqrt(err / n) * 100
    _title(sc, f"{kind.upper()} constellation" + (f" · SNR {snr:g} dB" if snr is not None else ""))
    _note(sc, f"EVM {evm:.3g} %")
    return sc, {"modulation": kind, "snr_db": snr, "evm_percent": evm, "symbols": n}


def _pulse(kind: str, t: float, beta: float) -> float:
    if kind == "rect":
        return 1.0 if -0.5 <= t < 0.5 else 0.0
    if kind == "rc":
        if abs(t) < 1e-9:
            return 1.0
        sinc = math.sin(math.pi * t) / (math.pi * t)
        d = 1 - (2 * beta * t) ** 2
        if abs(d) < 1e-9:
            return math.pi / 4 * (math.sin(math.pi / (2 * beta)) / (math.pi / (2 * beta)))
        return sinc * math.cos(math.pi * beta * t) / d
    if abs(t) < 1e-9:
        return 1 - beta + 4 * beta / math.pi
    if beta > 0 and abs(abs(t) - 1 / (4 * beta)) < 1e-9:
        return (
            beta
            / math.sqrt(2)
            * (
                (1 + 2 / math.pi) * math.sin(math.pi / (4 * beta))
                + (1 - 2 / math.pi) * math.cos(math.pi / (4 * beta))
            )
        )
    num = math.sin(math.pi * t * (1 - beta)) + 4 * beta * t * math.cos(math.pi * t * (1 + beta))
    return num / (math.pi * t * (1 - (4 * beta * t) ** 2))


def eye_panel(v: Verb, rng: random.Random) -> tuple[Scene, dict]:
    kind = (v.args[0] if v.args else "rrc").lower()
    if kind not in PULSES:
        raise EngDiagError(f"eye: choose a pulse shape: {', '.join(PULSES)}", v.line)
    try:
        beta = float(v.opts.get("rolloff", 0.35))
    except ValueError:
        raise EngDiagError("rolloff is a number between 0 and 1", v.line) from None
    if not 0 <= beta <= 1:
        raise EngDiagError("rolloff is a number between 0 and 1", v.line)
    sps = _count(v.opts, "sps", 8, 2, 32, v.line)
    span = _count(v.opts, "span", 2, 1, 4, v.line)
    snr = _db(v.opts["snr"], "snr", v.line) if "snr" in v.opts else None
    symbols = [rng.choice((-1.0, 1.0)) for _ in range(120)]
    taps = 8 * sps
    half = taps // 2
    shape = [_pulse(kind, (k - half) / sps, max(beta, 1e-6)) for k in range(taps + 1)]
    length = len(symbols) * sps + taps
    signal = [0.0] * length
    for i, a in enumerate(symbols):
        base = i * sps
        for k, h in enumerate(shape):
            signal[base + k] += a * h
    sigma = math.sqrt(0.5 / 10 ** (snr / 10)) if snr is not None else 0.0
    if sigma:
        signal = [s + rng.gauss(0, sigma) for s in signal]
    peak = max(abs(s) for s in signal) or 1.0
    sc = Scene()
    fx, fy = miniplot.draw_axes(
        sc,
        0,
        0,
        PW,
        PH,
        (-span / 2, span / 2),
        (-peak * 1.1, peak * 1.1),
        xlabel="t (symbol periods)",
    )
    _title(
        sc,
        f"Eye diagram · {kind}"
        + (f", roll-off {beta:g}" if kind != "rect" else "")
        + f", {sps} samples/symbol",
    )
    seg = span * sps
    for i in range(12, len(symbols) - 12):
        centre = i * sps + half
        pts = [(fx((k - seg / 2) / sps), fy(signal[centre - seg // 2 + k])) for k in range(seg + 1)]
        sc.line(*pts, stroke="accent", width=1.0, opacity=0.2)
    mid = [signal[i * sps + half] for i in range(12, len(symbols) - 12)]
    hi = min((s for s in mid if s > 0), default=0.0)
    lo = max((s for s in mid if s < 0), default=0.0)
    opening = max(0.0, hi - lo) / (2 * (max(abs(s) for s in mid) or 1.0)) * 100
    _note(sc, f"eye opening {opening:.3g} %")
    return sc, {"pulse": kind, "rolloff": beta, "sps": sps, "eye_opening_percent": opening}


def _q(x: float) -> float:
    return 0.5 * math.erfc(x / math.sqrt(2))


def ber_theory(kind: str, ebn0_db: float) -> float:
    g = 10 ** (ebn0_db / 10)
    if kind in ("bpsk", "qpsk"):
        return _q(math.sqrt(2 * g))
    k = {"psk8": 3, "qam16": 4, "qam64": 6}[kind]
    m = 2**k
    if kind == "psk8":
        return min(0.5, (2 / k) * _q(math.sqrt(2 * k * g) * math.sin(math.pi / m)))
    return min(0.5, (4 / k) * (1 - 1 / math.sqrt(m)) * _q(math.sqrt(3 * k / (m - 1) * g)))


def ber_panel(v: Verb) -> tuple[Scene, dict]:
    raw = " ".join(v.args).strip("[] ")
    kinds = [k.strip().lower() for k in raw.replace(",", " ").split() if k.strip()]
    if not kinds:
        raise EngDiagError(
            "ber: list the modulations, for example `ber [bpsk, qam16] ebn0=0..12dB`", v.line
        )
    for k in kinds:
        if k not in MODULATIONS:
            raise EngDiagError(
                f"ber: unknown modulation `{k}` (choose {', '.join(MODULATIONS)})", v.line
            )
    lo, hi = (0.0, 12.0)
    if "ebn0" in v.opts:
        a, b = v.opts["ebn0"].split("..", 1) if ".." in v.opts["ebn0"] else (None, None)
        if a is None:
            raise EngDiagError("ebn0: write a range such as 0..12dB", v.line)
        lo, hi = _db(a, "ebn0", v.line), _db(b, "ebn0", v.line)
    if not lo < hi <= 40:
        raise EngDiagError("ebn0 is an increasing range of dB values up to 40", v.line)
    sc = Scene()
    fx, fy = miniplot.draw_axes(
        sc, 0, 0, PW, PH, (lo, hi), (1e-6, 1.0), xlabel="Eb/N0 (dB)", ylabel="BER", log_y=True
    )
    _title(sc, "Bit error rate (theory)")
    steps = 80
    for idx, kind in enumerate(kinds):
        role = ROLES[idx % len(ROLES)]
        pts: list[Point] = []
        for i in range(steps + 1):
            e = lo + (hi - lo) * i / steps
            ber = ber_theory(kind, e)
            pts.append((fx(e), fy(ber)) if ber >= 1e-6 else (math.nan, math.nan))
        miniplot.curve(sc, pts, role=role, width=2.0)
        sc.line((PW - 70, 14 + 14 * idx), (PW - 54, 14 + 14 * idx), stroke=role, width=2.4)
        sc.text((PW - 50, 14 + 14 * idx), kind.upper(), size=10.5, anchor="start")
    at10 = {k: _ebn0_for(k, 1e-3) for k in kinds}
    return sc, {"modulations": kinds, "ebn0_db_for_ber_1e-3": at10}


def _ebn0_for(kind: str, target: float) -> float | None:
    lo, hi = -5.0, 40.0
    if ber_theory(kind, hi) > target:
        return None
    for _ in range(50):
        mid = (lo + hi) / 2
        if ber_theory(kind, mid) > target:
            lo = mid
        else:
            hi = mid
    return round(hi, 2)


# --- assembling ------------------------------------------------------------------------------


PANELS = {
    "bode": bode_panel,
    "step": step_panel,
    "rlocus": rlocus_panel,
    "nyquist": nyquist_panel,
    "pzmap": pzmap_panel,
    "ber": ber_panel,
}


def build(header: Header, body: str) -> Diagram:
    verbs = parse(body)
    try:
        columns = int(header.extra.get("columns", 2))
    except (TypeError, ValueError):
        raise EngDiagError("`columns` must be 1, 2 or 3") from None
    if columns not in (1, 2, 3):
        raise EngDiagError("`columns` must be 1, 2 or 3")
    seed = int(hashlib.sha1(body.encode()).hexdigest()[:8], 16)
    rng = random.Random(seed)
    diagram = Diagram(Scene())
    panels: list[Scene] = []
    for v in verbs:
        if v.name == "constellation":
            panel, info = constellation_panel(v, rng)
        elif v.name == "eye":
            panel, info = eye_panel(v, rng)
        else:
            panel, info = PANELS[v.name](v)
        if "title" in v.opts:
            x0, y0, x1, y1 = panel.bbox()
            panel.text((0, y0 - 6), v.opts["title"], size=11, anchor="start", fill="muted")
        panels.append(panel)
        diagram.results.setdefault(v.name, []).append(info)  # type: ignore[union-attr]
        label = f"{v.name} {v.expr}".strip()
        diagram.summary.append(label + (": " + ", ".join(info["text"]) if info.get("text") else ""))  # type: ignore[arg-type]
    diagram.scene = _grid(panels, columns)
    diagram.scene.title = header.label or "Plots"
    diagram.scene.desc = "; ".join(diagram.summary[:8])
    return diagram


def _grid(panels: list[Scene], columns: int, gap: float = 64.0) -> Scene:
    out = Scene()
    x = y = row_h = 0.0
    for k, p in enumerate(panels):
        x0, y0, x1, y1 = p.bbox()
        if k and k % columns == 0:
            x, y, row_h = 0.0, y + row_h + gap, 0.0
        out.extend(p, x - x0, y - y0)
        x += (x1 - x0) + gap
        row_h = max(row_h, y1 - y0)
    return out
