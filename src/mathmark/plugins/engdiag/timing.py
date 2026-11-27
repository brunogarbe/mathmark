"""``eng-timing``: digital timing diagrams and register bit fields from WaveDrom's WaveJSON.

The body is WaveJSON, so sources written for WaveDrom paste in unchanged (JSON, or YAML flow
syntax with unquoted keys)::

    { "signal": [
      { "name": "clk",  "wave": "p......." },
      { "name": "mosi", "wave": "x=.=.=.x", "data": ["CMD", "ADDR", "DATA"] }
    ]}

Supported wave characters: ``p P n N`` clocks, ``0 1 x z`` levels, ``= 2..9`` data, ``u d h l``
weak levels, ``.`` (repeat) and ``|`` (a gap), with ``data``, ``phase``, ``period``, ``node``,
``head`` (``text``, ``tick``, ``tock``), ``foot``, ``config.hscale``, ``edge`` and bit fields
(``{"reg": [{"bits": 8, "name": "ID", "attr": "RW"}]}``).
"""

from __future__ import annotations

import json
import re
from typing import Any

import yaml

from . import textfmt
from .envelope import EngDiagError, Header
from .model import Diagram, cap
from .scene import Point, Scene, vperp, vsub, vunit

KEYS: tuple[str, ...] = ()
SHOWS = ("diagram",)

MAX_SIGNALS = 200
MAX_WAVE = 400
LANE_H = 30.0
HIGH, LOW, MID = -9.0, 9.0, 0.0
SLOPE = 3.0
DATA_FILL = {"2": "ray", "3": "accent", "4": "reaction", "5": "signal", "6": "load", "7": "warn"}
WAVE_CHARS = set("pPnN01xz=2345679.|udhl8")


def _load(body: str) -> dict[str, Any]:
    text = body.strip()
    if not text:
        raise EngDiagError(
            "write a WaveJSON object such as { signal: [{ name: clk, wave: 'p...' }] }"
        )
    try:
        data = json.loads(text)
    except ValueError:
        try:
            data = yaml.safe_load(text)
        except yaml.YAMLError as exc:
            problem = getattr(exc, "problem", None) or str(exc)
            mark = getattr(exc, "problem_mark", None)
            raise EngDiagError(
                f"the WaveJSON could not be read ({problem})", mark.line + 1 if mark else None
            ) from None
    if not isinstance(data, dict):
        raise EngDiagError("WaveJSON must be an object with a `signal` or `reg` list")
    return data


class _Row:
    """One signal lane: its wave string and drawing options."""

    def __init__(
        self,
        name: str,
        wave: str,
        data: list[str],
        phase: float,
        period: float,
        node: str,
        depth: int,
    ) -> None:
        self.name, self.wave, self.data, self.phase = name, wave, data, phase
        self.period, self.node, self.depth = period, node, depth


def _flatten(items: list[Any], depth: int, rows: list[Any]) -> None:
    first = True
    for item in items:
        if isinstance(item, list):
            label = ""
            body = item
            if item and isinstance(item[0], str):
                label, body = item[0], item[1:]
            rows.append(("open", label, depth))
            _flatten(body, depth + 1, rows)
            rows.append(("close", label, depth))
        elif isinstance(item, dict):
            if not item:
                rows.append(_Row("", "", [], 0, 1, "", depth))
                continue
            wave = str(item.get("wave", ""))
            if len(wave) > MAX_WAVE:
                raise EngDiagError(
                    f"signal {item.get('name', '')!r}: the wave is longer than {MAX_WAVE}"
                )
            bad = sorted({c for c in wave if c not in WAVE_CHARS})
            if bad:
                raise EngDiagError(
                    f"signal {item.get('name', '')!r}: unknown wave character {bad[0]!r} "
                    "(use p P n N 0 1 x z = 2-9 u d h l . |)"
                )
            data = item.get("data", [])
            if isinstance(data, str):
                data = data.split()
            try:
                phase = float(item.get("phase", 0))
                period = float(item.get("period", 1))
            except (TypeError, ValueError):
                raise EngDiagError(
                    f"signal {item.get('name', '')!r}: phase and period must be numbers"
                ) from None
            if not 0 < period <= 16:
                raise EngDiagError("period must be between 0 and 16")
            rows.append(
                _Row(
                    str(item.get("name", "")),
                    wave,
                    [str(d) for d in data],
                    phase,
                    period,
                    str(item.get("node", "")),
                    depth,
                )
            )
        elif isinstance(item, str) and first:
            continue
        else:
            raise EngDiagError(f"cannot read the signal entry {item!r}")
        first = False


# --- drawing one wave -------------------------------------------------------------------------


def _level_y(state: str) -> float:
    return {"1": HIGH, "h": HIGH, "u": HIGH, "0": LOW, "l": LOW, "d": LOW}.get(state, MID)


def _expand(wave: str) -> list[tuple[str, int, bool]]:
    """Runs of ``(state, cycles, gaps)``; ``.`` extends the previous state, ``|`` marks a gap."""
    runs: list[list[Any]] = []
    for ch in wave:
        if ch == ".":
            if not runs:
                raise EngDiagError("a wave cannot start with `.`")
            runs[-1][1] += 1
        elif ch == "|":
            if not runs:
                raise EngDiagError("a wave cannot start with `|`")
            runs[-1][1] += 1
            runs[-1][2].append(runs[-1][1] - 1)
        else:
            runs.append([ch, 1, []])
    return [(r[0], r[1], r[2]) for r in runs]  # type: ignore[misc]


def draw_wave(sc: Scene, row: _Row, x0: float, yc: float, hs: float) -> None:
    cw = hs * row.period
    x = x0 - row.phase * cw
    data = list(row.data)
    prev_end = None  # level (relative to the lane centre) where the previous state ended
    for state, cycles, gaps in _expand(row.wave):
        xs, xe = x, x + cycles * cw
        x = xe
        if state in "pPnN":
            for k in range(cycles):
                a = xs + k * cw
                hi = state in "pP"
                y_hi, y_lo = yc + HIGH, yc + LOW
                first, second = (y_lo, y_hi) if hi else (y_hi, y_lo)
                pts = [
                    (a, first),
                    (a, second),
                    (a + cw / 2, second),
                    (a + cw / 2, first),
                    (a + cw, first),
                ]
                if k == 0 and prev_end is not None:
                    pts[0] = (a, yc + prev_end)  # join the previous state
                sc.line(*pts, width=1.6)
                if state in "PN" and k == 0:
                    sc.arrow(
                        (a - 5, yc - 13),
                        (a, yc + (HIGH if hi else LOW)),
                        role="accent",
                        width=1.2,
                        head=5,
                    )
            prev_end = LOW if state in "pP" else HIGH
            _gap_marks(sc, gaps, xs, cw, yc)
            continue
        if state in "01udhlz":
            y = yc + _level_y(state)
            joining = prev_end is not None and prev_end != _level_y(state)
            start = [(xs, yc + prev_end)] if joining else []
            pts = [*start, (xs + (SLOPE if joining else 0), y), (xe, y)]
            dash = "dash" if state in "udhl" else ""
            sc.line(
                *pts,
                width=1.6 if state != "z" else 1.2,
                dash=dash,
                stroke="muted" if state == "z" else "fg",
            )
            prev_end = _level_y(state)
        else:  # x or data
            top, bot, mid = yc + HIGH, yc + LOW, yc
            s = min(SLOPE + 1.5, (xe - xs) / 3)
            if state == "x":
                sc.poly(
                    [
                        (xs, mid),
                        (xs + s, top),
                        (xe - s, top),
                        (xe, mid),
                        (xe - s, bot),
                        (xs + s, bot),
                    ],
                    stroke="muted",
                    fill="faint",
                    width=1.2,
                )
                sc.line((xs + s, bot), (xe - s, top), stroke="muted", width=0.8)
                sc.line((xs + s, top), (xe - s, bot), stroke="muted", width=0.8)
            else:
                fill = DATA_FILL.get(state)
                sc.poly(
                    [
                        (xs, mid),
                        (xs + s, top),
                        (xe - s, top),
                        (xe, mid),
                        (xe - s, bot),
                        (xs + s, bot),
                    ],
                    fill=fill,
                    width=1.6,
                )
                if fill:
                    sc.poly(
                        [
                            (xs, mid),
                            (xs + s, top),
                            (xe - s, top),
                            (xe, mid),
                            (xe - s, bot),
                            (xs + s, bot),
                        ],
                        stroke=None,
                        fill=fill,
                        opacity=0.3,
                    )
                if data:
                    sc.text(((xs + xe) / 2, mid), data.pop(0), size=11)
            prev_end = MID
        _gap_marks(sc, gaps, xs, cw, yc)


def _gap_marks(sc: Scene, gaps: list[int], xs: float, cw: float, yc: float) -> None:
    for g in gaps:
        gx = xs + (g + 0.5) * cw
        sc.poly(
            [(gx - 3, yc + 11), (gx + 5, yc - 11), (gx + 9, yc - 11), (gx + 1, yc + 11)],
            stroke=None,
            fill="bg",
        )
        sc.line((gx - 3, yc + 11), (gx + 5, yc - 11), width=1.2)
        sc.line((gx + 1, yc + 11), (gx + 9, yc - 11), width=1.2)


# --- signals ----------------------------------------------------------------------------------


def _edges(sc: Scene, edges: list[Any], nodes: dict[str, Point]) -> None:
    for spec in edges:
        m = re.fullmatch(r"\s*(\w)\s*(<?-?[~|]?-?[|]?>|<->|-{1,2}|~)\s*(\w)\s*(.*)", str(spec))
        if not m or m.group(1) not in nodes or m.group(3) not in nodes:
            raise EngDiagError(
                f"cannot read the edge {spec!r}; use `a->b text` with node letters from `node`"
            )
        a, b = nodes[m.group(1)], nodes[m.group(3)]
        shape, label = m.group(2), m.group(4).strip()
        both = shape.startswith("<")
        arrow = ">" in shape
        d = vsub(b, a)
        n = max((d[0] ** 2 + d[1] ** 2) ** 0.5, 1e-6)
        if "~" in shape:
            c = (
                (a[0] + b[0]) / 2 + vperp(vunit(d))[0] * n * 0.18,
                (a[1] + b[1]) / 2 + vperp(vunit(d))[1] * n * 0.18,
            )
            pts = [
                (
                    (1 - t) ** 2 * a[0] + 2 * (1 - t) * t * c[0] + t**2 * b[0],
                    (1 - t) ** 2 * a[1] + 2 * (1 - t) * t * c[1] + t**2 * b[1],
                )
                for t in [k / 14 for k in range(15)]
            ]
            sc.line(*pts[:-2], stroke="accent", width=1.2)
            sc.arrow(pts[-3], b, role="accent", width=1.2, head=6)
        elif "|" in shape:
            mid_x = (a[0] + b[0]) / 2
            if shape.startswith("-|"):
                pts = [a, (b[0], a[1]), b]
            else:
                pts = [a, (mid_x, a[1]), (mid_x, b[1]), b]
            sc.line(*pts[:-1], stroke="accent", width=1.2)
            sc.arrow(pts[-2], b, role="accent", width=1.2, head=6)
        elif arrow:
            sc.arrow(a, b, role="accent", width=1.2, head=6, both=both)
        else:
            sc.line(a, b, stroke="accent", width=1.2)
        if label:
            mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            sc.text((mid[0] + 4, mid[1] - 7), label, size=10.5, fill="accent", anchor="start")


def _signals(header: Header, data: dict[str, Any], sc: Scene, diagram: Diagram) -> None:
    items = data["signal"]
    if not isinstance(items, list):
        raise EngDiagError("`signal` must be a list of { name, wave } entries")
    rows: list[Any] = []
    _flatten(items, 0, rows)
    real = [r for r in rows if isinstance(r, _Row)]
    cap(len(real), MAX_SIGNALS, "signals")
    cfg = data.get("config") or {}
    try:
        hscale = float(cfg.get("hscale", 1)) if isinstance(cfg, dict) else 1.0
    except (TypeError, ValueError):
        raise EngDiagError("config.hscale must be a number") from None
    hs = 30.0 * max(0.3, min(hscale, 6.0))
    cycles = max(
        (sum(c for _, c, _ in _expand(r.wave)) * r.period if r.wave else 0 for r in real), default=1
    )
    name_w = max((textfmt.text_width(r.name, 12) for r in real), default=0) + 14
    depth_max = max((r.depth for r in real), default=0)
    left = name_w + 18 * depth_max + 14
    head = data.get("head") if isinstance(data.get("head"), dict) else {}
    foot = data.get("foot") if isinstance(data.get("foot"), dict) else {}
    top = 14.0
    if head.get("text"):
        sc.text((left, top), str(head["text"]), size=13, anchor="start", bold=True)
        top += 20
    ticks = head.get("tick", head.get("tock"))
    first = head.get("tick") is not None or head.get("tock") is not None
    if first:
        start = float(ticks) if isinstance(ticks, (int, float)) else 0.0
        for k in range(int(cycles)):
            lab = str(int(start + k)) if isinstance(ticks, (int, float)) else str(k)
            sc.text((left + (k + 0.5) * hs, top), lab, size=10, fill="muted")
        top += 14
    y = top + LANE_H / 2
    nodes: dict[str, Point] = {}
    group_stack: list[tuple[str, float, int]] = []
    group_marks: list[tuple[str, float, float, int]] = []
    for r in rows:
        if isinstance(r, tuple):
            if r[0] == "open":
                group_stack.append((r[1], y - LANE_H / 2, r[2]))
            else:
                label, y0, depth = group_stack.pop()
                group_marks.append((label, y0, y - LANE_H / 2, depth))
            continue
        if r.wave:
            sc.line((left, y + 13), (left + cycles * hs, y + 13), stroke="faint", width=0.6)
            draw_wave(sc, r, left, y, hs)
        if r.name:
            sc.text((left - 8, y), r.name, size=12, anchor="end")
        for k, ch in enumerate(r.node):
            if ch != ".":
                pt = (left + (k - r.phase) * hs * r.period, y)
                nodes[ch] = pt
                sc.text((pt[0] + 5, pt[1] - 13), ch, size=9, fill="muted")
        y += LANE_H
    for label, y0, y1, depth in group_marks:
        x = 14 + depth * 18
        sc.line((x, y0 + 4), (x, y1 - 4), width=1.4)
        if label:
            sc.text((x - 7, (y0 + y1) / 2), label, size=11, rotate=-90)
    edges = data.get("edge")
    if isinstance(edges, list):
        _edges(sc, edges, nodes)
    if foot.get("text"):
        sc.text((left, y + 8), str(foot["text"]), size=11, anchor="start", fill="muted")
    for r in real:
        if r.name:
            diagram.summary.append(f"{r.name}: {r.wave}" + (f" data={r.data}" if r.data else ""))
    sc.title = header.label or str(head.get("text") or "Timing diagram")


# --- bit fields -------------------------------------------------------------------------------


def _register(header: Header, data: dict[str, Any], sc: Scene, diagram: Diagram) -> None:
    fields = data["reg"]
    if not isinstance(fields, list) or not fields:
        raise EngDiagError("`reg` must be a list of { bits, name, attr } fields")
    cfg = data.get("config") if isinstance(data.get("config"), dict) else {}
    total = 0
    items: list[tuple[int, int, str, str, str]] = []
    for f in fields:
        if not isinstance(f, dict) or "bits" not in f:
            raise EngDiagError(f"each register field needs `bits`, got {f!r}")
        try:
            bits = int(f["bits"])
        except (TypeError, ValueError):
            raise EngDiagError(f"`bits` must be a whole number, got {f['bits']!r}") from None
        if not 1 <= bits <= 128:
            raise EngDiagError("a field has 1 to 128 bits")
        name = "" if f.get("name") is None else str(f["name"])
        attr = "" if f.get("attr") is None else str(f["attr"])
        kind = "" if f.get("type") is None else str(f["type"])
        items.append((total, bits, name, attr, kind))
        total += bits
    try:
        width_bits = int(cfg.get("bits", total))
        lanes = max(1, int(cfg.get("lanes", 1)))
    except (TypeError, ValueError):
        raise EngDiagError("config.bits and config.lanes must be whole numbers") from None
    width_bits = max(width_bits, total)
    if width_bits > 512 or lanes > 16:
        raise EngDiagError("a register has at most 512 bits in 16 lanes")
    per = -(-width_bits // lanes)
    bw = max(14.0, min(26.0, 640.0 / per))
    lane_h, y = 44.0, 24.0
    fills = ["ray", "accent", "reaction", "signal", "load", "warn"]
    for lane in range(lanes):
        lo, hi = lane * per, (lane + 1) * per - 1
        ytop = y + lane * (lane_h + 30)
        for bit in range(lo, min(hi, width_bits - 1) + 1):
            col = hi - bit
            if bit in (lo, hi) or per <= 16:
                sc.text((8 + col * bw + bw / 2, ytop - 8), str(bit), size=9.5, fill="muted")
        sc.rect(8, ytop, per * bw, lane_h, width=1.6)
        for idx, (start, bits, name, attr, kind) in enumerate(items):
            a, b = max(start, lo), min(start + bits - 1, hi)
            if a > b:
                continue
            x1 = 8 + (hi - b) * bw
            w = (b - a + 1) * bw
            if kind:
                fill = fills[(int(kind) if kind.isdigit() else idx) % len(fills)]
                sc.rect(x1, ytop, w, lane_h, stroke=None, fill=fill, opacity=0.22)
            sc.line((x1, ytop), (x1, ytop + lane_h), width=1.6)  # the field's left edge
            if name:
                sc.text((x1 + w / 2, ytop + lane_h / 2), name, size=12)
            if attr:
                sc.text((x1 + w / 2, ytop + lane_h + 11), attr, size=10, fill="muted")
    for start, bits, name, attr, _ in items:
        diagram.summary.append(f"bits {start + bits - 1}:{start} {name} {attr}".rstrip())
    sc.title = header.label or "Register"


def build(header: Header, body: str) -> Diagram:
    data = _load(body)
    sc = Scene()
    diagram = Diagram(sc)
    if "signal" in data and "reg" in data:
        raise EngDiagError("use either `signal` (waveforms) or `reg` (bit fields) in one block")
    if "signal" in data:
        _signals(header, data, sc, diagram)
    elif "reg" in data:
        _register(header, data, sc, diagram)
    else:
        raise EngDiagError(
            "WaveJSON needs a `signal` list (waveforms) or a `reg` list (bit fields)"
        )
    if header.title and not sc.title:
        sc.title = header.title
    sc.desc = "; ".join(diagram.summary[:12])
    return diagram
