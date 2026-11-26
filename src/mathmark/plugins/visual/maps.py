"""Validated map data, provider URLs and a local schematic fallback. Never fetches map data."""

from __future__ import annotations

import hashlib
import html
import json
import math
import re
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlencode, urlsplit

ENGINES = {"leaflet", "google-embed", "static"}
MODES = {"place", "view", "directions", "search", "streetview"}
OSM_URL = "https://tile.openstreetmap.org/{z}/{x}/{y}.png"
OSM_CREDIT = "OpenStreetMap contributors"
FIELDS = {
    "engine",
    "center",
    "zoom",
    "height",
    "caption",
    "title",
    "alt",
    "poster",
    "markers",
    "geojson",
    "fit_bounds",
    "basemap",
    "tiles",
    "mode",
    "query",
    "origin",
    "destination",
    "waypoints",
    "travelmode",
    "maptype",
    "language",
    "region",
    "location",
    "pano",
    "heading",
    "pitch",
    "fov",
}


class MapError(ValueError):
    """A map specification cannot be used safely or consistently."""


@dataclass
class MapSpec:
    engine: str
    data: dict = field(default_factory=dict)
    params: dict = field(default_factory=dict)
    caption: str = ""
    alt: str = ""
    poster: tuple[str, bytes] | None = None
    assets: dict[str, bytes] = field(default_factory=dict)


def confined(base: Path | None, name: str) -> Path:
    folder = (base or Path.cwd()).resolve()
    path = (folder / name).resolve()
    if not path.is_relative_to(folder) or not path.is_file():
        raise MapError(f"map: local file {name!r} is missing or outside the document folder")
    if path.stat().st_size > 5_000_000:
        raise MapError("map: a local data file or poster cannot exceed 5 MB")
    return path


def number(value: object, label: str, low: float, high: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise MapError(f"map: {label} must be a number between {low} and {high}")
    if not low <= value <= high or not math.isfinite(value):
        raise MapError(f"map: {label} must be finite and between {low} and {high}")
    return float(value)


def integer(value: object, label: str, low: int, high: int) -> int:
    if isinstance(value, str) and re.fullmatch(r"\d+", value):
        value = int(value)
    result = number(value, label, low, high)
    if not result.is_integer():
        raise MapError(f"map: {label} must be an integer")
    return int(result)


def position(value: object, label: str) -> dict[str, float]:
    if not isinstance(value, dict) or set(value) != {"lat", "lon"}:
        raise MapError(f"map: {label} must be {{lat: number, lon: number}}")
    return {
        "lat": number(value["lat"], f"{label}.lat", -90, 90),
        "lon": number(value["lon"], f"{label}.lon", -180, 180),
    }


def text(value: object, label: str, limit: int = 2000) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise MapError(f"map: {label} must be nonempty text of at most {limit} characters")
    return value.strip()


def boolean(value: object, label: str) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str) and value.lower() in {"true", "false"}:
        return value.lower() == "true"
    raise MapError(f"map: {label} must be true or false")


def geojson(value: object) -> dict:
    """Accept geographic primitives; retain only plain label text from properties."""
    count = 0

    def point(item: object) -> list[float]:
        nonlocal count
        count += 1
        if count > 20_000:
            raise MapError("map: GeoJSON is limited to 20000 positions")
        if not isinstance(item, list) or len(item) not in (2, 3):
            raise MapError(
                "map: GeoJSON positions must be [longitude, latitude, optional altitude]"
            )
        out = [number(item[0], "longitude", -180, 180), number(item[1], "latitude", -90, 90)]
        if len(item) == 3:
            out.append(number(item[2], "altitude", -1e7, 1e7))
        return out

    def line(item: object, ring: bool = False) -> list:
        if not isinstance(item, list) or len(item) < (4 if ring else 2):
            raise MapError("map: a line needs two positions; a polygon ring needs four")
        result = [point(p) for p in item]
        if ring and result[0] != result[-1]:
            raise MapError("map: polygon rings must be closed")
        return result

    def visit(item: object, depth: int = 0) -> dict:
        if depth > 12 or not isinstance(item, dict):
            raise MapError("map: invalid or excessively nested GeoJSON")
        kind = item.get("type")
        if kind in ("FeatureCollection", "GeometryCollection"):
            key = "features" if kind == "FeatureCollection" else "geometries"
            children = item.get(key)
            if not isinstance(children, list) or len(children) > 2000:
                raise MapError(f"map: {key} must be a list with at most 2000 items")
            if kind == "FeatureCollection" and any(
                not isinstance(c, dict) or c.get("type") != "Feature" for c in children
            ):
                raise MapError("map: FeatureCollection items must be Features")
            if kind == "GeometryCollection" and any(
                isinstance(c, dict) and c.get("type") in ("Feature", "FeatureCollection")
                for c in children
            ):
                raise MapError("map: GeometryCollection items must be geometries")
            return {"type": kind, key: [visit(c, depth + 1) for c in children]}
        if kind == "Feature":
            props = item.get("properties")
            if props is None:
                props = {}
            if not isinstance(props, dict):
                raise MapError("map: GeoJSON properties must be an object or null")
            label = props.get("name") or props.get("label")
            geometry = item.get("geometry")
            if isinstance(geometry, dict) and geometry.get("type") in (
                "Feature",
                "FeatureCollection",
            ):
                raise MapError("map: Feature.geometry must be a geometry or null")
            return {
                "type": kind,
                "properties": {"name": text(label, "feature name")} if label else {},
                "geometry": visit(item.get("geometry"), depth + 1)
                if item.get("geometry") is not None
                else None,
            }
        coords = item.get("coordinates")
        if kind == "Point":
            result = point(coords)
        elif kind == "LineString":
            result = line(coords)
        elif kind in ("MultiPoint", "MultiLineString", "Polygon", "MultiPolygon"):
            if not isinstance(coords, list):
                raise MapError("map: GeoJSON coordinates must be a list")
            if kind == "MultiPoint":
                result = [point(c) for c in coords]
            elif kind in ("MultiLineString", "Polygon"):
                result = [line(c, kind == "Polygon") for c in coords]
            else:
                result = []
                for polygon in coords:
                    if not isinstance(polygon, list):
                        raise MapError("map: MultiPolygon needs a list of polygons")
                    result.append([line(c, True) for c in polygon])
        else:
            raise MapError(f"map: unsupported GeoJSON type {str(kind)[:40]!r}")
        return {"type": kind, "coordinates": result}

    return visit(value)


def paths(data: dict) -> list[list[list[float]]]:
    """Flatten geometry to paths for the schematic and view bounds."""
    result = []

    def visit(obj: dict | None) -> None:
        if not obj:
            return
        kind = obj["type"]
        if kind == "Feature":
            visit(obj["geometry"])
        elif kind in ("FeatureCollection", "GeometryCollection"):
            for child in obj.get("features", obj.get("geometries", [])):
                visit(child)
        else:
            coords = obj["coordinates"]
            if kind == "Point":
                result.append([coords])
            elif kind == "MultiPoint":
                result.extend([[c] for c in coords])
            elif kind == "LineString":
                result.append(coords)
            elif kind in ("MultiLineString", "Polygon"):
                result.extend(coords)
            elif kind == "MultiPolygon":
                for polygon in coords:
                    result.extend(polygon)

    visit(data.get("geojson"))
    for marker in data.get("markers", []):
        result.append([[marker["position"]["lon"], marker["position"]["lat"]]])
    return result


def tiles(value: object, base: Path | None, spec: MapSpec) -> dict:
    if not isinstance(value, dict) or set(value) - {"url", "attribution"}:
        raise MapError("map: tiles needs url and plain-text attribution")
    url = text(value.get("url"), "tile URL")
    credit = text(value.get("attribution"), "tile attribution")
    if not all(url.count("{" + c + "}") == 1 for c in ("z", "x", "y")):
        raise MapError("map: tile URL must contain {z}, {x} and {y} exactly once")
    if set(re.findall(r"\{([^{}]+)\}", url)) != {"x", "y", "z"}:
        raise MapError("map: only {z}, {x} and {y} tile placeholders are supported")
    try:
        parsed = urlsplit(url)
    except ValueError as exc:
        raise MapError("map: invalid tile URL") from exc
    if parsed.scheme or parsed.netloc:
        if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
            raise MapError("map: remote tiles require an HTTPS URL without embedded credentials")
        if "{" in parsed.netloc or "}" in parsed.netloc:
            raise MapError("map: tile placeholders belong in the path or query")
        return {"url": url, "attribution": credit}
    match = re.fullmatch(r"(.+?/)?\{z\}/\{x\}/\{y\}\.(png|jpg|webp)", url)
    if not match:
        raise MapError("map: local tiles must use folder/{z}/{x}/{y}.png (or jpg/webp)")
    folder = ((base or Path.cwd()) / (match[1] or ".")).resolve()
    if not folder.is_relative_to((base or Path.cwd()).resolve()) or not folder.is_dir():
        raise MapError("map: local tile folder is missing or outside the document folder")
    files = []
    total = 0
    for path in sorted(folder.glob(f"*/*/*.{match[2]}")):
        rel = path.relative_to(folder)
        if not re.fullmatch(r"\d+/\d+/\d+\.(png|jpg|webp)", rel.as_posix()):
            continue
        checked = confined(base, str(path))
        total += checked.stat().st_size
        if total > 20_000_000 or len(files) >= 2000:
            raise MapError("map: local tiles are limited to 20 MB and 2000 files")
        files.append((rel, checked.read_bytes()))
    if not files:
        raise MapError("map: no local tiles match the requested pyramid")
    digest = hashlib.sha256()
    for rel, content in files:
        digest.update(rel.as_posix().encode() + content)
    prefix = "map-tiles-" + digest.hexdigest()[:12] + "-"
    for rel, content in files:
        spec.assets[prefix + "-".join(rel.parts)] = content
    return {"url": prefix + "{z}-{x}-{y}." + match[2], "attribution": credit}


def parse_map(raw: object, base: Path | None, engine: str) -> MapSpec:
    if not isinstance(raw, dict) or any(not isinstance(k, str) for k in raw):
        raise MapError("map: write a YAML object with center or query")
    unknown = set(raw) - FIELDS
    if unknown:
        raise MapError(f"map: unknown property {sorted(unknown)[0]!r}")
    engine = {
        "auto": "leaflet",
        "": "leaflet",
        "none": "static",
        "off": "static",
        "svg": "static",
    }.get(engine, engine)
    if engine not in ENGINES:
        raise MapError("map: engine must be leaflet, google-embed or static")
    spec = MapSpec(
        engine,
        caption=str(raw.get("caption") or raw.get("title") or ""),
        alt=str(raw.get("alt") or ""),
    )
    data = spec.data
    data["zoom"] = integer(raw.get("zoom", 13), "zoom", 0, 21)
    data["height"] = integer(raw.get("height", 420), "height", 200, 1200)
    if "poster" in raw:
        path = confined(base, text(raw["poster"], "poster"))
        if path.suffix.lower() not in {".png", ".jpg", ".jpeg", ".webp"}:
            raise MapError("map: poster must be PNG, JPEG or WebP")
        spec.poster = (path.name, path.read_bytes())
    if "center" in raw:
        data["center"] = position(raw["center"], "center")
    mode = raw.get("mode", "place" if "query" in raw else "view")
    if not isinstance(mode, str) or mode not in MODES:
        raise MapError("map: mode must be place, view, directions, search or streetview")
    spec.params["mode"] = mode
    for key in ("query", "origin", "destination", "pano", "language", "region"):
        if key in raw:
            spec.params[key] = text(raw[key], key)
    if "location" in raw:
        spec.params["location"] = position(raw["location"], "location")
    if "waypoints" in raw:
        value = raw["waypoints"]
        if not isinstance(value, list) or not 1 <= len(value) <= 20:
            raise MapError("map: waypoints must be a list of 1 to 20 place names")
        spec.params["waypoints"] = [text(p, "waypoint") for p in value]
    for key, low, high in (("heading", -180, 360), ("pitch", -90, 90), ("fov", 10, 100)):
        if key in raw:
            spec.params[key] = number(raw[key], key, low, high)
    for key, choices in (
        ("travelmode", {"driving", "walking", "bicycling", "transit", "flying"}),
        ("maptype", {"roadmap", "satellite"}),
    ):
        if key in raw:
            if not isinstance(raw[key], str) or raw[key] not in choices:
                raise MapError(f"map: unsupported {key}")
            spec.params[key] = raw[key]
    if engine in {"google-embed", "static"}:
        if mode in {"place", "search"} and "query" not in spec.params:
            raise MapError(f"map: {mode} mode requires query")
        if mode == "directions" and not all(k in spec.params for k in ("origin", "destination")):
            raise MapError("map: directions requires origin and destination")
        if mode == "streetview" and not any(k in spec.params for k in ("location", "pano")):
            raise MapError("map: streetview requires location or pano")
        allowed = {
            "place": {"query"},
            "view": set(),
            "search": {"query"},
            "directions": {"origin", "destination", "waypoints", "travelmode"},
            "streetview": {"location", "pano", "heading", "pitch", "fov"},
        }[mode]
        extras = set(spec.params) - allowed - {"mode", "language", "region", "maptype"}
        if extras:
            raise MapError(f"map: {sorted(extras)[0]} is not supported in {mode} mode")
    if engine == "google-embed":
        if mode == "streetview" and set(raw) & {"center", "zoom", "maptype"}:
            raise MapError(
                "map: streetview uses location/pano and heading/pitch/fov, not center/zoom/maptype"
            )
        if set(raw) & {"markers", "geojson", "tiles", "basemap", "fit_bounds"}:
            raise MapError("map: Google Embed cannot render custom overlays; use leaflet")
        if mode == "view" and "center" not in data:
            raise MapError("map: Google view mode requires center")
        return spec
    if engine == "leaflet" and (
        mode != "view"
        or set(raw)
        & {
            "query",
            "origin",
            "destination",
            "waypoints",
            "location",
            "pano",
            "heading",
            "pitch",
            "fov",
            "maptype",
            "travelmode",
            "language",
            "region",
        }
    ):
        raise MapError(
            "map: Leaflet uses coordinates and GeoJSON; use google-embed for place queries"
        )
    markers = raw.get("markers", [])
    if not isinstance(markers, list) or len(markers) > 200:
        raise MapError("map: markers must be a list of at most 200 items")
    data["markers"] = []
    for marker in markers:
        if not isinstance(marker, dict) or set(marker) - {"position", "label"}:
            raise MapError("map: each marker needs position and optional plain-text label")
        data["markers"].append(
            {
                "position": position(marker.get("position"), "marker position"),
                "label": text(marker["label"], "marker label") if "label" in marker else "",
            }
        )
    if "geojson" in raw:
        value = raw["geojson"]
        if isinstance(value, str):
            path = confined(base, value)
            try:
                value = json.loads(path.read_text(encoding="utf-8-sig"))
            except (ValueError, UnicodeError) as exc:
                raise MapError("map: GeoJSON file is not valid JSON") from exc
        data["geojson"] = geojson(value)
    points = [p for path in paths(data) for p in path]
    if engine == "leaflet" and any(abs(p[1]) > 85.05112878 for p in points):
        raise MapError("map: Leaflet Web Mercator latitude must be within +/-85.05112878")
    if "center" not in data and points:
        data["center"] = {
            "lat": (min(p[1] for p in points) + max(p[1] for p in points)) / 2,
            "lon": (min(p[0] for p in points) + max(p[0] for p in points)) / 2,
        }
    if engine == "leaflet" and "center" not in data:
        raise MapError("map: provide center, markers or a nonempty GeoJSON geometry")
    if engine == "leaflet" and abs(data["center"]["lat"]) > 85.05112878:
        raise MapError("map: Leaflet Web Mercator latitude must be within +/-85.05112878")
    data["fit_bounds"] = boolean(raw.get("fit_bounds", "center" not in raw), "fit_bounds")
    basemap = raw.get("basemap", "none")
    if not isinstance(basemap, str) or basemap not in {"none", "osm"}:
        raise MapError("map: basemap must be none or osm")
    if "tiles" in raw and basemap != "none":
        raise MapError("map: choose basemap or custom tiles, not both")
    if "tiles" in raw:
        data["tiles"] = tiles(raw["tiles"], base, spec)
    elif basemap == "osm":
        data["tiles"] = {"url": OSM_URL, "attribution": OSM_CREDIT, "osm": True}
    return spec


def latlon(point: dict) -> str:
    return f"{point['lat']:g},{point['lon']:g}"


def google_url(spec: MapSpec, key: str) -> str:
    mode = spec.params["mode"]
    params = {"key": key}
    for name, value in spec.params.items():
        if name == "mode":
            continue
        api_name = {"query": "q", "travelmode": "mode"}.get(name, name)
        params[api_name] = (
            latlon(value)
            if isinstance(value, dict)
            else "|".join(value)
            if isinstance(value, list)
            else value
        )
    if mode != "streetview":
        params["zoom"] = spec.data["zoom"]
        if "center" in spec.data:
            params["center"] = latlon(spec.data["center"])
    return f"https://www.google.com/maps/embed/v1/{mode}?" + urlencode(params)


def public_url(spec: MapSpec) -> str:
    params = spec.params
    if params["mode"] == "directions":
        return "https://www.google.com/maps/dir/?" + urlencode(
            {
                "api": 1,
                "origin": params["origin"],
                "destination": params["destination"],
            }
        )
    point = spec.data.get("center") or params.get("location")
    query = params.get("query") or (latlon(point) if point else params.get("pano", "map"))
    return "https://www.google.com/maps/search/?" + urlencode({"api": 1, "query": query})


def summary(spec: MapSpec) -> str:
    lines = [spec.caption or "Map"]
    if "center" in spec.data:
        lines.append("Center (latitude, longitude): " + latlon(spec.data["center"]))
    for key in ("query", "origin", "destination"):
        if key in spec.params:
            lines.append(f"{key.capitalize()}: {spec.params[key]}")
    for marker in spec.data.get("markers", []):
        lines.append(f"{marker['label'] or 'Marker'}: {latlon(marker['position'])}")
    lines.append(public_url(spec))
    return "\n".join(lines)


def schematic(spec: MapSpec) -> str:
    """Mercator-projected overlay sketch, with no downloaded basemap."""
    tracks = paths(spec.data)
    if not tracks and "center" in spec.data:
        c = spec.data["center"]
        tracks = [[[c["lon"], c["lat"]]]]
    points = [p for track in tracks for p in track]
    if not points:
        return ""

    def project(p: list) -> tuple[float, float]:
        lat = max(-85.05112878, min(85.05112878, p[1]))
        return p[0], math.degrees(math.log(math.tan(math.pi / 4 + math.radians(lat) / 2)))

    projected = [project(p) for p in points]
    xmin, xmax = min(p[0] for p in projected), max(p[0] for p in projected)
    ymin, ymax = min(p[1] for p in projected), max(p[1] for p in projected)
    scale = min(520 / max(xmax - xmin, 0.002), 260 / max(ymax - ymin, 0.002))

    def screen(p: list) -> tuple[float, float]:
        x, y = project(p)
        return 320 + (x - (xmin + xmax) / 2) * scale, 185 - (y - (ymin + ymax) / 2) * scale

    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 370" role="img" '
        f'aria-label="{html.escape(spec.alt or spec.caption or "Map schematic", quote=True)}">',
        '<rect width="640" height="370" fill="#f1f5f9"/>',
        '<text x="20" y="27" fill="#334155" font-size="15">Local map schematic (no basemap)</text>',
    ]
    for track in tracks:
        if len(track) == 1:
            x, y = screen(track[0])
            out.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="6" fill="#0369a1"/>')
        else:
            coords = " ".join(f"{x:.2f},{y:.2f}" for x, y in map(screen, track))
            out.append(
                f'<polyline points="{coords}" fill="none" stroke="#0284c7" stroke-width="3"/>'
            )
    for index, marker in enumerate(spec.data.get("markers", []), 1):
        x, y = screen([marker["position"]["lon"], marker["position"]["lat"]])
        out.append(
            f'<text x="{x + 9:.2f}" y="{y - 7:.2f}" fill="#0f172a" font-size="13">{index}</text>'
        )
    out.append(
        '<text x="20" y="350" fill="#475569" font-size="12">'
        "Overlay overview; use the coordinate list for exact positions.</text></svg>"
    )
    return "".join(out)
