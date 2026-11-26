"""Zip the installer scripts and the newest wheel into dist/release.

The file is ``mathmark-<version>-installer.zip``. Run it after ``uv build --out-dir dist/release``
(``just release`` does both). The install scripts look for a ``mathmark-*.whl`` next to themselves,
so the unpacked zip installs without a connection to PyPI.
"""

from __future__ import annotations

import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RELEASE = ROOT / "dist" / "release"
SCRIPTS = ("install.cmd", "install.ps1", "install.sh", "uninstall.ps1", "uninstall.sh")


def main() -> int:
    wheels = sorted(RELEASE.glob("mathmark-*.whl"), key=lambda p: p.stat().st_mtime)
    if not wheels:
        sys.stderr.write("no wheel in dist/release; run `uv build --out-dir dist/release` first\n")
        return 1
    wheel = wheels[-1]
    version = wheel.name.split("-")[1]
    target = RELEASE / f"mathmark-{version}-installer.zip"
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as bundle:
        for name in SCRIPTS:
            info = zipfile.ZipInfo(f"mathmark-{version}/{name}")
            info.external_attr = (0o755 if name.endswith(".sh") else 0o644) << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            bundle.writestr(info, (ROOT / "installer" / name).read_bytes())
        bundle.write(wheel, f"mathmark-{version}/{wheel.name}")
        bundle.write(ROOT / "docs" / "install.md", f"mathmark-{version}/INSTALL.md")
        bundle.write(ROOT / "THIRD_PARTY_NOTICES.md", f"mathmark-{version}/THIRD_PARTY_NOTICES.md")
    sys.stdout.write(f"{target} ({target.stat().st_size / 1e6:.1f} MB)\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
