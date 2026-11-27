"""Vendor pinned alphaTab and Video.js releases, verifying npm's SHA-512 tarball integrity.

Run from the repository root with Python. No npm installation or package scripts are used.
"""

from __future__ import annotations

import base64
import hashlib
import io
import json
import posixpath
import re
import tarfile
from pathlib import Path
from urllib.request import urlopen

VENDOR = Path(__file__).resolve().parents[1] / "src/mathmark/renderers/js/vendor"
RELEASES = {
    "alphatab": ("@coderline/alphatab", "1.9.0"),
    "videojs": ("@videojs/cdn", "10.7.0"),
}


def download(url: str) -> bytes:
    with urlopen(url, timeout=60) as response:
        return response.read()


def main() -> None:
    for folder, (package, version) in RELEASES.items():
        metadata = json.loads(download(f"https://registry.npmjs.org/{package}/{version}"))
        tarball = download(metadata["dist"]["tarball"])
        integrity = "sha512-" + base64.b64encode(hashlib.sha512(tarball).digest()).decode()
        if integrity != metadata["dist"]["integrity"]:
            raise RuntimeError(f"Integrity mismatch: {package}@{version}")
        with tarfile.open(fileobj=io.BytesIO(tarball), mode="r:gz") as archive:
            files = {
                member.name.removeprefix("package/"): archive.extractfile(member).read()
                for member in archive.getmembers()
                if member.isfile()
            }
        if folder == "alphatab":
            chosen = {
                name.removeprefix("dist/"): files[name]
                for name in (
                    "LICENSE",
                    "dist/alphaTab.min.js",
                    "dist/font/Bravura.woff2",
                    "dist/font/Bravura-OFL.txt",
                    "dist/soundfont/sonivox.sf2",
                    "dist/soundfont/LICENSE",
                )
            }
        else:
            chosen = {}

            def visit(name: str, chosen: dict = chosen, files: dict = files) -> None:
                name = posixpath.normpath(name)
                if name in chosen:
                    return
                if name.startswith("../") or name not in files:
                    raise RuntimeError(f"Invalid module dependency: {name}")
                chosen[name] = files[name]
                for dependency in re.findall(
                    r"""["'](\.{1,2}/[^"']+\.js)["']""", files[name].decode("utf-8")
                ):
                    visit(posixpath.join(posixpath.dirname(name), dependency))

            visit("audio.js")
            visit("video.js")
            for name in ("LICENSE", "global.css", "package.json"):
                chosen[name] = files[name]
            chosen["LICENSE-APACHE-2.0.txt"] = (
                Path(__file__).parent / "licenses" / "Apache-2.0.txt"
            ).read_bytes()
        destination = VENDOR / folder
        for name, content in chosen.items():
            target = (destination / name).resolve()
            if not target.is_relative_to(destination.resolve()):
                raise RuntimeError(f"Invalid vendor path: {name}")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content)
        manifest = {
            "package": package,
            "version": version,
            "tarball": metadata["dist"]["tarball"],
            "integrity": integrity,
            "files": {
                name: hashlib.sha256(content).hexdigest()
                for name, content in sorted(chosen.items())
            },
        }
        (destination / "VENDORED.json").write_text(
            json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
        )
        print(f"{package}@{version}: {len(chosen)} verified files")


if __name__ == "__main__":
    main()
