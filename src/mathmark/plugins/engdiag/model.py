"""What a dialect hands back, and the line-oriented helpers the dialects share."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .envelope import EngDiagError, Header
from .scene import Scene


@dataclass
class Diagram:
    """A drawn block: the picture, a text description, solver output and warnings."""

    scene: Scene
    summary: list[str] = field(default_factory=list)  # plain-text description, one fact per line
    results: dict[str, Any] = field(default_factory=dict)  # solver output (JSON-compatible)
    notes: list[str] = field(default_factory=list)  # problems that did not stop the drawing


@dataclass
class Source:
    """A dialect's input: its header and its body with line numbers."""

    header: Header
    body: str


def strip_comment(line: str) -> str:
    """Remove a ``#`` comment (a ``#`` at the start or after a space, outside quotes)."""
    quote = ""
    for i, ch in enumerate(line):
        if quote:
            if ch == quote:
                quote = ""
        elif ch in "\"'":
            quote = ch
        elif ch == "#" and (i == 0 or line[i - 1] in " \t"):
            return line[:i].rstrip()
    return line.rstrip()


def statements(body: str, *, split_semicolons: bool = False) -> list[tuple[int, str]]:
    """Non-empty lines without comments as ``(line number, text)``.

    With *split_semicolons* a line such as ``weight A;  weight B`` becomes two statements.
    """
    out: list[tuple[int, str]] = []
    for number, raw in enumerate(body.split("\n"), 1):
        text = strip_comment(raw).strip()
        if not text:
            continue
        if split_semicolons:
            for part in split_top(text, ";"):
                if part.strip():
                    out.append((number, part.strip()))
        else:
            out.append((number, text))
    return out


def split_top(text: str, sep: str) -> list[str]:
    """Split on *sep* outside quotes and brackets."""
    parts: list[str] = []
    depth, quote, start = 0, "", 0
    for i, ch in enumerate(text):
        if quote:
            if ch == quote:
                quote = ""
        elif ch in "\"'":
            quote = ch
        elif ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth = max(0, depth - 1)
        elif ch == sep and depth == 0:
            parts.append(text[start:i])
            start = i + 1
    parts.append(text[start:])
    return parts


def words(text: str) -> list[str]:
    """Split on whitespace outside quotes and brackets; quotes around a word are removed."""
    out: list[str] = []
    depth, quote, current, had_quote = 0, "", [], False
    for ch in text:
        if quote:
            if ch == quote:
                quote = ""
            else:
                current.append(ch)
        elif ch in "\"'" and (not current or had_quote or current[-1] in "=:"):
            quote, had_quote = ch, True
        elif ch in "([{":
            depth += 1
            current.append(ch)
        elif ch in ")]}":
            depth = max(0, depth - 1)
            current.append(ch)
        elif ch in " \t" and depth == 0:
            if current or had_quote:
                out.append("".join(current))
            current, had_quote = [], False
        else:
            current.append(ch)
    if quote:
        raise EngDiagError(f"unterminated quote in {text!r}")
    if current or had_quote:
        out.append("".join(current))
    return out


def keyword_args(tokens: list[str]) -> tuple[list[str], dict[str, str]]:
    """Separate ``key=value`` tokens from positional ones."""
    positional: list[str] = []
    named: dict[str, str] = {}
    for tok in tokens:
        key, eq, value = tok.partition("=")
        if eq and key and key.replace("_", "").isalnum() and not tok.startswith(("(", "[", "{")):
            named[key] = value
        else:
            positional.append(tok)
    return positional, named


def point_arg(text: str) -> tuple[str, str]:
    """``(x, y)`` -> ``("x", "y")`` (the numbers may carry units)."""
    t = text.strip()
    if not (t.startswith("(") and t.endswith(")")) or "," not in t:
        raise EngDiagError(f"expected a point such as (2m, 1m), got {text!r}")
    a, b = t[1:-1].split(",", 1)
    return a.strip(), b.strip()


def cap(count: int, limit: int, what: str, line: int | None = None) -> None:
    """Refuse absurdly large inputs before they become a huge drawing."""
    if count > limit:
        raise EngDiagError(f"more than {limit} {what}", line)
