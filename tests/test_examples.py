"""End-to-end test: the CLI renders every example in `examples/` into `output/`."""

from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
EXAMPLES_DIR = ROOT_DIR / "examples"
OUTPUT_DIR = ROOT_DIR / "output"

EXPECTED_OUTPUTS = [f"{p.stem}.html" for p in sorted(EXAMPLES_DIR.glob("[0-9][0-9]_*.md"))] + [
    f"11_full_pipeline.{ext}" for ext in ("tex", "typ", "md", "txt")
]


def test_run_all_examples() -> None:
    """Execute `examples/run_all.py` and verify every generated output file in `output/`."""
    run_all_path = EXAMPLES_DIR / "run_all.py"
    spec = importlib.util.spec_from_file_location("run_all", run_all_path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.run_all()

    for rel in EXPECTED_OUTPUTS:
        path = OUTPUT_DIR / rel
        assert path.exists(), f"Missing output file: {path}"
        assert path.stat().st_size > 0, f"Empty output file: {path}"
