"""`mathmark check`: validate a Markdown document against the MathMark extensions.

The renderers are forgiving by design: a broken fretboard becomes a small error box, a math
problem is a warning, an unknown reference becomes plain text. That is right for readers but wrong
for an author (human or AI) who needs to know what to fix. `check_source` parses the document with
the full MathMark pipeline and reports every such problem with a line number:

* front matter that is not valid YAML, or has no ``title``;
* ``fretboard`` / ``chess`` blocks that failed to parse, and notes cropped by the viewport;
* math problems (unknown LaTeX commands, unbalanced groups, blocked unsafe commands);
* unresolved ``[[#id]]`` references and duplicate ids;
* citations without a bibliography, or with keys missing from it;
* ``!include`` files that are missing, circular or outside the base directory;
* unclosed or unknown ``:::`` containers, images that do not exist, and misspelled fence names.

Line numbers refer to the document after ``!include`` expansion, so they are exact whenever no
include precedes the reported line.
"""

from __future__ import annotations

import argparse
import difflib
import json
import re
import sys
import warnings
from collections.abc import Iterable, Sequence
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from markdown_it import MarkdownIt
from markdown_it.token import Token

from mathmark import create_mathmark_parser
from mathmark.plugins.engdiag import IMPLEMENTED as _ENG_DIALECTS
from mathmark.plugins.poetry import poetry_plugin
from mathmark.plugins.visual import FENCE_NAMES
from mathmark.renderers.formats import MATHJAX_FONTS
from mathmark.themes import active as active_theme
from mathmark.toc import resolve as toc_resolve

__all__ = ["Diagnostic", "check_source", "main"]

#: Fence languages MathMark turns into something other than code.
_EXTENSION_FENCES = (
    "fretboard",
    "chess",
    "pgn",
    "math",
    "asciimath",
    "am",
    *FENCE_NAMES,
    *(f"eng-{d}" for d in _ENG_DIALECTS),
)
# Valid code languages that also resemble an extension name in the typo heuristic.
_CODE_FENCES_NEAR_EXTENSIONS = frozenset({"asm", "csh", "css", "latex", "tex"})
_URL_RE = re.compile(r"^(?:[a-z][a-z0-9+.-]*:|//|#)", re.IGNORECASE)


@dataclass(frozen=True)
class Diagnostic:
    """One problem found in a document."""

    severity: str  # "error" | "warning"
    code: str
    message: str
    line: int | None = None


def _inline_line(parent: Token, needle: str, fallback: int | None) -> int | None:
    """Line of *needle* inside the inline token *parent* (its first line if not found)."""
    if not parent.map:
        return fallback
    base = parent.map[0] + 1
    index = parent.content.find(needle) if needle else -1
    return base + parent.content.count("\n", 0, index) if index >= 0 else base


def _tokens(tokens: Iterable[Token]) -> Iterable[Token]:
    for token in tokens:
        yield token
        if token.children:
            yield from _tokens(token.children)


def check_source(
    source: str, *, base_dir: str | Path | None = None, allow_html: bool = False
) -> list[Diagnostic]:
    """Parse and render *source* with the MathMark pipeline and return its problems."""
    base = Path(base_dir).resolve() if base_dir is not None else Path.cwd()
    md = create_mathmark_parser(base_dir=base, allow_html=allow_html, allow_unsafe_attrs=allow_html)
    env: dict[str, Any] = {"base_dir": base}
    found: list[Diagnostic] = []

    def add(severity: str, code: str, message: str, line: int | None) -> None:
        found.append(Diagnostic(severity, code, message, line))

    # The sections plugin raises on a repeated explicit id, which would hide every other problem.
    # Report repeats here and rename them so the rest of the document can still be checked.
    source = _rename_duplicate_ids(
        source, lambda msg, line: add("error", "duplicate-id", msg, line)
    )

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")  # the same messages are reported below, with lines
        try:
            tokens = md.parse(source, env)
            md.renderer.render(tokens, md.options, env)
        except Exception as exc:  # noqa: BLE001 - any failure here is a document problem
            add("error", "render-failed", f"{type(exc).__name__}: {exc}", None)
            return found

    try:  # an unknown `toc` value or option is only noticed when the page is assembled
        toc_resolve(env, active_theme(env))
    except ValueError:
        pass  # an unknown theme is reported with the other front-matter problems

    # Problems the renderers only noticed while drawing (unknown engine or highlighter, ...).
    seen_warnings: set[tuple[str, str, int | None]] = set()
    for code, message, where in env.get("mm_warnings", []):
        if (code, message, where) not in seen_warnings:
            seen_warnings.add((code, message, where))
            add("warning", code, message, where)

    # --- front matter ---------------------------------------------------------------------
    if env.get("front_matter_error"):
        add("error", "front-matter", f"invalid YAML front matter: {env['front_matter_error']}", 1)
    elif not (env.get("front_matter") or {}).get("title"):
        add("warning", "front-matter-title", "front matter has no `title`", 1)
    font = str((env.get("front_matter") or {}).get("mathjax_font") or "").strip()
    short = font.lower().removeprefix("mathjax-")
    if font and "/" not in font and short != "default" and short not in MATHJAX_FONTS:
        near = difflib.get_close_matches(short, ["default", *MATHJAX_FONTS], n=1, cutoff=0.6)
        hint = f"; did you mean `{near[0]}`?" if near else ""
        add(
            "error",
            "mathjax-font",
            f"unknown mathjax_font {font!r}; MathJax would draw no equations{hint} "
            f"(choose default or one of {', '.join(MATHJAX_FONTS)})",
            1,
        )

    for message in env.get("math_style_diagnostics", []):  # math-bb, math-rm, math-vec, ...
        add("warning", "math-styles", message, 1)

    ids: dict[str, int | None] = {}
    last_line: int | None = None
    cited: list[tuple[str, int | None]] = []

    for top in tokens:
        if top.map:
            last_line = top.map[0] + 1
        line = last_line

        # --- block-level problems ---------------------------------------------------------
        if top.type == "poem_open":
            for message in top.meta.get("errors", []):
                add("error", "poem", message, line)
        elif top.type == "fretboard":
            if "fretboard_error" in top.meta:
                add("error", "fretboard", str(top.meta["fretboard_error"]), line)
            for notice in top.meta.get("fretboard_warnings", []):
                add("warning", "fretboard-viewport", notice, line)
        elif top.type == "chess_board" and "chess_error" in top.meta:
            add("error", "chess", str(top.meta["chess_error"]), line)
        elif top.type == "mm_visual":
            visual = top.meta["visual"]
            if visual.error:
                add("error", visual.name, visual.error, line)
        elif top.type == "eng_diagram" and "engdiag_error" in top.meta:
            name = top.info.strip().split()[0] if top.info.strip() else "eng-diagram"
            inside = top.meta.get("engdiag_error_line")
            # the block's own line numbers count from the line after the fence
            add("error", name, str(top.meta["engdiag_error"]), (line + inside) if inside else line)
        elif top.type == "include_comment" and top.content.startswith(
            ("Error: ", "Circular reference detected: ")
        ):
            add("error", "include", top.content, _include_line(source, top.content, line))
        elif top.type == "math_block":
            _math(add, top.meta.get("diagnostics", []), str(top.meta.get("raw", "")), line)
        elif top.type == "fence":
            word = top.info.strip().split()[0] if top.info.strip() else ""
            near = difflib.get_close_matches(word, _EXTENSION_FENCES, n=1, cutoff=0.75)
            if (
                word
                and word not in _EXTENSION_FENCES
                and word.lower() not in _CODE_FENCES_NEAR_EXTENSIONS
                and near
            ):
                add(
                    "warning",
                    "fence-name",
                    f"fence `{word}` is plain code; did you mean `{near[0]}`?",
                    line,
                )

        tok_id = top.attrGet("id")
        if tok_id and top.nesting >= 0 and top.type != "inline":
            if tok_id in ids:
                add(
                    "error",
                    "duplicate-id",
                    f"id {tok_id!r} is already used on line {ids[tok_id]}",
                    line,
                )
            else:
                ids[tok_id] = line

        if top.type != "inline" or not top.children:
            continue

        # --- inline problems --------------------------------------------------------------
        text = top.content.lstrip()
        if text.startswith(":::") and not top.meta.get("poem_role"):
            add(
                "warning",
                "container",
                "unclosed or unknown `:::` container; it is shown as text",
                line,
            )
        for child in _tokens(top.children):
            if child.type == "math_inline":
                raw = str(child.meta.get("raw", ""))
                _math(add, child.meta.get("diagnostics", []), raw, _inline_line(top, raw, line))
            elif child.type == "xref":
                if not child.meta.get("resolved", {}).get("exists", False):
                    target = child.meta.get("target", "")
                    add(
                        "error",
                        "xref",
                        f"unresolved reference [[#{target}]]: no element has that id",
                        _inline_line(top, str(target), line),
                    )
            elif child.type == "citation":
                for item in child.meta.get("items", []):
                    cited.append((item["key"], _inline_line(top, "@" + item["key"], line)))
            elif child.type == "image":
                src = str(child.attrGet("src") or "")
                if src and not _URL_RE.match(src) and not (base / src.split("?")[0]).exists():
                    add(
                        "warning",
                        "image",
                        f"image file not found: {src}",
                        _inline_line(top, src, line),
                    )

    # --- citations ------------------------------------------------------------------------
    bibliography = env.get("bibliography") or {}
    reported: set[str] = set()
    for key, where in cited:
        if key in reported:
            continue
        if not bibliography:
            reported.add(key)
            add(
                "error",
                "citation",
                f"citation @{key} but the document has no bibliography "
                "(add a `::: bibtex` block or `bibliography:` in the front matter)",
                where,
            )
        elif key not in bibliography:
            reported.add(key)
            add("error", "citation", f"citation @{key} is not in the bibliography", where)

    found.sort(key=lambda d: (d.line is None, d.line or 0, d.code))
    return found


def _include_line(source: str, message: str, fallback: int | None) -> int | None:
    """Line of the `!include` directive that produced *message* in the original document."""
    target = message.rsplit(": ", 1)[-1].replace(" skipped", "").strip()
    for number, text in enumerate(source.split("\n"), 1):
        stripped = text.strip()
        if stripped.startswith(("!include", "!insert")) and target and target in stripped:
            return number
    return fallback


_ATTR_ID_RE = re.compile(r"\{[^{}\n]*?#([A-Za-z_][\w:.-]*)[^{}\n]*\}")
_FENCE_RE = re.compile(r"^\s{0,3}(`{3,}|~{3,})(.*)$")
_CODE_SPAN_RE = re.compile(r"(?<!`)(?P<ticks>`+)(?!`)(.+?)(?<!`)(?P=ticks)(?!`)")


def _rename_duplicate_ids(source: str, report: Any) -> str:
    """Report `{#id}` attributes that repeat an earlier id and rewrite them to unique ids."""
    seen: dict[str, int] = {}
    out: list[str] = []
    fence: str | None = None
    poetry_lines: set[int] = set()
    if re.search(r":{3,}[ \t]*poem\b", source, re.IGNORECASE):
        # Verse and literal title/author fields are not paragraph attribute blocks.
        # Use the real block parser to respect enclosing quotes, lists and code fences.
        for token in MarkdownIt("commonmark").use(poetry_plugin).parse(source):
            if token.type == "poem_open" and token.map:
                poetry_lines.update(range(*token.map))
    for number, text in enumerate(source.split("\n"), 1):
        if number - 1 in poetry_lines:
            out.append(text)
            continue
        opening = _FENCE_RE.match(text)
        in_body = fence is not None
        if opening and not in_body:
            fence = opening.group(1)[0] * 3  # remember the marker character
        elif (
            opening and in_body and opening.group(1)[0] == fence[0] and not opening.group(2).strip()
        ):
            fence = None
        if not in_body:  # ids on a fence's opening line count, its body does not

            spans = [m.span() for m in _CODE_SPAN_RE.finditer(text)] if not opening else []

            def rename(
                match: re.Match[str],
                number: int = number,
                spans: list[tuple[int, int]] = spans,
            ) -> str:
                if any(a <= match.start() < b for a, b in spans):
                    return match.group(0)  # an id shown inside a code span is documentation
                name = match.group(1)
                if name not in seen:
                    seen[name] = number
                    return match.group(0)
                report(f"id {name!r} is already used on line {seen[name]}", number)
                return match.group(0).replace(f"#{name}", f"#{name}-duplicate-{number}", 1)

            text = _ATTR_ID_RE.sub(rename, text)
        out.append(text)
    return "\n".join(out)


def _math(add: Any, messages: Sequence[str], raw: str, line: int | None) -> None:
    """Report the diagnostics of one math expression."""
    blocked = {m.rsplit("\\", 1)[1] for m in messages if m.startswith("blocked unsafe")}
    shown = raw if len(raw) <= 60 else raw[:57] + "..."
    for message in messages:
        if message.startswith("opaque LaTeX"):
            continue  # intentional `\latex{...}` / `tex"..."`; only informational
        if message.startswith("unknown LaTeX command") and message.rsplit("\\", 1)[1] in blocked:
            continue  # the "blocked" message already names it
        severity = "error" if message.startswith("blocked unsafe") else "warning"
        add(severity, "math", f"{message} (in `{shown}`)", line)


# --- command line -----------------------------------------------------------------------------


def build_argparser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="mathmark check",
        description="Validate a Markdown document against the MathMark extensions.",
    )
    parser.add_argument("input", nargs="?", help="Markdown file, or '-' / omitted for stdin.")
    parser.add_argument("--strict", action="store_true", help="Exit with status 1 on warnings too.")
    parser.add_argument("--json", action="store_true", help="Print the diagnostics as JSON.")
    parser.add_argument(
        "--allow-html", action="store_true", help="Trusted input: allow raw HTML and unsafe LaTeX."
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run `mathmark check`; exit status 0 = clean, 1 = problems found, 2 = unreadable input."""
    args = build_argparser().parse_args(argv)
    try:
        if args.input and args.input != "-":
            path = Path(args.input).resolve()
            source, base, name = path.read_text(encoding="utf-8"), path.parent, args.input
        else:
            source, base, name = sys.stdin.read(), Path.cwd(), "<stdin>"
    except (OSError, UnicodeDecodeError) as exc:
        sys.stderr.write(f"mathmark check: cannot read input: {exc}\n")
        return 2

    diagnostics = check_source(source, base_dir=base, allow_html=args.allow_html)
    errors = [d for d in diagnostics if d.severity == "error"]
    warns = [d for d in diagnostics if d.severity == "warning"]
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if args.json:
        payload = {"file": name, "errors": len(errors), "warnings": len(warns)}
        payload["diagnostics"] = [asdict(d) for d in diagnostics]
        sys.stdout.write(json.dumps(payload, indent=2, ensure_ascii=False) + "\n")
    else:
        for d in diagnostics:
            where = f"{name}:{d.line}" if d.line else name
            sys.stdout.write(f"{where}: {d.severity}: {d.message} [{d.code}]\n")
        sys.stdout.write(f"{name}: {len(errors)} error(s), {len(warns)} warning(s)\n")
    return 1 if errors or (args.strict and warns) else 0


if __name__ == "__main__":
    raise SystemExit(main())
