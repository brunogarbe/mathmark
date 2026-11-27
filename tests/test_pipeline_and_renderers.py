"""End-to-end tests for the MathMark pipeline, multi-format renderers, and CLI."""

from __future__ import annotations

from pathlib import Path

from mathmark import render_mathmark
from mathmark.cli import DEMO_DOCUMENT, main


def test_render_all_formats() -> None:
    html_out = render_mathmark(DEMO_DOCUMENT, output_format="html")
    assert "<!DOCTYPE html>" in html_out
    assert 'id="sec-intro"' in html_out
    assert "Doe, 1999" in html_out
    assert '<section id="bibliography">' in html_out

    latex_out = render_mathmark(DEMO_DOCUMENT, output_format="latex")
    assert r"\documentclass[12pt]{article}" in latex_out
    assert r"\cite{doe99,smith2000}" in latex_out
    assert r"\bibitem{doe99}" in latex_out

    typst_out = render_mathmark(DEMO_DOCUMENT, output_format="typst")
    assert "= Introduction <sec-intro>" in typst_out
    assert "#link(<ref-doe99>)[Doe, 1999]" in typst_out
    assert "#link(<ref-smith2000>)[Smith, 2000]" in typst_out

    md_out = render_mathmark(DEMO_DOCUMENT, output_format="markdown")
    assert "# Introduction" in md_out
    assert "## References" in md_out

    plain_out = render_mathmark(DEMO_DOCUMENT, output_format="plain")
    assert "Introduction" in plain_out
    assert "(Doe, 1999; Smith, 2000)" in plain_out


def test_cli_demo_to_file(tmp_path: Path) -> None:
    out_file = tmp_path / "demo.html"
    exit_code = main(["--demo", "-f", "html", "-o", str(out_file)])
    assert exit_code == 0
    assert out_file.exists()
    content = out_file.read_text(encoding="utf-8")
    assert "<!DOCTYPE html>" in content
