# Installing MathMark

MathMark is a Python package that installs a `mathmark` command. It needs Python 3.10 or newer, but you do
not have to install Python yourself: [uv](https://docs.astral.sh/uv/) downloads one when needed. The install is
per user, needs no administrator rights and lives in its own isolated environment.

The package is about 7 MB (it contains the offline engines for plots, diagrams, 3D models and code
colours). The optional tools `latex`/`dvisvgm` and `asy` (only for `--render-external`) are not installed.

## One command (you already have uv)

```powershell
uv tool install mathmark            # from the Python Package Index, once it is published
uv tool install .\mathmark-0.1.0-py3-none-any.whl   # from a wheel file
uv tool install .                   # from the source folder
```

`pipx install mathmark` works the same way. Upgrade with `uv tool upgrade mathmark`, remove with
`uv tool uninstall mathmark`.

## The installer scripts

They do the same, and install uv first if it is missing. The scripts are in `installer/`.

**Windows**: double-click `installer\install.cmd`, or:

```powershell
powershell -ExecutionPolicy Bypass -File installer\install.ps1
```

**Linux and macOS**:

```sh
sh installer/install.sh
```

What they do:

1. Look for `uv`. If it is missing they ask, then run Astral's official installer
   (<https://astral.sh/uv/install.ps1> or <https://astral.sh/uv/install.sh>). Nothing is downloaded before you
   answer.
2. Run `uv tool install --force <source>`.
3. Run `uv tool update-shell` so the tool folder is on your PATH.
4. Run `mathmark --version` to prove it works.

Where MathMark comes from, in order: the `-Source` / `--source` option (a wheel, folder, URL or specifier such
as `mathmark==0.1.0`); a `mathmark-*.whl` next to the script or in `..\dist\release`; the package `mathmark`
from PyPI.

| Option (PowerShell / shell) | Meaning |
| --- | --- |
| `-Source X` / `--source X` | what to install |
| `-Yes` / `--yes` | do not ask before installing uv |
| `-NoBootstrap` / `--no-bootstrap` | fail instead of installing uv (for locked-down machines) |
| `-NoPathUpdate` / `--no-path-update` | leave your PATH and shell profile alone |

Open a **new terminal** afterwards if `mathmark` is not found yet; PATH changes only reach new shells. Then:

```powershell
mathmark --version
mathmark --demo -o demo.html
```

## Remove it

```powershell
powershell -ExecutionPolicy Bypass -File installer\uninstall.ps1     # or: sh installer/uninstall.sh
uv tool uninstall mathmark                                           # the same, by hand
```

This removes MathMark only. uv, the Python it downloaded and the PATH entry stay (other tools may use them);
`uv self uninstall` removes uv.

## Making a release

```powershell
just release          # or: uv build --out-dir dist/release
```

`just release` runs the tests, builds `dist/release/mathmark-<version>-py3-none-any.whl` and the source
archive, and zips the installer scripts together with the wheel as `mathmark-<version>-installer.zip`.
That zip works without internet access once uv and a Python are present: unpack it and run `install.cmd` or
`install.sh`; the scripts find the wheel next to them.

To publish to PyPI (needs your account and token): `uv publish dist/release/*`. Before the first public
release choose and add a licence to `pyproject.toml` (none is declared yet) and bump `version`.

Notes for redistribution: the wheel carries `mathmark/THIRD_PARTY_NOTICES.md` and the licence text of each
bundled engine. The chess viewer is GPL-3.0-or-later and `occt-import-js` is LGPL-2.1; read the notices
before shipping the package in another product.

Keep `THIRD_PARTY_NOTICES.md` and the `themes/` folder in version control: they are required build inputs.
The source archive includes them; the wheel installs the TOML and CSS files under `mathmark/themes_data/`.
Verify a release from a clean checkout so local, untracked files cannot hide missing package inputs.

## Not included

A single-file `mathmark.exe` with Python bundled (PyInstaller) and a wizard-style `Setup.exe` (Inno Setup) are
not provided. They would be 60 to 80 MB, usually need a code-signing certificate to avoid antivirus warnings,
and are only worth it for users who cannot run a command line at all.
