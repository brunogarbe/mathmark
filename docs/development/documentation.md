# Building the documentation

The manual uses Sphinx, MyST Markdown and Shibuya. Documentation dependencies are
separate from the package's runtime dependencies:

```powershell
uv sync --group docs
uv run --group docs sphinx-build -n -W --keep-going -b html docs docs/_build/html
uv run python docs/check_site.py docs/_build/html
uv run mathmark serve docs/_build/html --port 8000
```

Open `http://127.0.0.1:8000/`. `just docs` builds the same site; `just docs-serve`
builds it and starts the local server. The build needs no Node.js, ffmpeg, TeX or
browser installation. The original example assets and browser libraries are
already bundled in the repository.

## Sources and generated output

All paths below are relative to the repository root:

| Content | Path |
| --- | --- |
| Manual source and Sphinx configuration | `docs/` and `docs/conf.py` |
| HTML manual entry point | `docs/_build/html/index.html` |
| MathMark-rendered demonstration pages | `docs/_build/html/_examples/` |
| Generated gallery include | `docs/_generated/examples.md` |
| LaTeX manual source | `docs/_build/latex/mathmark.tex` |

Open `docs/_build/html/index.html` directly after building, or use the local server
above. For example, in a checkout at `D:\Projects\Code\mathmark`, the manual is
`D:\Projects\Code\mathmark\docs\_build\html\index.html`. The server starts only
when you run the serve command. Generated HTML is not committed or deployed by a build.

## Gallery and source links

`docs/_ext/mathmark_docs.py` generates the gallery and command-line help. It
renders examples with MathMark into `_examples/` in the Sphinx HTML output and
preserves their CSS, JavaScript, media, posters and downloadable source. Generated
gallery markup lives in `docs/_generated/`; both that folder and `docs/_build/`
are ignored by Git. Existing repository Markdown remains the source of the
language reference.

Links from the reference to numbered examples resolve to gallery entries.
Other repository files become local downloads, which keeps source links usable
without a hosted Git repository. Code examples are left literal during this
adaptation. MyST parses the manual; MathMark parses the demonstration documents.
`docs/check_site.py` verifies the manual's local links, assets and HTML anchors;
the gallery's demonstration corpus is checked separately by MathMark's tests.

For a typeset manual, generate LaTeX source:

```powershell
uv run --group docs sphinx-build -n -W --keep-going -b latex docs docs/_build/latex
```

Compiling that source to PDF additionally requires a TeX distribution. Interactive
examples remain HTML; the printed manual describes them and retains source
references.

After editing a language feature, update its reference and numbered example,
run `mathmark check` on new valid examples, and rebuild the documentation with
warnings treated as errors. Browser features also need a playback/interaction
check of their rendered pages.

When a feature changes authoring syntax, also update the applicable references in
`skills/mathmark-authoring/` and `skills/mathmark-summaries/`. Keep the summary
validator's supported requirements consistent with the skills. Build the portable
authoring guide with `just skill-guide` and run the skill tests:

```powershell
uv run pytest tests/test_skill.py tests/test_summary_skill.py
```

For circuit summaries, the portable validator supports `--require engdiag`; it checks for a parsed
engineering diagram and reports drawing errors and solver notes. A code listing of a fence does not count.
Keep every linked skill reference in version control, and regenerate the portable guide after editing one.

API docstrings use NumPy-style sections. Put prose after parameter descriptions under a `Notes` heading,
and use fully qualified Sphinx references when the target is documented under a public alias. Rebuild with
`-n -W` to catch malformed docstrings and missing API targets.

The poetry reference is [here](../plugins/poetry.md); its complete demonstration is
[`examples/42_poetry.md`](../../examples/42_poetry.md). It is included automatically
in the gallery. MyST parses documentation examples as literal code; the gallery
uses MathMark to render the actual `::: poem` environment.
