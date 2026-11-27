"""The documentation bridge must resolve repository links without changing code examples."""

from __future__ import annotations

import importlib.util
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_site_checker_detects_missing_files_and_anchors(tmp_path):
    checker = load_module("check_site", ROOT / "docs/check_site.py")
    (tmp_path / "index.html").write_text(
        '<a href="page.html#good">Good</a><a href="page.html#bad">Bad</a>'
        '<img src="missing.png"><a href="https://example.com">External</a>',
        encoding="utf-8",
    )
    (tmp_path / "page.html").write_text('<h1 id="good">A title</h1>', encoding="utf-8")
    problems = checker.check_site(tmp_path)
    assert len(problems) == 2
    assert any("missing anchor page.html#bad" in problem for problem in problems)
    assert any("missing target missing.png" in problem for problem in problems)


def test_repository_links_preserve_inline_and_fenced_code():
    pytest.importorskip("sphinx")
    bridge = load_module("mathmark_docs", ROOT / "docs/_ext/mathmark_docs.py")
    path = ROOT / "docs/plugins/tablature.md"
    app = SimpleNamespace(confdir=ROOT / "docs", env=SimpleNamespace(doc2path=lambda name: path))
    link = "[Example](../../examples/30_tablature.md)"
    text = [
        link + "\n\n`" + link + "`\n\n```markdown\n" + link + "\n```\n"
        "\n[Source](../../src/mathmark/check.py)\n[Internal](media.md)\n"
    ]
    bridge.adapt_repository_links(app, "plugins/tablature", text)
    assert "{ref}`Example <example-30-tablature>`" in text[0]
    assert text[0].count(link) == 2
    assert "{download}`Source </../src/mathmark/check.py>`" in text[0]
    assert "[Internal](media.md)" in text[0]
