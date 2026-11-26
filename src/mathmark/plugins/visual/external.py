"""Optional build-time renderers for TikZ (LaTeX + dvisvgm) and Asymptote (``asy``).

Both are programs, not data, so they only run when the user opts in (``--render-external``) and the
source passes a check for commands that read or write files or start programs, unless the document
is trusted (``--allow-html``). Results are cached by content hash. A missing tool is not an error:
the caller keeps the static source listing.
"""

from __future__ import annotations

import hashlib
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

CACHE_DIR = Path(tempfile.gettempdir()) / "mathmark-cache"
TIMEOUT = 90

_TEX_BLOCKED = re.compile(
    r"\\(?:write|openout|openin|read|input|include|immediate|newwrite|newread|special|directlua|"
    r"luaexec|ShellEscape|pdfshellescape|verbatiminput|lstinputlisting|catcode|usepackage|"
    r"documentclass|RequirePackage|end\s*\{document\}|begin\s*\{document\})(?![A-Za-z])"
)
_ASY_BLOCKED = re.compile(
    r"\b(?:system|input|output|execute|eval|unravel|getenv|delete|rename|mkdir|cd|stdin|stdout|"
    r"file|readline)\s*\(|\bimport\s+\"|\binclude\s+\"|\bfile\s+\w+\s*="
)


class ExternalError(RuntimeError):
    """The external renderer failed; the message is shown to the author."""


def tex_unsafe(source: str) -> str | None:
    """The first TeX command in *source* that reads files or starts programs, if any."""
    m = _TEX_BLOCKED.search(source)
    return m.group(0).strip() if m else None


def asy_unsafe(source: str) -> str | None:
    m = _ASY_BLOCKED.search(source)
    return m.group(0).strip() if m else None


def tikz_document(source: str, libraries: list[str], packages: list[str]) -> str:
    uses_axis = "axis" in source or "addplot" in source
    lines = [r"\documentclass[tikz,border=4pt]{standalone}"]
    if uses_axis:
        lines += [r"\usepackage{pgfplots}", r"\pgfplotsset{compat=1.17}"]
    lines += [rf"\usepackage{{{p}}}" for p in packages]
    if libraries:
        lines.append(rf"\usetikzlibrary{{{','.join(libraries)}}}")
    lines += [r"\begin{document}", source.strip(), r"\end{document}"]
    return "\n".join(lines) + "\n"


def _clean_svg(svg: str) -> str:
    svg = re.sub(r"^<\?xml[^>]*\?>\s*", "", svg)
    svg = re.sub(r"<!DOCTYPE[^>]*>\s*", "", svg)
    if re.search(r"<script|javascript:|onload\s*=", svg, re.IGNORECASE):
        raise ExternalError("the generated SVG contains script and was discarded")
    return svg.replace("<svg ", '<svg class="mm-ext-svg" ', 1).strip()


def _cached(key: str) -> str | None:
    path = CACHE_DIR / f"{key}.svg"
    return path.read_text(encoding="utf-8") if path.is_file() else None


def _store(key: str, svg: str) -> None:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    (CACHE_DIR / f"{key}.svg").write_text(svg, encoding="utf-8")


def _run(cmd: list[str], cwd: Path, what: str) -> None:
    env = {**os.environ, "openin_any": "p", "openout_any": "p", "shell_escape": "f"}
    try:
        done = subprocess.run(  # noqa: S603 - fixed argument list, no shell
            cmd, cwd=cwd, env=env, capture_output=True, timeout=TIMEOUT, check=False
        )
    except subprocess.TimeoutExpired:
        raise ExternalError(f"{what} took longer than {TIMEOUT} seconds") from None
    except OSError as exc:
        raise ExternalError(f"cannot run {what}: {exc}") from None
    if done.returncode != 0:
        out = (done.stdout + done.stderr).decode("utf-8", "replace")
        errors = [ln for ln in out.splitlines() if ln.startswith("!") or "error" in ln.lower()]
        raise ExternalError(f"{what} failed: " + (" | ".join(errors[:3]) or out.strip()[-300:]))


def tools_for(kind: str) -> bool:
    if kind == "tikz":
        return bool(shutil.which("latex") and shutil.which("dvisvgm"))
    return bool(shutil.which("asy"))


def render_tikz(source: str, libraries: list[str], packages: list[str]) -> str:
    """TikZ/PGFPlots source -> SVG through ``latex`` and ``dvisvgm`` (paths, no font files)."""
    doc = tikz_document(source, libraries, packages)
    key = "tikz-" + hashlib.sha256(doc.encode()).hexdigest()[:24]
    cached = _cached(key)
    if cached:
        return cached
    with tempfile.TemporaryDirectory(prefix="mm-tikz-") as tmp:
        work = Path(tmp)
        (work / "figure.tex").write_text(doc, encoding="utf-8")
        _run(
            [
                "latex",
                "-no-shell-escape",
                "-interaction=nonstopmode",
                "-halt-on-error",
                "figure.tex",
            ],
            work,
            "latex",
        )
        _run(["dvisvgm", "--no-fonts", "-o", "figure.svg", "figure.dvi"], work, "dvisvgm")
        svg = _clean_svg((work / "figure.svg").read_text(encoding="utf-8"))
    _store(key, svg)
    return svg


def render_asy(source: str) -> str:
    """Asymptote source -> SVG through ``asy`` in safe mode."""
    key = "asy-" + hashlib.sha256(source.encode()).hexdigest()[:24]
    cached = _cached(key)
    if cached:
        return cached
    with tempfile.TemporaryDirectory(prefix="mm-asy-") as tmp:
        work = Path(tmp)
        (work / "figure.asy").write_text(source, encoding="utf-8")
        _run(["asy", "-safe", "-noV", "-f", "svg", "-o", "figure", "figure.asy"], work, "asy")
        out = next(work.glob("figure*.svg"), None)
        if out is None:
            raise ExternalError("asy produced no SVG file")
        svg = _clean_svg(out.read_text(encoding="utf-8"))
    _store(key, svg)
    return svg
