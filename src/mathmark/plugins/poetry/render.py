"""Verse layout for the non-HTML exporters; inline content uses their usual renderers."""

from __future__ import annotations

import re
from collections.abc import Callable, Iterator, Sequence

from markdown_it.token import Token


def take_poem(opening: Token, tokens: Iterator[Token]) -> list[Token]:
    """Consume through the matching closing token from the surrounding token stream."""
    result = [opening]
    for token in tokens:
        result.append(token)
        if token.type == "poem_close":
            break
    return result


def render_poem(
    fmt: str,
    tokens: Sequence[Token],
    inline: Callable[[Sequence[Token]], str],
    escape: Callable[[str], str],
) -> str:
    """Render a complete poem without letting generic paragraph spacing split its lines."""
    opening = tokens[0]
    if fmt == "markdown":
        return f"{opening.markup} {opening.info}\n{opening.content}{opening.markup}"

    title = str(opening.meta.get("title", ""))
    identifier = opening.attrGet("id")
    lines = []
    if fmt == "latex":
        if identifier:
            lines.append(r"\hypertarget{" + escape(identifier) + "}{}")
        lines.append(r"\begin{verse}")
        if title:
            lines.append(r"\textbf{" + escape(title) + r"}\par\nobreak\smallskip")
    elif fmt == "typst":
        lines.append("#block[")
        if title:
            lines.append(f"#strong[{escape(title)}]\n#parbreak()\n#v(0.5em)")
    elif title:
        lines.extend([title, ""])

    indent = 0
    attribution = []
    in_attribution = False
    for token in tokens[1:]:
        if token.type == "poem_stanza_open" and fmt == "typst":
            lines.append("#block(above: 0em, below: 1em)[\n#set block(spacing: 0.4em)")
        elif token.type == "poem_line_open":
            indent = token.meta["indent"]
        elif token.type == "poem_attribution_open":
            in_attribution = True
        elif token.type == "poem_author" and token.content:
            attribution.append("— " + escape(token.content))
        elif token.type == "inline":
            if in_attribution:
                attribution.append(inline(token.children or []))
                continue
            # Explicit spaces are needed in TeX/Typst; ordinary markup collapses them.
            children = list(token.children or [])
            if fmt in {"latex", "typst"}:
                expanded = []
                for child in children:
                    if child.type == "text":
                        for part in re.split(r"( {2,})", child.content):
                            copy = Token("text", "", 0)
                            copy.content = part
                            if part.startswith("  "):
                                copy.type = "poem_space"
                            expanded.append(copy)
                    else:
                        expanded.append(child)
                children = expanded
            rendered = inline(children)
            if fmt == "latex":
                lines.append(rf"\hspace*{{{indent * 0.5:g}em}}{rendered}\\")
            elif fmt == "typst":
                # Every source line is its own paragraph with a hanging continuation.
                lines.append(
                    f"#pad(left: {indent * 0.5:g}em)["
                    "#set par(first-line-indent: 0em, hanging-indent: 1.5em, spacing: 0em)\n"
                    f"{rendered}\n#parbreak()\n]\n"
                )
            else:
                lines.append(" " * indent + rendered)
        elif token.type == "poem_stanza_close":
            # The verse environment already gives wrapped continuations a hanging indent.
            lines.append(r"\par\medskip" if fmt == "latex" else "]" if fmt == "typst" else "")
    if attribution:
        lines.extend(["", " ".join(attribution)])
    if fmt == "latex":
        lines.append(r"\end{verse}")
    elif fmt == "typst":
        label = f" <{identifier}>" if identifier and re.fullmatch(r"[\w.:-]+", identifier) else ""
        lines.append("]" + label)
    return "\n".join(lines).rstrip()
