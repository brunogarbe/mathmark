"""The MathMark math plugin: delimiters, labels, numbering and dialect translation.

One plugin owns everything about math, so there is a single numbering sequence and one label syntax.

Syntax
------
* Inline: ``$x^2$`` (Pandoc rules: ``costs $5 and $10`` stays text) and GitHub-style
  ``$`x^2`$`` (always hybrid). Optionally classic backticks (``backticks=True``).
* Display: ``$$ ... $$`` on one line or several. With ``allow_labels`` a label may follow the
  closing ``$$``: ``$$a=1$$ {eq1}``, ``{#eq1}`` or ``(eq1)``. A numeric label sets the number.
* Fences: ```` ```math ````, ```` ```asciimath ```` / ```` ```am ````, optionally with a label:
  ```` ```math {#eq1} ```` or ```` ```asciimath (eq1) ````.

Dialects
--------
``dialect="auto"`` guesses per expression between LaTeX (passed through), the hybrid dialect
(AsciiMath grammar plus Unicode and LaTeX constructs) and the loose Typst-style parser.
``"latex"``, ``"hybrid"``, ``"typst"`` force one of them; a front-matter ``math:`` key does the same
for a document (when the option is ``"auto"``). The former ``"asciimath"`` name is an alias of
``"hybrid"``, which is a superset of AsciiMath.
``asciimath`` / ``am`` fences and ``$`...`$`` are always hybrid.

Tokens are ``math_inline`` / ``math_block`` with ``token.content`` holding the LaTeX and ``meta``
holding ``source``, ``normalized``, ``latex``, ``typst``, ``dialect``, ``ast`` and ``number``.
Labelled equations land in ``env["mathmark_references"]`` so ``[[#eq1]]`` can reference them.
"""

from __future__ import annotations

import html
import re
import warnings
from collections.abc import MutableMapping, Sequence
from typing import Any

from markdown_it import MarkdownIt
from markdown_it.renderer import RendererProtocol
from markdown_it.rules_block import StateBlock
from markdown_it.rules_core import StateCore
from markdown_it.rules_inline import StateInline
from markdown_it.token import Token
from markdown_it.utils import OptionsDict

from .ast import normalize_math
from .safety import neutralize_latex
from .styles import SymbolStyles

DIALECTS = ("auto", "latex", "typst", "hybrid")
#: Removed dialect names that are still accepted and mean the same as their replacement.
DIALECT_ALIASES = {"asciimath": "hybrid"}

_ID = r"[A-Za-z_][\w\-:.]*"
# A label after the closing `$$`: `(eq1)`, `{#eq1}`, `{eq1}` or `{#eq1 .class}`.
_LABEL_RE = re.compile(
    rf"^(?P<body>.*?)\$\$\s*(?:\((?P<paren>[^)]+)\)|\{{\s*#?(?P<brace>{_ID})[^{{}}]*\}})\s*$"
)
_FENCE_RE = re.compile(
    rf"^(?P<lang>\w+)\b\s*(?:\{{\s*#?(?P<brace>{_ID})[^{{}}]*\}}|\((?P<paren>{_ID})\))?"
)
_ASCIIMATH_FENCES = frozenset({"asciimath", "am"})


def _label_of(match: re.Match[str]) -> str:
    return (match.group("paren") or match.group("brace")).strip()


# --- inline -----------------------------------------------------------------------------------


def _make_inline_rule(*, dollar_math: bool, dollar_backtick: bool, backticks: bool):  # type: ignore[no-untyped-def]
    """Build the inline rule recognising `$...$`, `$`...`$` and (optionally) backtick math."""

    def push(state: StateInline, raw: str, dialect: str | None) -> None:
        token = state.push("math_inline", "math", 0)
        token.content = raw
        token.meta = {"raw": raw, "dialect_hint": dialect}

    def rule(state: StateInline, silent: bool) -> bool:
        src, pos = state.src, state.pos
        char = src[pos]

        if char == "`" and backticks and not src.startswith("``", pos):
            start = pos + 1
            end = start
            while True:
                end = src.find("`", end)
                if end == -1 or not src.startswith("`", end + 1):
                    break
                end += 2  # skip a run of several backticks
            if end == -1 or end <= start or not src[start:end].strip() or "\n" in src[start:end]:
                return False
            if not silent:
                push(state, src[start:end], "hybrid")
            state.pos = end + 1
            return True

        if char != "$" or not (dollar_math or dollar_backtick):
            return False

        if dollar_backtick and src.startswith("$`", pos):
            start = pos + 2
            end = src.find("`$", start)
            if end == -1 or end <= start or not src[start:end].strip() or "\n" in src[start:end]:
                return False
            if not silent:
                push(state, src[start:end], "hybrid")
            state.pos = end + 2
            return True

        if not dollar_math:
            return False
        if src.startswith("$$", pos):
            # Display math is a block construct. Keep a stray `$$` literal so the second `$`
            # cannot open an inline equation.
            if not silent:
                state.pending += "$$"
            state.pos += 2
            return True

        # Pandoc's rules for `$...$` (so "costs $5 and $10" is text, not math):
        #  1. the opening `$` is immediately followed by a non-whitespace character;
        #  2. the closing `$` is immediately preceded by a non-whitespace character;
        #  3. the closing `$` is not immediately followed by a digit.
        # A `$` preceded by an odd number of backslashes is escaped and never closes.
        start = pos + 1
        if start >= len(src) or src[start].isspace():
            return False
        end = start
        while True:
            end = src.find("$", end)
            if end == -1:
                return False
            backslashes = len(src[start:end]) - len(src[start:end].rstrip("\\"))
            if backslashes % 2 == 0:
                break
            end += 1
        if end == start:
            return False
        raw = src[start:end]
        if raw[-1].isspace():
            return False
        if src[end + 1 : end + 2].isdigit():
            return False
        if not silent:
            push(state, raw, None)
        state.pos = end + 1
        return True

    return rule


# --- block ($$ ... $$) --------------------------------------------------------------------------


def _make_block_rule(*, allow_labels: bool):  # type: ignore[no-untyped-def]
    """Build the block rule for `$$ ... $$` display math with an optional label suffix."""

    def rule(state: StateBlock, start: int, end: int, silent: bool) -> bool:
        if state.sCount[start] - state.blkIndent >= 4:
            return False
        first = state.src[state.bMarks[start] + state.tShift[start] : state.eMarks[start]].strip()
        if not first.startswith("$$"):
            return False

        label: str | None = None
        body: list[str] = []

        def closing(text: str) -> bool:
            """Detect a closing `$$` (with label); on success fills `body` and `label`."""
            nonlocal label
            if allow_labels:
                m = _LABEL_RE.match(text)
                if m:
                    label = _label_of(m)
                    if m.group("body").strip():
                        body.append(m.group("body").strip())
                    return True
            if text.rstrip().endswith("$$"):
                tail = text.rstrip()[:-2].strip()
                if tail:
                    body.append(tail)
                return True
            return False

        next_line = start + 1
        found = closing(first[2:])
        if not found:
            if first[2:].strip():
                body.append(first[2:].strip())
            while next_line < end:
                line = state.src[state.bMarks[next_line] : state.eMarks[next_line]].strip()
                next_line += 1
                if closing(line):
                    found = True
                    break
                body.append(line)
        raw = "\n".join(body).strip()
        if not found or not raw:
            return False
        if silent:
            return True

        token = state.push("math_block", "math", 0)
        token.block = True
        token.content = raw
        token.meta = {"raw": raw, "dialect_hint": None, "label": label}
        token.map = [start, next_line]
        state.line = next_line
        return True

    return rule


# --- core: fences, conversion, numbering ----------------------------------------------------------


def _make_fence_rule(fence_names: frozenset[str]):  # type: ignore[no-untyped-def]
    """Build the core rule turning math fences into `math_block` tokens."""

    def rule(state: StateCore) -> None:
        for token in state.tokens:
            if token.type != "fence":
                continue
            m = _FENCE_RE.match(token.info.strip())
            if not m or m.group("lang") not in fence_names:
                continue
            lang = m.group("lang")
            raw = token.content.strip()
            token.type = "math_block"
            token.tag = "math"
            token.info = ""
            token.markup = ""
            token.content = raw
            token.meta = {
                "raw": raw,
                "dialect_hint": "hybrid" if lang in _ASCIIMATH_FENCES else None,
                "label": (m.group("brace") or m.group("paren")),
            }

    return rule


def _make_convert_rule(  # type: ignore[no-untyped-def]
    *,
    dialect: str,
    number_equations: bool,
    hybrid_bare: bool = True,
    allow_unsafe_latex: bool | None = None,
):
    """Build the core rule that translates math and numbers/labels equations in document order."""

    def rule(state: StateCore) -> None:
        fm: dict[str, Any] = state.env.get("front_matter") or {}
        doc_dialect = str(fm.get("math", dialect)) if dialect == "auto" else dialect
        doc_dialect = DIALECT_ALIASES.get(doc_dialect, doc_dialect)
        if doc_dialect not in DIALECTS:
            doc_dialect = dialect
        auto_number = bool(
            number_equations
            or fm.get("number-equations", False)
            or state.env.get("number_equations", False)
        )
        counter = int(state.env.get("equation_counter", 0))
        # Symbol styles (`math-bb`, `math-rm`, `math-vec`, ...). The header fields are parsed again
        # on their own (`inlineMode`), so their notes would only repeat the document's.
        styles, style_notes = SymbolStyles.from_front_matter(fm)
        if styles and doc_dialect in ("latex", "typst"):
            style_notes.append(
                "the math-* symbol styles only apply to the hybrid dialect, "
                f"not to `math: {doc_dialect}` expressions"
            )
        if not state.inlineMode:
            for note in style_notes:
                text = f"math: {note}"
                state.env.setdefault("math_style_diagnostics", []).append(text)
                warnings.warn(text, stacklevel=1)
        # Untrusted input (the default) must not reach \href{javascript:...}, \input, ...
        trusted = bool(
            state.md.options.get("html") if allow_unsafe_latex is None else allow_unsafe_latex
        )
        state.env["math_trusted"] = trusted

        def convert(token: Token) -> None:
            if "raw" not in token.meta or "normalized" in token.meta:
                return
            hint = token.meta.get("dialect_hint")
            info = normalize_math(
                token.meta["raw"], hint or doc_dialect, bare=hybrid_bare, styles=styles
            )
            if not trusted:
                safe, blocked = neutralize_latex(info["latex"])
                if blocked:
                    info["latex"] = info["normalized"] = safe
                    info["diagnostics"] = [
                        *info.get("diagnostics", []),
                        *(f"blocked unsafe LaTeX command \\{name}" for name in blocked),
                    ]
            for message in info.get("diagnostics", ()):
                text = f"math: {message} (in {info['source']!r})"
                state.env.setdefault("math_diagnostics", []).append(text)
                if not message.startswith("opaque LaTeX"):  # intentional, only recorded
                    warnings.warn(text, stacklevel=1)
            token.meta.update(info)
            token.content = info["normalized"]

        for token in state.tokens:
            if token.type == "math_block":
                convert(token)
                label = token.meta.get("label")
                if not (label or auto_number):
                    continue
                counter += 1
                number = str(label) if label and str(label).isdigit() else str(counter)
                token.meta["number"] = number
                if label and not str(label).isdigit():
                    token.attrSet("id", str(label))
                    refs = state.env.setdefault("mathmark_references", {})
                    refs[str(label)] = {
                        "kind": "equation",
                        "id": str(label),
                        "number": number,
                        "href": f"#{label}",
                    }
            elif token.type == "inline" and token.children:
                for child in token.children:
                    if child.type in ("math_inline", "math_single"):
                        convert(child)
        state.env["equation_counter"] = counter

    return rule


# --- rendering ------------------------------------------------------------------------------------


def _data_attrs(token: Token) -> str:
    source = html.escape(token.meta.get("source", token.content), quote=True)
    normalized = html.escape(token.meta.get("normalized", token.content), quote=True)
    dialect = html.escape(token.meta.get("dialect", "plain"), quote=True)
    return f'data-dialect="{dialect}" data-source="{source}" data-normalized="{normalized}"'


def _render_math_inline(
    self: RendererProtocol,
    tokens: Sequence[Token],
    idx: int,
    options: OptionsDict,
    env: MutableMapping[str, Any],
) -> str:
    token = tokens[idx]
    content = html.escape(token.content, quote=False)
    return f'<span class="math-inline" {_data_attrs(token)}>\\({content}\\)</span>'


def _render_math_block(
    self: RendererProtocol,
    tokens: Sequence[Token],
    idx: int,
    options: OptionsDict,
    env: MutableMapping[str, Any],
) -> str:
    token = tokens[idx]
    content = html.escape(token.content, quote=False)
    eq_id = token.attrGet("id")
    number = token.meta.get("number")
    id_attr = f' id="{html.escape(str(eq_id), quote=True)}"' if eq_id else ""
    num_html = (
        f'<span class="equation-number">({html.escape(str(number))})</span>' if number else ""
    )
    return (
        f'<div class="math-block equation"{id_attr} {_data_attrs(token)}>'
        f'<span class="equation-content">\\[{content}\\]</span>{num_html}</div>\n'
    )


# --- plugin ---------------------------------------------------------------------------------------


def _put(
    ruler: Any, name: str, fn: Any, *, before: str | None = None, after: str | None = None
) -> None:
    """Register *fn* as *name*, replacing a rule of the same name (so reconfiguring is safe)."""
    if name in [r for r in ruler.get_all_rules()]:
        ruler.at(name, fn)
    elif before is not None:
        ruler.before(before, name, fn)
    else:
        ruler.after(after, name, fn)


def math_plugin(
    md: MarkdownIt,
    *,
    dialect: str = "auto",
    number_equations: bool = False,
    allow_labels: bool = True,
    dollar_math: bool = True,
    dollar_backtick: bool = True,
    backticks: bool = False,
    fence_names: Sequence[str] = ("math", "asciimath", "am"),
    hybrid_bare: bool = True,
    allow_unsafe_latex: bool | None = None,
) -> None:
    r"""Register inline, display and fenced math with labels, numbering and translation.

    Parameters
    ----------
    dialect:
        ``"auto"`` (guess per expression), ``"latex"``, ``"hybrid"`` (AsciiMath grammar plus
        Unicode and LaTeX constructs) or ``"typst"``. ``"asciimath"`` is an alias of ``"hybrid"``.
        A front-matter ``math:`` key overrides ``"auto"`` for one document.
    number_equations:
        Number every display equation (labelled ones are always numbered). Also enabled by the
        front-matter key ``number-equations``.
    allow_labels:
        Capture a label after the closing ``$$``: ``$$a=1$$ {eq1}``, ``{#eq1}`` or ``(eq1)``.
    dollar_math:
        Handle ``$...$`` and ``$$...$$``.
    dollar_backtick:
        Handle GitHub-style ``$`...`$`` (always hybrid).
    backticks:
        Also treat plain backtick spans as AsciiMath. This replaces CommonMark inline code.
    fence_names:
        Fence languages converted to display math; ``asciimath`` and ``am`` are read as hybrid.
    hybrid_bare:
        Allow the LaTeX-derived names that need no backslash (``binom(n,k)``, ``box(x)``, ...)
        in the hybrid dialect.
    allow_unsafe_latex:
        Pass LaTeX such as ``\href``, ``\class`` or ``\input`` through unchanged. ``None``
        (default) follows the parser's ``html`` option, so it is only allowed for trusted input
        (``allow_html=True``); otherwise those commands are shown as literal text with a warning.
    """
    dialect = DIALECT_ALIASES.get(dialect, dialect)
    if dialect not in DIALECTS:
        raise ValueError(f"Unknown math dialect {dialect!r}; choose from {', '.join(DIALECTS)}")

    inline = _make_inline_rule(
        dollar_math=dollar_math, dollar_backtick=dollar_backtick, backticks=backticks
    )
    _put(md.inline.ruler, "math_inline", inline, before="escape")
    block = (
        _make_block_rule(allow_labels=allow_labels)
        if dollar_math
        else (lambda state, start, end, silent: False)
    )
    _put(md.block.ruler, "math_block", block, before="fence")
    _put(md.core.ruler, "math_fence", _make_fence_rule(frozenset(fence_names)), after="block")
    _put(
        md.core.ruler,
        "math_translate",
        _make_convert_rule(
            dialect=dialect,
            number_equations=number_equations,
            hybrid_bare=hybrid_bare,
            allow_unsafe_latex=allow_unsafe_latex,
        ),
        after="inline",
    )

    md.add_render_rule("math_inline", _render_math_inline)
    md.add_render_rule("math_single", _render_math_inline)
    md.add_render_rule("math_block", _render_math_block)
    md.add_render_rule("math_block_eqno", _render_math_block)

    md.__dict__["_mathmark_math_config"] = {
        "dialect": dialect,
        "number_equations": number_equations,
        "allow_labels": allow_labels,
        "dollar_math": dollar_math,
        "dollar_backtick": dollar_backtick,
        "backticks": backticks,
        "fence_names": tuple(fence_names),
        "hybrid_bare": hybrid_bare,
        "allow_unsafe_latex": allow_unsafe_latex,
    }


def _apply_preset(md: MarkdownIt, preset: dict[str, Any]) -> None:
    """Apply a legacy preset, merging with an earlier `math_plugin` call on the same parser.

    Direct `math_plugin` calls replace the configuration; the legacy entry point
    `math_translate_plugin` adds to it.
    """
    previous = md.__dict__.get("_mathmark_math_config")
    if previous is None:
        math_plugin(md, **preset)
        return
    merged = dict(previous)
    for key in ("number_equations", "allow_labels", "dollar_math", "dollar_backtick", "backticks"):
        merged[key] = bool(previous[key] or preset[key])
    dialects = (previous["dialect"], preset["dialect"])
    merged["dialect"] = "auto" if "auto" in dialects else preset["dialect"]
    merged["fence_names"] = tuple(dict.fromkeys((*previous["fence_names"], *preset["fence_names"])))
    math_plugin(md, **merged)


def math_translate_plugin(md: MarkdownIt, *, number_equations: bool = False) -> None:
    """Backward-compatible preset: `$`/`$$` and ```` ```math ```` with automatic dialects."""
    _apply_preset(
        md,
        {
            "dialect": "auto",
            "number_equations": number_equations,
            "allow_labels": True,
            "dollar_math": True,
            "dollar_backtick": False,
            "backticks": False,
            "fence_names": ("math",),
        },
    )
