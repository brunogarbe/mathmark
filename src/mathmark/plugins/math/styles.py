r"""Per-document symbol styles, set from the front matter.

A document can say once how some symbols are drawn instead of wrapping every occurrence::

    ---
    math: hybrid
    math-bb:  [F, v]        # bold: \mathbf{F}
    math-bbb: [R, N]        # blackboard bold: \mathbb{R}
    math-rm:  [d, e, i]     # upright: \mathrm{d}
    math-vec: [r, a]        # vectors: \vec{r} (or bold with ``math-vec-style: bold``)
    ---

The styles are applied to the parsed tree, after the grammar has decided what every token is, so
they never change how ``dx/dy`` is grouped or where ``sin`` ends. They only reach single letters
and ordinary symbols (Greek letters, ``\nabla``, ...): an operator, a number or a symbol such as
``RR`` is never restyled. Markup written in the expression always wins: nothing is wrapped
inside ``bb(...)``, ``\mathrm{...}`` and the other font commands, and a ``vec(...)`` already
drawn is not given a second arrow. ``\mathit{i}`` therefore opts one ``i`` out of ``math-rm``.
Only the hybrid dialect is styled; pure LaTeX and Typst expressions are passed through as written.
"""

from __future__ import annotations

import difflib
import re
from collections.abc import Mapping
from dataclasses import dataclass, field, fields, replace
from functools import lru_cache
from typing import Any

from .asciimath import _ORDINARY_LATEX, Leaf, Node, Seq, Unary
from .hybrid import Cmd, Raw, parse_hybrid
from .limits import MAX_STYLE_ENTRY_LENGTH, MAX_STYLE_SYMBOLS

#: Front-matter keys that list symbols, and the font each one selects.
FONT_KEYS = {"math-bb": "bold", "math-bbb": "blackboard", "math-rm": "roman"}
VECTOR_KEY = "math-vec"
VECTOR_STYLE_KEY = "math-vec-style"
VECTOR_STYLES = ("arrow", "bold")
KNOWN_KEYS = (*FONT_KEYS, VECTOR_KEY, VECTOR_STYLE_KEY)

# When a symbol is listed under several fonts the first of these wins (and a note is reported).
_FONT_PRIORITY = ("bold", "blackboard", "roman")

# LaTeX and Typst templates of each font; Greek letters need \boldsymbol to become bold.
_FONT_CMDS = {
    "bold": ("mathbf", r"\mathbf{#1}", "bold(#1)"),
    "bold-greek": ("boldsymbol", r"\boldsymbol{#1}", "bold(#1)"),
    "blackboard": ("mathbb", r"\mathbb{#1}", "bb(#1)"),
    "roman": ("mathrm", r"\mathrm{#1}", "upright(#1)"),
}

# Commands that already choose a font or an accent, so symbols inside them are left alone.
_FONT_COMMANDS = frozenset(
    "mathbf mathbb mathcal mathfrak mathscr mathit mathsf mathtt mathrm boldsymbol bm "
    "operatorname text textrm textbf textit mbox".split()
)
_VECTOR_COMMANDS = frozenset({"vec", "overrightarrow"})
_UNARY_COMMAND = re.compile(r"\\([A-Za-z]+)\{#\}")
_SEPARATORS = re.compile(r"[,\s]+")


def _style_key(leaf: Leaf) -> str | None:
    """The name a styleable leaf is listed under, or ``None`` for numbers, operators, text..."""
    if leaf.sym is None:
        return leaf.value if leaf.kind == "id" else None
    return leaf.sym.latex if leaf.sym.latex in _ORDINARY_LATEX else None


@lru_cache(maxsize=2048)
def symbol_key(entry: str) -> str | None:
    """Resolve one front-matter entry (``v``, ``alpha``, ``α``, ``\\alpha``) to its leaf name.

    ``None`` when the entry is not exactly one letter or ordinary symbol.
    """
    if not entry or len(entry) > MAX_STYLE_ENTRY_LENGTH:
        return None
    node, diagnostics = parse_hybrid(entry)
    if diagnostics:
        return None
    while isinstance(node, Seq) and len(node.items) == 1:
        node = node.items[0]
    return _style_key(node) if isinstance(node, Leaf) else None


def _command_name(node: Node) -> str | None:
    if isinstance(node, Cmd):
        return node.name
    if isinstance(node, Unary):
        match = _UNARY_COMMAND.fullmatch(node.sym.latex)
        return match.group(1) if match else None
    return None


def _read_symbols(key: str, value: Any, notes: list[str]) -> set[str]:
    """The leaf names listed under *key*; every problem is appended to *notes*."""
    if value is None:
        return set()
    if isinstance(value, str):
        entries: list[Any] = [part for part in _SEPARATORS.split(value.strip()) if part]
    elif isinstance(value, (list, tuple)):
        entries = list(value)
    else:
        notes.append(f"{key} must be a list or a string of symbols, not {value!r}")
        return set()
    if len(entries) > MAX_STYLE_SYMBOLS:
        notes.append(
            f"{key} lists {len(entries)} symbols; only the first {MAX_STYLE_SYMBOLS} are used"
        )
        entries = entries[:MAX_STYLE_SYMBOLS]
    keys: set[str] = set()
    for entry in entries:
        if not isinstance(entry, str):  # YAML turned `no`, `on`, `1`, ... into a bool or a number
            notes.append(f"{key}: {entry!r} is not text; quote the symbol in the YAML")
            continue
        for part in (p for p in _SEPARATORS.split(entry.strip()) if p):
            name = symbol_key(part)
            if name is None:
                notes.append(f"{key}: {part!r} is not a single letter or ordinary symbol")
            else:
                keys.add(name)
    return keys


@dataclass
class SymbolStyles:
    """Which symbols are drawn bold, blackboard, upright or as vectors in one document."""

    fonts: dict[str, str] = field(default_factory=dict)
    vectors: frozenset[str] = frozenset()
    vector_style: str = "arrow"

    def __bool__(self) -> bool:
        return bool(self.fonts or self.vectors)

    @classmethod
    def from_front_matter(cls, fm: Mapping[str, Any] | None) -> tuple[SymbolStyles, list[str]]:
        """Read the ``math-bb``, ``math-bbb``, ``math-rm``, ``math-vec``, ``math-vec-style`` keys.

        Returns the styles and a list of problems (unknown ``math-*`` key, a value that is not a
        list of symbols, a symbol listed under two fonts, ...). Nothing here raises.
        """
        notes: list[str] = []
        if not fm:
            return cls(), notes
        for key in fm:
            name = str(key)
            if name.lower().startswith(("math-", "math_")) and name not in KNOWN_KEYS:
                dashed = name.replace("_", "-")
                near = difflib.get_close_matches(dashed, KNOWN_KEYS, n=1, cutoff=0.6)
                hint = f"; did you mean `{near[0]}`?" if near else ""
                notes.append(f"unknown front-matter key `{name}`{hint}")

        listed = {
            font: _read_symbols(key, fm[key], notes) for key, font in FONT_KEYS.items() if key in fm
        }
        vectors = _read_symbols(VECTOR_KEY, fm[VECTOR_KEY], notes) if VECTOR_KEY in fm else set()

        style = fm.get(VECTOR_STYLE_KEY, "arrow")
        if style is None:
            style = "arrow"
        if style not in VECTOR_STYLES:
            notes.append(
                f"{VECTOR_STYLE_KEY} must be one of {', '.join(VECTOR_STYLES)}, not {style!r}; "
                "using arrow"
            )
            style = "arrow"

        keys_of = {font: key for key, font in FONT_KEYS.items()}
        fonts: dict[str, str] = {}
        for font in reversed(_FONT_PRIORITY):  # the first font in the priority list wins
            for name in listed.get(font, ()):
                fonts[name] = font
        for name in sorted({n for names in listed.values() for n in names}):
            used = [f for f in _FONT_PRIORITY if name in listed.get(f, ())]
            if len(used) > 1:
                first, second = keys_of[used[0]], keys_of[used[1]]
                notes.append(f"`{name}` is listed in {first} and {second}; {first} is used")
        if style == "bold":
            for name in sorted(vectors & {n for n, f in fonts.items() if f != "bold"}):
                ignored = keys_of[fonts[name]]
                notes.append(
                    f"`{name}` is a vector symbol drawn in bold; its entry in {ignored} is ignored"
                )
        return cls(fonts, frozenset(vectors), style), notes

    # ---- applying -------------------------------------------------------------------------

    def apply(self, node: Node) -> Node:
        """A copy of the parsed tree *node* with the styles applied (the tree itself is kept)."""
        return self._map(node, False, False) if self else node

    def _map(self, node: Node, font_blocked: bool, vector_blocked: bool) -> Node:
        if isinstance(node, Leaf):
            return self._leaf(node, font_blocked, vector_blocked)
        if isinstance(node, Raw):
            return node
        command = _command_name(node)
        if command in _FONT_COMMANDS:
            font_blocked = True
        elif command in _VECTOR_COMMANDS:
            vector_blocked = True
        changes = {
            f.name: self._map_value(getattr(node, f.name), font_blocked, vector_blocked)
            for f in fields(node)
        }
        return replace(node, **changes)

    def _map_value(self, value: Any, font_blocked: bool, vector_blocked: bool) -> Any:
        if isinstance(value, Node):
            return self._map(value, font_blocked, vector_blocked)
        if isinstance(value, list):
            return [self._map_value(item, font_blocked, vector_blocked) for item in value]
        return value

    def _leaf(self, leaf: Leaf, font_blocked: bool, vector_blocked: bool) -> Node:
        key = _style_key(leaf)
        if key is None:
            return leaf
        font = None if font_blocked else self.fonts.get(key)
        accent = key in self.vectors and not vector_blocked
        if key in self.vectors and self.vector_style == "bold":  # bold stands for the arrow
            accent = False
            font = None if font_blocked else "bold"
        node: Node = leaf
        if font is not None:
            template = _FONT_CMDS["bold-greek" if font == "bold" and leaf.sym else font]
            node = Cmd(template[0], template[1], template[2], [leaf])
        if accent:
            node = Cmd("vec", r"\vec{#1}", "arrow(#1)", [node])
        return node
