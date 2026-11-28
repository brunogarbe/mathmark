"""The ``::: poem`` container; its body is verse with inline Markdown."""

from __future__ import annotations

import html
import re

from markdown_it import MarkdownIt
from markdown_it.rules_block import StateBlock
from markdown_it.rules_core import StateCore
from markdown_it.token import Token

from mathmark.plugins.attrs import parse_attrs
from mathmark.plugins.citations import parse_citation_group

OPENING = re.compile(r"^(:{3,})[ \t]*poem(?:[ \t]+(.*))?$", re.IGNORECASE)


def _block(state: StateBlock, start: int, end: int, silent: bool) -> bool:
    if state.is_code_block(start):
        return False
    first = state.src[state.bMarks[start] + state.tShift[start] : state.eMarks[start]]
    match = OPENING.fullmatch(first.rstrip())
    if not match:
        return False
    if silent:
        return True

    marker, parameters = match[1], (match[2] or "").strip()
    errors = []
    try:
        attrs = parse_attrs(parameters.strip("{}") if parameters.startswith("{") else parameters)
        attributes = attrs.attrs
    except ValueError as exc:
        attributes = {}
        errors.append(str(exc))
    citation = attributes.get("cite", "")
    if "cite" in attributes and not parse_citation_group(citation):
        errors.append('cite expects a citation group such as "[@key, p. 12]"')

    closing = re.compile(rf"^:{{{len(marker)},}}[ \t]*$")
    stop = start + 1
    closed = False
    while stop < end:
        if state.sCount[stop] < state.blkIndent and not state.isEmpty(stop):
            break
        line = state.src[state.bMarks[stop] + state.tShift[stop] : state.eMarks[stop]]
        if state.sCount[stop] - state.blkIndent < 4 and closing.fullmatch(line):
            closed = True
            break
        stop += 1
    if not closed:
        errors.append(f"unclosed poem; expected a closing {marker}")

    opening = state.push("poem_open", "div", 1)
    opening.block = True
    opening.markup = marker
    opening.info = "poem" + (" " + parameters if parameters else "")
    opening.content = state.getLines(start + 1, stop, state.blkIndent, True)
    opening.map = [start, stop + int(closed)]
    opening.attrs = {k: v for k, v in attributes.items() if k not in {"title", "author", "cite"}}
    opening.attrJoin("class", "poem")
    opening.meta = {
        "title": attributes.get("title", ""),
        "author": attributes.get("author", ""),
        "cite": citation,
        "errors": errors,
    }
    state.env["has_poetry"] = True

    def push(kind: str, tag: str, nesting: int, **kwargs) -> Token:
        token = state.push(kind, tag, nesting)
        token.block = True
        for name, value in kwargs.items():
            setattr(token, name, value)
        return token

    if opening.meta["title"]:
        push("poem_title", "p", 0, content=opening.meta["title"])
    in_stanza = False
    for number in range(start + 1, stop):
        line = state.getLines(number, number + 1, state.blkIndent, False).expandtabs(4)
        if not line.strip():
            if in_stanza:
                push("poem_stanza_close", "div", -1)
                in_stanza = False
            continue
        if not in_stanza:
            push("poem_stanza_open", "div", 1, attrs={"class": "poem-stanza"})
            in_stanza = True
        indent = len(line) - len(line.lstrip(" "))
        push(
            "poem_line_open",
            "div",
            1,
            attrs={"class": "poem-line", "style": f"--poem-indent: {indent}ch"},
            meta={"indent": indent},
        )
        push(
            "inline",
            "",
            0,
            content=line[indent:],
            children=[],
            map=[number, number + 1],
            meta={"poem_role": "line"},
        )
        push("poem_line_close", "div", -1)
    if in_stanza:
        push("poem_stanza_close", "div", -1)
    if opening.meta["author"] or citation:
        push("poem_attribution_open", "p", 1, attrs={"class": "poem-attribution"})
        push("poem_author", "span", 0, meta={"poem": opening.meta})
        if citation:
            push(
                "inline",
                "",
                0,
                content=citation,
                children=[],
                map=[start, start + 1],
                meta={"poem_role": "citation"},
            )
        push("poem_attribution_close", "p", -1)
    push("poem_close", "div", -1, markup=marker)
    state.line = stop + int(closed)
    return True


def _authors(state: StateCore) -> None:
    bibliography = state.env.get("bibliography", {})
    for token in state.tokens:
        if token.type != "poem_author":
            continue
        poem = token.meta["poem"]
        author = poem["author"]
        items = parse_citation_group(poem["cite"])
        if not author and len(items) == 1:
            entry = bibliography.get(items[0].key)
            fields = getattr(entry, "fields", entry or {})
            fields = fields.get("fields", fields)
            people = []
            for person in fields.get("author", "").split(" and "):
                parts = [part.strip() for part in person.split(",")]
                # BibTeX: Last, First; or Last, Jr, First.
                people.append(
                    " ".join(parts[-1:] + parts[:1] + parts[1:-1])
                    if len(parts) > 1
                    else person.strip()
                )
            author = ", ".join(person for person in people if person)
        token.content = author


def poetry_plugin(md: MarkdownIt) -> None:
    """Register ``::: poem #id title="..." author="..." cite="[@key]"``.

    Newlines delimit verse lines, blank lines delimit stanzas, and spaces remain
    significant. Each verse line passes through the normal inline parser, so
    emphasis, links, citations, math and footnotes share the document's rules.
    A single cited bibliography entry supplies the author when none is explicit.
    """
    md.block.ruler.before(
        "fence", "poem", _block, {"alt": ["paragraph", "reference", "blockquote", "list"]}
    )
    md.core.ruler.before("inline", "poem_authors", _authors)

    def title(self, tokens, idx, options, env):
        return '<p class="poem-title">' + html.escape(tokens[idx].content) + "</p>\n"

    def author(self, tokens, idx, options, env):
        name = tokens[idx].content
        return '<span class="poem-author">— ' + html.escape(name) + "</span> " if name else ""

    md.add_render_rule("poem_title", title)
    md.add_render_rule("poem_author", author)
