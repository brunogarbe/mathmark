"""The installer scripts, the version flag and the release zip."""

from __future__ import annotations

import importlib.util
import zipfile
from pathlib import Path

import pytest

from mathmark.cli import main

ROOT = Path(__file__).resolve().parent.parent
INSTALLER = ROOT / "installer"
SCRIPTS = ["install.cmd", "install.ps1", "install.sh", "uninstall.ps1", "uninstall.sh"]


def test_version_flag(capsys):
    with pytest.raises(SystemExit) as stop:
        main(["--version"])
    assert stop.value.code == 0
    assert capsys.readouterr().out.startswith("mathmark ")


@pytest.mark.parametrize("name", SCRIPTS)
def test_scripts_exist_and_shell_scripts_use_unix_line_endings(name):
    data = (INSTALLER / name).read_bytes()
    assert data
    if name.endswith(".sh"):
        assert b"\r" not in data and data.startswith(b"#!/bin/sh")


def test_scripts_offer_the_documented_options():
    ps = (INSTALLER / "install.ps1").read_text(encoding="utf-8")
    sh = (INSTALLER / "install.sh").read_text(encoding="utf-8")
    for option in ("Source", "Yes", "NoBootstrap", "NoPathUpdate"):
        assert f"${option}" in ps
    for option in ("--source", "--yes", "--no-bootstrap", "--no-path-update"):
        assert option in sh
    assert "uv tool install --force" in ps and "uv tool install --force" in sh.replace(
        '"$UV"', "uv"
    )


def test_sdist_is_limited_to_the_project_files():
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert "[tool.hatch.build.targets.sdist]" in text and '"/installer"' in text
    assert "THIRD_PARTY_NOTICES.md" in text.split("force-include")[1]


def test_release_zip(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location(
        "make_release_zip", INSTALLER / "make_release_zip.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    release = tmp_path / "release"
    release.mkdir()
    (release / "mathmark-9.9.9-py3-none-any.whl").write_bytes(b"wheel")
    monkeypatch.setattr(module, "RELEASE", release)
    assert module.main() == 0
    with zipfile.ZipFile(release / "mathmark-9.9.9-installer.zip") as bundle:
        names = set(bundle.namelist())
        assert (
            bundle.read("mathmark-9.9.9/THIRD_PARTY_NOTICES.md")
            == (ROOT / "THIRD_PARTY_NOTICES.md").read_bytes()
        )
    assert {f"mathmark-9.9.9/{n}" for n in SCRIPTS} <= names
    assert "mathmark-9.9.9/mathmark-9.9.9-py3-none-any.whl" in names
    assert "mathmark-9.9.9/INSTALL.md" in names


def test_release_zip_needs_a_wheel(tmp_path, monkeypatch, capsys):
    spec = importlib.util.spec_from_file_location(
        "make_release_zip", INSTALLER / "make_release_zip.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(module, "RELEASE", tmp_path)
    assert module.main() == 1
    assert "uv build" in capsys.readouterr().err
