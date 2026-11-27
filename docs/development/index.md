# Development

MathMark is a Python package built on `markdown-it-py`. Language features live
in isolated plugins, and a common pipeline feeds the supported output formats.

```{toctree}
:maxdepth: 1

plugins
documentation
```

From a checkout, run the normal development checks with:

```powershell
uv sync
uv run pytest
uv run ruff check src tests examples
```

Build a distribution with `uv build`. The [installation guide](../install.md)
also describes the installer archive and release process.
