"""Sphinx documentation: Markdown manual, public API and MathMark-rendered examples."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(Path(__file__).parent / "_ext")]

project = "MathMark"
author = "MathMark contributors"
copyright = "2026, MathMark contributors"
release = "0.1.0"

extensions = [
    "myst_parser",
    "sphinx.ext.autodoc",
    "sphinx.ext.autosummary",
    "sphinx.ext.napoleon",
    "mathmark_docs",
]
source_suffix = {".md": "markdown", ".rst": "restructuredtext"}
root_doc = "index"
exclude_patterns = ["_build", "_generated", "Thumbs.db", ".DS_Store"]
myst_heading_anchors = 6
myst_enable_extensions = ["colon_fence", "dollarmath"]
autodoc_member_order = "bysource"
autodoc_typehints = "description"
autodoc_docstring_signature = False
autosummary_generate = True
nitpicky = True
# External type names are displayed without links; builds do not fetch inventories.
nitpick_ignore = [
    ("py:class", name)
    for name in (
        "pathlib.Path",
        "collections.abc.Mapping",
        "collections.abc.MutableMapping",
        "collections.abc.Sequence",
        "markdown_it.main.MarkdownIt",
        "markdown_it.token.Token",
    )
]
html_theme = "shibuya"
html_title = "MathMark documentation"
html_static_path = ["_static"]
html_css_files = ["mathmark-docs.css"]
html_show_sourcelink = True
html_copy_source = True
html_last_updated_fmt = None
latex_documents = [("index", "mathmark.tex", "MathMark manual", author, "manual")]
