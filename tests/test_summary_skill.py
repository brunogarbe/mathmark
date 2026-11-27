"""Acceptance checks for the portable summary validator."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

SCRIPT = (
    Path(__file__).resolve().parents[1] / "skills/mathmark-summaries/scripts/validate_summary.py"
)


@pytest.mark.parametrize(
    ("source", "required", "expected"),
    [
        ("```fretboard\nchord: Am\nshape: x02210\n```\n", ["fretboard"], 0),
        ("$x^2$\n", ["math"], 0),
        ("```chess\nmoves: e4 e5\n```\n", ["chess"], 0),
        ("::: remark\nThe main takeaway.\n:::\n", [], 0),
        ('::: poem author="MathMark contributors"\nAn original line.\n:::\n', ["poetry"], 0),
        ("::: poem\nAn original line.\n:::\n", [], 0),
        ("::: poem\n:::\n", ["poetry"], 1),
        ("::: poem\nAn unclosed line.\n", ["poetry"], 1),
        ('::: poem cite="@invalid"\nA line.\n:::\n', ["poetry"], 1),
        ('::: poem cite="[@missing]"\nA line.\n:::\n', ["poetry"], 1),
        ("```markdown\n::: poem\nA line.\n:::\n```\n", ["poetry"], 1),
        ("Plain summary.\n", [], 1),
        ("Plain summary.\n", ["fretboard"], 1),
        ("```fretboard\nbackground: 1@5 2@6\n```\n", ["fretboard"], 1),
        ("See [[#missing]].\n", [], 1),
        ("```chess\nfen: nonsense\n```\n", [], 1),
        ("Read [@missing].\n", [], 1),
        ("!include missing-file.md\n", [], 1),
        ("$\\unknowncommand{x}$\n", [], 1),
        ("```markdown\n```fretboard\nchord: Am\n```\n", ["fretboard"], 1),
    ],
)
def test_summary_acceptance(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    source: str,
    required: list[str],
    expected: int,
) -> None:
    spec = importlib.util.spec_from_file_location("summary_validator", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    path = tmp_path / "summary.md"
    path.write_text(source, encoding="utf-8")
    args = [str(SCRIPT), str(path)]
    for feature in required:
        args.extend(["--require", feature])
    monkeypatch.setattr(sys, "argv", args)
    assert module.main() == expected
    assert path.read_text(encoding="utf-8") == source
