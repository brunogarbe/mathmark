"""Fretboard Markdown fence promotion and output integration."""

from __future__ import annotations

import html
import re
import shlex
import warnings
from collections.abc import MutableMapping, Sequence
from pathlib import Path
from typing import Any

from markdown_it import MarkdownIt
from markdown_it.rules_core import StateCore
from markdown_it.token import Token

from ... import settings
from .model import Fretboard, FretboardError
from .parser import fretboard_warnings, option_key, parse_fretboard
from .render import md_alt, svg_filename, to_svg, to_tikz

_TRAILING_ATTR_RE = re.compile(r"\s*\{([^{}]+)\}\s*$")


def _parse_info_options(info: str, names: Sequence[str]) -> tuple[dict[str, str], str | None]:
    """Parse fence info string `fretboard key=val ... {#id .class}`."""
    stripped = info.strip()
    if not stripped:
        return {}, None

    attr_block: str | None = None
    m_attr = _TRAILING_ATTR_RE.search(stripped)
    if m_attr:
        attr_block = m_attr.group(1)
        stripped = stripped[: m_attr.start()].strip()

    try:
        parts = shlex.split(stripped)
    except ValueError as exc:
        raise FretboardError(f"Invalid fence option quoting: {stripped!r}") from exc

    if not parts or parts[0] not in names:
        return {}, None

    if attr_block:  # `{#id title="x"}` takes the same key=value options as the bare form
        try:
            braced = shlex.split(attr_block)
        except ValueError as exc:
            raise FretboardError(f"Invalid fence option quoting: {attr_block!r}") from exc
        parts += [w for w in braced if "=" in w and not w.startswith(("#", "."))]

    opts: dict[str, str] = {}
    for part in parts[1:]:
        if "=" not in part:
            raise FretboardError(f"Expected key=value fence option, got {part!r}")
        k, v = part.split("=", 1)
        key = option_key(k.strip())  # `e` and `E` are different strings, other names are folded
        if key == "caption":
            key = "title"  # the caption of a diagram is its `title`
        if key in opts:
            raise FretboardError(f"Duplicate fence option: {key!r}")
        opts[key] = v.strip()
    return opts, attr_block


def fretboard_plugin(
    md: MarkdownIt,
    *,
    names: Sequence[str] = ("fretboard",),
    inline_svg: bool = True,
    output_dir: str | Path | None = None,
    strict: bool = False,
) -> None:
    """Register the fretboard diagram plugin on a `MarkdownIt` instance.

    Parameters
    ----------
    md:
        The `MarkdownIt` parser instance.
    names:
        Fence info language names to recognize (default: `("fretboard",)`).
    inline_svg:
        If `True`, HTML output embeds `<svg>` directly inside `<figure class="fretboard">`.
        If `False`, HTML output emits `<img class="fretboard" src="fretboard-<hash>.svg">`.
    output_dir:
        Optional directory where generated `.svg` files are written on disk.
    strict:
        If `True`, invalid fretboard syntax raises `FretboardError`.
        If `False`, invalid syntax renders `<pre class="fretboard-error">`.
    """
    fence_names = set(names)
    base_out_dir = Path(output_dir) if output_dir is not None else None

    def _promote_fretboard_tokens(state: StateCore) -> None:
        for token in state.tokens:
            if token.type != "fence":
                continue
            info_words = token.info.strip().split()
            if not info_words or info_words[0] not in fence_names:
                continue

            token.type = "fretboard"
            token.tag = "figure"
            try:
                opts, attr_block = _parse_info_options(token.info, names)
                if attr_block:
                    for part in shlex.split(attr_block):
                        if part.startswith("#") and len(part) > 1:
                            token.attrSet("id", part[1:])
                        elif part.startswith(".") and len(part) > 1:
                            token.attrJoin("class", part[1:])
                fb = parse_fretboard(token.content, **opts)
            except FretboardError as exc:
                if strict:
                    raise
                token.meta["fretboard_error"] = str(exc)
                continue

            svg_str = to_svg(fb)
            fname = svg_filename(fb, svg_str)
            token.meta["fretboard"] = fb
            token.meta["fretboard_svg"] = svg_str
            token.meta["fretboard_filename"] = fname
            notices = fretboard_warnings(fb)
            if notices:
                token.meta["fretboard_warnings"] = notices
                state.env.setdefault("fretboard_warnings", []).extend(notices)
                for notice in notices:
                    warnings.warn(f"fretboard: {notice}", stacklevel=1)

            assets = state.env.setdefault("fretboard_assets", {})
            assets[fname] = svg_str

            target_dir = base_out_dir or state.env.get("fretboard_output_dir")
            if target_dir is not None:
                target_path = Path(target_dir)
                target_path.mkdir(parents=True, exist_ok=True)
                (target_path / fname).write_text(svg_str, encoding="utf-8")

    md.core.ruler.after("block", "fretboard", _promote_fretboard_tokens)

    def _render_html(
        self: Any,
        tokens: Sequence[Token],
        idx: int,
        options: Any,
        env: MutableMapping[str, Any],
    ) -> str:
        tok = tokens[idx]
        settings.use_extension(env, "fretboard")
        if "fretboard_error" in tok.meta:
            err = html.escape(str(tok.meta["fretboard_error"]))
            return f'<pre class="fretboard-error">{err}</pre>\n'

        fb: Fretboard = tok.meta["fretboard"]
        svg_str: str = tok.meta["fretboard_svg"]
        fname: str = tok.meta["fretboard_filename"]

        if "fretboard" not in (tok.attrGet("class") or "").split():
            tok.attrJoin("class", "fretboard")  # rendering twice must not repeat the class
        attrs_html = self.renderAttrs(tok)

        if inline_svg:
            return f"<figure{attrs_html}>\n{svg_str}\n</figure>\n"

        alt = html.escape(fb.title or "Fretboard diagram")
        return (
            f'<figure{attrs_html}><img class="fretboard-img" src="{fname}" alt="{alt}"/></figure>\n'
        )

    def _render_latex(
        self: Any,
        tokens: Sequence[Token],
        idx: int,
        options: Any,
        env: MutableMapping[str, Any],
    ) -> str:
        tok = tokens[idx]
        if "fretboard_error" in tok.meta:
            message = " ".join(str(tok.meta["fretboard_error"]).split())  # keep it one comment line
            return f"% fretboard error: {message}\n"
        fb: Fretboard = tok.meta["fretboard"]
        return "\\begin{center}\n" + to_tikz(fb) + "\n\\end{center}\n"

    def _render_markdown(
        self: Any,
        tokens: Sequence[Token],
        idx: int,
        options: Any,
        env: MutableMapping[str, Any],
    ) -> str:
        tok = tokens[idx]
        if "fretboard_error" in tok.meta:
            info = tok.info.strip()
            return f"{tok.markup}{info}\n{tok.content}{tok.markup}\n"
        fb: Fretboard = tok.meta["fretboard"]
        fname: str = tok.meta["fretboard_filename"]
        alt = fb.title or "Fretboard diagram"
        return f"![{md_alt(alt)}]({fname})\n"

    md.add_render_rule("fretboard", _render_html, fmt="html")
    md.add_render_rule("fretboard", _render_latex, fmt="latex")
    md.add_render_rule("fretboard", _render_markdown, fmt="markdown")
    md.add_render_rule("fretboard", _render_markdown, fmt="md")
