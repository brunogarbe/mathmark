"""A reference corpus of equations: hybrid notation in, the expected LaTeX out.

``data/math_equations.json`` holds each equation as it is written in the "Equation Reference"
section of ``examples/04_math_translate.md`` (``hybrid``) next to the LaTeX it must translate
to (``latex``). The LaTeX is compared in canonical form (see ``latex_canon``), so spacing and
redundant braces do not matter but every symbol and every fraction, root, script and delimiter
does. Where the original LaTeX writes a literal slash (``s/\\sqrt n``) the hybrid reading is a
real fraction, so ``latex`` holds that equivalent spelling and ``reference`` the original.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from latex_canon import canonical

from mathmark.plugins.math import hybrid_to_latex, hybrid_to_typst, interpret_hybrid

HERE = Path(__file__).parent
EQUATIONS = json.loads((HERE / "data" / "math_equations.json").read_text(encoding="utf-8"))
EXAMPLE = HERE.parent / "examples" / "04_math_translate.md"


def _id(eq: dict) -> str:
    return f"{eq['section'].split()[0]}-{eq['name']}"


@pytest.mark.parametrize("eq", EQUATIONS, ids=_id)
def test_hybrid_translates_to_the_expected_latex(eq: dict) -> None:
    assert interpret_hybrid(eq["hybrid"])["diagnostics"] == []
    assert canonical(hybrid_to_latex(eq["hybrid"])) == canonical(eq["latex"])


@pytest.mark.parametrize("eq", EQUATIONS, ids=_id)
def test_hybrid_translates_to_typst(eq: dict) -> None:
    assert hybrid_to_typst(eq["hybrid"]).strip()


def test_the_corpus_covers_every_section() -> None:
    sections = {eq["section"].split()[0] for eq in EQUATIONS}
    assert len(EQUATIONS) >= 300
    assert {s.split(".")[0] for s in sections} == {"1", "2", "3", "4", "5"}
    assert len(sections) >= 30


def test_the_example_lists_every_equation() -> None:
    text = EXAMPLE.read_text(encoding="utf-8")
    missing = [_id(eq) for eq in EQUATIONS if f"$`{eq['hybrid']}`$" not in text]
    assert missing == []


@pytest.mark.parametrize(
    ("a", "b"),
    [
        (r"\frac12", r"\frac{1}{2}"),
        (r"x^{2}", r"x^2"),
        (r"a_i^2", r"a^2_i"),
        (r"\lvert x\rvert\le y", r"\left|x\right|\leq y"),
        (r"\lVert x\rVert", r"\left\|x\right\|"),
        (r"\operatorname{rank}A", r"\text{ rank }A"),
        (r"\iint_D f\,dA", r"\int\int_D f dA"),
        (r"\hat\theta=\arg\max_\theta L", r"\hat{\theta}=\mathrm{arg}\max_{\theta}L"),
        (r"a,\quad b", r"a, b"),
    ],
)
def test_canonical_form_ignores_spelling(a: str, b: str) -> None:
    assert canonical(a) == canonical(b)


@pytest.mark.parametrize(
    ("a", "b"),
    [
        (r"\frac12", r"\frac21"),
        (r"x^2_i", r"x_2^i"),
        (r"\sqrt{x}y", r"\sqrt{xy}"),
        (r"a\le b", r"a\ge b"),
        (r"\mathbf v", r"\mathcal v"),
        (r"\lvert x\rvert", r"\lVert x\rVert"),
    ],
)
def test_canonical_form_keeps_real_differences(a: str, b: str) -> None:
    assert canonical(a) != canonical(b)
