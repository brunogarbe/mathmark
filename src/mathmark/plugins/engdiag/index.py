"""EngDiag Markdown integration: promote ``eng-<dialect>`` fences and render them in every format.

Each fence becomes one ``eng_diagram`` token. ``meta["engdiag"]`` holds the drawing (an
:class:`EngDiagram`) or ``meta["engdiag_error"]`` holds a message and, when known, the line of the
block it refers to. Output: inline SVG in HTML, a TikZ picture in LaTeX, an SVG file for Typst and
Markdown, a text description for plain text.
"""

from __future__ import annotations

import hashlib
import html
import re
from collections.abc import MutableMapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from markdown_it import MarkdownIt
from markdown_it.rules_core import StateCore
from markdown_it.token import Token

from ... import settings
from . import beam, block, circuit, engplot, fbd, logic, mech, optics, textfmt, timing
from .envelope import EngDiagError, Header, build_header, check_dialect, parse_info, split_header
from .model import Diagram
from .scene import DiagramTooLarge, standalone_svg, to_svg, to_tikz

#: dialect name -> module with ``build``, ``KEYS`` and ``SHOWS``
DIALECTS = {
    "circuit": circuit,
    "logic": logic,
    "timing": timing,
    "block": block,
    "mech": mech,
    "fbd": fbd,
    "optics": optics,
    "beam": beam,
    "plot": engplot,
}
TITLES = {
    "circuit": "Circuit",
    "logic": "Logic diagram",
    "timing": "Timing diagram",
    "block": "Block diagram",
    "mech": "Mechanical system",
    "fbd": "Free-body diagram",
    "optics": "Optical diagram",
    "beam": "Structure",
    "plot": "Plots",
}
_INTERNAL = (
    ArithmeticError,
    RecursionError,
    IndexError,
    KeyError,
    ValueError,
    TypeError,
    AttributeError,
)


@dataclass
class EngDiagram:
    """A drawn block, ready for every output format."""

    dialect: str
    header: Header
    diagram: Diagram
    svg: str  # inline, follows the page theme unless the header fixes one
    svg_file: str  # a stand-alone file with fixed colours
    tikz: str
    filename: str
    uid: str

    @property
    def caption(self) -> str:
        return self.header.label

    @property
    def plain_caption(self) -> str:
        """The caption without ``$...$`` markup, for cross-reference labels."""
        return textfmt.plain(self.header.label)


def draw(
    dialect: str,
    content: str,
    options: dict[str, str] | None = None,
    uid: str = "eng",
    base_dir: str | Path | None = None,
) -> EngDiagram:
    """Parse and draw one block; raise :class:`~mathmark.plugins.engdiag.EngDiagError` on error.

    *base_dir* is the folder a ``spice:`` netlist file of an ``eng-circuit`` block is read from
    (nothing outside it is ever read); it defaults to the current folder.
    """
    check_dialect(dialect)
    module = DIALECTS[dialect]
    raw, body, offset = split_header(content)
    header = build_header(raw, options or {}, keys=module.KEYS, shows=module.SHOWS)
    if dialect != "circuit":
        for key in ("spice", "subckt"):
            if key in header.extra:
                raise EngDiagError(f"`{key}` is a header key of eng-circuit only")
    try:
        if dialect == "circuit":
            diagram = module.build(header, body, base_dir)
        else:
            diagram = module.build(header, body)
    except EngDiagError as exc:
        raise EngDiagError(exc.message, exc.line + offset if exc.line else None) from None
    except DiagramTooLarge as exc:
        raise EngDiagError(str(exc)) from None
    except _INTERNAL as exc:
        raise EngDiagError(f"the block could not be drawn ({type(exc).__name__}: {exc})") from exc
    scene = diagram.scene
    if not scene.title:
        scene.title = header.label or TITLES[dialect]
    theme = header.theme
    svg = to_svg(scene, uid=uid, theme=theme, width=header.width, height=header.height)
    file_theme = theme if theme != "auto" else "light"
    svg_file = standalone_svg(
        to_svg(
            scene,
            uid=uid,
            theme=file_theme,
            standalone=True,
            width=header.width,
            height=header.height,
        )
    )
    tikz = to_tikz(scene, theme=file_theme)
    # Hash the actual exported drawing, including fence overrides and SVG IDs.
    digest = hashlib.sha1(svg_file.encode()).hexdigest()[:10]
    stem = re.sub(r"[^A-Za-z0-9_-]", "-", header.id) if header.id else f"engdiag-{dialect}"
    return EngDiagram(dialect, header, diagram, svg, svg_file, tikz, f"{stem}-{digest}.svg", uid)


def parse_engdiag(
    source: str, dialect: str | None = None, base_dir: str | Path | None = None
) -> EngDiagram:
    """Draw a body with *dialect*, or a fence (also accepting the legacy name/body form).

    *base_dir* is where a ``spice:`` netlist file is looked for
    (see :func:`mathmark.plugins.engdiag.draw`).
    """
    if dialect is None:
        first, _, rest = source.lstrip("\r\n").partition("\n")
        if re.match(r"^ {0,3}(`{3,}|~{3,})", first):
            tokens = MarkdownIt("commonmark").parse(source)
            if len(tokens) != 1 or tokens[0].type != "fence":
                raise EngDiagError("provide one engineering diagram fence")
            info, rest = tokens[0].info, tokens[0].content
        else:
            info = first.strip()
        parsed = parse_info(info)
        if parsed is None:
            raise EngDiagError("start with the fence name, for example `eng-circuit`")
        dialect, options = parsed[0], parsed[1]
        return draw(dialect, rest, options, base_dir=base_dir)
    return draw(dialect, source, base_dir=base_dir)


def _assets(env: MutableMapping[str, Any]) -> dict[str, str]:
    return env.setdefault("engdiag_assets", {})


def engdiag_plugin(
    md: MarkdownIt,
    *,
    output_dir: str | Path | None = None,
    strict: bool = False,
    inline_svg: bool = True,
) -> None:
    """Register the ``eng-<dialect>`` fences on *md*.

    *strict* makes an invalid block raise :class:`~mathmark.plugins.engdiag.EngDiagError`;
    otherwise it renders as an error
    box. With *output_dir* the generated ``.svg`` files are also written there; *inline_svg* False
    makes HTML refer to the file with an ``<img>`` instead of embedding the drawing.
    """
    base_out = Path(output_dir) if output_dir is not None else None

    def _promote(state: StateCore) -> None:
        env = state.env
        for token in state.tokens:
            if token.type != "fence" or not token.info.strip().lower().startswith("eng-"):
                continue
            token.type = "eng_diagram"
            token.tag = "figure"
            try:
                parsed = parse_info(token.info)
                if parsed is None:
                    token.type = "fence"
                    continue
                dialect, options, marks = parsed
                for mark in marks:
                    if mark.startswith("#") and len(mark) > 1:
                        token.attrSet("id", mark[1:])
                    elif mark.startswith(".") and len(mark) > 1:
                        token.attrJoin("class", mark[1:])
                count = env["engdiag_count"] = env.get("engdiag_count", 0) + 1
                uid = f"eng{count}{hashlib.sha1(token.content.encode()).hexdigest()[:5]}"
                drawn = draw(dialect, token.content, options, uid, env.get("base_dir"))
            except EngDiagError as exc:
                if strict:
                    raise
                token.meta["engdiag_error"] = exc.message
                token.meta["engdiag_error_line"] = exc.line
                continue
            if drawn.header.id and not token.attrGet("id"):
                token.attrSet("id", drawn.header.id)
            token.meta["engdiag"] = drawn
            _assets(env)[drawn.filename] = drawn.svg_file
            target = base_out or env.get("engdiag_output_dir")
            if target is not None:
                Path(target).mkdir(parents=True, exist_ok=True)
                (Path(target) / drawn.filename).write_text(drawn.svg_file, encoding="utf-8")

    md.core.ruler.after("block", "engdiag", _promote)

    def _render_html(
        self: Any, tokens: Sequence[Token], idx: int, options: Any, env: MutableMapping[str, Any]
    ) -> str:
        tok = tokens[idx]
        settings.use_extension(env, "engdiag")
        if "engdiag_error" in tok.meta:
            dialect = tok.info.strip().split()[0] if tok.info.strip() else "eng"
            message = html.escape(f"{dialect} error: {_error_text(tok)}")
            return f'<pre class="engdiag-error">{message}</pre>\n'
        d: EngDiagram = tok.meta["engdiag"]
        line = tok.map[0] + 1 if tok.map else None
        for note in d.diagram.notes:
            settings.warn(env, f"eng-{d.dialect}", note, line)
        for cls in ("engdiag", f"eng-{d.dialect}"):
            if cls not in (tok.attrGet("class") or "").split():
                tok.attrJoin("class", cls)  # rendering twice must not repeat the class
        attrs = self.renderAttrs(tok)
        caption = f"<figcaption>{textfmt.to_html(d.caption)}</figcaption>\n" if d.caption else ""
        if inline_svg:
            picture = d.svg.replace(
                '<svg class="engdiag-svg"',
                '<svg class="engdiag-svg" style="max-width:100%;height:auto"',
                1,
            )
        else:
            alt = html.escape(textfmt.plain(d.caption) or TITLES[d.dialect])
            picture = f'<img class="engdiag-img" src="{html.escape(d.filename)}" alt="{alt}">'
        return f"<figure{attrs}>\n{picture}\n{caption}</figure>\n"

    md.add_render_rule("eng_diagram", _render_html, fmt="html")


# --- the other formats ------------------------------------------------------------------------


def _tex_caption(text: str) -> str:
    return textfmt.tex(text)


def _error_text(tok: Token) -> str:
    """The message of a failed block, with the line inside the block when it is known."""
    line = tok.meta.get("engdiag_error_line")
    message = str(tok.meta["engdiag_error"])
    return f"line {line}: {message}" if line else message


def render_other(fmt: str, tok: Token, env: MutableMapping[str, Any]) -> str:
    """Text for *fmt* (``plain``, ``markdown``, ``latex`` or ``typst``) without trailing newline."""
    if "engdiag_error" in tok.meta:
        message = " ".join(_error_text(tok).split())
        if fmt == "markdown":
            return f"{tok.markup}{tok.info.strip()}\n{tok.content.rstrip(chr(10))}\n{tok.markup}"
        word = tok.info.strip().split()[0] if tok.info.strip() else "eng"
        return {
            "plain": f"[{word} error: {message}]",
            "latex": f"% {word} error: {message}",
            "typst": f"// {word} error: {message}",
        }[fmt]
    d: EngDiagram = tok.meta["engdiag"]
    ident = tok.attrGet("id")
    label = d.caption
    if fmt == "plain":
        lines = [
            f"[{TITLES[d.dialect]}: {textfmt.plain(label)}]" if label else f"[{TITLES[d.dialect]}]"
        ]
        lines += ["  " + textfmt.plain(s) for s in d.diagram.summary]
        return "\n".join(lines)
    if fmt == "markdown":
        _assets(env)[d.filename] = d.svg_file
        alt = (textfmt.plain(label) or TITLES[d.dialect]).replace("[", "(").replace("]", ")")
        tag = f"{{#{ident}}}" if ident and re.fullmatch(r"[\w.:-]+", ident) else ""
        return f"![{alt}]({d.filename}){tag}"
    if fmt == "latex":
        body = d.tikz
        if not label and not ident:
            return "\\begin{center}\n" + body + "\n\\end{center}"
        lines = ["\\begin{figure}[htbp]", "\\centering", body]
        if label:
            lines.append(f"\\caption{{{_tex_caption(label)}}}")
        elif ident:
            lines.append("\\refstepcounter{figure}")
        if ident and re.fullmatch(r"[\w.:-]+", ident):
            lines.append(f"\\label{{{ident}}}")
        lines.append("\\end{figure}")
        return "\n".join(lines)
    _assets(env)[d.filename] = d.svg_file
    cap = f", caption: [{_typst_text(textfmt.plain(label))}]" if label else ""
    tag = f" <{ident}>" if ident and re.fullmatch(r"[\w.:-]+", ident) else ""
    return f'#figure(image("{d.filename}", width: 85%){cap}){tag}'


def _typst_text(text: str) -> str:
    return "".join("\\" + c if c in "\\#$*_`@<>~[]" else c for c in text)


def has_diagrams(tokens: Sequence[Token]) -> bool:
    """True when the LaTeX preamble needs the ``tikz`` package for these tokens."""
    return any(t.type == "eng_diagram" and "engdiag" in t.meta for t in tokens)
