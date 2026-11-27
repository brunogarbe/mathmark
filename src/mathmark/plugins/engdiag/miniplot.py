"""Small response plots drawn into a scene: step response and Bode diagram of a ``Rat``.

Pure Python: the step response integrates a state-space realisation with RK4, the Bode plot
evaluates H(j*omega) on a logarithmic grid.
"""

from __future__ import annotations

import cmath
import math
from collections.abc import Sequence

from .envelope import EngDiagError
from .ratfun import Rat
from .scene import Point, Scene


def nice_ticks(lo: float, hi: float, target: int = 5) -> list[float]:
    span = hi - lo
    if span <= 0 or not math.isfinite(span):
        return [lo]
    raw = span / max(1, target)
    mag = 10 ** math.floor(math.log10(raw))
    step = next(m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw)
    first = math.ceil(lo / step - 1e-9) * step
    out, v = [], first
    while v <= hi + step * 1e-9:
        out.append(round(v, 12))
        v += step
    return out


def _fmt(v: float) -> str:
    if v == 0:
        return "0"
    text = f"{v:.3g}"
    return text.replace("e+0", "e").replace("e-0", "e-")


def draw_axes(
    sc: Scene,
    x: float,
    y: float,
    w: float,
    h: float,
    xr: tuple[float, float],
    yr: tuple[float, float],
    *,
    title: str = "",
    xlabel: str = "",
    ylabel: str = "",
    log_x: bool = False,
    log_y: bool = False,
) -> tuple:
    """Frame with ticks; returns functions mapping data x and y to scene coordinates."""

    def fx(v: float) -> float:
        if log_x:
            return x + w * (math.log10(v) - math.log10(xr[0])) / (
                math.log10(xr[1]) - math.log10(xr[0])
            )
        return x + w * (v - xr[0]) / ((xr[1] - xr[0]) or 1.0)

    def fy(v: float) -> float:
        if log_y:
            lo, hi = math.log10(yr[0]), math.log10(yr[1])
            return y + h * (1 - (math.log10(max(v, 1e-300)) - lo) / ((hi - lo) or 1.0))
        return y + h * (1 - (v - yr[0]) / ((yr[1] - yr[0]) or 1.0))

    sc.rect(x, y, w, h, width=1.2, stroke="muted")
    xt = (
        [10.0**k for k in range(math.ceil(math.log10(xr[0])), math.floor(math.log10(xr[1])) + 1)]
        if log_x
        else nice_ticks(*xr)
    )
    for t in xt:
        if xr[0] - 1e-12 <= t <= xr[1] * (1 + 1e-9):
            sc.line((fx(t), y), (fx(t), y + h), stroke="faint", width=0.8)
            sc.text((fx(t), y + h + 10), _fmt(t), size=9.5, fill="muted")
    yt = (
        [10.0**k for k in range(math.ceil(math.log10(yr[0])), math.floor(math.log10(yr[1])) + 1)]
        if log_y
        else nice_ticks(*yr, target=4)
    )
    for t in yt:
        if yr[0] - 1e-12 <= t <= yr[1] * (1 + 1e-9):
            sc.line((x, fy(t)), (x + w, fy(t)), stroke="faint", width=0.8)
            sc.text((x - 5, fy(t)), _fmt(t), size=9.5, anchor="end", fill="muted")
    if title:
        sc.text((x + w / 2, y - 9), title, size=11.5, bold=True)
    if xlabel:
        sc.text((x + w / 2, y + h + 24), xlabel, size=10.5, fill="muted")
    if ylabel:
        sc.text((x - 36, y + h / 2), ylabel, size=10.5, rotate=-90, fill="muted")
    return fx, fy


def curve(sc: Scene, pts: Sequence[Point], role: str = "accent", width: float = 1.8) -> None:
    run: list[Point] = []
    for p in pts:
        if math.isfinite(p[0]) and math.isfinite(p[1]):
            run.append(p)
        elif len(run) > 1:
            sc.line(*run, stroke=role, width=width)
            run = []
        else:
            run = []
    if len(run) > 1:
        sc.line(*run, stroke=role, width=width)


# --- step response ----------------------------------------------------------------------------


def step_response(
    tf: Rat, t_end: float | None = None, n: int = 400
) -> tuple[list[float], list[float]]:
    num, den = [float(c) for c in tf.num.c], [float(c) for c in tf.den.c]
    order = len(den) - 1
    if len(num) - 1 > order:
        raise EngDiagError(
            "the transfer function is improper (more zeros than poles), so it has no step response"
        )
    if order == 0:
        t = [0.0, 1.0]
        return t, [num[0] / den[0] if num else 0.0] * 2
    lead = den[-1]
    a = [c / lead for c in den[:-1]]  # a0..a_{n-1}
    b = [c / lead for c in num] + [0.0] * (order + 1 - len(num))
    d = b[order]
    cvec = [b[i] - d * a[i] for i in range(order)]
    poles = tf.poles()
    mags = [abs(p) for p in poles if abs(p) > 1e-9]
    if t_end is None:
        decay = [abs(p.real) for p in poles if abs(p.real) > 1e-9]
        slow = min(decay) if decay else (min(mags) if mags else 1.0)
        t_end = 5.0 / slow  # about five time constants
        unstable = [p.real for p in poles if p.real > 1e-9]
        if unstable:
            t_end = min(t_end, 8.0 / max(unstable))
        t_end = max(t_end, 6.0 / max(mags, default=1.0))  # a few periods of the fastest mode
    steps = min(20000, max(n, int(t_end * max(mags, default=1.0) * 10)))
    h = t_end / steps
    x = [0.0] * order

    def deriv(state: list[float]) -> list[float]:
        out = state[1:] + [1.0 - sum(a[i] * state[i] for i in range(order))]
        return out

    ts, ys = [0.0], [d + sum(cvec[i] * x[i] for i in range(order))]
    stride = max(1, steps // n)
    for k in range(1, steps + 1):
        k1 = deriv(x)
        k2 = deriv([xi + h / 2 * ki for xi, ki in zip(x, k1, strict=False)])
        k3 = deriv([xi + h / 2 * ki for xi, ki in zip(x, k2, strict=False)])
        k4 = deriv([xi + h * ki for xi, ki in zip(x, k3, strict=False)])
        x = [
            xi + h / 6 * (p + 2 * q + 2 * r + s)
            for xi, p, q, r, s in zip(x, k1, k2, k3, k4, strict=False)
        ]
        if k % stride == 0:
            ts.append(k * h)
            ys.append(d + sum(cvec[i] * x[i] for i in range(order)))
        if not all(math.isfinite(v) and abs(v) < 1e12 for v in x):
            break
    return ts, ys


def draw_step(
    sc: Scene, x: float, y: float, w: float, h: float, tf: Rat, title: str = "Step response"
) -> dict:
    ts, ys = step_response(tf)
    ymin, ymax = min(ys + [0.0]), max(ys + [0.0])
    final = tf.dc_gain()
    if final is not None and math.isfinite(final):
        ymin, ymax = min(ymin, final), max(ymax, final)
    pad = (ymax - ymin) * 0.08 or 0.5
    fx, fy = draw_axes(
        sc, x, y, w, h, (0.0, ts[-1]), (ymin - pad * 0, ymax + pad), title=title, xlabel="t (s)"
    )
    if final is not None and math.isfinite(final):
        sc.line((fx(0), fy(final)), (fx(ts[-1]), fy(final)), stroke="muted", dash="dash", width=1.0)
    curve(sc, [(fx(t), fy(v)) for t, v in zip(ts, ys, strict=False)])
    peak = max(ys)
    overshoot = None
    if final and abs(final) > 1e-9 and math.isfinite(final):
        overshoot = max(0.0, (peak - final) / abs(final) * 100)
    return {"t_end": ts[-1], "final_value": final, "peak": peak, "overshoot_percent": overshoot}


# --- Bode -------------------------------------------------------------------------------------


def bode_range(tf: Rat) -> tuple[float, float]:
    mags = [abs(z) for z in [*tf.poles(), *tf.zeros()] if abs(z) > 1e-12]
    if not mags:
        return 0.1, 100.0
    lo = 10 ** (math.floor(math.log10(min(mags))) - 1)
    hi = 10 ** (math.ceil(math.log10(max(mags))) + 1)
    return lo, max(hi, lo * 100)


def draw_bode(sc: Scene, x: float, y: float, w: float, h: float, tf: Rat) -> dict:
    lo, hi = bode_range(tf)
    n = 240
    ws = [
        10 ** (math.log10(lo) + (math.log10(hi) - math.log10(lo)) * k / (n - 1)) for k in range(n)
    ]
    mag: list[float] = []
    phase: list[float] = []
    last = None
    for wv in ws:
        try:
            v = tf(1j * wv)
        except ZeroDivisionError:
            mag.append(float("nan"))
            phase.append(float("nan"))
            continue
        mag.append(20 * math.log10(max(abs(v), 1e-300)))
        ph = math.degrees(cmath.phase(v))
        if last is not None:
            while ph - last > 180:
                ph -= 360
            while ph - last < -180:
                ph += 360
        last = ph
        phase.append(ph)
    finite_m = [m for m in mag if math.isfinite(m)] or [0.0]
    m_lo, m_hi = min(finite_m), max(finite_m)
    pad = max((m_hi - m_lo) * 0.1, 3.0)
    fx, fy = draw_axes(
        sc, x, y, w, h, (lo, hi), (m_lo - pad, m_hi + pad), title="Bode", ylabel="dB", log_x=True
    )
    curve(sc, [(fx(wv), fy(m)) for wv, m in zip(ws, mag, strict=False)])
    finite_p = [p for p in phase if math.isfinite(p)] or [0.0]
    p_lo, p_hi = min(finite_p), max(finite_p)
    ppad = max((p_hi - p_lo) * 0.1, 10.0)
    y2 = y + h + 36
    gx, gy = draw_axes(
        sc,
        x,
        y2,
        w,
        h,
        (lo, hi),
        (p_lo - ppad, p_hi + ppad),
        ylabel="deg",
        xlabel="rad/s",
        log_x=True,
    )
    curve(sc, [(gx(wv), gy(p)) for wv, p in zip(ws, phase, strict=False)], role="signal")
    return {"omega_range": [lo, hi]}
