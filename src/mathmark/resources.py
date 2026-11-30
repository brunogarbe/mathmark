"""Browser resources for HTML output: vendored engines ("packs"), the Prism bundle, page tags.

Plugins record what a page needs in ``env["mm_page"]`` while the document is parsed or rendered
(`use_code`, `use_pack`); `page_tags` turns that into the ``<style>``/``<script>`` tags of the
standalone page, and `export_resources` copies the files the page links to (the ``js/`` folder next
to the output). Pages that need nothing get no tags at all.

Small things (Prism, the loaders) are inlined when the page is self-contained; engines are large,
so they are always linked from ``js/vendor/<name>/`` and loaded on demand by ``mm-visuals.js``.
Score pages also embed shared score/font/synthesis bytes to support direct ``file://`` opening.
"""

from __future__ import annotations

import base64
import hashlib
import json
from collections.abc import MutableMapping
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

JS_DIR = Path(__file__).resolve().parent / "renderers" / "js"
VENDOR = JS_DIR / "vendor"

DEFAULT_PRISM_THEME = "github"
#: Prism colour schemes. All but ``github`` are Prism's own (``vendor/prism/themes/``) and fixed
#: light or dark; ``github`` is MathMark's (``js/prism-github.css``) and follows the page.
PRISM_THEMES = {
    "github": "prism-github.css",
    "default": "prism.min.css",
    "dark": "prism-dark.min.css",
    "funky": "prism-funky.min.css",
    "okaidia": "prism-okaidia.min.css",
    "twilight": "prism-twilight.min.css",
    "coy": "prism-coy.min.css",
    "solarizedlight": "prism-solarizedlight.min.css",
    "tomorrow": "prism-tomorrow.min.css",
}
HIGHLIGHTERS = ("prism", "none")


@dataclass(frozen=True)
class Pack:
    """A vendored browser engine: scripts loaded in order, optional styles, extra files to copy."""

    scripts: tuple[str, ...]
    styles: tuple[str, ...] = ()
    also: tuple[str, ...] = ()  # copied next to the scripts but not loaded (wasm, licences)
    global_name: str = ""  # window global the scripts define
    alias: str = ""  # keep the global under this name (for bundles sharing one global)
    title: str = ""
    licence: str = ""


PACKS: dict[str, Pack] = {
    "alphatab": Pack(
        ("alphatab/alphaTab.min.js",),
        also=(
            "alphatab/font/Bravura.woff2",
            "alphatab/font/Bravura-OFL.txt",
            "alphatab/soundfont/sonivox.sf2",
            "alphatab/soundfont/LICENSE",
        ),
        global_name="alphaTab",
        title="alphaTab 1.9.0",
        licence="MPL-2.0",
    ),
    "videojs": Pack(
        ("videojs/video.js", "videojs/audio.js"),
        also=tuple(
            p.relative_to(VENDOR).as_posix()
            for p in sorted((VENDOR / "videojs").rglob("*.js"))
            if p.name not in {"video.js", "audio.js"}
        )
        + ("videojs/global.css",),
        title="Video.js 10.7.0",
        licence="Apache-2.0",
    ),
    "leaflet": Pack(
        ("leaflet/leaflet.js",),
        styles=("leaflet/leaflet.css",),
        also=tuple(
            f"leaflet/images/{name}.png"
            for name in ("layers", "layers-2x", "marker-icon", "marker-icon-2x", "marker-shadow")
        ),
        global_name="L",
        title="Leaflet 1.9.4",
        licence="BSD-2-Clause",
    ),
    "function-plot": Pack(
        ("function-plot/function-plot.js",),
        global_name="functionPlot",
        title="function-plot 1.26.0",
        licence="MIT",
    ),
    "mermaid": Pack(
        ("mermaid/mermaid.min.js",), global_name="mermaid", title="Mermaid 12.3.0", licence="MIT"
    ),
    "vega": Pack(
        ("vega/vega.min.js", "vega/vega-lite.min.js", "vega/vega-embed.min.js"),
        global_name="vegaEmbed",
        title="Vega 6.4.0, Vega-Lite 6.5.0, vega-embed 7.4.0",
        licence="BSD-3-Clause",
    ),
    "plotly": Pack(
        ("plotly/plotly-cartesian.min.js",),
        global_name="Plotly",
        alias="PlotlyCartesian",
        title="plotly.js 4.3.0 (cartesian)",
        licence="MIT",
    ),
    "plotly-gl3d": Pack(
        ("plotly/plotly-gl3d.min.js",),
        global_name="Plotly",
        alias="PlotlyGl3d",
        title="plotly.js 4.3.0 (gl3d)",
        licence="MIT",
    ),
    "jsxgraph": Pack(
        ("jsxgraph/jsxgraphcore.js",),
        styles=("jsxgraph/jsxgraph.css",),
        global_name="JXG",
        title="JSXGraph 1.14.3",
        licence="MIT",
    ),
    "o3dv": Pack(
        ("o3dv/o3dv.min.js",),
        also=(
            "occt-import-js/occt-import-js.js",
            "occt-import-js/occt-import-js.wasm",
            "occt-import-js/occt-import-js-worker.js",
            "occt-import-js/license.occt.txt",
            "occt-import-js/license.occt-import-js.txt",
            "occt-import-js/LICENSE.md",
        ),
        global_name="OV",
        title="Online3DViewer 0.18.0 + occt-import-js 0.0.23",
        licence="MIT; LGPL-2.1 (occt-import-js)",
    ),
}

#: Pack that renders each native engine name.
ENGINE_PACKS = {
    "leaflet": ("leaflet",),
    "function-plot": ("function-plot",),
    "mermaid": ("mermaid",),
    "vega-lite": ("vega",),
    "plotly": ("plotly",),
    "jsxgraph": ("jsxgraph",),
    "o3dv": ("o3dv",),
}


def _state(env: MutableMapping[str, Any]) -> dict[str, Any]:
    return env.setdefault(
        "mm_page", {"packs": [], "code": None, "visual": False, "files": {}, "model_bytes": 0}
    )


def use_pack(env: MutableMapping[str, Any], name: str) -> None:
    """Record that the page needs the engine pack *name*."""
    if name not in PACKS:
        raise KeyError(name)
    state = _state(env)
    state["visual"] = True
    if name not in state["packs"]:
        state["packs"].append(name)


def use_visual(env: MutableMapping[str, Any]) -> None:
    """Record a visual that only needs the shared styles (for example a Google iframe)."""
    _state(env)["visual_styles"] = True


def use_code(
    env: MutableMapping[str, Any],
    language: str,
    *,
    highlighter: str,
    theme: str,
    numbers: bool,
    highlight_lines: bool,
) -> None:
    """Record a code block: which Prism language, plugins and theme the page needs."""
    state = _state(env)
    code = state["code"] or {"languages": [], "numbers": False, "lines": False}
    code.update(highlighter=highlighter, theme=theme)
    if language and language not in code["languages"]:
        code["languages"].append(language)
    code["numbers"] = code["numbers"] or numbers
    code["lines"] = code["lines"] or highlight_lines
    state["code"] = code


# --- Prism ------------------------------------------------------------------------------------


@lru_cache(maxsize=1)
def _components() -> dict[str, Any]:
    return json.loads((VENDOR / "prism" / "components.json").read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def _prism_aliases() -> dict[str, str]:
    table: dict[str, str] = {}
    for name, info in _components()["languages"].items():
        if name == "meta":
            continue
        table[name] = name
        aliases = info.get("alias", [])
        for alias in [aliases] if isinstance(aliases, str) else aliases:
            table[alias] = name
    return table


#: Names authors commonly write that Prism spells differently.
_LANGUAGE_ALIASES = {
    "sh": "bash",
    "shell": "bash",
    "zsh": "bash",
    "console": "bash",
    "shell-session": "bash",
    "tex": "latex",
    "yml": "yaml",
    "js": "javascript",
    "mjs": "javascript",
    "node": "javascript",
    "ts": "typescript",
    "py": "python",
    "py3": "python",
    "python3": "python",
    "c++": "cpp",
    "h": "c",
    "hpp": "cpp",
    "rs": "rust",
    "golang": "go",
    "ps1": "powershell",
    "pwsh": "powershell",
    "htm": "markup",
    "jsonc": "json",
    "text": "",
    "txt": "",
    "plain": "",
    "plaintext": "",
    "output": "",
    "math": "",
    "text/x-python": "python",
}


def prism_language(name: str) -> str:
    """Canonical Prism language id for the fence language *name* ('' when Prism has none)."""
    key = name.strip().lower()
    if not key:
        return ""
    key = _LANGUAGE_ALIASES.get(key, key)
    return _prism_aliases().get(key, "") if key else ""


def _requires(language: str, seen: list[str]) -> None:
    info = _components()["languages"].get(language, {})
    need = info.get("require", [])
    for dep in [need] if isinstance(need, str) else need:
        _requires(dep, seen)
    if language not in seen:
        seen.append(language)


def prism_bundle(languages: list[str], numbers: bool, lines: bool) -> str:
    """One script: Prism core, the needed languages (dependencies first) and the plugins."""
    base = VENDOR / "prism"
    parts = [(base / "prism.js").read_text(encoding="utf-8")]
    order: list[str] = []
    for language in languages:
        _requires(language, order)
    builtin = {"markup", "css", "clike", "javascript"}
    for language in order:
        path = base / "components" / f"prism-{language}.min.js"
        if language not in builtin and path.is_file():
            parts.append(path.read_text(encoding="utf-8"))
    if numbers:
        parts.append((base / "plugins/line-numbers/prism-line-numbers.min.js").read_text("utf-8"))
    if lines:
        parts.append(
            (base / "plugins/line-highlight/prism-line-highlight.min.js").read_text("utf-8")
        )
    return "\n;\n".join(parts)


def prism_css(theme: str, numbers: bool, lines: bool) -> str:
    base = VENDOR / "prism"
    name = PRISM_THEMES.get(theme, PRISM_THEMES[DEFAULT_PRISM_THEME])
    own = JS_DIR / name  # MathMark's own scheme sits beside the scripts, Prism's in vendor/
    sheet = own if own.is_file() else base / "themes" / name
    css = [sheet.read_text(encoding="utf-8")]
    if numbers:
        css.append((base / "plugins/line-numbers/prism-line-numbers.min.css").read_text("utf-8"))
    if lines:
        css.append(
            (base / "plugins/line-highlight/prism-line-highlight.min.css").read_text("utf-8")
        )
    return "\n".join(css)


# --- page tags --------------------------------------------------------------------------------


def _inline_js(code: str) -> str:
    return "<script>\n" + code.replace("</script", "<\\/script") + "\n</script>"


def _read(name: str) -> str:
    return (JS_DIR / name).read_text(encoding="utf-8")


def page_config(env: MutableMapping[str, Any]) -> dict[str, Any]:
    """The JSON the loader reads: base URL and, per pack, scripts, styles and the global name."""
    packs = {}
    for name in _state(env)["packs"]:
        pack = PACKS[name]
        packs[name] = {
            "scripts": [f"vendor/{s}" for s in pack.scripts],
            "styles": [f"vendor/{s}" for s in pack.styles],
            "global": pack.global_name,
            "alias": pack.alias,
        }
    config: dict[str, Any] = {"base": "js/", "packs": packs}
    score = _state(env).get("score")
    if score:
        # file:// cannot fetch scores, fonts or SoundFonts through XHR/workers.
        # Share these bytes once per page; HTTP pages keep using cacheable asset URLs.
        config["score"] = {
            "files": score["files"],
            "font": "data:font/woff2;base64," + _score_binary("font/Bravura.woff2"),
        }
        if score["synth"]:
            config["score"]["soundFont"] = _score_binary("soundfont/sonivox.sf2")
            config["score"]["worker"] = _score_binary("alphaTab.min.js")
    return config


@lru_cache(maxsize=3)
def _score_binary(name: str) -> str:
    return base64.b64encode((VENDOR / "alphatab" / name).read_bytes()).decode("ascii")


def prism_file_name(code: dict[str, Any]) -> str:
    text = prism_bundle(code["languages"], code["numbers"], code["lines"])
    return f"mm-prism-{hashlib.sha1(text.encode()).hexdigest()[:8]}.js"


def page_tags(env: MutableMapping[str, Any], inline: bool) -> tuple[str, str]:
    """``(head, tail)`` HTML for code highlighting and visual engines ('' when not needed)."""
    state = env.get("mm_page")
    if not state or not (state.get("code") or state.get("visual") or state.get("visual_styles")):
        return "", ""
    # The layout sheets of the extensions (code bar, plots, ...) come from the theme file.
    head: list[str] = []
    tail: list[str] = []
    code = state.get("code")
    if code:
        if code["highlighter"] == "prism":
            css = prism_css(code["theme"], code["numbers"], code["lines"])
            head.append("  <style>\n" + css.replace("</", "<\\/") + "\n  </style>")
            bundle = prism_bundle(code["languages"], code["numbers"], code["lines"])
            if inline:
                tail.append(_inline_js(bundle))
            else:
                tail.append(f'<script src="js/{prism_file_name(code)}"></script>')
        tail.append(
            _inline_js(_read("mm-code.js")) if inline else '<script src="js/mm-code.js"></script>'
        )
    if state.get("visual"):
        config = json.dumps(page_config(env), separators=(",", ":")).replace("</", "<\\/")
        tail.append(f'<script id="mm-config" type="application/json">{config}</script>')
        tail.append(
            _inline_js(_read("mm-visuals.js"))
            if inline
            else '<script src="js/mm-visuals.js"></script>'
        )
    if state.get("media"):
        tail.append(
            _inline_js(_read("mm-media.js")) if inline else '<script src="js/mm-media.js"></script>'
        )
    return ("\n".join(head) + "\n" if head else ""), "\n".join(tail) + "\n"


def export_resources(
    env: MutableMapping[str, Any], dest_dir: str | Path, *, packs_only: bool = False
) -> list[Path]:
    """Copy the scripts and packs a linked page needs into *dest_dir* (the page's ``js/``).

    With *packs_only* (a self-contained page) only the engine packs are copied: the small scripts
    are already inside the HTML.
    """
    state = env.get("mm_page")
    if not state:
        return []
    dest = Path(dest_dir)
    written: list[Path] = []

    def write(rel: str, data: bytes) -> None:
        target = dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        written.append(target)

    code = state.get("code")
    if code and not packs_only:
        if code["highlighter"] == "prism":
            text = prism_bundle(code["languages"], code["numbers"], code["lines"])
            write(prism_file_name(code), text.encode("utf-8"))
        write("mm-code.js", (JS_DIR / "mm-code.js").read_bytes())
    if state.get("visual"):
        if not packs_only:
            write("mm-visuals.js", (JS_DIR / "mm-visuals.js").read_bytes())
        for name in state["packs"]:
            pack = PACKS[name]
            licences = {p.parent for p in map(Path, pack.scripts)}
            for rel in (*pack.scripts, *pack.styles, *pack.also):
                write(f"vendor/{rel}", (VENDOR / rel).read_bytes())
            for folder in licences:
                for lic in sorted((VENDOR / folder).glob("LICENSE*")):
                    write(f"vendor/{folder.as_posix()}/{lic.name}", lic.read_bytes())
    if state.get("media") and not packs_only:
        write("mm-media.js", (JS_DIR / "mm-media.js").read_bytes())
    return written
