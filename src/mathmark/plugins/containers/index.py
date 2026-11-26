"""Academic containers plugin (figures, theorem statements, CSV tables) for markdown-it-py."""

from __future__ import annotations

import csv
import html
import re
from collections.abc import MutableMapping, Sequence
from pathlib import Path
from typing import Any

from markdown_it import MarkdownIt
from markdown_it.renderer import RendererProtocol
from markdown_it.rules_core import StateCore
from markdown_it.token import Token
from markdown_it.utils import OptionsDict
from mdit_py_plugins.container import container_plugin

from mathmark.plugins.attrs import parse_attrs

STATEMENT_KINDS = {
    "theorem",
    "lemma",
    "proposition",
    "corollary",
    "definition",
    "example",
    "remark",
    "proof",
}

_CSV_IMG_RE = re.compile(
    r"^!\[(?P<label>[^\]]*)\]\((?P<target>[^)]+)\)(?:\{(?P<attrs>[^{}]+)\})?\s*$"
)


def _prepare_statements(state: StateCore) -> None:
    """Adapt standard container tokens to the public statement token contract."""
    tokens: list[Token] = []
    for token in state.tokens:
        parts = token.type.split("_")
        if len(parts) != 3 or parts[0] != "container" or parts[1] not in STATEMENT_KINDS:
            tokens.append(token)
            continue
        kind = parts[1]
        token.type = f"{kind}_{parts[2]}"
        if token.nesting == 1:
            rest = token.info.strip().split(maxsplit=1)
            raw = rest[1].strip().strip("{}") if len(rest) > 1 else ""
            try:
                attrs = parse_attrs(raw).attrs if raw else {}
            except ValueError:
                attrs = {"id": raw[1:].split()[0]} if raw.startswith("#") else {}
            token.attrs = {"class": f"statement {kind} {attrs.get('class', '')}".strip()}
            token.attrs.update({k: v for k, v in attrs.items() if k not in {"class", "title"}})
            token.meta = {"kind": kind, "id": attrs.get("id", ""), "title": attrs.get("title", "")}
            tokens.append(token)
            title = Token("statement_title", "div", 0)
            title.attrs = {"class": "statement-title"}
            title.meta = {"kind": kind, "title": attrs.get("title", "")}
            tokens.append(title)
        else:
            tokens.append(token)
    state.tokens = tokens


def _render_statement_open(
    self: RendererProtocol,
    tokens: Sequence[Token],
    idx: int,
    options: OptionsDict,
    env: MutableMapping[str, Any],
) -> str:
    attrs = tokens[idx].attrs or {}
    attrs_str = "".join(
        f' {name}="{html.escape(str(val), quote=True)}"' for name, val in attrs.items()
    )
    return f"<div{attrs_str}>\n"


def _render_statement_title(
    self: RendererProtocol,
    tokens: Sequence[Token],
    idx: int,
    options: OptionsDict,
    env: MutableMapping[str, Any],
) -> str:
    title = str(tokens[idx].meta.get("title", "")).strip()
    return f'<div class="statement-title">{html.escape(title)}</div>\n'


def _render_statement_close(
    self: RendererProtocol,
    tokens: Sequence[Token],
    idx: int,
    options: OptionsDict,
    env: MutableMapping[str, Any],
) -> str:
    return "</div>\n"


def theorem_plugin(md: MarkdownIt) -> None:
    """Register theorem-like custom containers (`::: theorem #id`, `::: proof`, etc.)."""
    for kind in sorted(STATEMENT_KINDS):
        container_plugin(
            md,
            kind,
            validate=lambda params, markup, kind=kind: (
                bool(params.strip()) and params.strip().split()[0].lower() == kind
            ),
        )
    md.core.ruler.before("inline", "prepare_statements", _prepare_statements)
    md.add_render_rule("statement_title", _render_statement_title)
    for kind in STATEMENT_KINDS:
        md.add_render_rule(f"{kind}_open", _render_statement_open)
        md.add_render_rule(f"{kind}_close", _render_statement_close)


def _prepare_figures(state: StateCore) -> None:
    """Apply `::: figure #id .class caption="..."` parameters to the figure tokens.

    The id makes the figure a cross-reference target; the caption is shown as a `<figcaption>`
    and used as the reference label.
    """
    open_figures: list[Token] = []
    for token in state.tokens:
        if token.type == "container_figure_open":
            rest = token.info.strip().split(maxsplit=1)
            raw = rest[1].strip().strip("{}") if len(rest) > 1 else ""
            try:
                attrs = parse_attrs(raw).attrs if raw else {}
            except ValueError:
                attrs = {"id": raw[1:].split()[0]} if raw.startswith("#") else {}
            token.attrs = {k: v for k, v in attrs.items() if k != "caption"}
            token.meta["id"] = attrs.get("id", "")
            token.meta["caption"] = str(attrs.get("caption", "")).strip()
            open_figures.append(token)
        elif token.type == "container_figure_close" and open_figures:
            token.meta["caption"] = open_figures.pop().meta.get("caption", "")


def figure_plugin(md: MarkdownIt) -> None:
    """Register `::: figure` container support rendering `<figure>` elements."""
    md.core.ruler.before("inline", "prepare_figures", _prepare_figures)

    def _render_figure_open(
        self: RendererProtocol,
        tokens: Sequence[Token],
        idx: int,
        options: OptionsDict,
        env: MutableMapping[str, Any],
    ) -> str:
        attrs = tokens[idx].attrs or {}
        attrs_str = "".join(
            f' {name}="{html.escape(str(val), quote=True)}"' for name, val in attrs.items()
        )
        return f"<figure{attrs_str}>\n"

    def _render_figure_close(
        self: RendererProtocol,
        tokens: Sequence[Token],
        idx: int,
        options: OptionsDict,
        env: MutableMapping[str, Any],
    ) -> str:
        caption = str(tokens[idx].meta.get("caption", ""))
        figcaption = f"<figcaption>{html.escape(caption)}</figcaption>\n" if caption else ""
        return f"{figcaption}</figure>\n"

    container_plugin(
        md,
        name="figure",
        render=_render_figure_open,
    )
    md.add_render_rule("container_figure_open", _render_figure_open)
    md.add_render_rule("container_figure_close", _render_figure_close)


def _build_csv_table_tokens(
    csv_path: Path, label: str, attrs: dict[str, str], delimiter: str
) -> list[Token]:
    """Read *csv_path* and construct standard markdown-it table tokens."""
    if not csv_path.exists():
        return []

    with csv_path.open("r", encoding="utf-8", newline="") as f:
        rows = list(csv.reader(f, delimiter=delimiter))

    if not rows:
        return []

    tokens: list[Token] = []
    t_open = Token("table_open", "table", 1)
    if "id" in attrs:
        t_open.attrSet("id", attrs["id"])
    if "class" in attrs:
        t_open.attrSet("class", attrs["class"])
    caption = attrs.get("caption") or label
    if caption:
        t_open.meta["caption"] = caption
    tokens.append(t_open)

    has_header = attrs.get("header", "true").lower() != "false"
    if has_header:
        tokens.append(Token("thead_open", "thead", 1))
        tokens.append(Token("tr_open", "tr", 1))
        for cell in rows[0]:
            tokens.append(Token("th_open", "th", 1))
            tokens.append(Token("inline", "", 0, content=cell, children=[]))
            tokens.append(Token("th_close", "th", -1))
        tokens.append(Token("tr_close", "tr", -1))
        tokens.append(Token("thead_close", "thead", -1))
        body_rows = rows[1:]
    else:
        body_rows = rows

    tokens.append(Token("tbody_open", "tbody", 1))
    for row in body_rows:
        tokens.append(Token("tr_open", "tr", 1))
        for cell in row:
            tokens.append(Token("td_open", "td", 1))
            tokens.append(Token("inline", "", 0, content=cell, children=[]))
            tokens.append(Token("td_close", "td", -1))
        tokens.append(Token("tr_close", "tr", -1))
    tokens.append(Token("tbody_close", "tbody", -1))
    tokens.append(Token("table_close", "table", -1))
    return tokens


def csv_table_plugin(
    md: MarkdownIt,
    *,
    base_dir: str | Path | None = None,
    allow_outside_base: bool = False,
) -> None:
    """Register CSV/TSV external table embedding (`![Caption](data.csv){as=table}`).

    Files outside the base directory are ignored unless *allow_outside_base* is True.
    """
    default_base = Path(base_dir).resolve() if base_dir else None

    def _csv_core_rule(state: StateCore) -> None:
        base = Path(state.env.get("base_dir") or default_base or Path.cwd()).resolve()
        tokens = state.tokens
        i = 0
        while i < len(tokens) - 2:
            if (
                tokens[i].type == "paragraph_open"
                and tokens[i + 1].type == "inline"
                and tokens[i + 2].type == "paragraph_close"
            ):
                content = tokens[i + 1].content.strip()
                match = _CSV_IMG_RE.match(content)
                if match:
                    target = match.group("target").strip()
                    raw_attrs = match.group("attrs") or ""
                    parsed = parse_attrs(raw_attrs).attrs if raw_attrs else {}
                    suffix = Path(target).suffix.lower()
                    if parsed.get("as") == "table" or suffix in {".csv", ".tsv"}:
                        delim = parsed.get("delimiter", "," if suffix == ".csv" else "\t")
                        csv_path = (base / target).resolve()
                        if not allow_outside_base and not csv_path.is_relative_to(base):
                            i += 1
                            continue
                        replacement = _build_csv_table_tokens(
                            csv_path, match.group("label").strip(), parsed, delim
                        )
                        if replacement:
                            tokens[i : i + 3] = replacement
                            i += len(replacement)
                            continue
            i += 1

    md.core.ruler.before("inline", "csv_table_embed", _csv_core_rule)


def academic_containers_plugin(
    md: MarkdownIt,
    *,
    base_dir: str | Path | None = None,
    allow_outside_base: bool = False,
) -> None:
    """Convenience plugin registering `figure_plugin`, `theorem_plugin`, and `csv_table_plugin`."""
    figure_plugin(md)
    theorem_plugin(md)
    csv_table_plugin(md, base_dir=base_dir, allow_outside_base=allow_outside_base)
