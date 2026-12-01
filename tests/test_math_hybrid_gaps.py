"""Constructs added to close the gaps listed in ``math_spec.md``: braces, TeX infix primitives,
phantoms, spacing, prescripts, class commands and bare AsciiMath words."""

from __future__ import annotations

import shutil
import subprocess

import pytest

from mathmark.plugins.math import hybrid_to_latex, hybrid_to_typst, interpret_hybrid

LATEX = [
    # AsciiMath braces
    ('ubrace(1+2+3+4)_("4 terms")', r"\underbrace{1 + 2 + 3 + 4}_{\text{ 4 terms }}"),
    ('obrace(1+2+3+4)^("4 terms")', r"\overbrace{1 + 2 + 3 + 4}^{\text{ 4 terms }}"),
    ("underbrace(a+b)_(n)", r"\underbrace{a + b}_{n}"),
    ("overbrace(a+b)^(n)", r"\overbrace{a + b}^{n}"),
    # TeX infix primitives split their group
    (r"a \over b", r"\frac{a}{b}"),
    (
        r"\alpha_2^3 \over \beta_2^3 + \gamma_2^3",
        r"\frac{\alpha_{2}^{3}}{\beta_{2}^{3} + \gamma_{2}^{3}}",
    ),
    (r"n \choose k", r"\binom{n}{k}"),
    (r"x \atop y", r"{x \atop y}"),
    (r"\left( a \over b \right)", r"\left( \frac{a}{b} \right)"),
    (r"\frac{a \over b}{c}", r"\frac{\frac{a}{b}}{c}"),
    (
        r"\begin{aligned} a \over b & c \end{aligned}",
        r"\begin{aligned} \frac{a}{b} & c \end{aligned}",
    ),
    # phantoms, smashes, spacing
    (r"x = \phantom{-}1", r"x = \phantom{-} 1"),
    (r"\hphantom{xy} \vphantom{x} \smash{y}", r"\hphantom{x y} \vphantom{x} \smash{y}"),
    (r"a \hspace{1em} b", r"a \hspace{1em} b"),
    (r"a \mathstrut b", r"a \mathstrut b"),
    ("a qquad b", r"a \qquad b"),
    # prescripts, rules, tags
    (r"\prescript{14}{6}{C}", r"{}_{6}^{14}{C}"),
    (r"\begin{array}{c} a \\ \hline b \end{array}", r"\begin{array}{c} a \\ \hline b \end{array}"),
    (r"a = b \tag*{(*)}", r"a = b \tag*{(*)}"),
    # math classes
    (
        r"\mathop{x} \mathrel{R} \mathbin{+} \mathord{y}",
        r"\mathop{x} \mathrel{R} \mathbin{+} \mathord{y}",
    ),
    # bare AsciiMath words
    ("liminf_(n->oo) a_n", r"\liminf_{n \to \infty} a_{n}"),
    ("limsup_(n->oo) a_n", r"\limsup_{n \to \infty} a_{n}"),
    ("lg x", r"\lg x"),
    ("bigcup_(i=1)^n A_i", r"\bigcup_{i = 1}^{n} A_{i}"),
    ("bigcap_i A_i", r"\bigcap_{i} A_{i}"),
    ("bigoplus_i V_i", r"\bigoplus_{i} V_{i}"),
    # LaTeX names
    (r"a \mod n", r"a \mod n"),
    (r"x \dag y", r"x \dag y"),
    (r"\varGamma \varOmega", r"\varGamma \varOmega"),
    (r"\bigtriangleup \bigtriangledown", r"\bigtriangleup \bigtriangledown"),
]


@pytest.mark.parametrize(("expr", "latex"), LATEX)
def test_gap_constructs_translate_without_diagnostics(expr: str, latex: str) -> None:
    assert interpret_hybrid(expr)["diagnostics"] == []
    assert hybrid_to_latex(expr) == latex


def test_brace_label_becomes_the_second_typst_argument() -> None:
    assert hybrid_to_typst('ubrace(1+2)_("n")') == 'underbrace(1 + 2, "n")'
    assert hybrid_to_typst(r"\overbrace{a+b}^{n}") == "overbrace(a + b, n)"
    assert hybrid_to_typst("overbrace(a)^(n)_(m)") == "overbrace(a, n)_(m)"


def test_infix_primitives_in_typst() -> None:
    assert hybrid_to_typst(r"a \over b") == "(a)/(b)"
    assert hybrid_to_typst(r"n \choose k") == "binom(n, k)"
    assert hybrid_to_typst(r"x \atop y") == "vec(delim: #none, x, y)"


def test_second_infix_in_one_group_is_ambiguous() -> None:
    result = interpret_hybrid(r"a \over b \over c")
    assert any("ambiguous" in message for message in result["diagnostics"])


def test_unterminated_infix_operands_do_not_raise() -> None:
    for expr in (r"\over", r"a \over", r"\atop b", r"{ \choose }"):
        assert isinstance(hybrid_to_latex(expr), str)
        assert isinstance(hybrid_to_typst(expr), str)


@pytest.mark.parametrize(
    ("length", "typst"),
    [
        ("1em", "1em"),
        ("-3.5pt", "-3.5pt"),
        (" .5 cm ", "0.5cm"),
        ("2ex", "1em"),
        ("1em); #panic(", "0pt"),  # nothing but a number and a unit reaches the Typst source
        ("evil", "0pt"),
        ("", "0pt"),
    ],
)
def test_hspace_length_is_sanitised_for_typst(length: str, typst: str) -> None:
    assert hybrid_to_typst(rf"a \hspace{{{length}}} b") == f"a #h({typst}) b"


def test_empty_prescript_argument_stays_valid_typst() -> None:
    assert hybrid_to_typst(r"\prescript{}{6}{C}") == "attach(C, tl: zws, bl: 6)"


def test_new_words_do_not_swallow_neighbouring_names() -> None:
    assert hybrid_to_latex("lim_(x->0) f") == r"\lim_{x \to 0} f"
    assert hybrid_to_latex("log x + ln x") == r"\log x + \ln x"
    assert hybrid_to_latex("quad") == r"\quad"
    assert hybrid_to_latex("sum_i x_i") == r"\sum_{i} x_{i}"


TYPST_SAMPLES = [
    r"\begin{Vmatrix} a & b \\ c & d \end{Vmatrix}",
    'ubrace(1+2+3+4)_("4 terms")',
    "obrace(a)^(n)_(m)",
    r"\underbrace{a_1 + ... + a_n}_{n}",
    r"a \over b",
    r"n \choose k",
    r"x \atop y",
    r"x = \phantom{-}1",
    r"\hphantom{xy} \vphantom{x} \smash{y}",
    r"a \hspace{1em} b",
    r"a \hspace{evil(} b",
    r"a \mathstrut b",
    "a qquad b",
    r"\prescript{14}{6}{C}",
    r"\prescript{}{6}{C}",
    r"\begin{array}{c} a \\ \hline b \end{array}",
    r"a = b \tag*{(*)}",
    r"\mathop{x} \mathrel{R} \mathbin{+} \mathord{y} \mathpunct{,} \mathopen{(} \mathclose{)}",
    "liminf_(n->oo) a_n",
    "limsup_(n->oo) a_n",
    "lg x",
    "bigcup_(i=1)^n A_i, bigcap_i A_i, bigvee_i p_i, bigwedge_i p_i",
    "bigoplus_i V_i, bigotimes_i V_i, bigsqcup_i V_i",
    r"a \mod n",
    r"x \dag y \ddag z",
    r"\varGamma \varDelta \varTheta \varLambda \varXi \varPi "
    r"\varSigma \varUpsilon \varPhi \varPsi \varOmega",
    r"\bigtriangleup \bigtriangledown",
]


@pytest.mark.skipif(shutil.which("typst") is None, reason="typst is not installed")
def test_gap_constructs_compile_with_typst(tmp_path) -> None:
    source = "\n\n".join(f"$ {hybrid_to_typst(sample)} $" for sample in TYPST_SAMPLES) + "\n"
    (tmp_path / "gaps.typ").write_text(source, encoding="utf-8")
    result = subprocess.run(
        ["typst", "compile", str(tmp_path / "gaps.typ"), str(tmp_path / "gaps.pdf")],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr[:800]
