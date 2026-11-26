"""Validated YouTube video blocks. Never fetches anything; only builds links and an embed URL.

A ``video`` fence names one YouTube video (``url:`` or ``id:``), an optional ``start`` and ``end``
time, and a caption. Only YouTube hosts are accepted, the video id must be exactly 11 safe
characters and times are plain numbers, so a document from someone else can neither point the
embed at another site nor inject markup. The embed uses the privacy-enhanced host
``www.youtube-nocookie.com``.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from urllib.parse import parse_qs, urlencode, urlsplit

FIELDS = {"url", "id", "start", "end", "caption", "title", "alt", "engine"}
EMBED_ENGINE = {"auto": "iframe", "": "iframe", "iframe": "iframe", "youtube": "iframe"}
LINK_ENGINE = {"link", "static", "none", "off"}
MAX_SECONDS = 24 * 3600
_ID_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")
_HOSTS = {
    "youtube.com",
    "www.youtube.com",
    "m.youtube.com",
    "music.youtube.com",
    "youtube-nocookie.com",
    "www.youtube-nocookie.com",
    "youtu.be",
}
_PATH_ID = re.compile(r"^/(?:embed|shorts|live|v)/([^/?#]+)")
_UNITS_RE = re.compile(r"^(?:(\d+)h)?(?:(\d+)m)?(?:(\d+)s?)?$", re.IGNORECASE)


class VideoError(ValueError):
    """A video block that cannot be used; the message says what to fix."""


@dataclass
class VideoSpec:
    id: str
    start: int | None = None
    end: int | None = None
    caption: str = ""
    title: str = ""
    alt: str = ""
    engine: str = "iframe"

    @property
    def label(self) -> str:
        return self.title or self.caption or "YouTube video"


def parse_seconds(value: object, label: str) -> int:
    """``90``, ``"90"``, ``"1m30s"``, ``"1h2m3s"`` or ``"1:30"`` / ``"1:02:03"`` -> seconds."""
    if isinstance(value, bool):
        raise VideoError(f"video: {label} must be a time such as 90, 1m30s or 1:30")
    if isinstance(value, (int, float)):
        seconds = int(value) if float(value).is_integer() else -1
    else:
        text = str(value).strip()
        seconds = -1
        clock = re.fullmatch(r"(?:(\d+):)?(\d{1,2}):(\d{1,2})", text)
        units = _UNITS_RE.fullmatch(text)
        if clock:
            hours, minutes, secs = (int(g or 0) for g in clock.groups())
            if minutes < 60 and secs < 60:
                seconds = hours * 3600 + minutes * 60 + secs
        elif units and any(units.groups()):
            hours, minutes, secs = (int(g or 0) for g in units.groups())
            seconds = hours * 3600 + minutes * 60 + secs
    if not 0 <= seconds <= MAX_SECONDS:
        raise VideoError(f"video: {label} must be a time such as 90, 1m30s or 1:30 (under 24 h)")
    return seconds


def video_id(raw: str) -> tuple[str, int | None]:
    """The video id of a YouTube address (or a bare id) and a start time carried by the URL."""
    text = raw.strip()
    if _ID_RE.match(text):
        return text, None
    parts = urlsplit(text)
    if parts.scheme not in ("http", "https") or (parts.hostname or "") not in _HOSTS:
        raise VideoError(
            "video: only YouTube is supported; use `url: https://www.youtube.com/watch?v=...`, "
            "a youtu.be link or an 11-character `id:`"
        )
    if parts.username or parts.password or parts.port not in (None, 80, 443):
        raise VideoError("video: the address cannot contain credentials or a port")
    query = parse_qs(parts.query)
    found = ""
    if parts.hostname == "youtu.be":
        found = parts.path.strip("/").split("/")[0]
    elif parts.path.rstrip("/") == "/watch":
        found = (query.get("v") or [""])[0]
    else:
        match = _PATH_ID.match(parts.path)
        found = match.group(1) if match else ""
    if not _ID_RE.match(found):
        raise VideoError("video: could not find an 11-character video id in the address")
    start = None
    for key in ("start", "t"):
        if query.get(key):
            try:
                start = parse_seconds(query[key][0], "the t= time of the address")
            except VideoError:
                start = None  # a malformed t= in a pasted link is ignored, not an error
            break
    return found, start


def parse_video(raw: object, engine: str = "auto") -> VideoSpec:
    """Validate a ``video`` block (a mapping, or just the address as a string)."""
    if isinstance(raw, str):
        raw = {"url": raw}
    if not isinstance(raw, dict):
        raise VideoError("video: write `url: https://www.youtube.com/watch?v=VIDEO_ID`")
    data = {str(k).lower(): value for k, value in raw.items()}
    unknown = set(data) - FIELDS
    if unknown:
        raise VideoError(f"video: unknown property {sorted(unknown)[0]!r}")
    source = data.get("url") or data.get("id")
    if not isinstance(source, str) or not source.strip():
        raise VideoError("video: give the video with `url:` (or `id:`)")
    found, from_url = video_id(source)
    start = (
        parse_seconds(data["start"], "start") if data.get("start") not in (None, "") else from_url
    )
    end = parse_seconds(data["end"], "end") if data.get("end") not in (None, "") else None
    if start is not None and end is not None and end <= start:
        raise VideoError("video: `end` must be later than `start`")
    wanted = str(data.get("engine") or engine or "auto").strip().lower()
    if wanted in LINK_ENGINE:
        chosen = "link"
    elif wanted in EMBED_ENGINE:
        chosen = "iframe"
    else:
        raise VideoError(f"video: unknown engine {wanted!r} (use iframe or link)")
    return VideoSpec(
        id=found,
        start=start,
        end=end,
        caption=str(data.get("caption") or ""),
        title=str(data.get("title") or ""),
        alt=str(data.get("alt") or ""),
        engine=chosen,
    )


def clock(seconds: int) -> str:
    """``90`` -> ``1:30``; ``3723`` -> ``1:02:03``."""
    hours, rest = divmod(seconds, 3600)
    minutes, secs = divmod(rest, 60)
    return f"{hours}:{minutes:02d}:{secs:02d}" if hours else f"{minutes}:{secs:02d}"


def watch_url(spec: VideoSpec) -> str:
    """The public page of the video, at the start time when there is one."""
    url = f"https://www.youtube.com/watch?v={spec.id}"
    return url + (f"&t={spec.start}s" if spec.start else "")


def embed_url(spec: VideoSpec) -> str:
    """The privacy-enhanced iframe address (no cookies until the visitor plays the video)."""
    params: dict[str, str | int] = {"rel": 0}
    if spec.start:
        params["start"] = spec.start
    if spec.end:
        params["end"] = spec.end
    return f"https://www.youtube-nocookie.com/embed/{spec.id}?{urlencode(params)}"


def summary(spec: VideoSpec) -> str:
    """Lines of text for formats that cannot play a video."""
    lines = [f"YouTube video: {spec.label}", watch_url(spec)]
    if spec.start or spec.end:
        span = clock(spec.start or 0) + (f" to {clock(spec.end)}" if spec.end else " onwards")
        lines.append(f"Plays {span}")
    return "\n".join(lines)
