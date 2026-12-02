"""Command-line interface for MathMark."""

from __future__ import annotations

import argparse
import shutil
import sys
from collections.abc import Sequence
from pathlib import Path

from mathmark import render_mathmark
from mathmark.renderers import export_theme_css, export_viewer_js, list_themes
from mathmark.resources import export_resources
from mathmark.themes import export_theme, resolve_theme

DEMO_DOCUMENT = r"""---
title: Reusable Scientific Article Template in HTML with PubCSS
subtitle: Modular markdown-it-py plugin architecture
authors:
  - name: Alice M. Researcher
    affiliation: Department of Applied Computing, Example University
  - name: Bruno T. Analyst
    affiliation: Institute of Scientific Systems, Example Lab
abstract: >
  This demo document verifies YAML front matter, AsciiMath/Typst math translation,
  Pandoc citations, embedded BibTeX blocks, custom attributes, theorem blocks,
  and cross-references.
---

# Introduction {#sec-intro .hero}

Inline AsciiMath/Typst equation: $sum_(i=1)^n i = (n(n+1))/2$ and LaTeX $\frac{a+b}{c}$.

See citations [@doe99; @smith2000] and [[#eq-euler]].

$$
e^(i pi) + 1 = 0
$$ (eq-euler)

::: theorem #thm-main
For every $x in RR$, $x^2 >= 0$.
:::

::: figure
![Sample Figure](image.jpg){.img-fluid}
:::

::: bibtex
@article{doe99,
  author = {Doe, Jane},
  title  = {A Study on Parsers},
  year   = {1999},
  journal = {Journal of Parsing}
}

@book{smith2000,
  author = {Smith, John and Miller, Alice},
  title  = {Markdown Systems},
  year   = {2000},
  publisher = {Example Press}
}
:::
"""


def load_input(input_path: str | None, demo: bool = False) -> tuple[str, Path]:
    """Load markdown source from *input_path*, `--demo`, or stdin."""
    if demo or (input_path is None and sys.stdin.isatty()):
        return DEMO_DOCUMENT, Path.cwd()
    if input_path:
        path = Path(input_path).resolve()
        return path.read_text(encoding="utf-8"), path.parent
    return sys.stdin.read(), Path.cwd()


def _version() -> str:
    """The installed package version (``unknown`` when run from an unpacked source tree)."""
    from importlib.metadata import PackageNotFoundError, version

    try:
        return version("mathmark")
    except PackageNotFoundError:
        return "unknown"


def build_argparser() -> argparse.ArgumentParser:
    """Build the CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="mathmark",
        description="Modular scientific Markdown parser with math, citations, and BibTeX.",
        epilog=(
            "Run `mathmark check FILE` to validate; `mathmark serve DIR` to view exports locally."
        ),
    )
    parser.add_argument(
        "input",
        nargs="?",
        help="Input markdown file. If omitted, reads stdin or renders demo.",
    )
    parser.add_argument(
        "-f",
        "--format",
        default="html",
        choices=["plain", "markdown", "html", "latex", "typst"],
        help="Output format (default: html).",
    )
    parser.add_argument("-o", "--output", help="Output file path. Defaults to stdout.")
    parser.add_argument(
        "--fragment",
        action="store_true",
        help="For HTML output, emit only the HTML body fragment without <html>/<head>.",
    )
    parser.add_argument(
        "--theme",
        default=None,
        metavar="NAME|FILE.toml",
        help="HTML theme: a name from --list-themes or the path of your own theme file "
        "(default: default, or the `theme` front-matter key).",
    )
    parser.add_argument(
        "--css",
        action="append",
        default=[],
        metavar="FILE",
        help="Extra stylesheet appended after the theme (repeatable). Relative paths resolve "
        "next to the input file.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"mathmark {_version()}",
        help="Show the installed version and exit.",
    )
    parser.add_argument(
        "--list-themes",
        action="store_true",
        help="List the available HTML themes and exit.",
    )
    parser.add_argument(
        "--export-theme",
        metavar="DIR",
        help="Copy the theme file(s) and stylesheets of --theme (default: default) into DIR and "
        "exit. Edit them and use `--theme DIR/NAME.toml` as a starting point for your own style.",
    )
    parser.add_argument(
        "--link-css",
        action="store_true",
        help="Link the stylesheets as css/<file> (the default when writing to -o FILE). Files are "
        "copied to a css/ folder next to the output.",
    )
    parser.add_argument(
        "--embed-css",
        action="store_true",
        help="Embed the stylesheets in the HTML (the default for stdout and --fragment).",
    )
    parser.add_argument(
        "--allow-html",
        action="store_true",
        help="Pass raw HTML and unsafe attributes (onclick, javascript: URLs) through. "
        "Only use with trusted input.",
    )
    parser.add_argument(
        "--highlighter",
        choices=["prism", "none"],
        default=None,
        help="Code highlighter for HTML (default: prism, or the `highlighter` front-matter key).",
    )
    parser.add_argument(
        "--highlight-theme",
        default=None,
        metavar="NAME",
        help="Prism colour theme: github (light and dark with the page; the default of the "
        "default theme), or the fixed default, dark, funky, okaidia, twilight, coy, "
        "solarizedlight, tomorrow.",
    )
    parser.add_argument(
        "--toc",
        choices=["left", "right", "none"],
        default=None,
        help="Table of contents of HTML pages: a sidebar on the left or right, or none "
        "(default: the `toc` front-matter key, then the theme's [toc] position).",
    )
    parser.add_argument(
        "--engine",
        action="append",
        default=[],
        metavar="KIND=NAME",
        help="Engine for a kind of block, e.g. plot=plotly or plot=svg (repeatable). Plot engines: "
        "function-plot, jsxgraph, plotly, vega-lite, svg; map engines: leaflet, google-embed, "
        "static; local audio/video: videojs, native, link; YouTube: iframe, link; "
        "tab: alphatab, static; or auto.",
    )
    parser.add_argument(
        "--render-external",
        action="store_true",
        help="Let tikz and asy blocks run LaTeX/dvisvgm or asy to draw an SVG (needs those tools).",
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Render the built-in demo document.",
    )
    return parser


def _parse_engines(items: Sequence[str]) -> dict[str, str]:
    engines: dict[str, str] = {}
    for item in items:
        kind, sep, name = item.partition("=")
        if not sep or not kind.strip() or not name.strip():
            raise SystemExit(f"mathmark: --engine expects KIND=NAME, got {item!r}")
        engines[kind.strip().lower()] = name.strip().lower()
    return engines


def _copy_user_css(css: Sequence[str], base_dir: Path, css_dir: Path) -> list[str]:
    """Copy ``--css`` files into *css_dir* and return the ``css/<name>`` links to use."""
    links: list[str] = []
    for entry in css:
        path = Path(entry)
        if not path.is_absolute():
            path = base_dir / path
        css_dir.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, css_dir / path.name)
        links.append(f"css/{path.name}")
    return links


def main(argv: Sequence[str] | None = None) -> int:
    """Entry point for the `mathmark` CLI."""
    arguments = list(sys.argv[1:] if argv is None else argv)
    if arguments[:1] == ["serve"]:
        from mathmark.serve import main as serve_main

        return serve_main(arguments[1:])
    if arguments[:1] == ["check"]:  # `mathmark check FILE`; write `./check` for a file named check
        from mathmark.check import main as check_main

        return check_main(arguments[1:])
    parser = build_argparser()
    args = parser.parse_args(arguments)

    if args.list_themes:
        for name, description in list_themes().items():
            sys.stdout.write(f"{name:<16} {description}\n")
        return 0

    if args.export_theme:
        try:
            chosen = resolve_theme(args.theme, Path.cwd(), allow_file=True)
        except ValueError as exc:
            parser.error(str(exc))
        for path in export_theme(chosen, args.export_theme):
            sys.stdout.write(f"{path}\n")
        return 0

    source, base_dir = load_input(args.input, args.demo)
    if args.theme:
        try:
            resolve_theme(args.theme, base_dir, allow_file=True)
        except ValueError as exc:
            parser.error(str(exc))
    link_css = bool(args.output) and args.format == "html" and not args.fragment
    if args.embed_css:
        link_css = False
    elif args.link_css:
        link_css = True
    env: dict = {}
    css = list(args.css)
    css_dir = Path(args.output).resolve().parent / "css" if args.output else None
    if link_css and css_dir is not None:
        css = _copy_user_css(css, base_dir, css_dir)
    rendered = render_mathmark(
        source,
        output_format=args.format,
        standalone=not args.fragment,
        base_dir=base_dir,
        allow_html=args.allow_html,
        allow_unsafe_attrs=args.allow_html,
        inline_css=not link_css,
        theme=args.theme,
        css=css,
        env=env,
        highlighter=args.highlighter,
        highlight_theme=args.highlight_theme,
        engines=_parse_engines(args.engine),
        render_external=args.render_external,
        toc=args.toc,
    )
    if link_css and css_dir is not None:
        export_theme_css(args.theme, css_dir, env.get("front_matter"), env)
        if "data-pgn=" in rendered:
            export_viewer_js(css_dir.parent / "js")
    if args.output and args.format == "html" and not args.fragment:
        # Linked pages need the scripts; self-contained ones only the (large) engine packs.
        export_resources(env, Path(args.output).resolve().parent / "js", packs_only=not link_css)

    if args.output:
        Path(args.output).write_text(rendered, encoding="utf-8")
        # Markdown and Typst reference diagram SVGs by file name: save them beside the output.
        # LaTeX and Typst also reference poster images of 3D models and rendered diagrams.
        assets = {}
        if args.format in ("markdown", "typst"):
            assets.update(env.get("fretboard_assets") or {})
            assets.update(env.get("engdiag_assets") or {})  # the SVGs of eng-* diagrams
        if args.format in ("html", "latex", "typst"):
            assets.update(env.get("visual_assets") or {})
        if assets:
            asset_dir = Path(args.output).resolve().parent
            for name, content in assets.items():
                target = asset_dir / name
                if isinstance(content, bytes):
                    target.write_bytes(content)
                else:
                    target.write_text(content, encoding="utf-8")
    else:
        if hasattr(sys.stdout, "reconfigure"):  # Windows consoles default to a legacy codepage
            sys.stdout.reconfigure(encoding="utf-8")
        sys.stdout.write(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
