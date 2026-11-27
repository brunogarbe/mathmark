"""Local media and alphaTab scores. Assets are confined, named by content, and exported together."""

from __future__ import annotations

import hashlib
import math
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

MEDIA_TYPES = {
    ".mp4": "video/mp4",
    ".webm": "video/webm",
    ".ogv": "video/ogg",
    ".mp3": "audio/mpeg",
    ".wav": "audio/wav",
    ".ogg": "audio/ogg",
    ".oga": "audio/ogg",
    ".m4a": "audio/mp4",
    ".aac": "audio/aac",
    ".flac": "audio/flac",
    ".opus": "audio/ogg",
}
SCORE_TYPES = {".gp3", ".gp4", ".gp5", ".gpx", ".gp", ".atex", ".alphatex"}
PICTURES = {".png", ".jpg", ".jpeg", ".webp"}
COMMON = {"src", "caption", "title", "alt", "poster", "engine"}


class MediaError(ValueError):
    """An invalid score, asset, timing map or media option."""


@dataclass
class MediaSpec:
    kind: str
    data: dict[str, Any]
    assets: dict[str, bytes] = field(default_factory=dict)

    @property
    def caption(self) -> str:
        return self.data.get("caption", "")

    @property
    def title(self) -> str:
        return self.data.get("title") or self.caption or self.kind.capitalize()


def number(value: Any, label: str, *, minimum: float = 0) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise MediaError(f"{label} must be a number")
    if not math.isfinite(value) or value < minimum:
        raise MediaError(f"{label} must be finite and at least {minimum:g}")
    return float(value)


def seconds(value: Any, label: str) -> float:
    if isinstance(value, str):
        if re.fullmatch(r"\d+(?:\.\d+)?", value):
            value = float(value)
        elif re.fullmatch(r"\d+:\d{2}(?::\d{2})?(?:\.\d+)?", value):
            parts = [float(p) for p in value.split(":")]
            if any(p >= 60 for p in parts[1:]):
                raise MediaError(f"{label}: invalid clock time")
            value = sum(p * 60**i for i, p in enumerate(reversed(parts)))
        else:
            raise MediaError(f"{label}: use seconds or a quoted clock time such as '1:30.5'")
    return number(value, label)


def boolean(value: Any, label: str) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str) and value.lower() in {"true", "false"}:
        return value.lower() == "true"
    raise MediaError(f"{label} must be true or false")


def choice(value: Any, choices: set[str], label: str) -> str:
    if not isinstance(value, str) or value not in choices:
        raise MediaError(f"{label}: choose {', '.join(sorted(choices))}")
    return value


def mapping(raw: Any, kind: str, fields: set[str]) -> dict[str, Any]:
    if not isinstance(raw, dict) or not all(isinstance(k, str) for k in raw):
        raise MediaError(f"{kind}: write a YAML mapping")
    unknown = set(raw) - fields
    if unknown:
        raise MediaError(f"{kind}: unknown property {sorted(unknown)[0]!r}")
    return raw


def text(value: Any, label: str) -> str:
    if not isinstance(value, str):
        raise MediaError(f"{label} must be text")
    return value


class Assets:
    def __init__(self, base: Path | None, root: Path | None):
        self.base = (base or Path.cwd()).resolve()
        self.root = (root or self.base).resolve()
        self.files: dict[str, bytes] = {}

    def path(self, name: Any, extensions: set[str], limit: int) -> Path:
        if not isinstance(name, str) or not name.strip():
            raise MediaError("src needs a local file name")
        if re.match(r"^[a-zA-Z][a-zA-Z\d+.-]*:", name) or name.startswith(("/", "\\")):
            raise MediaError("use a relative local asset path")
        path = (self.base / name).resolve()
        if not path.is_relative_to(self.root):
            raise MediaError("asset outside the document directory")
        if path.suffix.lower() not in extensions:
            raise MediaError(f"unsupported asset format {path.suffix!r}")
        if not path.is_file():
            raise MediaError(f"asset not found: {name}")
        if path.stat().st_size > limit:
            raise MediaError(f"asset exceeds {limit // 1_000_000} MB: {name}")
        return path

    def add(self, name: Any, extensions: set[str], limit: int = 256_000_000) -> str:
        path = self.path(name, extensions, limit)
        content = path.read_bytes()
        digest = hashlib.sha256(content).hexdigest()[:16]
        output = f"asset-{digest}{path.suffix.lower()}"
        self.files[output] = content
        return output


def _common(raw: dict[str, Any], assets: Assets) -> dict[str, Any]:
    data = {key: text(raw[key], key) for key in ("title", "caption", "alt") if key in raw}
    if raw.get("poster"):
        data["poster"] = assets.add(raw["poster"], PICTURES, 8_000_000)
    return data


def parse_media(
    raw: Any, kind: str, base: Path | None, root: Path | None, engine: str = "auto"
) -> MediaSpec:
    raw = mapping(
        raw,
        kind,
        COMMON
        | {
            "sources",
            "start",
            "end",
            "loop",
            "muted",
            "preload",
            "text_tracks",
        },
    )
    assets = Assets(base, root)
    data = _common(raw, assets)
    data["engine"] = choice(
        raw.get("engine", engine), {"auto", "native", "videojs", "link"}, f"{kind} engine"
    )
    data["kind"] = kind
    if ("src" in raw) == ("sources" in raw):
        raise MediaError(f"{kind}: supply exactly one of src or sources")
    sources = [{"src": raw["src"]}] if "src" in raw else raw["sources"]
    if not isinstance(sources, list) or not 1 <= len(sources) <= 8:
        raise MediaError("sources must contain 1 to 8 source objects")
    data["sources"] = []
    for source in sources:
        source = mapping(source, "source", {"src", "type"})
        src = source.get("src")
        mime = MEDIA_TYPES.get(Path(str(src)).suffix.lower(), "")
        if not mime.startswith(kind + "/"):
            raise MediaError(f"{kind}: unsupported {kind} file {src!r}")
        if "type" in source and source["type"] != mime:
            raise MediaError(f"source type must be {mime!r} for this file")
        data["sources"].append({"src": assets.add(src, set(MEDIA_TYPES)), "type": mime})
    data["start"] = seconds(raw.get("start", 0), "start")
    if "end" in raw:
        data["end"] = seconds(raw["end"], "end")
        if data["end"] <= data["start"]:
            raise MediaError("end must be later than start")
    for key in ("loop", "muted"):
        data[key] = boolean(raw.get(key, False), key)
    data["preload"] = choice(
        raw.get("preload", "metadata"), {"none", "metadata", "auto"}, "preload"
    )
    tracks = raw.get("text_tracks", [])
    if not isinstance(tracks, list) or len(tracks) > 16:
        raise MediaError("text_tracks must be a list of at most 16 tracks")
    data["text_tracks"] = []
    defaults = 0
    for track in tracks:
        track = mapping(track, "text track", {"src", "kind", "lang", "label", "default"})
        item = {
            "src": assets.add(track.get("src"), {".vtt"}, 2_000_000),
            "kind": choice(
                track.get("kind", "captions"),
                {"captions", "subtitles", "chapters", "descriptions"},
                "track kind",
            ),
            "lang": text(track.get("lang", "en"), "track lang"),
            "label": text(track.get("label", ""), "track label"),
            "default": boolean(track.get("default", False), "track default"),
        }
        defaults += item["default"]
        data["text_tracks"].append(item)
    if defaults > 1:
        raise MediaError("only one text track may be default")
    return MediaSpec(kind, data, assets.files)


def sync_points(raw: Any, assets: Assets) -> list[dict[str, Any]]:
    raw = mapping(raw, "sync", {"points", "src"})
    if ("points" in raw) == ("src" in raw):
        raise MediaError("sync: supply exactly one of points or src")
    if "src" in raw:
        path = assets.path(raw["src"], {".yaml", ".yml"}, 2_000_000)
        try:
            raw = mapping(yaml.safe_load(path.read_text(encoding="utf-8")), "sync file", {"points"})
        except yaml.YAMLError as exc:
            raise MediaError(f"invalid synchronization YAML: {exc}") from None
    points = raw.get("points")
    if not isinstance(points, list) or not 2 <= len(points) <= 10000:
        raise MediaError("sync points must contain between 2 and 10000 anchors")
    result = []
    previous_time = -1.0
    seen = set()
    for point in points:
        point = mapping(point, "sync point", {"bar", "pass", "position", "time"})
        bar, occurrence = point.get("bar"), point.get("pass", 1)
        if any(isinstance(n, bool) or not isinstance(n, int) or n < 1 for n in (bar, occurrence)):
            raise MediaError("sync bar and pass must be positive integers")
        position = number(point.get("position", 0), "sync position")
        if position > 1:
            raise MediaError("sync position must be between 0 and 1")
        time = seconds(point.get("time"), "sync time")
        key = (bar, occurrence, position)
        if time <= previous_time or key in seen:
            raise MediaError("sync times must increase and score positions must be unique")
        seen.add(key)
        previous_time = time
        result.append(
            {
                "barIndex": bar - 1,
                "barOccurence": occurrence - 1,
                "barPosition": position,
                "millisecondOffset": time * 1000,
            }
        )
    return result


def parse_score(
    raw: Any, base: Path | None, root: Path | None, *, source: str = "", engine: str = "auto"
) -> MediaSpec:
    raw = mapping(
        raw,
        "tab",
        COMMON
        | {
            "tracks",
            "notation",
            "layout",
            "playback",
            "media",
            "sync",
        },
    )
    assets = Assets(base, root)
    data = _common(raw, assets)
    wanted_engine = raw.get("engine", engine)
    data["engine"] = choice(
        "off" if wanted_engine is False else wanted_engine,
        {"auto", "alphatab", "static", "none", "off"},
        "tab engine",
    )
    if source:
        if "src" in raw:
            raise MediaError("alphatex: inline notation cannot also have src")
        if len(source) > 2_000_000:
            raise MediaError("alphaTex source exceeds 2 MB")
        data["source"] = source
    else:
        path = assets.path(raw.get("src"), SCORE_TYPES, 20_000_000)
        if path.suffix.lower() in {".atex", ".alphatex"}:
            data["source"] = path.read_text(encoding="utf-8-sig")
        data["src"] = assets.add(raw["src"], SCORE_TYPES, 20_000_000)
    if "source" in data and not data["source"].strip():
        raise MediaError("alphaTex notation is empty")
    tracks = raw.get("tracks")
    if isinstance(tracks, str):
        try:
            tracks = [int(n) for n in tracks.split(",")]
        except ValueError:
            raise MediaError("tracks: use positive track numbers, e.g. tracks=1,2") from None
    if tracks is not None:
        if (
            not isinstance(tracks, list)
            or not tracks
            or any(isinstance(n, bool) or not isinstance(n, int) or n < 1 for n in tracks)
        ):
            raise MediaError("tracks must be a nonempty list of positive integers")
        if len(set(tracks)) != len(tracks):
            raise MediaError("tracks must not contain duplicates")
        data["tracks"] = [n - 1 for n in tracks]
    data["notation"] = choice(
        raw.get("notation", "score-tab"), {"tab", "score", "score-tab"}, "notation"
    )
    data["layout"] = choice(raw.get("layout", "page"), {"page", "horizontal"}, "layout")
    playback = raw.get("playback", "synth")
    data["playback"] = choice(
        "off" if playback is False else playback, {"off", "synth", "backing", "media"}, "playback"
    )
    if data["playback"] == "media":
        media = raw.get("media", "")
        if not isinstance(media, str) or not re.fullmatch(r"#[A-Za-z_][\w.:-]*", media):
            raise MediaError("playback: media needs a media reference such as '#performance'")
        data["media"] = media[1:]
    elif "media" in raw:
        raise MediaError("media requires playback: media")
    if "sync" in raw:
        if data["playback"] not in {"media", "backing"}:
            raise MediaError("sync requires playback: media or backing")
        data["sync"] = sync_points(raw["sync"], assets)
    return MediaSpec("tab", data, assets.files)


def summary(spec: MediaSpec) -> str:
    data = spec.data
    if spec.kind != "tab":
        lines = [f"{spec.kind.capitalize()}: {spec.title}"]
        lines.extend(source["src"] for source in data["sources"])
        if data["start"] or "end" in data:
            lines.append(
                f"Plays {data['start']:g}s"
                + (f" to {data['end']:g}s" if "end" in data else " onwards")
            )
        return "\n".join(lines)
    lines = [f"Tablature: {spec.title}"]
    if "src" in data:
        lines.append(data["src"])
    if "source" in data:
        lines.append(data["source"].strip())
    if "media" in data:
        lines.append("Synchronized with #" + data["media"])
    return "\n".join(lines)
