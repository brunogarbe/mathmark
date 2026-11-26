"""Render every `examples/*.md` document through the `mathmark` CLI into `output/`.

Equivalent to running, per example:  mathmark examples/NN_name.md -f html -o output/NN_name.html
(The full-pipeline example is also rendered to every other output format.)
"""

from __future__ import annotations

import argparse
from pathlib import Path

from mathmark.cli import main

EXAMPLES_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = EXAMPLES_DIR.parent / "output"

EXTENSIONS = {"html": "html", "latex": "tex", "typst": "typ", "markdown": "md", "plain": "txt"}


def run_all(theme: str | None = None) -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    for source in sorted(EXAMPLES_DIR.glob("[0-9][0-9]_*.md")):
        formats = EXTENSIONS if source.stem.startswith("11_") else {"html": "html"}
        for fmt, ext in formats.items():
            target = OUTPUT_DIR / f"{source.stem}.{ext}"
            args = [str(source), "-f", fmt, "-o", str(target)]
            if theme and fmt == "html":
                args += ["--theme", theme]
            main(args)
            print(f"{source.name} -> {target.relative_to(OUTPUT_DIR.parent)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--theme", help="HTML theme for every example, e.g. mathjax-stix2")
    run_all(parser.parse_args().theme)
