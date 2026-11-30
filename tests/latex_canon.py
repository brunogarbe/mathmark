"""Canonical form of a LaTeX math string, so equivalent spellings compare equal.

Two LaTeX strings that typeset the same formula can differ in spacing, redundant braces
(``\\frac12`` vs ``\\frac{1}{2}``), the order of a subscript and a superscript, and in the
spelling of a delimiter or relation (``\\lvert`` vs ``\\left|``, ``\\leq`` vs ``\\le``).
:func:`canonical` removes those differences and nothing more: the structure of the formula,
and every symbol that renders differently, are still compared.
"""

from __future__ import annotations

import re

_TOKEN = re.compile(r"\\[A-Za-z]+|\\.|\s+|.", re.S)

# Commands that take brace arguments, with the number of mandatory ones.
_ARITY = {
    "frac": 2, "binom": 2, "overset": 2, "underset": 2, "sqrt": 1, "pmod": 1,
    "mathbf": 1, "mathcal": 1, "mathbb": 1, "mathrm": 1, "mathfrak": 1, "mathscr": 1,
    "hat": 1, "overline": 1, "underline": 1, "dot": 1, "ddot": 1, "vec": 1, "tilde": 1,
    "xrightarrow": 1, "boxed": 1, "cancel": 1, "overbrace": 1, "underbrace": 1,
}  # fmt: skip

# Spellings that mean the same thing, mapped to one canonical token.
_ALIASES = {
    "\\leq": "\\le", "\\geq": "\\ge", "\\neq": "\\ne", "\\to": "\\rightarrow",
    "\\land": "\\wedge", "\\lor": "\\vee", "\\Rightarrow": "\\implies",
    "\\iff": "\\Leftrightarrow", "\\varepsilon": "\\epsilon", "\\dfrac": "\\frac",
    "\\tfrac": "\\frac", "\\dbinom": "\\binom", "\\tbinom": "\\binom",
    "\\boldsymbol": "\\mathbf", "\\bar": "\\overline", "\\ldots": "\\dots",
    "\\cdots": "\\dots", "\\operatorname": "\\mathrm", "\\text": "\\mathrm",
    "\\ast": "*", "\\lvert": "|", "\\rvert": "|", "\\mid": "|", "\\vert": "|",
    "\\lVert": "‖", "\\rVert": "‖", "\\Vert": "‖", "\\|": "‖",
}  # fmt: skip

# Spacing and sizing that never changes what the formula says.
_IGNORED = {
    "\\,", "\\;", "\\ ", "\\!", "\\:", "\\>", "\\quad", "\\qquad", "\\left", "\\right",
    "\\big", "\\Big", "\\bigg", "\\Bigg", "\\displaystyle",
}  # fmt: skip

# Commands that spell several tokens: ``\iint`` is two integral signs, ``\arg`` is upright text.
_EXPANSIONS = {
    "\\iint": ["\\int", "\\int"],
    "\\iiint": ["\\int", "\\int", "\\int"],
    "\\arg": ["\\mathrm", "{", "a", "r", "g", "}"],
}


def _lex(src: str) -> list[str]:
    tokens: list[str] = []
    for match in _TOKEN.finditer(src):
        tok = match.group(0)
        if tok.isspace() or tok in _IGNORED:
            continue
        if tok in _EXPANSIONS:
            tokens.extend(_EXPANSIONS[tok])
            continue
        tok = _ALIASES.get(tok, tok)
        tokens.append(tok)
    return tokens


def _group(tokens: list[str], i: int = 0, nested: bool = False) -> tuple[list, int]:
    """Nest the tokens by braces: a group is a list, everything else a string."""
    out: list = []
    while i < len(tokens):
        tok = tokens[i]
        if tok == "}":
            if nested:
                return out, i + 1
        elif tok == "{":
            sub, i = _group(tokens, i + 1, True)
            out.append(sub)
            continue
        else:
            out.append(tok)
        i += 1
    return out, i


def _arity(tok: object) -> int:
    if tok in ("^", "_"):
        return 1
    if isinstance(tok, str) and tok.startswith("\\"):
        return _ARITY.get(tok[1:], 0)
    return 0


def _take(items: list, i: int) -> tuple[object, int]:
    """Read one term at ``items[i]``; a command or script marker takes its arguments with it."""
    item = items[i]
    i += 1
    if isinstance(item, list):
        return _bind(item), i
    need = _arity(item)
    if not need:
        return item, i
    args: list = []
    if item == "\\sqrt" and i < len(items) and items[i] == "[":
        end = items.index("]", i)
        args.append(("index", tuple(items[i + 1 : end])))
        i = end + 1
    for _ in range(need):
        if i >= len(items):
            break
        arg, i = _take(items, i)
        args.append(arg)
    return (item, tuple(args)), i


def _bind(items: list) -> list:
    out: list = []
    i = 0
    while i < len(items):
        term, i = _take(items, i)
        out.append(term)
    return _order_scripts(out)


def _order_scripts(terms: list) -> list:
    """``x^a_b`` and ``x_b^a`` are the same: put the subscript first."""
    for i in range(len(terms) - 1):
        a, b = terms[i], terms[i + 1]
        if isinstance(a, tuple) and isinstance(b, tuple) and a[0] == "^" and b[0] == "_":
            terms[i], terms[i + 1] = b, a
    return terms


def _unwrap(term: object) -> object:
    """Drop braces around a single term: ``{x}`` is ``x``."""
    if isinstance(term, list):
        inner = [_unwrap(t) for t in term]
        return inner[0] if len(inner) == 1 else inner
    if isinstance(term, tuple):
        head, args = term
        return (head, tuple(_unwrap(a) for a in args))
    return term


def _render(term: object, *, argument: bool = False) -> str:
    if isinstance(term, str):
        return term
    if isinstance(term, list):
        body = " ".join(_render(t) for t in term)
        return "{" + body + "}"
    head, args = term  # type: ignore[misc]
    if head == "index":
        return "[" + " ".join(args) + "]"
    parts = []
    for arg in args:
        if isinstance(arg, tuple) and arg[0] == "index":
            parts.append(_render(arg))
        else:
            body = " ".join(_render(t) for t in arg) if isinstance(arg, list) else _render(arg)
            parts.append("{" + body + "}")
    return head + "".join(parts)


def canonical(latex: str) -> str:
    """Return ``latex`` with spacing, redundant braces and equivalent spellings normalised."""
    tree, _ = _group(_lex(latex))
    terms = [_unwrap(t) for t in _bind(tree)]
    return " ".join(_render(t) for t in terms)
