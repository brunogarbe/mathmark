"""Table of contents of an HTML page: built from the rendered headings, drawn as a sidebar.

Where it sits and how it looks is a theme setting (the ``[toc]`` section of a theme file); the
command line (``--toc``) and the document's front matter (``toc:``) can override it::

    [toc]
    css = "toc.css"        # the sidebar: loaded only on pages that show one
    position = "right"     # right, left or none (no table of contents)
    depth = 4              # levels of nesting listed
    collapsed = true       # only the branch being read is unfolded
    numbers = true         # show the section numbers (the ones the page shows at its headings)
    min = 2                # no table of contents below this many headings
    title = "Contents"     # the heading of the sidebar

The list comes from the ``<h1>`` to ``<h6>`` elements that have an ``id`` (the sections plugin
gives every heading one), so it follows the anchors of the page and costs nothing at render time.
A heading with the class ``no-toc`` is left out. Pages without enough headings get no sidebar.

The behaviour (fold and unfold, the heading in view, the drawer of narrow screens)
is ``renderers/js/mm-toc.js``, inlined into the page; the page stays readable without scripts.
"""

from __future__ import annotations

import html
import re
from collections.abc import Mapping, MutableMapping
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

from . import settings
from .themes import POSITIONS, TOC_OPTIONS, Theme

_SCRIPT = Path(__file__).resolve().parent / "renderers" / "js" / "mm-toc.js"
_KEEP = frozenset({"code", "em", "strong", "i", "b", "sub", "sup", "kbd", "mark"})
_SKIP_CLASS = "no-toc"


@dataclass
class Entry:
    """One heading of the page and the headings nested under it."""

    level: int  # 1 to 6, the heading's own level
    ident: str
    text: str  # the title as HTML (text and a few inline tags, math kept as its delimiters)
    number: str
    children: list[Entry] = field(default_factory=list)


class _Headings(HTMLParser):
    """Collects the headings (with an id) of an HTML fragment, in document order."""

    def __init__(self, *, top_level: bool = False) -> None:
        super().__init__(convert_charrefs=True)
        self._top_level = top_level  # back matter: every heading is a top-level entry
        self._sections: list[str] = []  # ids of the <section>s around the current position
        self.found: list[tuple[int, str, str, str]] = []  # level, id, html, number
        self._open: tuple[int, str, str, bool] | None = None
        self._parts: list[str] = []
        self._link_depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "section":
            self._sections.append(dict((name, value or "") for name, value in attrs).get("id", ""))
        elif len(tag) == 2 and tag[0] == "h" and tag[1] in "123456":
            values = {name: value or "" for name, value in attrs}
            if self._top_level and not values.get("id") and self._sections:
                values["id"] = self._sections[-1]  # the bibliography: the section carries the id
            skip = _SKIP_CLASS in values.get("class", "").split()
            level = 1 if self._top_level else int(tag[1])
            self._open = (level, values.get("id", ""), values.get("data-number", ""), skip)
            self._parts = []
            self._link_depth = 0
        elif self._open and tag in _KEEP:
            self._parts.append(f"<{tag}>")
        elif self._open and tag == "a":
            self._link_depth += 1  # the entry is itself a link: keep the text, drop the link

    def handle_endtag(self, tag: str) -> None:
        if tag == "section" and self._sections:
            self._sections.pop()
        if not self._open:
            return
        if tag in _KEEP:
            self._parts.append(f"</{tag}>")
        elif tag == "a" and self._link_depth:
            self._link_depth -= 1
        elif len(tag) == 2 and tag[0] == "h" and tag[1] in "123456":
            level, ident, number, skip = self._open
            title = "".join(self._parts).strip()
            if ident and title and not skip:
                self.found.append((level, ident, title, number))
            self._open = None

    def handle_data(self, data: str) -> None:
        if self._open:
            self._parts.append(html.escape(data, quote=False))


def collect(body_html: str, *, top_level: bool = False) -> list[tuple[int, str, str, str]]:
    """``(level, id, title HTML, number)`` of each heading of *body_html* that can be linked to.

    With *top_level* (the bibliography after the document) every heading counts as level 1 and a
    heading without an id takes the id of its ``<section>``.
    """
    parser = _Headings(top_level=top_level)
    parser.feed(body_html)
    parser.close()
    return parser.found


def nest(headings: list[tuple[int, str, str, str]], depth: int) -> tuple[list[Entry], int]:
    """The headings as a tree (a heading nests under the nearest earlier one of a lower level).

    Entries deeper than *depth* levels of nesting are left out. Also returns how many were kept.
    """
    roots: list[Entry] = []
    stack: list[Entry] = []
    kept = 0
    for level, ident, title, number in headings:
        while stack and stack[-1].level >= level:
            stack.pop()
        if len(stack) >= depth:
            continue
        entry = Entry(level, ident, title, number)
        (stack[-1].children if stack else roots).append(entry)
        stack.append(entry)
        kept += 1
    return roots, kept


# --- settings ---------------------------------------------------------------------------------


def _bool(value: Any) -> bool | None:
    if isinstance(value, bool):
        return value
    text = str(value).strip().lower()
    if text in ("1", "true", "yes", "on"):
        return True
    if text in ("0", "false", "no", "off"):
        return False
    return None


def _override(env: MutableMapping[str, Any]) -> tuple[Any, Mapping[str, Any]]:
    """The position asked for by the call or the front matter, and the front matter's options."""
    cli = (env.get("mm_settings") or {}).get("toc")
    front = settings.front_matter(env).get("toc")
    options = front if isinstance(front, Mapping) else {}
    asked = cli if cli not in (None, "") else options.get("position", front)
    return (None if isinstance(asked, Mapping) else asked), options


def resolve(env: MutableMapping[str, Any], theme: Theme) -> dict[str, Any]:
    """The table-of-contents settings of the page: the theme's, then the front matter's, then the
    call's ``toc`` (position only). ``position`` is ``none`` when there is no sidebar."""
    out: dict[str, Any] = dict(theme.toc)
    asked, options = _override(env)

    for key in options.keys() - TOC_OPTIONS.keys():
        settings.warn(env, "toc", f"unknown toc option {key!r}; it is ignored")

    for key, rule in TOC_OPTIONS.items():
        if key == "position" or key not in options:
            continue
        value = options[key]
        if rule is bool:
            ok = _bool(value)
            valid = ok is not None
            value = ok
        elif rule is str:
            valid = isinstance(value, str) and bool(value.strip())
        else:
            low, high = rule
            valid = isinstance(value, int) and not isinstance(value, bool) and low <= value <= high
        if valid:
            out[key] = value.strip() if isinstance(value, str) else value
        else:
            settings.warn(env, "toc", f"toc {key} {value!r} is not valid; the theme's is used")

    if asked not in (None, ""):
        word = str(asked).strip().lower()
        flag = _bool(asked)
        if word in POSITIONS:
            out["position"] = word
        elif flag is False:
            out["position"] = "none"
        elif flag is True:
            out["position"] = out["position"] if out["position"] != "none" else "right"
        else:
            settings.warn(
                env, "toc", f"unknown toc {asked!r}; use {', '.join(POSITIONS)} (or true/false)"
            )
    return out


# --- HTML -------------------------------------------------------------------------------------


def _item(entry: Entry, options: Mapping[str, Any], counter: list[int]) -> str:
    ident = html.escape(entry.ident, quote=True)
    number = ""
    if options["numbers"] and entry.number:
        number = f'<span class="mm-toc-num">{html.escape(entry.number)}</span> '
    link = f'<a class="mm-toc-link" href="#{ident}">{number}{entry.text}</a>'
    if not entry.children:
        return f'<li class="mm-toc-item">\n<div class="mm-toc-row">{link}</div>\n</li>'
    counter[0] += 1
    sub = f"mm-toc-sub-{counter[0]}"
    label = html.escape(re.sub(r"<[^>]+>", "", entry.text), quote=True)
    toggle = (
        f'<button type="button" class="mm-toc-fold" aria-expanded="true" aria-controls="{sub}" '
        f'aria-label="Sub-sections of {label}"></button>'
    )
    return (
        f'<li class="mm-toc-item has-children">\n<div class="mm-toc-row">{toggle}{link}</div>\n'
        f"{_list(entry.children, options, counter, sub)}\n</li>"
    )


def _list(
    entries: list[Entry], options: Mapping[str, Any], counter: list[int], ident: str = ""
) -> str:
    attr = f' id="{ident}"' if ident else ""
    items = "\n".join(_item(entry, options, counter) for entry in entries)
    return f'<ul class="mm-toc-list"{attr}>\n{items}\n</ul>'


def build(body_html: str, env: MutableMapping[str, Any], theme: Theme, tail_html: str = "") -> str:
    """The sidebar for *body_html* and the back matter *tail_html* (the bibliography).

    ``""`` when the theme, the call or the front matter says none, or the page has fewer than
    ``min`` headings.
    """
    options = resolve(env, theme)
    if options["position"] == "none":
        return ""
    roots, kept = nest(
        [*collect(body_html), *collect(tail_html, top_level=True)], int(options["depth"])
    )
    if kept < int(options["min"]):
        return ""
    title = html.escape(str(options["title"]))
    collapsed = "true" if options["collapsed"] else "false"
    script = _SCRIPT.read_text(encoding="utf-8").replace("</script", "<\\/script")
    return (
        f'<div class="mm-toc-root" data-position="{options["position"]}" '
        # Hidden from the first paint, so the unfolded, unplaced list never shows while the page
        # loads; the script reveals it once it has folded and placed it (the noscript rule keeps
        # it visible when there is no scripting).
        f'data-collapsed="{collapsed}" style="visibility:hidden">\n'
        f'<button type="button" class="mm-toc-open" aria-controls="mm-toc" aria-expanded="false">'
        f"{title}</button>\n"
        '<div class="mm-toc-backdrop"></div>\n'
        f'<nav class="mm-toc" id="mm-toc" aria-label="{title}">\n'
        f'<div class="mm-toc-head"><span class="mm-toc-title">{title}</span></div>\n'
        f"{_list(roots, options, [0])}\n"
        "</nav>\n"
        f"<script>\n{script}\n</script>\n"
        "<noscript><style>.mm-toc-root { visibility: visible !important; }</style></noscript>\n"
        "</div>"
    )
