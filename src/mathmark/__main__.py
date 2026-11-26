"""Allow running `python -m mathmark`."""

from __future__ import annotations

from mathmark.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
