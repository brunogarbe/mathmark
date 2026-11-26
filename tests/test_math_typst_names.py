"""Every Typst spelling the math package can emit must compile with the real Typst compiler."""

from __future__ import annotations

import shutil
import subprocess

import pytest

from mathmark.plugins.math import hybrid, hybrid_to_typst
from mathmark.plugins.math import unicode_map as um
from mathmark.plugins.math.asciimath import _TABLE
from mathmark.plugins.math.typst_names import TYPST_NAMES


def all_typst_spellings() -> dict[str, str]:
    items: dict[str, str] = {}
    for char, entry in um._BY_CHAR.items():
        items[f"U+{ord(char):04X}"] = hybrid_to_typst(char + ("x" if entry.kind == "u" else ""))
    for name in sorted(hybrid._KNOWN_NAMES | hybrid._FUNCTION_NAMES | hybrid._BIG_OPERATORS):
        items["\\" + name] = hybrid_to_typst("\\" + name)
    for key, symbol in _TABLE.items():
        if symbol.kind in ("sym", "op", "fn"):
            items["asciimath " + key] = symbol.typst
        elif symbol.kind == "u":
            items["asciimath " + key] = symbol.typst.replace("#", "x")
        elif symbol.kind == "b":
            items["asciimath " + key] = symbol.typst.replace("#1", "a").replace("#2", "b")
    return items


def test_table_only_names_known_latex_symbols() -> None:
    known = hybrid._KNOWN_NAMES | hybrid._FUNCTION_NAMES | hybrid._BIG_OPERATORS
    assert not set(TYPST_NAMES) - known


def test_named_symbols_use_the_verified_spelling() -> None:
    assert hybrid_to_typst(r"\wp") == "℘"
    assert hybrid_to_typst(r"\oslash") == "⊘"
    assert hybrid_to_typst(r"\bowtie") == "join"
    assert hybrid_to_typst(r"\leqslant") == "lt.eq.slant"
    assert hybrid_to_typst(r"\displaystyle x") == "x"  # a style switch has no Typst form
    assert hybrid_to_typst("lub x") == 'op("lub") x'


@pytest.mark.skipif(shutil.which("typst") is None, reason="typst is not installed")
def test_every_symbol_compiles_with_typst(tmp_path) -> None:
    items = all_typst_spellings()
    source = "\n\n".join(f"$ {typst} $" for typst in items.values()) + "\n"
    (tmp_path / "all.typ").write_text(source, encoding="utf-8")
    result = subprocess.run(
        ["typst", "compile", str(tmp_path / "all.typ"), str(tmp_path / "all.pdf")],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode:
        labels = {typst: label for label, typst in items.items()}
        rejected = sorted({labels.get(t, t) for t in items.values() if f" {t} " in result.stderr})
        raise AssertionError(f"typst rejected symbols: {rejected or result.stderr[:500]}")
