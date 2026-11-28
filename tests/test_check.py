"""`mathmark check`: every kind of authoring problem is reported with a line number."""

from __future__ import annotations

import json

import pytest

from mathmark.check import check_source
from mathmark.check import main as check_main
from mathmark.cli import main

FENCE = "`" * 3
FRONT = "---\ntitle: T\n---\n\n"


def codes(source: str, **kw) -> dict[str, list]:
    out: dict[str, list] = {}
    for d in check_source(source, **kw):
        out.setdefault(d.code, []).append(d)
    return out


def test_a_clean_document_has_no_diagnostics() -> None:
    source = (
        FRONT
        + "# Intro {#sec-intro}\n\nInline $x^2$.\n\n$$\nE = m c^2\n$$ {#eq-e}\n\n"
        + f"{FENCE}fretboard {{#fig-am}}\nchord: Am\nshape: x02210\n{FENCE}\n\n"
        + "See [[#eq-e]] and [[#fig-am]].\n"
    )
    assert check_source(source) == []


def test_missing_title_is_a_warning_on_line_one() -> None:
    (d,) = check_source("# Hello\n")
    assert (d.severity, d.code, d.line) == ("warning", "front-matter-title", 1)


def test_invalid_front_matter_is_an_error() -> None:
    found = codes("---\ntitle: [unclosed\n---\n\nbody\n")
    assert found["front-matter"][0].severity == "error"


def test_fretboard_error_and_viewport_warning_carry_line_numbers() -> None:
    source = (
        FRONT
        + f"{FENCE}fretboard\nnotes: 6@x\n{FENCE}\n\n"
        + f"{FENCE}fretboard\nframes: 5..8\nchord: x32010\n{FENCE}\n\n"
        + f"{FENCE}fretboard\nfrets: 5..8\nchord: x32010\n{FENCE}\n"
    )
    found = codes(source)
    assert [d.line for d in found["fretboard"]] == [5, 9]  # bad note, unknown key
    assert "Invalid dot" in found["fretboard"][0].message
    assert found["fretboard-viewport"][0].line == 14
    assert found["fretboard-viewport"][0].severity == "warning"


def test_chess_error_is_reported() -> None:
    found = codes(FRONT + f"{FENCE}chess\nfen: not-a-fen\n{FENCE}\n")
    assert found["chess"][0].severity == "error" and found["chess"][0].line == 5


def test_math_problems_and_blocked_commands() -> None:
    source = FRONT + "A $\\nosuchthing y$ and $\\href{javascript:1}{x}$ and $x^2$.\n"
    found = codes(source)
    messages = [d.message for d in found["math"]]
    assert any("unknown LaTeX command \\nosuchthing" in m for m in messages)
    blocked = [d for d in found["math"] if "blocked unsafe" in d.message]
    assert blocked and blocked[0].severity == "error" and blocked[0].line == 5
    # The duplicate "unknown command \href" warning is folded into the blocked error.
    assert not any("unknown LaTeX command \\href" in m for m in messages)


def test_opaque_latex_is_not_reported() -> None:
    assert "math" not in codes(FRONT + "$\\latex{\\weird{x}}$\n")


def test_math_block_line_numbers() -> None:
    found = codes(FRONT + "text\n\n$$\n\\nosuchthing\n$$\n")
    assert found["math"][0].line == 7


def test_unresolved_reference_and_duplicate_ids() -> None:
    source = (
        FRONT
        + f"{FENCE}fretboard {{#fig-a}}\nchord: Am\nshape: x02210\n{FENCE}\n\n"
        + f"{FENCE}fretboard {{#fig-a}}\nchord: C\nshape: x32010\n{FENCE}\n\n"
        + "See [[#nowhere]] and [[#fig-a]].\n"
    )
    found = codes(source)
    assert found["duplicate-id"][0].line == 10 and "line 5" in found["duplicate-id"][0].message
    assert found["xref"][0].line == 15 and "nowhere" in found["xref"][0].message
    assert len(found["xref"]) == 1  # fig-a exists


def test_ids_inside_code_fences_are_ignored() -> None:
    source = FRONT + f"{FENCE}markdown\n# A {{#x}}\n# B {{#x}}\n{FENCE}\n"
    assert "duplicate-id" not in codes(source)


def test_citations_without_and_with_a_bibliography() -> None:
    assert codes(FRONT + "See [@ghost].\n")["citation"][0].message.startswith("citation @ghost but")
    bib = (
        "::: bibtex\n@book{known,\n  author = {A, B},\n  title = {T},\n  year = {2000}\n}\n:::\n\n"
    )
    found = codes(FRONT + bib + "See [@known; @ghost].\n")
    assert [d.message for d in found["citation"]] == ["citation @ghost is not in the bibliography"]


def test_include_errors_unknown_containers_images_and_fence_names(tmp_path) -> None:
    source = (
        FRONT
        + "!include missing.md\n\n"
        + "::: mystery\ntext\n:::\n\n"
        + "![chart](chart.png)\n\n"
        + f"{FENCE}fretbaord\nchord: Am\n{FENCE}\n"
    )
    found = codes(source, base_dir=tmp_path)
    assert found["include"][0].line == 5
    assert found["container"][0].severity == "warning"
    assert "chart.png" in found["image"][0].message
    assert "did you mean `fretboard`" in found["fence-name"][0].message
    (tmp_path / "chart.png").write_bytes(b"x")
    (tmp_path / "missing.md").write_text("ok\n", encoding="utf-8")
    assert "image" not in codes(source, base_dir=tmp_path) and "include" not in codes(
        source, base_dir=tmp_path
    )


@pytest.mark.parametrize(
    ("language", "body"),
    [
        ("python", "print(1)"),
        ("css", "body { color: red; }"),
        ("CSS", "body { color: red; }"),
        ("asm", "nop"),
        ("csh", "echo hello"),
    ],
)
def test_remote_images_and_known_code_fences_are_fine(language: str, body: str) -> None:
    source = FRONT + "![x](https://example.com/a.png)\n\n" + f"{FENCE}{language}\n{body}\n{FENCE}\n"
    assert check_source(source) == []


# --- command line -----------------------------------------------------------------------------


def write(tmp_path, text: str):
    path = tmp_path / "doc.md"
    path.write_text(text, encoding="utf-8")
    return path


def test_cli_exit_codes_and_text_output(tmp_path, capsys) -> None:
    good = write(tmp_path, FRONT + "Hello $x$.\n")
    assert main(["check", str(good)]) == 0
    assert "0 error(s), 0 warning(s)" in capsys.readouterr().out

    bad = write(tmp_path, FRONT + "See [[#nowhere]].\n")
    assert main(["check", str(bad)]) == 1
    out = capsys.readouterr().out
    assert "doc.md:5: error: unresolved reference [[#nowhere]]" in out and "[xref]" in out


def test_warnings_fail_only_with_strict(tmp_path) -> None:
    path = write(tmp_path, "# No title\n")
    assert check_main([str(path)]) == 0
    assert check_main(["--strict", str(path)]) == 1


def test_json_output(tmp_path, capsys) -> None:
    path = write(tmp_path, FRONT + "See [[#nowhere]].\n")
    assert check_main(["--json", str(path)]) == 1
    payload = json.loads(capsys.readouterr().out)
    assert payload["errors"] == 1 and payload["warnings"] == 0
    assert payload["diagnostics"][0] == {
        "severity": "error",
        "code": "xref",
        "message": "unresolved reference [[#nowhere]]: no element has that id",
        "line": 5,
    }


def test_stdin_and_unreadable_input(tmp_path, monkeypatch, capsys) -> None:
    import io

    monkeypatch.setattr("sys.stdin", io.StringIO(FRONT + "[[#x]]\n"))
    assert check_main(["-"]) == 1
    assert "<stdin>:5" in capsys.readouterr().out
    assert check_main([str(tmp_path / "absent.md")]) == 2


def test_check_does_not_shadow_rendering_of_other_files(tmp_path) -> None:
    src = write(tmp_path, FRONT + "Hello\n")
    out = tmp_path / "out.html"
    assert main([str(src), "-o", str(out)]) == 0 and out.exists()


@pytest.mark.parametrize("name", ["examples/10_fretboard.md", "examples/04_math_translate.md"])
def test_bundled_examples_have_no_errors(name: str) -> None:
    from pathlib import Path

    path = Path(__file__).resolve().parent.parent / name
    errors = [
        d
        for d in check_source(path.read_text(encoding="utf-8"), base_dir=path.parent)
        if d.severity == "error"
    ]
    assert errors == []


def test_inline_content_keeps_markup_and_ids_in_code_spans_are_not_duplicates():
    from mathmark import create_mathmark_parser

    tokens = create_mathmark_parser().parse("Some *emph* and `code` and [l](http://x)\n")
    assert [t.content for t in tokens if t.type == "inline"] == [
        "Some *emph* and `code` and [l](http://x)"
    ]
    source = (
        "---\ntitle: t\n---\n\nUse `{#a}` and `{#a}`.\n\n"
        "| a |\n| - |\n| `::: poem` |\n\n```latex\nx\n```\n"
    )
    assert check_source(source) == []
