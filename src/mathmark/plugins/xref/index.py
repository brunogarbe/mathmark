"""Cross-reference plugin (`[[target]]` or `[[target|Custom Label]]`) for markdown-it-py."""

from __future__ import annotations

import html
import re
from collections.abc import MutableMapping, Sequence
from typing import Any

from markdown_it import MarkdownIt
from markdown_it.renderer import RendererProtocol
from markdown_it.rules_core import StateCore
from markdown_it.rules_inline import StateInline
from markdown_it.token import Token
from markdown_it.utils import OptionsDict

_XREF_RE = re.compile(r"^\[\[(?P<id>[A-Za-z0-9_:\-./#]+)(?:\|(?P<label>[^\]]+))?\]\]")


def _xref_inline_rule(state: StateInline, silent: bool) -> bool:
    """Tokenize `[[id]]` or `[[id|label]]` cross-references."""
    pos = state.pos
    src = state.src

    if pos + 1 >= len(src) or src[pos : pos + 2] != "[[":
        return False

    match = _XREF_RE.match(src[pos:])
    if not match:
        return False

    target = match.group("id").lstrip("#").strip()
    label = (match.group("label") or "").strip()

    if not silent:
        token = state.push("xref", "a", 0)
        token.content = match.group(0)
        token.meta = {"target": target, "label": label}

    state.pos += match.end()
    return True


def _xref_core_rule(state: StateCore) -> None:
    """Scan all numbered/identified block tokens and resolve `xref` targets."""
    refs: dict[str, dict[str, Any]] = state.env.setdefault("mathmark_references", {})
    counters: dict[str, int] = {}

    for idx, token in enumerate(state.tokens):
        tok_id = token.attrGet("id") or (token.meta or {}).get("id")
        if not tok_id:
            continue

        if tok_id in refs:
            continue

        if token.type == "heading_open":
            inline_tok = state.tokens[idx + 1] if idx + 1 < len(state.tokens) else None
            title = inline_tok.content if inline_tok and inline_tok.type == "inline" else tok_id
            sec_num = token.meta.get("section_number")
            refs[tok_id] = {
                "kind": "section",
                "id": tok_id,
                "label": title,
                "number": sec_num,
                "href": f"#{tok_id}",
            }
        elif token.type in ("math_block", "math_block_eqno"):
            counters["equation"] = counters.get("equation", 0) + 1
            num = token.meta.get("number") or str(counters["equation"])
            refs[tok_id] = {
                "kind": "equation",
                "id": tok_id,
                "label": f"Equation ({num})",
                "number": num,
                "href": f"#{tok_id}",
            }
        elif token.type == "table_open":
            counters["table"] = counters.get("table", 0) + 1
            num = str(counters["table"])
            refs[tok_id] = {
                "kind": "table",
                "id": tok_id,
                "label": f"Table {num}",
                "number": num,
                "href": f"#{tok_id}",
            }
        elif (token.type == "fretboard" and "fretboard_error" in token.meta) or (
            token.type == "chess_board" and "chess_error" in token.meta
        ):
            continue  # a failed diagram is not a figure: no number, and no dangling reference
        elif token.type == "mm_visual" and token.meta["visual"].error:
            continue  # a failed plot or diagram is not a figure
        elif token.type == "eng_diagram" and "engdiag_error" in token.meta:
            continue  # nor is a failed engineering diagram
        elif token.type in (
            "container_figure_open",
            "fretboard",
            "chess_board",
            "mm_visual",
            "eng_diagram",
        ):
            counters["figure"] = counters.get("figure", 0) + 1
            num = str(counters["figure"])
            fb = token.meta.get("fretboard")
            visual = token.meta.get("visual")
            eng = token.meta.get("engdiag")
            title = (
                getattr(fb, "title", None)
                or token.meta.get("chess_caption")
                or token.meta.get("caption")
                or (visual.label if visual is not None else None)
                or (eng.plain_caption if eng is not None else None)
            )
            label = f"Figure {num} ({title})" if title else f"Figure {num}"
            refs[tok_id] = {
                "kind": "figure",
                "id": tok_id,
                "label": label,
                "number": num,
                "href": f"#{tok_id}",
            }
        elif token.type == "poem_open":
            refs[tok_id] = {
                "kind": "poem",
                "id": tok_id,
                "label": token.meta.get("title") or "Poem",
                "href": f"#{tok_id}",
            }
        elif token.type.endswith("_open") and "kind" in token.meta:
            kind = token.meta["kind"]
            counters[kind] = counters.get(kind, 0) + 1
            num = str(counters[kind])
            refs[tok_id] = {
                "kind": kind,
                "id": tok_id,
                "label": f"{kind.capitalize()} {num}",
                "number": num,
                "href": f"#{tok_id}",
            }

    # Resolve inline xref tokens
    inline_groups = [t.children for t in state.tokens if t.type == "inline" and t.children]
    metadata = state.env.get("front_matter_tokens", {})
    inline_groups.extend(metadata.values())
    for children in inline_groups:
        for child in children:
            if child.type != "xref":
                continue
            target = child.meta["target"]
            custom_label = child.meta.get("label")
            ref_info = refs.get(target)
            if ref_info:
                if custom_label:
                    display = custom_label
                elif ref_info["kind"] == "equation" and ref_info.get("number"):
                    display = f"Equation {ref_info['number']}"
                elif ref_info.get("label"):
                    display = str(ref_info["label"])
                else:
                    display = target
                child.meta["resolved"] = {
                    "exists": True,
                    "kind": ref_info["kind"],
                    "href": ref_info.get("href", f"#{target}"),
                    "display": display,
                }
            else:
                child.meta["resolved"] = {
                    "exists": False,
                    "href": f"#{target}",
                    "display": custom_label or target,
                }

    if metadata:
        state.env["front_matter_rendered"] = {
            key: state.md.renderer.renderInline(children, state.md.options, state.env)
            for key, children in metadata.items()
        }


def _render_xref(
    self: RendererProtocol,
    tokens: Sequence[Token],
    idx: int,
    options: OptionsDict,
    env: MutableMapping[str, Any],
) -> str:
    """Render an `xref` token as an HTML link (or `<span class="missing-ref">`)."""
    token = tokens[idx]
    resolved = token.meta.get("resolved", {})
    target = token.meta.get("target", "")
    display = html.escape(resolved.get("display") or token.meta.get("label") or target)
    safe_target = html.escape(target, quote=True)
    if not resolved.get("exists", False):
        return f'<span class="missing-ref" data-ref="{safe_target}">{display}</span>'
    href = html.escape(resolved.get("href", f"#{target}"), quote=True)
    return (
        f'<a href="{href}" class="xref" data-ref="{html.escape(target, quote=True)}">{display}</a>'
    )


def xref_plugin(md: MarkdownIt) -> None:
    """Register `[[#id|label]]` cross-reference parsing and resolution on *md*."""
    md.inline.ruler.before("link", "xref", _xref_inline_rule)
    md.core.ruler.push("xref_resolve", _xref_core_rule)
    md.add_render_rule("xref", _render_xref)
