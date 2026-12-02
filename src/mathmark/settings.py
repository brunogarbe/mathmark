"""User settings for the highlighter and the visual engines, and how they are resolved.

Precedence, most specific first: the block itself, then the command line / Python call
(``env["mm_settings"]``), then the document's front matter, then the built-in default::

    ```python {highlighter=none}      # block
    mathmark doc.md --highlighter none --engine plot=plotly      # command line
    highlighter: prism / engines: {plot: vega-lite}              # front matter
"""

from __future__ import annotations

from collections.abc import MutableMapping
from typing import Any

from . import themes
from .resources import HIGHLIGHTERS, PRISM_THEMES

ENGINE_KINDS = ("plot", "code", "model", "map", "video", "audio", "tab")
DEFAULT_HIGHLIGHTER = "prism"


def warn(env: MutableMapping[str, Any], code: str, message: str, line: int | None = None) -> None:
    """Record a problem for `mathmark check` (renderers stay forgiving)."""
    env.setdefault("mm_warnings", []).append((code, message, line))


def _front(env: MutableMapping[str, Any]) -> dict[str, Any]:
    fm = env.get("front_matter")
    return fm if isinstance(fm, dict) else {}


def front_matter(env: MutableMapping[str, Any]) -> dict[str, Any]:
    """The document's front matter (empty when it has none)."""
    return _front(env)


def _given(env: MutableMapping[str, Any], key: str) -> Any:
    """CLI/API value first, then front matter; ``None`` when neither sets *key*."""
    cli = env.get("mm_settings") or {}
    if cli.get(key) not in (None, ""):
        return cli[key]
    return _front(env).get(key)


def highlighter(
    env: MutableMapping[str, Any], block: str | None = None, line: int | None = None
) -> str:
    """The code highlighter for a block: ``prism`` (default) or ``none``."""
    for value in (
        block,
        _given(env, "highlighter"),
        (_front(env).get("engines") or {}).get("code")
        if isinstance(_front(env).get("engines"), dict)
        else None,
    ):
        if value in (None, ""):
            continue
        name = str(value).strip().lower()
        if name in HIGHLIGHTERS:
            return name
        warn(
            env,
            "highlighter",
            f"unknown highlighter {value!r}; use {' or '.join(HIGHLIGHTERS)}",
            line,
        )
        break
    return DEFAULT_HIGHLIGHTER


def use_extension(env: MutableMapping[str, Any], name: str) -> None:
    """Record that the page uses extension *name*, so the theme's layout sheet for it is loaded."""
    themes.use_extension(env, name)


def highlight_theme(env: MutableMapping[str, Any]) -> str:
    """The Prism colours: the call or front matter's ``highlight_theme``, else the theme's."""
    from_theme = themes.active(env).prism
    value = _given(env, "highlight_theme")
    if value in (None, ""):
        return from_theme
    name = str(value).strip().lower().removeprefix("prism-")
    if name in PRISM_THEMES:
        return name
    warn(
        env,
        "highlight-theme",
        f"unknown highlight_theme {value!r}; choose from {', '.join(PRISM_THEMES)}",
    )
    return from_theme


def engine(env: MutableMapping[str, Any], kind: str, block: str | None = None) -> str:
    """The requested engine for *kind* (``plot``, ``code`` or ``model``); ``auto`` when unset."""
    cli = (env.get("mm_settings") or {}).get("engines") or {}
    fm = _front(env).get("engines")
    fm = fm if isinstance(fm, dict) else {}
    for value in (block, cli.get(kind), fm.get(kind)):
        if value not in (None, ""):
            return str(value).strip().lower()
    return "auto"


def flag(env: MutableMapping[str, Any], key: str, default: bool = False) -> bool:
    value = _given(env, key)
    if value is None:
        return default
    return str(value).strip().lower() in ("1", "true", "yes", "on")
