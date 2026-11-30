"""The part every EngDiag block shares: the fence name, the optional YAML header and its keys.

````
```eng-circuit {#fig-rc width=320}
title: RC low-pass
solve: true
---
V1 1 0 ac 1; down
```
````

The fence is named ``eng-<dialect>``. Everything above a line of three dashes is a YAML header
(a leading ``---`` line is allowed too); the rest is the dialect's own language. The header keys
below are common to all dialects; each dialect declares a few more. Unknown keys are errors, so a
misspelling cannot silently do nothing.
"""

from __future__ import annotations

import difflib
import re
import shlex
from dataclasses import dataclass, field
from typing import Any

import yaml

MAX_BLOCK_CHARS = 200_000
MAX_BLOCK_LINES = 4000


class EngDiagError(ValueError):
    """A block that cannot be drawn. ``line`` is 1-based within the block body when known."""

    def __init__(self, message: str, line: int | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.line = line

    def __str__(self) -> str:
        return f"line {self.line}: {self.message}" if self.line else self.message


#: Dialect names recognised in ``eng-<dialect>`` fences.
IMPLEMENTED = ("circuit", "logic", "timing", "block", "mech", "fbd", "optics", "beam", "plot")
#: Named in the language design, drawn by a later version: they give a clear error today.
RESERVED = ("raw",)

COMMON_KEYS = (
    "title",
    "caption",
    "id",
    "backend",
    "symbols",
    "units",
    "theme",
    "size",
    "format",
    "solve",
    "show",
)
THEME_NAMES = ("auto", "light", "dark", "print")
_ID = re.compile(r"^[A-Za-z_][\w\-:.]*$")
_TRAILING_ATTR = re.compile(r"\{([^{}]*)\}\s*$")
_INFO_OPTIONS = (
    "caption",
    "title",
    "width",
    "height",
    "theme",
    "symbols",
    "units",
    "solve",
    "show",
    "spice",
    "subckt",
)


@dataclass
class Header:
    """The validated header of a block."""

    title: str = ""
    caption: str = ""
    id: str = ""
    symbols: str = "ieee"
    units: str = "SI"
    theme: str = "auto"
    width: float | None = None
    height: float | None = None
    solve: bool = False
    show: list[str] = field(default_factory=list)
    extra: dict[str, Any] = field(default_factory=dict)

    @property
    def label(self) -> str:
        return self.caption or self.title


def parse_info(info: str) -> tuple[str, dict[str, str], list[str]] | None:
    """Split ``eng-circuit width=320 {#id .class caption="x"}`` into (dialect, options, marks).

    Returns ``None`` when the fence is not an EngDiag fence. ``marks`` are the ``#id`` and
    ``.class`` words.
    """
    stripped = info.strip()
    inside: list[str] = []
    m = _TRAILING_ATTR.search(stripped)
    if m:
        try:
            words = shlex.split(m.group(1))
        except ValueError:
            words = m.group(1).split()
        if any(w.startswith(("#", ".")) or "=" in w for w in words):
            inside = words
            stripped = stripped[: m.start()].strip()
    try:
        parts = shlex.split(stripped)
    except ValueError:
        parts = stripped.split()
    if not parts or not parts[0].lower().startswith("eng-"):
        return None
    dialect = parts[0].lower()[4:]
    options: dict[str, str] = {}
    marks: list[str] = []
    for part in [*parts[1:], *inside]:
        if part.startswith(("#", ".")):
            marks.append(part)
        elif "=" in part:
            key, value = part.split("=", 1)
            options[key.strip().lower()] = value.strip()
        else:
            raise EngDiagError(f"unexpected {part!r} in the fence line; options are key=value")
    return dialect, options, marks


def _suggest(word: str, choices: tuple[str, ...] | list[str]) -> str:
    near = difflib.get_close_matches(word, list(choices), n=1, cutoff=0.6)
    return f"; did you mean `{near[0]}`?" if near else ""


def check_dialect(dialect: str) -> None:
    if dialect in IMPLEMENTED:
        return
    if dialect in RESERVED:
        raise EngDiagError(
            f"`eng-{dialect}` is part of the EngDiag design but is not drawn by this version; "
            f"available dialects: {', '.join('eng-' + d for d in IMPLEMENTED)}"
        )
    near = difflib.get_close_matches(dialect, IMPLEMENTED, n=1, cutoff=0.6)
    hint = f"; did you mean `eng-{near[0]}`?" if near else ""
    raise EngDiagError(
        f"unknown dialect `eng-{dialect}`{hint} "
        f"(available: {', '.join('eng-' + d for d in IMPLEMENTED)})"
    )


def split_header(content: str) -> tuple[dict[str, Any], str, int]:
    """Split a block into (header mapping, body, number of lines removed before the body)."""
    if len(content) > MAX_BLOCK_CHARS or content.count("\n") > MAX_BLOCK_LINES:
        raise EngDiagError(
            f"the block is larger than {MAX_BLOCK_LINES} lines or {MAX_BLOCK_CHARS // 1000} kB"
        )
    lines = content.split("\n")
    rule = [i for i, ln in enumerate(lines) if ln.strip() == "---"]
    if not rule:
        return {}, content, 0
    first = next((i for i, ln in enumerate(lines) if ln.strip()), 0)
    if rule[0] == first and len(rule) >= 2:  # "---" header "---" body
        start, end = rule[0] + 1, rule[1]
    elif rule[0] == first:  # a lone leading "---": an empty header above the rule
        return {}, "\n".join(lines[rule[0] + 1 :]), rule[0] + 1
    else:  # header "---" body
        start, end = 0, rule[0]
    text = "\n".join(lines[start:end])
    if not text.strip():
        return {}, "\n".join(lines[end + 1 :]), end + 1
    try:
        data = yaml.safe_load(text)
    except yaml.YAMLError as exc:
        mark = getattr(exc, "problem_mark", None)
        where = start + (mark.line + 1 if mark else 1)
        problem = getattr(exc, "problem", None) or str(exc)
        raise EngDiagError(
            f"the header is not valid YAML ({problem}); quote values that contain `: `", where
        ) from None
    if not isinstance(data, dict):
        raise EngDiagError(
            "the text above `---` must be `key: value` header lines; "
            "put the diagram below the line",
            start + 1,
        )
    return data, "\n".join(lines[end + 1 :]), end + 1


def _as_bool(value: Any, key: str) -> bool:
    if isinstance(value, bool):
        return value
    if str(value).strip().lower() in ("true", "yes", "on", "1"):
        return True
    if str(value).strip().lower() in ("false", "no", "off", "0"):
        return False
    raise EngDiagError(f"`{key}` must be true or false, got {value!r}")


def _length(value: Any, key: str) -> float:
    if isinstance(value, bool):
        raise EngDiagError(f"`{key}` must be a size such as 320 or 30em")
    if isinstance(value, (int, float)):
        out = float(value)
    else:
        m = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*(px|em)?\s*", str(value))
        if not m:
            raise EngDiagError(f"`{key}` must be a size such as 320, 320px or 30em, got {value!r}")
        out = float(m.group(1)) * (16.0 if m.group(2) == "em" else 1.0)
    if not 20 <= out <= 4000:
        raise EngDiagError(f"`{key}` must be between 20 and 4000 pixels, got {value!r}")
    return out


def _words(value: Any) -> list[str]:
    if isinstance(value, str):
        return [w for w in re.split(r"[\s,]+", value.strip("[] ")) if w]
    if isinstance(value, (list, tuple)):
        return [str(w) for w in value]
    raise EngDiagError(f"`show` must be a list such as [diagram, moment], got {value!r}")


def build_header(
    raw: dict[str, Any],
    overrides: dict[str, str],
    *,
    keys: tuple[str, ...] = (),
    shows: tuple[str, ...] | None = ("diagram",),
) -> Header:
    """Validate header mapping *raw* (plus fence-line *overrides*) against the allowed keys.

    *shows* lists the views a dialect offers; ``None`` leaves ``show`` to the dialect (its views
    are named after things in the block, such as a pulley).
    """
    allowed = (*COMMON_KEYS, *keys)
    merged: dict[str, Any] = {}
    for key, value in raw.items():
        name = str(key).strip().lower()
        if name not in allowed:
            raise EngDiagError(
                f"unknown header key `{key}`{_suggest(name, allowed)} "
                f"(allowed: {', '.join(allowed)})"
            )
        merged[name] = value
    for key, value in overrides.items():
        if key not in _INFO_OPTIONS:
            raise EngDiagError(
                f"unknown fence option `{key}`{_suggest(key, _INFO_OPTIONS)} "
                f"(allowed: {', '.join(_INFO_OPTIONS)})"
            )
        merged[("_" + key) if key in ("width", "height") else key] = value
    header = Header()
    for key, value in merged.items():
        if key in ("_width", "_height"):
            continue
        if key == "title":
            header.title = str(value).strip()
        elif key == "caption":
            header.caption = str(value).strip()
        elif key == "id":
            ident = str(value).strip()
            if not _ID.match(ident):
                raise EngDiagError(f"`id` must be a slug such as fig-rc, got {value!r}")
            header.id = ident
        elif key == "symbols":
            header.symbols = str(value).strip().lower()
            if header.symbols not in ("ieee", "iec"):
                raise EngDiagError("`symbols` must be ieee or iec")
        elif key == "units":
            header.units = str(value).strip().upper()
            if header.units not in ("SI", "US"):
                raise EngDiagError("`units` must be SI or US")
        elif key == "theme":
            header.theme = str(value).strip().lower()
            if header.theme not in THEME_NAMES:
                raise EngDiagError(f"`theme` must be one of {', '.join(THEME_NAMES)}")
        elif key == "size":
            if isinstance(value, dict):
                header.width = _length(value["width"], "size.width") if "width" in value else None
                header.height = (
                    _length(value["height"], "size.height") if "height" in value else None
                )
            elif isinstance(value, (list, tuple)) and len(value) == 2:
                header.width, header.height = _length(value[0], "size"), _length(value[1], "size")
            elif isinstance(value, str) and "x" in value.lower():
                a, b = value.lower().split("x", 1)
                header.width, header.height = _length(a, "size"), _length(b, "size")
            else:
                header.width = _length(value, "size")
        elif key == "format":
            if str(value).strip().lower() != "svg":
                raise EngDiagError(
                    "`format` must be svg: the drawing is vector (SVG in HTML, Typst and "
                    "Markdown, TikZ in LaTeX)"
                )
        elif key == "backend":
            if str(value).strip().lower() not in ("native", "auto"):
                raise EngDiagError(
                    f"backend {value!r} is not available: this version draws every dialect "
                    "natively (`backend: native`)"
                )
        elif key == "solve":
            header.solve = _as_bool(value, "solve")
        elif key == "show":
            header.show = [w.lower() for w in _words(value)]
        else:
            header.extra[key] = value
    if "_width" in merged:
        header.width = _length(merged["_width"], "width")
    if "_height" in merged:
        header.height = _length(merged["_height"], "height")
    for item in header.show if shows is not None else ():
        if item not in shows:
            raise EngDiagError(
                f"unknown view `{item}` in `show`{_suggest(item, shows)} "
                f"(this dialect offers: {', '.join(shows)})"
            )
    return header
