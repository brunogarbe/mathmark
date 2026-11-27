"""``eng-optics``: ray diagrams, lens layouts and laser benches.

Three modes, chosen with ``mode:`` in the header:

``paraxial`` (default)  textbook ray diagrams: thin lenses, mirrors and stops placed along the axis
    with ``@``; the image is found with ray-transfer matrices::

        object  h=5mm             @0
        lens    L1 f=50mm D=25mm  @100mm
        image   auto
        rays    principal

``sequential``  real lens layouts from a surface table (see ``optics_seq``).

``bench``  components at ``@(x, y)`` on a table, seen from above, joined by ``beam`` chains::

        laser   L    @(0,0)        dir=right
        bs      BS   @(150mm,0)    45deg  "50:50"
        mirror  M1   @(300mm,0)    normal=left
        beam    L -> BS -> M1 -> BS

Light travels left to right along the axis. Each position is a length (millimetres by default).
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field

from .envelope import EngDiagError, Header
from .model import Diagram, cap, keyword_args, point_arg, statements, words
from .scene import Point, Scene, lerp, math_dir, vadd, vlen, vmul, vperp, vsub, vunit
from .units import UnitError, quantity

KEYS = ("mode",)
SHOWS = ("diagram", "layout", "image", "spot")
MODES = ("paraxial", "sequential", "bench")
MAX_ELEMENTS = 60


def _q(text: str, expect: str, what: str, line: int):
    try:
        return quantity(text, expect, "mm" if expect == "length" else None)
    except UnitError as exc:
        raise EngDiagError(f"{what}: {exc}", line) from None


def _at(tokens: list[str], line: int) -> tuple[str | None, list[str]]:
    """Pull the ``@position`` token out of a statement."""
    for i, t in enumerate(tokens):
        if t.startswith("@"):
            return t[1:], tokens[:i] + tokens[i + 1 :]
    return None, tokens


# --- paraxial -----------------------------------------------------------------------------------


@dataclass
class Element:
    kind: str  # object | lens | mirror | stop
    name: str
    z: float  # metres
    f: float | None = None
    diameter: float | None = None
    height: float = 0.0
    line: int = 0


@dataclass
class Ray:
    points: list[Point] = field(default_factory=list)  # (z, y) in metres
    u: float = 0.0  # slope dy/ds along the direction of travel
    role: str = "ray"
    blocked: bool = False
    direction: float = 1.0  # +1 travelling toward +z, -1 after a mirror


def parse_paraxial(body: str) -> tuple[list[Element], dict[str, str]]:
    elements: list[Element] = []
    options: dict[str, str] = {}
    for line, text in statements(body):
        tokens = words(text)
        head = tokens[0].lower()
        pos, rest = _at(tokens[1:], line)
        rest, named = keyword_args(rest)
        if head == "object":
            if pos is None or "h" not in named:
                raise EngDiagError("write `object h=5mm @0`", line)
            elements.append(
                Element(
                    "object",
                    "object",
                    _q(pos, "length", "object", line).value,
                    height=_q(named["h"], "length", "object", line).value,
                    line=line,
                )
            )
        elif head in ("lens", "mirror", "stop"):
            if not rest or pos is None:
                raise EngDiagError(f"write `{head} NAME f=50mm D=25mm @100mm`", line)
            f = None
            if "f" in named:
                f = _q(named["f"], "length", rest[0], line).value
            elif "R" in named and head == "mirror":
                f = _q(named["R"], "length", rest[0], line).value / 2
            if head in ("lens", "mirror") and (f is None or f == 0):
                raise EngDiagError(
                    f"`{head} {rest[0]}` needs a focal length `f=` (negative for diverging)", line
                )
            d = _q(named["D"], "length", rest[0], line).value if "D" in named else None
            if head == "stop" and d is None:
                raise EngDiagError(f"`stop {rest[0]}` needs a diameter `D=`", line)
            elements.append(
                Element(head, rest[0], _q(pos, "length", rest[0], line).value, f, d, line=line)
            )
        elif head == "image":
            options["image"] = (rest[0] if rest else "auto").lower()
        elif head == "rays":
            options["rays"] = (rest[0] if rest else "principal").lower()
            if "n" in named:
                options["n"] = named["n"]
        else:
            raise EngDiagError(
                f"unknown statement `{head}` in a paraxial diagram "
                "(use object, lens, mirror, stop, image, rays)",
                line,
            )
        cap(len(elements), MAX_ELEMENTS, "elements", line)
    if not any(e.kind == "object" for e in elements):
        raise EngDiagError("add an object: `object h=5mm @0`")
    optical = [e for e in elements if e.kind in ("lens", "mirror")]
    if not optical:
        raise EngDiagError("add a `lens` or `mirror`")
    return elements, options


def trace(
    rays: list[Ray], elements: list[Element], z0: float, y0: float, d0: float = 1.0
) -> list[tuple[float, float, float]]:
    """Trace every ray in place; returns, for each, the final (position, slope, direction)."""
    ordered = sorted((e for e in elements if e.kind != "object"), key=lambda e: e.z)
    finals = []
    for ray in rays:
        z, y, u, d = z0, y0, ray.u, d0
        ray.points = [(z, y)]
        queue = ordered if d > 0 else list(reversed(ordered))
        for el in queue:
            if (el.z - z) * d <= 1e-12:
                continue
            y += u * abs(el.z - z)
            z = el.z
            ray.points.append((z, y))
            if el.diameter is not None and abs(y) > el.diameter / 2 + 1e-12:
                ray.blocked = True
                break
            if el.kind in ("lens", "mirror") and el.f:
                u -= y / el.f
                if el.kind == "mirror":
                    d = -d
                    queue = [e for e in ordered if (e.z - z) * d > 1e-12]
                    queue = sorted(queue, key=lambda e: e.z, reverse=d < 0)
        finals.append((z, y, u) if not ray.blocked else (z, y, math.nan))
        ray.u, ray.direction = u, d
    return finals


def _first_optical(elements: list[Element]) -> Element:
    return min((e for e in elements if e.kind in ("lens", "mirror")), key=lambda e: e.z)


def build_paraxial(header: Header, body: str) -> Diagram:
    elements, options = parse_paraxial(body)
    obj = next(e for e in elements if e.kind == "object")
    first = _first_optical(elements)
    a = first.z - obj.z
    if a <= 0:
        raise EngDiagError("the object must lie to the left of the first lens or mirror")
    f = first.f or 1.0
    h = obj.height
    mode = options.get("rays", "principal")
    rays: list[Ray] = []
    if mode == "principal":
        rays = [
            Ray(u=0.0, role="ray"),
            Ray(u=-h / a, role="accent"),
            Ray(u=h / (f - a) if abs(f - a) > 1e-12 else 0.0, role="signal"),
        ]
    elif mode == "fan":
        n = int(options.get("n", 5))
        if not 2 <= n <= 15:
            raise EngDiagError("`rays fan n=5`: n is between 2 and 15")
        half = (first.diameter or 2 * abs(h) * 2) / 2
        for k in range(n):
            y_lens = -half + 2 * half * k / (n - 1)
            rays.append(Ray(u=(y_lens - h) / a, role="ray"))
    else:
        raise EngDiagError("`rays` is principal or fan")
    finals = trace(rays, elements, obj.z, h)
    # the image from the first two rays that were not blocked
    ok = [
        (r, fin)
        for r, fin in zip(rays, finals, strict=False)
        if not r.blocked and math.isfinite(fin[2])
    ]
    image: dict[str, float | bool] | None = None
    diagram = Diagram(Scene())
    last_z = max(e.z for e in elements)
    if len(ok) >= 2 and options.get("image", "auto") != "none":
        (ra, fa), (_, fb) = ok[0], ok[1]
        direction = ra.direction
        zA, yA, uA = fa
        zB, yB, uB = fb
        if abs(uA - uB) > 1e-12 and abs(zA - zB) < 1e-9:
            s = (yB - yA) / (uA - uB)
            z_img = zA + direction * s
            y_img = yA + uA * s
            image = {
                "z": z_img,
                "y": y_img,
                "real": s > 0,
                "magnification": y_img / h,
                "direction": direction,
            }
            last_z = max(last_z, z_img)
    notes = diagram.notes
    for r in rays:
        if r.blocked:
            notes.append("a ray misses a lens, mirror or stop (it is drawn up to the edge)")
            break
    _draw_paraxial(diagram.scene, elements, rays, image, obj)
    if image is not None:
        where = image["z"] - first.z
        kind = "real" if image["real"] else "virtual"
        orient = "inverted" if image["magnification"] < 0 else "upright"
        mm = lambda v: f"{v * 1000:.4g} mm"  # noqa: E731
        side = "after" if where >= 0 else "before"
        text = (
            f"image: {mm(abs(where))} {side} {first.name} ({kind}, {orient}), "
            f"magnification {image['magnification']:.3g}×"  # noqa: RUF001
        )
        diagram.summary.append(text)
        diagram.results["image"] = {
            "position_mm": image["z"] * 1000,
            "height_mm": image["y"] * 1000,
            "magnification": image["magnification"],
            "real": bool(image["real"]),
        }
        if header.solve or "image" in header.show:
            x0, y0, x1, y1 = diagram.scene.bbox()
            diagram.scene.text(((x0 + x1) / 2, y1 + 30), text, size=12.5)
    elif len(ok) >= 2:
        diagram.summary.append("the rays leave parallel: the image is at infinity")
    for e in elements:
        what = {
            "object": f"object {e.height * 1000:.4g} mm high",
            "lens": f"lens f = {e.f * 1000 if e.f else 0:.4g} mm",
            "mirror": f"mirror f = {e.f * 1000 if e.f else 0:.4g} mm",
            "stop": f"stop D = {(e.diameter or 0) * 1000:.4g} mm",
        }[e.kind]
        diagram.summary.append(f"{e.name}: {what} at z = {e.z * 1000:.4g} mm")
    diagram.scene.title = header.label or "Ray diagram"
    diagram.scene.desc = "; ".join(diagram.summary[:8])
    return diagram


def _draw_paraxial(
    sc: Scene, elements: list[Element], rays: list[Ray], image: dict | None, obj: Element
) -> None:
    zs = [e.z for e in elements] + ([image["z"]] if image else [])
    zmin, zmax = min(zs), max(zs)
    sz = 560.0 / max(zmax - zmin, 1e-6)  # pixels per metre along the axis
    lens_half = [e.diameter / 2 for e in elements if e.kind in ("lens", "mirror") and e.diameter]
    reach = [abs(obj.height) * 1.2] + ([abs(image["y"]) * 1.1] if image else [])
    if lens_half:
        ymax = max(lens_half + reach)
    else:  # no apertures given: fit the rays that reach the lenses
        ymax = max(reach + [abs(p[1]) * 1.1 for r in rays for p in r.points])
    sy = 85.0 / max(ymax, 1e-12)  # pixels per metre across the axis (stretched, as in textbooks)

    def X(z: float) -> float:
        return (z - zmin) * sz

    def Y(y: float) -> float:
        return -y * sy

    def extend(p: Point, u: float, direction: float, px: float) -> Point:
        """Continue from pixel point *p* by *px* pixels along the axis with slope *u*."""
        return (p[0] + direction * px, p[1] - u * px * sy / sz)

    sc.line(
        (X(zmin) - 50, 0), (X(zmax) + 90, 0), stroke="muted", width=1.2, dash="dash"
    )  # the axis
    one_lens = sum(1 for e in elements if e.kind in ("lens", "mirror")) == 1
    for e in elements:
        half_px = (e.diameter / 2 if e.diameter else ymax) * sy
        if e.kind == "object":
            sc.arrow((X(e.z), 0), (X(e.z), Y(e.height)), role="accent", width=2.6, head=10)
            sc.text((X(e.z), 14), "object", size=11.5, fill="muted")
        elif e.kind == "lens":
            _lens(sc, X(e.z), half_px, (e.f or 0) > 0)
            sc.text((X(e.z), half_px + 16), e.name, size=12.5, bold=True)
            if one_lens and e.f:
                for sign, name in ((-1, "F"), (1, "F′")):
                    fx = X(e.z + sign * abs(e.f))
                    sc.dot((fx, 0), 3.2)
                    sc.text((fx, 14), name, size=11.5, fill="muted")
        elif e.kind == "mirror":
            sc.line((X(e.z), -half_px), (X(e.z), half_px), width=3.0)
            for k in range(-4, 5):
                y = k * half_px / 4
                sc.line((X(e.z), y), (X(e.z) + 9, y + 8), stroke="muted", width=1.2)
            sc.text((X(e.z), half_px + 16), e.name, size=12.5, bold=True)
        else:  # stop: two jaws leaving the aperture open
            half = (e.diameter or 0) / 2 * sy
            sc.line((X(e.z), -half), (X(e.z), -half - 22), width=3.0)
            sc.line((X(e.z), half), (X(e.z), half + 22), width=3.0)
            sc.text((X(e.z), half + 38), e.name, size=12, fill="muted")
    for ray in rays:
        pts = [(X(z), Y(y)) for z, y in ray.points]
        if len(pts) >= 2:
            sc.line(*pts, stroke=ray.role, width=1.7)
            _mid_arrow(sc, pts, ray.role)
        if ray.blocked or not pts:
            continue
        last = pts[-1]
        if image is not None and image["real"]:
            target = (X(image["z"]), Y(image["y"]))
            sc.line(last, target, stroke=ray.role, width=1.7)
            _mid_arrow(sc, [last, target], ray.role)
            sc.line(target, extend(target, ray.u, ray.direction, 26), stroke=ray.role, width=1.7)
        elif image is not None:  # virtual image: the rays diverge, their extensions meet behind
            sc.line(last, extend(last, ray.u, ray.direction, 90), stroke=ray.role, width=1.7)
            sc.line(last, (X(image["z"]), Y(image["y"])), stroke=ray.role, width=1.1, dash="dash")
        else:
            sc.line(last, extend(last, ray.u, ray.direction, 90), stroke=ray.role, width=1.7)
    if image is not None:
        ix = X(image["z"])
        sc.arrow(
            (ix, 0),
            (ix, Y(image["y"])),
            role="accent",
            width=2.6,
            head=10,
            dash="" if image["real"] else "dash",
        )
        below = image["y"] > 0  # label on the side away from the arrow
        sc.text(
            (ix, 14 if below else -14),
            "image" if image["real"] else "virtual image",
            size=11.5,
            fill="muted",
        )


def _lens(sc: Scene, x: float, half: float, converging: bool) -> None:
    """A thin lens: a line with arrowheads pointing outward (converging) or inward (diverging)."""
    sc.line((x, -half), (x, half), width=2.4)
    for sign in (-1, 1):
        end = sign * half
        if converging:
            sc.line((x - 7, end - sign * 9), (x, end), (x + 7, end - sign * 9), width=2.4)
        else:
            sc.line((x - 7, end), (x, end - sign * 9), (x + 7, end), width=2.4)


def _mid_arrow(sc: Scene, pts: list[Point], role: str) -> None:
    if len(pts) < 2:
        return
    a, b = pts[-2], pts[-1]
    if vlen(vsub(b, a)) < 50:
        return
    m = lerp(a, b, 0.5)
    d = vunit(vsub(b, a))
    sc.arrow(vsub(m, vmul(d, 3)), vadd(m, vmul(d, 3)), role=role, width=1.7, head=8)


# --- bench ------------------------------------------------------------------------------------


@dataclass
class Part:
    kind: str
    name: str
    pos: Point  # metres
    direction: float | None = None  # degrees (laser / lens axis)
    normal: float | None = None  # degrees, the reflecting side (mirror) or the plane normal (bs)
    label: str = ""
    f: float | None = None
    line: int = 0


BENCH_KINDS = (
    "laser",
    "mirror",
    "bs",
    "lens",
    "camera",
    "detector",
    "photodiode",
    "waveplate",
    "iris",
    "block",
)
DIRS = {"right": 0.0, "up": 90.0, "left": 180.0, "down": 270.0}


def _angle(text: str, what: str, line: int) -> float:
    t = text.lower()
    if t in DIRS:
        return DIRS[t]
    try:
        return quantity(t.lstrip("@"), "angle", "deg").to("deg")
    except UnitError:
        raise EngDiagError(
            f"{what}: `{text}` is not left, right, up, down or an angle like 45deg", line
        ) from None


def parse_bench(body: str) -> tuple[dict[str, Part], list[tuple[list[str], int]]]:
    parts: dict[str, Part] = {}
    beams: list[tuple[list[str], int]] = []
    for line, text in statements(body):
        if text.lower().startswith("beam "):
            chain = [c.strip() for c in text[5:].split("->")]
            if len(chain) < 2 or not all(chain):
                raise EngDiagError("write `beam L -> BS -> M1`", line)
            beams.append((chain, line))
            continue
        tokens = words(text)
        kind = tokens[0].lower()
        if kind not in BENCH_KINDS:
            raise EngDiagError(
                f"unknown component `{kind}` (use {', '.join(BENCH_KINDS)} and `beam A -> B`)", line
            )
        pos_text, rest = _at(tokens[1:], line)
        rest, named = keyword_args(rest)
        if not rest or pos_text is None:
            raise EngDiagError(f"write `{kind} NAME @(x, y)`", line)
        name = rest[0]
        if name in parts:
            raise EngDiagError(f"`{name}` is defined twice", line)
        try:
            ax, ay = point_arg(pos_text)
        except EngDiagError:
            raise EngDiagError(
                f"{name}: write the position as @(x, y), for example @(150mm, 0)", line
            ) from None
        part = Part(
            kind,
            name,
            (_q(ax, "length", name, line).value, _q(ay, "length", name, line).value),
            line=line,
        )
        extra = rest[1:]
        if "dir" in named:
            part.direction = _angle(named["dir"], name, line)
        if "normal" in named:
            part.normal = _angle(named["normal"], name, line)
        for word in extra:
            if re.fullmatch(r"-?[\d.]+deg", word):
                part.normal = (
                    (_angle(word, name, line) + 90.0) % 360.0
                    if kind == "bs"
                    else _angle(word, name, line)
                )
            else:
                part.label = word
        if "f" in named:
            part.f = _q(named["f"], "length", name, line).value
        if kind == "mirror" and part.normal is None:
            raise EngDiagError(
                f"mirror `{name}` needs `normal=` (the way its reflecting face points: "
                "left, right, up, down or an angle)",
                line,
            )
        if kind == "bs" and part.normal is None:
            raise EngDiagError(
                f"beam splitter `{name}` needs a plane angle such as `45deg` (or `normal=`)", line
            )
        if kind == "laser" and part.direction is None:
            part.direction = 0.0
        parts[name] = part
        cap(len(parts), MAX_ELEMENTS, "components", line)
    if not parts:
        raise EngDiagError("place a component first, for example `laser L @(0,0) dir=right`")
    return parts, beams


def _reflect(d: Point, n: Point) -> Point:
    k = 2 * (d[0] * n[0] + d[1] * n[1])
    return (d[0] - k * n[0], d[1] - k * n[1])


def build_bench(header: Header, body: str) -> Diagram:
    parts, beams = parse_bench(body)
    diagram = Diagram(Scene())
    sc = diagram.scene
    xs = [p.pos[0] for p in parts.values()]
    ys = [p.pos[1] for p in parts.values()]
    span = max(max(xs) - min(xs), max(ys) - min(ys), 1e-6)
    S = min(600.0 / span, 4000.0)

    def P(p: Point) -> Point:
        return (p[0] * S, -p[1] * S)

    for chain, line in beams:
        for n in chain:
            if n not in parts:
                raise EngDiagError(
                    f"`{n}` in a beam is not a component (placed: {', '.join(parts)})", line
                )
    for part in parts.values():
        _draw_part(sc, part, P(part.pos))
    for chain, line in beams:
        for k in range(len(chain) - 1):
            a, b = parts[chain[k]], parts[chain[k + 1]]
            pa, pb = P(a.pos), P(b.pos)
            if vlen(vsub(pa, pb)) < 1e-6:
                raise EngDiagError(f"`{a.name}` and `{b.name}` are at the same place", line)
            direction = vunit((b.pos[0] - a.pos[0], b.pos[1] - a.pos[1]))
            _check_hop(diagram, parts, chain, k, direction, line)
            start = vadd(pa, vmul(vunit(vsub(pb, pa)), 13 if a.kind not in ("block",) else 0))
            end = vsub(pb, vmul(vunit(vsub(pb, pa)), 13))
            sc.line(start, end, stroke="ray", width=2.0)
            mid = lerp(start, end, 0.5)
            u = vunit(vsub(end, start))
            sc.arrow(vsub(mid, vmul(u, 4)), vadd(mid, vmul(u, 5)), role="ray", width=2.0, head=9)
    for chain, _ in beams:
        diagram.summary.append("beam " + " → ".join(chain))
    for p in parts.values():
        diagram.summary.append(
            f"{p.name}: {p.kind} at ({p.pos[0] * 1000:.4g} mm, {p.pos[1] * 1000:.4g} mm)"
        )
    sc.title = header.label or "Optical bench"
    sc.desc = "; ".join(diagram.summary[:10])
    return diagram


def _check_hop(
    diagram: Diagram, parts: dict[str, Part], chain: list[str], k: int, out_dir: Point, line: int
) -> None:
    """Check that the beam leaving ``chain[k]`` toward the next part obeys the law of reflection."""
    part = parts[chain[k]]
    if part.kind == "laser" and part.direction is not None:
        want = (math.cos(math.radians(part.direction)), math.sin(math.radians(part.direction)))
        if k == 0 and (out_dir[0] * want[0] + out_dir[1] * want[1]) < 0.999:
            diagram.notes.append(
                f"the laser {part.name} points {part.direction:.0f}° "
                f"but the beam is drawn toward {chain[1]}"
            )
        return
    if k == 0 or part.kind not in ("mirror", "bs"):
        return
    prev = parts[chain[k - 1]]
    d_in = vunit((part.pos[0] - prev.pos[0], part.pos[1] - prev.pos[1]))
    n = (math.cos(math.radians(part.normal or 0.0)), math.sin(math.radians(part.normal or 0.0)))
    expected = _reflect(d_in, n)
    cos = out_dir[0] * expected[0] + out_dir[1] * expected[1]
    through = out_dir[0] * d_in[0] + out_dir[1] * d_in[1]
    if part.kind == "mirror" and cos < 0.998:
        angle = math.degrees(math.atan2(expected[1], expected[0])) % 360
        diagram.notes.append(
            f"the beam at mirror {part.name} would leave at {angle:.0f}°, not toward {chain[k + 1]}"
        )
    if part.kind == "bs" and cos < 0.998 and through < 0.998:
        angle = math.degrees(math.atan2(expected[1], expected[0])) % 360
        diagram.notes.append(
            f"beam splitter {part.name} sends light on at {angle:.0f}° or straight on, "
            f"not toward {chain[k + 1]}"
        )


def _draw_part(sc: Scene, p: Part, c: Point) -> None:
    k = p.kind
    if k == "laser":
        a = math.radians(p.direction or 0.0)
        u, v = (math.cos(a), -math.sin(a)), (math.sin(a), math.cos(a))
        corners = [
            vadd(c, vadd(vmul(u, x), vmul(v, y)))
            for x, y in ((-26, -11), (13, -11), (13, 11), (-26, 11))
        ]
        sc.poly(corners, fill="faint", width=1.8)
        sc.dot(vadd(c, vmul(u, 13)), 2.5, "ray")
        sc.text(vadd(c, vmul(v, -26)), p.name, size=12.5, bold=True)
    elif k == "mirror":
        n = math_dir(p.normal or 0.0)  # screen vector of the reflecting normal
        t = vperp(n)
        a, b = vadd(c, vmul(t, 19)), vsub(c, vmul(t, 19))
        sc.line(a, b, width=3.2)
        for i in range(-3, 4):
            q = vadd(c, vmul(t, i * 5.5))
            sc.line(q, vsub(vadd(q, vmul(t, -3)), vmul(n, 8)), stroke="muted", width=1.2)
        # beyond the end of the mirror, so the label never sits on a beam
        end = vmul(t, 32 if (t[1] < -1e-6 or (abs(t[1]) < 1e-6 and t[0] > 0)) else -32)
        sc.text(vadd(c, end), p.name, size=12.5, bold=True)
    elif k == "bs":
        n = math_dir(p.normal or 0.0)
        t = vperp(n)
        sq = [
            vadd(c, vadd(vmul(t, x), vmul(n, y)))
            for x, y in ((-13, -13), (13, -13), (13, 13), (-13, 13))
        ]
        sc.poly(sq, fill="faint", width=1.6)
        sc.line(vsub(c, vmul(t, 17)), vadd(c, vmul(t, 17)), width=2.0, stroke="accent")
        sc.text(  # the lower-right corner, away from the beams along the axes
            vadd(c, (20, 26)),
            p.name + (f"  {p.label}" if p.label else ""),
            size=12.5,
            bold=True,
            anchor="start",
        )
    elif k == "lens":
        a = math.radians(p.direction or 0.0)
        t = (-math.sin(a), -math.cos(a))
        sc.line(vsub(c, vmul(t, 22)), vadd(c, vmul(t, 22)), width=2.4)
        sc.text(vadd(c, (0, -32)), p.name, size=12.5, bold=True)
    else:
        sc.rect(c[0] - 17, c[1] - 12, 34, 24, fill="faint", width=1.8, rx=2)
        sc.text(vadd(c, (0, 28)), p.name, size=12.5, bold=True)
        sc.text(
            c,
            {
                "camera": "cam",
                "detector": "det",
                "photodiode": "PD",
                "waveplate": "λ/4",
                "iris": "iris",
                "block": "",
            }.get(k, ""),
            size=10.5,
            fill="muted",
        )


# --- entry point ------------------------------------------------------------------------------


def build(header: Header, body: str) -> Diagram:
    mode = str(header.extra.get("mode", "paraxial")).lower()
    if mode not in MODES:
        raise EngDiagError(f"`mode` must be one of {', '.join(MODES)}, got {mode!r}")
    if mode == "paraxial":
        return build_paraxial(header, body)
    if mode == "bench":
        return build_bench(header, body)
    from .optics_seq import build as build_sequential

    return build_sequential(header, body)
