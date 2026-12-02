"""MathMark: Modular scientific Markdown parser and multi-format publisher."""

from __future__ import annotations

from collections.abc import Mapping, MutableMapping, Sequence
from pathlib import Path
from typing import Any

from markdown_it import MarkdownIt
from mdit_py_plugins.footnote import footnote_plugin

from .plugins import (
    Arrow,
    Background,
    Barre,
    BibEntry,
    CitationItem,
    Dot,
    Fretboard,
    FretboardError,
    Layer,
    MathParser,
    ParsedAttrs,
    academic_containers_plugin,
    advanced_attrs_plugin,
    bibtex_plugin,
    chess_plugin,
    citation_plugin,
    code_plugin,
    csv_table_plugin,
    engdiag_plugin,
    extract_trailing_attr_block,
    figure_plugin,
    fretboard_plugin,
    guess_math_dialect,
    include_plugin,
    looks_like_latex,
    math_plugin,
    math_translate_plugin,
    normalize_math,
    parse_attrs,
    parse_bibtex_entries,
    parse_bibtex_fields,
    parse_citation_group,
    parse_engdiag,
    parse_fretboard,
    parse_plot,
    poetry_plugin,
    render_bibliography_html,
    section_wrapper_plugin,
    slugify,
    svg_filename,
    theorem_plugin,
    to_svg,
    to_tikz,
    visual_plugin,
    xref_plugin,
    yaml_front_matter_plugin,
)
from .renderers import (
    LaTeXRenderer,
    MarkdownRenderer,
    PlainTextRenderer,
    TypstRenderer,
    render_html_document,
)


def create_mathmark_parser(
    *,
    preset: str = "gfm-like",
    wrap_sections: bool = True,
    auto_slug: bool = True,
    number_equations: bool = False,
    render_bibtex_in_place: bool = False,
    base_dir: str | Path | None = None,
    allow_html: bool = False,
    allow_unsafe_attrs: bool = False,
) -> MarkdownIt:
    """Create a `MarkdownIt` parser configured with all MathMark plugins.

    Raw HTML in the source is escaped and unsafe attributes (`on*`, `javascript:` URLs) are
    dropped by default; pass *allow_html* / *allow_unsafe_attrs* only for trusted input.
    """
    md = (
        MarkdownIt(preset, {"html": allow_html})
        .enable("table")
        .use(include_plugin, base_dir=base_dir)
        .use(yaml_front_matter_plugin)
        .use(math_plugin, number_equations=number_equations)
        .use(bibtex_plugin, render_in_place=render_bibtex_in_place, base_dir=base_dir)
        .use(citation_plugin)
        .use(footnote_plugin)
        .use(academic_containers_plugin, base_dir=base_dir)
        .use(poetry_plugin)
        .use(fretboard_plugin)
        .use(chess_plugin)
        .use(engdiag_plugin)
        .use(visual_plugin, base_dir=base_dir, trusted=allow_html)
        .use(code_plugin)
        .use(advanced_attrs_plugin, allow_unsafe=allow_unsafe_attrs)
        .use(section_wrapper_plugin, wrap_sections=wrap_sections, auto_slug=auto_slug)
        .use(xref_plugin)
    )
    return md


def render_mathmark(
    source: str,
    *,
    output_format: str = "html",
    standalone: bool = True,
    env: MutableMapping[str, Any] | None = None,
    base_dir: str | Path | None = None,
    allow_html: bool = False,
    allow_unsafe_attrs: bool = False,
    inline_css: bool = True,
    theme: str | None = None,
    css: str | Path | Sequence[str | Path] | None = None,
    highlighter: str | None = None,
    highlight_theme: str | None = None,
    engines: Mapping[str, str] | None = None,
    render_external: bool = False,
    google_maps_api_key: str | None = None,
    toc: str | None = None,
) -> str:
    """Parse and render *source* into `html`, `latex`, `typst`, `markdown`, or `plain`.

    *theme* (a theme name, or the path of a theme ``.toml`` file) and *css* only affect HTML
    output, except that the theme also sets the default chess board colours; see
    `render_html_document` and ``docs/themes.md``.

    *highlighter* (``"prism"`` or ``"none"``), *highlight_theme* and *engines* (for example
    ``{"plot": "plotly"}``) override the front-matter keys of the same names; *render_external*
    lets ``tikz`` and ``asy`` blocks run LaTeX or ``asy`` to draw an SVG (off by default).
    ``google_maps_api_key`` supplies a browser-restricted Maps Embed key for HTML maps;
    if omitted, MATHMARK_GOOGLE_MAPS_API_KEY is read when a Google map is rendered.
    *toc* (``"left"``, ``"right"`` or ``"none"``) sets where the HTML table of contents goes,
    over the front matter's ``toc`` and the theme's ``[toc] position``.
    """
    if env is None:
        env = {}
    if base_dir is not None:
        env.setdefault("base_dir", Path(base_dir).resolve())
    env["mm_settings"] = {
        "theme": str(theme) if theme else None,
        "highlighter": highlighter,
        "highlight_theme": highlight_theme,
        "engines": dict(engines or {}),
        "render_external": render_external,
        "google_maps_api_key": google_maps_api_key,
        "toc": toc,
    }

    md = create_mathmark_parser(
        wrap_sections=(output_format == "html"),
        base_dir=base_dir,
        allow_html=allow_html,
        allow_unsafe_attrs=allow_unsafe_attrs,
    )

    if output_format == "html":
        body_html = md.render(source, env)
        return render_html_document(
            body_html, env, standalone=standalone, inline_css=inline_css, theme=theme, css=css
        )

    tokens = md.parse(source, env)
    format_renderers = {
        "plain": PlainTextRenderer,
        "markdown": MarkdownRenderer,
        "latex": LaTeXRenderer,
        "typst": TypstRenderer,
    }
    if output_format not in format_renderers:
        raise ValueError(f"Unsupported output format: {output_format!r}")

    renderer = format_renderers[output_format]()
    return renderer.render(tokens, env)


__all__ = [
    "Arrow",
    "Background",
    "Layer",
    "Barre",
    "BibEntry",
    "CitationItem",
    "Dot",
    "Fretboard",
    "FretboardError",
    "LaTeXRenderer",
    "MarkdownRenderer",
    "MathParser",
    "ParsedAttrs",
    "PlainTextRenderer",
    "TypstRenderer",
    "academic_containers_plugin",
    "advanced_attrs_plugin",
    "bibtex_plugin",
    "chess_plugin",
    "citation_plugin",
    "code_plugin",
    "create_mathmark_parser",
    "csv_table_plugin",
    "engdiag_plugin",
    "extract_trailing_attr_block",
    "figure_plugin",
    "fretboard_plugin",
    "guess_math_dialect",
    "include_plugin",
    "looks_like_latex",
    "math_plugin",
    "math_translate_plugin",
    "normalize_math",
    "parse_attrs",
    "parse_bibtex_entries",
    "parse_bibtex_fields",
    "parse_citation_group",
    "parse_engdiag",
    "parse_fretboard",
    "parse_plot",
    "poetry_plugin",
    "render_bibliography_html",
    "render_html_document",
    "render_mathmark",
    "section_wrapper_plugin",
    "slugify",
    "svg_filename",
    "theorem_plugin",
    "to_svg",
    "to_tikz",
    "visual_plugin",
    "xref_plugin",
    "yaml_front_matter_plugin",
]
