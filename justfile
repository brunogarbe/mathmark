# MathMark tasks. Run `just` to list them. Requires https://github.com/casey/just and uv.

set windows-shell := ["powershell.exe", "-NoLogo", "-NoProfile", "-Command"]

# Theme used by `just render` and `just serve` (see `just themes`).
theme := "mathjax-stix2"

# List the available recipes.
default:
    @just --list

# Install the project and its dev dependencies.
sync:
    uv sync

# Run the test suite; extra arguments go to pytest (just test -k hybrid).
test *args:
    uv run pytest -q {{args}}

# Lint the code.
lint:
    uv run ruff check src tests examples

# Lint and fix what can be fixed automatically.
fix:
    uv run ruff check --fix src tests examples

# Format the code.
fmt:
    uv run ruff format src tests examples

# Everything CI should check: lint and tests.
check: lint test

# Validate a Markdown document with the MathMark extensions: just validate summary.md
validate file:
    uv run mathmark check --strict {{file}}

# Build the portable AI authoring guide (skill content in one file).
skill-guide output="mathmark-authoring-guide.md":
    uv run python skills/mathmark-authoring/scripts/build_guide.py -o {{output}}

# Render a document: just render examples/14_code.md out/page.html
render input output="out.html":
    uv run mathmark {{input}} --theme {{theme}} -o {{output}}

# Render every example into output/ with the theme variable (just theme=mathjax-pagella examples).
examples:
    uv run python examples/run_all.py --theme {{theme}}

# List the bundled HTML themes.
themes:
    uv run mathmark --list-themes

# Build the Sphinx manual, API reference and rendered examples (warnings fail the build).
docs:
    uv run --group docs sphinx-build -n -W --keep-going -b html docs docs/_build/html
    uv run python docs/check_site.py docs/_build/html

# Build the documentation, then view it locally with media seeking enabled.
docs-serve port="8000": docs
    uv run mathmark serve docs/_build/html --port {{port}}

# Generate LaTeX source for the manual (compiling a PDF additionally needs TeX).
docs-latex:
    uv run --group docs sphinx-build -n -W --keep-going -b latex docs docs/_build/latex

# Render the built-in demo document.
demo:
    uv run mathmark --demo

# Render the examples, then serve output/ at http://127.0.0.1:8000 .
serve port="8000": examples
    uv run python -m http.server {{port}} --directory output --bind 127.0.0.1

# Build the sdist and wheel into dist/.
build:
    uv build

# Run the tests, build dist/release and zip the installer scripts with the wheel (see docs/install.md).
release: test
    uv build --out-dir dist/release
    uv run python installer/make_release_zip.py

# Remove generated output and caches.
clean:
    uv run python -c "import shutil; [shutil.rmtree(p, ignore_errors=True) for p in ('output', '.pytest_cache', '.ruff_cache')]"
