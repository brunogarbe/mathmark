"""Multi-format token renderers (HTML/PubCSS, LaTeX, Typst, Markdown, PlainText)."""

from __future__ import annotations

import hashlib
import html
import json
import re
from collections.abc import Mapping, MutableMapping, Sequence
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlsplit

from markdown_it.token import Token

from mathmark.plugins.bibtex import BibEntry, render_bibliography_html
from mathmark.plugins.citations.index import _extract_author_year, citation_text
from mathmark.plugins.containers import STATEMENT_KINDS
from mathmark.plugins.engdiag import has_diagrams as has_engdiag
from mathmark.plugins.engdiag import render_other as render_engdiag
from mathmark.plugins.fretboard import to_tikz
from mathmark.plugins.fretboard.render import md_alt
from mathmark.plugins.poetry.render import render_poem, take_poem
from mathmark.plugins.sections import slugify
from mathmark.plugins.visual import latex_packages, render_other
from mathmark.plugins.visual.index import _figure_tex
from mathmark.resources import page_tags

_CSS_DIR = Path(__file__).resolve().parent / "css"

#: Available HTML themes mapped to their bundled stylesheet files (first one is the base sheet).
THEMES: dict[str, tuple[str, ...]] = {
    "pubcss": ("pub.css", "screen.css"),
    "default": ("default.css",),
    "demo": ("demo.css",),
    "none": (),
}
DEFAULT_THEME = "default"

#: One-line descriptions shown by ``mathmark --list-themes``.
THEME_DESCRIPTIONS: dict[str, str] = {
    "pubcss": "print-oriented ACM-style article",
    "default": "clean responsive screen/print style with automatic dark mode (default)",
    "demo": "screen 'paper card' with red accents",
    "none": "no bundled stylesheet; combine with css=[...] for your own look",
}


def list_themes() -> dict[str, str]:
    """Return the available theme names mapped to a short description."""
    return {name: THEME_DESCRIPTIONS.get(name, "custom theme") for name in sorted(THEMES)}


def register_theme(name: str, *stylesheets: str | Path, description: str = "") -> None:
    """Register a theme made of one or more stylesheet *files*.

    The files are embedded (or linked with ``inline_css=False``) in the given order. Relative
    paths resolve against the document's ``base_dir``. Registering an existing name replaces it.
    """
    if not name or not name.replace("-", "").replace("_", "").isalnum():
        raise ValueError(f"Invalid theme name {name!r}; use letters, digits, '-' and '_'")
    THEMES[name] = tuple(str(s) for s in stylesheets)
    if description:
        THEME_DESCRIPTIONS[name] = description


MATHJAX_DEFAULT_FONT = "mathjax-newcm"  # MathJax's own font (New Computer Modern)

#: MathJax 4 font matching each bundled theme's body text.
MATHJAX_THEME_FONTS: dict[str, str] = {
    "default": MATHJAX_DEFAULT_FONT,  # MathJax's default font; was "mathjax-fira"
    "pubcss": "mathjax-termes",  # Times-like serif
    "demo": "mathjax-pagella",  # Palatino/Georgia-like serif
}

#: The MathJax 4 fonts (https://docs.mathjax.org/en/v4.1/output/fonts.html) and their sources.
#: Each one has a bundled ``css/mathjax-<name>.css`` that sets the page text in the matching
#: family, and a theme ``mathjax-<name>`` (``default.css`` plus that file) that also selects the
#: MathJax font.
MATHJAX_FONTS: dict[str, str] = {
    "newcm": "New Computer Modern (MathJax default)",
    "asana": "Asana-Math (Palatino-like)",
    "bonum": "Gyre Bonum (Bookman)",
    "dejavu": "Gyre DejaVu (DejaVu Sans)",
    "fira": "Fira and Fira-Math (sans-serif)",
    "modern": "Latin Modern",
    "pagella": "Gyre Pagella (Palatino)",
    "schola": "Gyre Schola (Century Schoolbook)",
    "stix2": "STIX2 (Times-like)",
    "termes": "Gyre Termes (Times)",
    "tex": "the original MathJax TeX font (Computer Modern)",
}
for _name, _source in MATHJAX_FONTS.items():
    THEMES[f"mathjax-{_name}"] = ("default.css", f"mathjax-{_name}.css")
    THEME_DESCRIPTIONS[f"mathjax-{_name}"] = f"default style, text and math both in {_source}"
    MATHJAX_THEME_FONTS[f"mathjax-{_name}"] = f"mathjax-{_name}"

#: Style themes layered on ``default.css`` (name -> extra sheets, description, MathJax font).
_STYLE_THEMES: dict[str, tuple[tuple[str, ...], str, str]] = {
    "functionplot": (
        ("functionplot.css",),
        "graph-paper look inspired by function-plot, styled plots",
        "mathjax-fira",
    ),
    "tufte": (
        ("tufte.css",),
        "after Tufte CSS: cream paper, 55% text column, italic headings",
        "mathjax-pagella",
    ),
    "stix": (
        ("mathjax-stix2.css", "stix.css"),
        "STIX Two Text body, Palatino-style headings, STIX2 math",
        "mathjax-stix2",
    ),
    "latex": (
        ("latex.css",),
        "LaTeX article look after LaTeX.css: Latin Modern, booktabs tables",
        "mathjax-modern",
    ),
    "longform": (
        ("longform.css",),
        "long-form reading: 68ch measure, 1.7 leading, drop cap, progress bar",
        "mathjax-pagella",
    ),
    "medium": (
        ("medium.css",),
        "Medium-style page: 680px column, serif body, bold sans titles",
        "mathjax-termes",
    ),
}
for _name, (_sheets, _text, _font) in _STYLE_THEMES.items():
    THEMES[_name] = ("default.css", *_sheets)
    THEME_DESCRIPTIONS[_name] = _text
    MATHJAX_THEME_FONTS[_name] = _font
_MATHJAX_BASE = "https://cdn.jsdelivr.net/npm/mathjax@4/"
_SAFE_FONT = re.compile(r"^[A-Za-z0-9_.:/@-]+$")


#: Second line of defence for untrusted documents: MathJax turns ``\href`` (and ``\mmlToken``
#: attributes) into links it opens itself on click, so refuse every scheme except http(s)/mailto
#: whatever way the link got into the page. The math plugin already neutralises those commands.
_LINK_GUARD = r"""  <script>
    document.addEventListener("click", function (event) {
      var link = event.target.closest ? event.target.closest("[data-mjx-href]") : null;
      if (!link) return;
      var url = (link.getAttribute("data-mjx-href") || "").replace(/[\u0000-\u0020]/g, "");
      var scheme = /^([a-z][a-z0-9+.\-]*):/i.exec(url);
      if (scheme && !/^(https?|mailto)$/i.test(scheme[1])) {
        event.preventDefault();
        event.stopImmediatePropagation();
      }
    }, true);
  </script>
"""


def _mathjax_setup(fm: Mapping[str, Any], theme_name: str) -> tuple[str, str]:
    """Return the MathJax script URL (HTML-escaped) and the ``window.MathJax`` configuration.

    MathJax 4 draws math with one of its bundled fonts, chosen to match the theme's text
    (`MATHJAX_THEME_FONTS`); text inside math (``\\text{...}``) inherits the page font. The front
    matter may set ``mathjax_font`` (a MathJax font name such as ``mathjax-stix2``, the short form
    ``stix2``, a font URL, or ``default`` for MathJax's own font) and ``mathjax_url``.
    """
    custom_url = fm.get("mathjax_url")
    requested = str(fm.get("mathjax_font") or "").strip()
    if requested.lower() == "default":
        requested = MATHJAX_DEFAULT_FONT
    elif requested and "/" not in requested and not requested.startswith("mathjax-"):
        requested = f"mathjax-{requested}"
    if requested and not _SAFE_FONT.match(requested):
        requested = ""
    known = {f"mathjax-{name}" for name in MATHJAX_FONTS}
    if requested and "/" not in requested and requested not in known and not custom_url:
        # A misspelt name (``dafault``) would make MathJax fail to load its font, and then no
        # equation is drawn at all. Use the theme's font; `mathmark check` reports the name.
        requested = ""
    if requested:
        font = requested
    elif custom_url:
        font = ""  # a custom MathJax build decides its own font
    else:
        font = MATHJAX_THEME_FONTS.get(theme_name, MATHJAX_DEFAULT_FONT)

    output: dict[str, Any] = {"mtextInheritFont": True, "merrorInheritFont": True}
    if font:
        output["font"] = font
    config = {
        "tex": {"inlineMath": [["\\(", "\\)"]], "displayMath": [["\\[", "\\]"]]},
        "output": output,
    }
    if custom_url:
        url = str(custom_url)
    elif font == MATHJAX_DEFAULT_FONT:
        url = _MATHJAX_BASE + "tex-chtml.js"  # includes the default font
    else:
        url = _MATHJAX_BASE + "tex-chtml-nofont.js"
    payload = json.dumps(config).replace("</", "<\\/")
    return html.escape(url, quote=True), payload


def _plain_inline(children: Sequence[Token]) -> str:
    """Flatten inline tokens to plain text; math is kept as its source."""
    parts: list[str] = []
    for child in children:
        if child.type in ("text", "code_inline"):
            parts.append(child.content)
        elif child.type in ("math_inline", "math_single"):
            parts.append(child.meta.get("source", child.content))
        elif child.type in ("softbreak", "hardbreak"):
            parts.append(" ")
    return "".join(parts)


def _front_matter_plain(env: Mapping[str, Any], key: str, default: str = "") -> str:
    """Plain text of a front-matter field parsed as inline Markdown (falls back to *default*)."""
    children = env.get("front_matter_tokens", {}).get(key)
    return _plain_inline(children) if children is not None else default


def export_theme_css(
    theme: str | None, dest_dir: str | Path, front_matter: Mapping[str, Any] | None = None
) -> list[Path]:
    """Copy the bundled stylesheets of *theme* into *dest_dir* (created if needed).

    This is the file the HTML links to with ``inline_css=False`` (``css/<file>``). The theme is
    resolved like `render_html_document` does (argument, then front-matter ``theme``, then the
    default); a front-matter ``pubcss_path`` replaces the base sheet, which is then not copied.
    Returns the written paths.
    """
    fm = front_matter or {}
    name = str(theme or fm.get("theme") or DEFAULT_THEME)
    if name not in THEMES:
        raise ValueError(f"Unknown theme {name!r}; choose from {', '.join(sorted(THEMES))}")
    dest = Path(dest_dir)
    dest.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for index, sheet_name in enumerate(THEMES[name]):
        if sheet_name not in _BUNDLED_CSS or (index == 0 and fm.get("pubcss_path")):
            continue
        target = dest / sheet_name
        target.write_text((_CSS_DIR / sheet_name).read_text(encoding="utf-8"), encoding="utf-8")
        written.append(target)
    return written


def _read_css(name: str, base: Path | None = None) -> str:
    """Read a bundled (or, with *base*, user-supplied) stylesheet, neutralising `</style`."""
    path = _CSS_DIR / name
    if name not in _BUNDLED_CSS:
        path = Path(name)
        if not path.is_absolute() and base is not None:
            path = base / path
    return path.read_text(encoding="utf-8").replace("</", "<\\/")


_BUNDLED_CSS = frozenset(p.name for p in _CSS_DIR.glob("*.css"))


_JS_DIR = Path(__file__).resolve().parent / "js"
_VIEWER_SCRIPTS = ("pgn-viewer.js", "chess-viewer.js")  # library first, then the page bootstrap
_VIEWER_NOTICES = ("pgn-viewer.LICENSE", "pgn-viewer.NOTICE.txt")
_VIEWER_ATTRIBUTION = (
    "<!-- Interactive chess boards: PGN Viewer (@mliebelt/pgn-viewer 1.6.11) by mliebelt, "
    "GPL-3.0-or-later (https://www.gnu.org/licenses/gpl-3.0.html). "
    "Source: https://github.com/mliebelt/pgn-viewer -->\n"
    '<p class="chess-credit" style="text-align:center;font-size:0.75rem;opacity:0.7">'
    'Interactive chess boards: <a href="https://github.com/mliebelt/pgn-viewer">PGN Viewer</a> '
    'by mliebelt, <a href="https://www.gnu.org/licenses/gpl-3.0.html">GPL-3.0-or-later</a>.</p>\n'
)


def _viewer_script_tags(body_html: str, inline: bool) -> str:
    """Script tags that make chess figures interactive; empty when the page has none to enhance."""
    if "data-pgn=" not in body_html:
        return ""
    if not inline:
        links = "\n".join(f'<script src="js/{name}"></script>' for name in _VIEWER_SCRIPTS)
        return _VIEWER_ATTRIBUTION + links + "\n"
    out = [_VIEWER_ATTRIBUTION.rstrip("\n")]
    for name in _VIEWER_SCRIPTS:
        code = (_JS_DIR / name).read_text(encoding="utf-8").replace("</script", "<\\/script")
        out.append("<script>\n" + code + "\n</script>")
    return "\n".join(out) + "\n"


def export_viewer_js(dest_dir: str | Path) -> list[Path]:
    """Copy the interactive chess viewer scripts into *dest_dir* (the ``js/`` of linked output)."""
    dest = Path(dest_dir)
    dest.mkdir(parents=True, exist_ok=True)
    written = []
    for name in (*_VIEWER_SCRIPTS, *_VIEWER_NOTICES):
        target = dest / name
        target.write_bytes((_JS_DIR / name).read_bytes())
        written.append(target)
    return written


def _style_tag(name: str, base: Path | None = None) -> str:
    """Return an inline `<style>` element holding the stylesheet *name*."""
    return "  <style>\n" + _read_css(name, base) + "\n  </style>"


def _as_list(value: Any) -> list[str]:
    """Normalise a `css` value (None, one path or a list of paths) to a list of strings."""
    if not value:
        return []
    if isinstance(value, (str, Path)):
        return [str(value)]
    if isinstance(value, Sequence):
        return [str(v) for v in value if v]
    return []


def render_html_document(
    body_html: str,
    env: MutableMapping[str, Any],
    *,
    standalone: bool = True,
    inline_css: bool = True,
    theme: str | None = None,
    css: str | Path | Sequence[str | Path] | None = None,
) -> str:
    """Wrap rendered HTML body with optional front-matter header, bibliography, and a CSS theme.

    *theme* selects a stylesheet set from `THEMES` (`"default"`, the default, `"pubcss"`,
    `"demo"`, `"none"`
    or one added with `register_theme`); when omitted the front-matter key `theme` is used.
    *css* adds extra stylesheet files after the theme (relative paths resolve against
    ``env["base_dir"]``); they are read from disk, so only pass trusted paths. By default all
    stylesheets are embedded in `<style>` blocks so the document is self-contained; with
    ``inline_css=False`` they are linked instead (bundled ones as `css/<file>`). The front
    matter may set `css:` (a URL/path or list, always *linked*, never read) and `pubcss_path`
    (replaces the theme's base stylesheet, linked).
    """
    fm: dict[str, Any] = env.get("front_matter", {})
    bib: dict[str, BibEntry] = env.get("bibliography", {})

    bib_html = render_bibliography_html(bib) if bib and 'id="bibliography"' not in body_html else ""

    if not standalone:
        return body_html + ("\n" + bib_html if bib_html else "")

    # Title, subtitle and abstract may contain inline Markdown and math; the front-matter plugin
    # pre-renders them. `<title>` stays plain text (math shown as its source).
    fm_html: dict[str, str] = env.get("front_matter_rendered", {})
    plain_title = _front_matter_plain(env, "title", str(fm.get("title", "Scientific Document")))
    title = html.escape(plain_title)
    title_html = fm_html.get("title") or html.escape(str(fm.get("title", "")))
    subtitle = fm.get("subtitle")
    subtitle_html = fm_html.get("subtitle") or (html.escape(str(subtitle)) if subtitle else "")
    lang = html.escape(str(fm.get("lang", "en")), quote=True)
    theme_name = str(theme or fm.get("theme") or DEFAULT_THEME)
    if theme_name not in THEMES:
        raise ValueError(f"Unknown theme {theme_name!r}; choose from {', '.join(sorted(THEMES))}")
    custom_base = fm.get("pubcss_path")
    base_dir = env.get("base_dir")
    base = Path(base_dir) if base_dir else None

    def link(href: str) -> str:
        return f'  <link rel="stylesheet" href="{html.escape(href, quote=True)}" />'

    def sheet(name: str) -> str:
        if inline_css:
            return _style_tag(name, base)
        return link(f"css/{name}" if name in _BUNDLED_CSS else name)

    css_tags: list[str] = []
    for index, name in enumerate(THEMES[theme_name]):
        if index == 0 and custom_base:
            css_tags.append(link(str(custom_base)))
        else:
            css_tags.append(sheet(name))
    # Front-matter stylesheets come from the document, so they are only ever linked.
    for href in _as_list(fm.get("css")):
        if not href.strip().lower().startswith(("javascript:", "data:", "vbscript:")):
            css_tags.append(link(href))
    css_tags.extend(sheet(name) for name in _as_list(css))
    if env.get("has_poetry") and theme_name != "none":
        # Embed the small layout sheet in linked exports, as with visual layout styles.
        css_tags.append(_style_tag("poetry.css"))
    css_block = "\n".join(css_tags)
    mathjax_url, mathjax_config = _mathjax_setup(fm, theme_name)
    link_guard = "" if env.get("math_trusted") else _LINK_GUARD
    resources_head, resources_tail = page_tags(env, inline_css)

    header_parts: list[str] = []
    if fm.get("title"):
        header_parts.append('<header class="article-header">')
        header_parts.append(f"  <h1>{title_html}</h1>")
        if subtitle:
            header_parts.append(f'  <p class="article-subtitle">{subtitle_html}</p>')
        authors = fm.get("authors", [])
        if isinstance(authors, list) and authors:
            header_parts.append('  <div class="authors">')
            for author in authors:
                if isinstance(author, dict):
                    name = html.escape(str(author.get("name", "")))
                    affil = html.escape(str(author.get("affiliation", "")))
                    header_parts.append(
                        f'    <div class="author"><span class="author-name">{name}</span>'
                        + (f' <span class="author-affil">({affil})</span>' if affil else "")
                        + "</div>"
                    )
                else:
                    header_parts.append(f'    <div class="author">{html.escape(str(author))}</div>')
            header_parts.append("  </div>")
        abstract = fm.get("abstract")
        if abstract:
            escaped_abs = fm_html.get("abstract") or html.escape(str(abstract).strip())
            header_parts.append(
                f'  <section class="abstract"><h2>Abstract</h2><p>{escaped_abs}</p></section>'
            )
        header_parts.append("</header>")

    header_block = "\n".join(header_parts)

    return f"""<!DOCTYPE html>
<html lang="{lang}">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{title}</title>
{css_block}
{resources_head}  <script>
    window.MathJax = {mathjax_config};
  </script>
{link_guard}  <script defer src="{mathjax_url}"></script>
</head>
<body>
<article>
{header_block}
{body_html}
{bib_html}
</article>
{resources_tail}{_viewer_script_tags(body_html, inline_css)}</body>
</html>
"""


class TokenStreamConverter:
    """Base converter that walks a `markdown-it-py` token stream to emit non-HTML formats."""

    def render(self, tokens: Sequence[Token], env: MutableMapping[str, Any]) -> str:
        """Render *tokens* with *env* into target format string."""
        raise NotImplementedError


def _target_id(token: Token) -> str:
    ident = str(token.attrGet("id") or "")
    return ident if re.fullmatch(r"[\w.:-]+", ident) else ""


def _image_asset(token: Token, env: MutableMapping[str, Any]) -> str | None:
    """Publish local images alongside generated diagrams for native document output."""
    src = token.attrGet("src") or ""
    url = urlsplit(src)
    if url.scheme or url.netloc:
        return None
    base = Path(env.get("base_dir") or Path.cwd()).resolve()
    source = (base / unquote(url.path)).resolve()
    if not source.is_relative_to(base) or not source.is_file():
        return None
    if source.suffix.lower() not in {".png", ".jpg", ".jpeg", ".svg", ".gif", ".webp", ".pdf"}:
        return None
    data = source.read_bytes()
    name = f"image-{hashlib.sha1(data).hexdigest()[:12]}{source.suffix.lower()}"
    env.setdefault("visual_assets", {})[name] = data
    return name


class PlainTextRenderer(TokenStreamConverter):
    """Render token stream to clean plain text."""

    def _render_inline(self, children: Sequence[Token], env: MutableMapping[str, Any]) -> str:
        parts: list[str] = []
        bib: dict[str, BibEntry] = env.get("bibliography", {})
        for child in children:
            if child.type in ("text", "code_inline"):
                parts.append(child.content)
            elif child.type in ("softbreak", "hardbreak"):
                parts.append("\n" if child.type == "hardbreak" else " ")
            elif child.type in ("math_inline", "math_single"):
                parts.append(child.meta.get("source", child.content))
            elif child.type == "citation":
                parts.append(citation_text(child, bib))
            elif child.type == "footnote_ref":
                parts.append(f"[{child.meta['id'] + 1}]")
            elif child.type == "xref":
                resolved = child.meta.get("resolved", {})
                parts.append(resolved.get("display", child.meta.get("target", "")))
            elif child.type == "image":
                parts.append(f"[Image: {child.content or child.attrGet('src') or ''}]")
        return "".join(parts)

    def render(self, tokens: Sequence[Token], env: MutableMapping[str, Any]) -> str:
        lines: list[str] = []
        fm: dict[str, Any] = env.get("front_matter", {})
        if fm.get("title"):
            title = _front_matter_plain(env, "title", str(fm["title"]))
            lines.append(title)
            lines.append("=" * len(title))
            lines.append("")

        quote_starts: list[int] = []
        stream = iter(tokens)
        for tok in stream:
            kind = tok.type.removesuffix("_open").removesuffix("_close")
            if tok.type == "poem_open":
                lines.append(render_poem(
                    "plain", take_poem(tok, stream),
                    lambda children: self._render_inline(children, env), str,
                ))
                lines.append("")
            elif kind in STATEMENT_KINDS and tok.nesting == 1:
                ref = env.get("mathmark_references", {}).get(tok.attrGet("id"), {})
                label = ref.get("label", kind.capitalize())
                title = tok.meta.get("title")
                lines.append(f"{label}: {title}" if title else label)
            elif tok.type == "container_figure_close":
                if tok.meta.get("caption"):
                    lines.append(str(tok.meta["caption"]))
                lines.append("")
            elif tok.type == "inline" and tok.children:
                lines.append(self._render_inline(tok.children, env))
            elif tok.type == "footnote_open":
                lines.append(f"[{tok.meta['id'] + 1}]")
            elif tok.type == "blockquote_open":
                quote_starts.append(len(lines))
            elif tok.type == "blockquote_close":
                start = quote_starts.pop() if quote_starts else 0
                while len(lines) > start and lines[-1] == "":
                    lines.pop()
                lines[start:] = [f"> {line}" if line else ">" for line in lines[start:]]
                lines.append("")
            elif tok.type in ("paragraph_close", "heading_close"):
                lines.append("")
            elif tok.type in ("math_block", "math_block_eqno"):
                lines.append(tok.meta.get("source", tok.content))
                lines.append("")
            elif tok.type in ("fence", "code_block"):
                lines.append(tok.content.rstrip("\n"))
                lines.append("")
            elif tok.type == "fretboard":
                if "fretboard_error" in tok.meta:
                    message = " ".join(str(tok.meta["fretboard_error"]).split())
                    lines.append(f"[Fretboard error: {message}]")
                else:
                    fb = tok.meta.get("fretboard")
                    title_str = fb.title if fb and fb.title else "Fretboard diagram"
                    lines.append(f"[Fretboard: {title_str}]")
                lines.append("")
            elif tok.type == "chess_board":
                if "chess_error" in tok.meta:
                    lines.append(f"[Chess error: {tok.meta['chess_error']}]")
                else:
                    if tok.meta.get("chess_caption"):
                        lines.append(tok.meta["chess_caption"])
                    lines.append(tok.meta["chess_ascii"])
                    if tok.meta.get("chess_moves"):
                        lines.append(tok.meta["chess_moves"])
                lines.append("")
            elif tok.type == "mm_visual":
                lines.append(render_other("plain", tok, env))
                lines.append("")
            elif tok.type == "eng_diagram":
                lines.append(render_engdiag("plain", tok, env))
                lines.append("")

        bib: dict[str, BibEntry] = env.get("bibliography", {})
        if bib:
            lines.append("References")
            lines.append("=" * 40)
            for idx, (_, entry) in enumerate(bib.items(), 1):
                authors = entry.fields.get("author", "Unknown").replace(" and ", ", ")
                lines.append(f"[{idx}] {authors} ({entry.year()}). {entry.title()}.")

        return "\n".join(lines).strip() + "\n"


def _bibliography_markdown(bibliography: Mapping[str, BibEntry]) -> str:
    """Keep bibliography definitions available when normalized Markdown is parsed again."""
    lines = ["## References", "", "::: bibtex"]
    for key, entry in bibliography.items():
        lines.append(f"@{entry.entry_type}{{{key},")
        lines.extend(f"  {name} = {{{value}}}," for name, value in entry.fields.items())
        lines.append("}")
    lines.append(":::")
    return "\n".join(lines)


class MarkdownRenderer(TokenStreamConverter):
    """Render token stream to normalized Markdown with LaTeX math."""

    @staticmethod
    def _title_part(title: str | None) -> str:
        """Format an optional link/image title, escaping embedded double quotes."""
        if not title:
            return ""
        return ' "' + title.replace("\\", "\\\\").replace('"', '\\"') + '"'

    @staticmethod
    def _attr_parts(attrs: Mapping[str, Any] | None, skip: set[str]) -> list[str]:
        """Format attributes as `#id`, `.class`, `key="value"` and bare-key parts."""
        parts: list[str] = []
        attrs = attrs or {}
        if attrs.get("id"):
            parts.append(f"#{attrs['id']}")
        parts.extend(f".{cls}" for cls in str(attrs.get("class", "")).split() if cls)
        for key, value in attrs.items():
            if key in skip or key in ("id", "class"):
                continue
            text = str(value)
            if text == "":
                parts.append(key)
            elif '"' not in text:
                parts.append(f'{key}="{text}"')
            elif "'" not in text:
                parts.append(f"{key}='{text}'")
        return parts

    @classmethod
    def _attr_block(cls, attrs: Mapping[str, Any] | None, skip: set[str]) -> str:
        """Format attributes as a `{#id .class key="value"}` block ("" when there are none)."""
        parts = cls._attr_parts(attrs, skip)
        return "{" + " ".join(parts) + "}" if parts else ""

    @classmethod
    def _statement_open(cls, kind: str, tok: Token) -> str:
        """Rebuild the `::: theorem #id .class title="..."` opening line of a statement block."""
        attrs: dict[str, Any] = {}
        if tok.attrs.get("id"):
            attrs["id"] = tok.attrs["id"]
        extra = str(tok.attrs.get("class", "")).split()[2:]  # drop "statement <kind>"
        if extra:
            attrs["class"] = " ".join(extra)
        for key, value in tok.attrs.items():
            if key not in ("id", "class"):
                attrs[key] = value
        title = str(tok.meta.get("title", ""))
        if title:
            attrs["title"] = title
        return " ".join([f"{tok.markup or chr(58) * 3} {kind}", *cls._attr_parts(attrs, set())])

    def _render_inline(self, children: Sequence[Token], env: MutableMapping[str, Any]) -> str:
        out: list[str] = []
        link_stack: list[Token] = []
        for child in children:
            if child.type == "text":
                out.append(child.content)
            elif child.type == "softbreak":
                out.append("\n")
            elif child.type == "hardbreak":
                out.append("  \n")
            elif child.type == "image":
                src = child.attrGet("src") or ""
                title_part = self._title_part(child.attrGet("title"))
                attr_block = self._attr_block(child.attrs, {"src", "alt", "title"})
                out.append(f"![{child.content}]({src}{title_part}){attr_block}")
            elif child.type == "link_open":
                link_stack.append(child)
                out.append("[")
            elif child.type == "link_close":
                opener = link_stack.pop() if link_stack else None
                href = (opener.attrGet("href") if opener else "") or ""
                title_part = self._title_part(opener.attrGet("title") if opener else None)
                attr_block = self._attr_block(opener.attrs, {"href", "title"}) if opener else ""
                out.append(f"]({href}{title_part}){attr_block}")
            elif child.type in ("em_open", "em_close"):
                out.append("*")
            elif child.type in ("strong_open", "strong_close"):
                out.append("**")
            elif child.type == "code_inline":
                out.append(f"`{child.content}`")
            elif child.type in ("math_inline", "math_single"):
                out.append(f"${child.content}$")
            elif child.type == "citation":
                out.append(child.content)
            elif child.type == "footnote_ref":
                label = child.meta.get("label", child.meta["id"] + 1)
                out.append(f"[^{label}]")
            elif child.type == "xref":
                resolved = child.meta.get("resolved", {})
                target = child.meta.get("target", "")
                out.append(f"[{resolved.get('display', target)}](#{target})")
        return "".join(out)

    def render(self, tokens: Sequence[Token], env: MutableMapping[str, Any]) -> str:
        blocks: list[str] = []
        heading_prefix = ""
        block_tok: Token | None = None  # open heading/paragraph whose attrs follow its text
        quote_starts: list[int] = []
        stream = iter(tokens)
        for tok in stream:
            kind = tok.type.removesuffix("_open").removesuffix("_close")
            if tok.type == "poem_open":
                blocks.append(render_poem(
                    "markdown", take_poem(tok, stream),
                    lambda children: self._render_inline(children, env), str,
                ))
            elif kind in STATEMENT_KINDS and tok.type == f"{kind}_open":
                blocks.append(self._statement_open(kind, tok))
            elif tok.type == "footnote_open":
                body = []
                for part in stream:
                    if part.type == "footnote_close":
                        break
                    if part.type != "footnote_anchor":
                        body.append(part)
                note_env = {**env, "bibliography": {}, "front_matter": {}}
                rendered = self.render(body, note_env).strip()
                label = tok.meta.get("label", tok.meta["id"] + 1)
                blocks.append(f"[^{label}]: " + "\n    ".join(rendered.splitlines()))
            elif kind in STATEMENT_KINDS and tok.type == f"{kind}_close":
                blocks.append(tok.markup or ":::")
            elif tok.type == "blockquote_open":
                quote_starts.append(len(blocks))
            elif tok.type == "container_figure_open":
                blocks.append(f"{tok.markup or chr(58) * 3} {tok.info.strip() or 'figure'}")
            elif tok.type == "container_figure_close":
                blocks.append(tok.markup or ":::")
            elif tok.type == "blockquote_close":
                start = quote_starts.pop() if quote_starts else 0
                inner = "\n\n".join(blocks[start:])
                quoted = "\n".join(f"> {line}" if line else ">" for line in inner.split("\n"))
                blocks[start:] = [quoted]
            elif tok.type == "heading_open":
                level = int(tok.tag[1])
                heading_prefix = "#" * level + " "
                block_tok = tok
            elif tok.type == "paragraph_open":
                block_tok = tok
            elif tok.type == "paragraph_close":
                block_tok = None
            elif tok.type == "inline" and tok.children:
                text = self._render_inline(tok.children, env)
                if block_tok is not None:
                    skip = {"data-number"}
                    if block_tok.type == "heading_open" and block_tok.attrs.get("id") == slugify(
                        tok.content
                    ):
                        skip.add("id")  # auto-generated slug, not written by the author
                        attrs = {k: v for k, v in block_tok.attrs.items() if k != "id"}
                    else:
                        attrs = dict(block_tok.attrs)
                    attr_block = self._attr_block(attrs, skip)
                    if attr_block:
                        text = f"{text} {attr_block}"
                blocks.append(f"{heading_prefix}{text}")
                heading_prefix = ""
                block_tok = None
            elif tok.type in ("math_block", "math_block_eqno"):
                ident = _target_id(tok)
                label = f" {{#{ident}}}" if ident else ""
                if not ident and tok.meta.get("number"):
                    label = f" ({tok.meta['number']})"
                blocks.append(f"$$\n{tok.content}\n$${label}")
            elif tok.type in ("fence", "code_block"):
                lang = tok.info.strip() if tok.info else ""
                blocks.append(f"```{lang}\n{tok.content.rstrip()}\n```")
            elif tok.type == "mm_visual":
                blocks.append(render_other("markdown", tok, env))
            elif tok.type == "eng_diagram":
                blocks.append(render_engdiag("markdown", tok, env))
            elif tok.type == "chess_board":
                # Chess blocks are their own Markdown source, so keep the fence verbatim.
                lang = tok.info.strip() if tok.info else "chess"
                blocks.append(f"```{lang}\n{tok.content.rstrip()}\n```")
            elif tok.type == "fretboard":
                if "fretboard_error" in tok.meta:
                    lang = tok.info.strip() if tok.info else "fretboard"
                    blocks.append(f"```{lang}\n{tok.content.rstrip()}\n```")
                else:
                    fb = tok.meta["fretboard"]
                    fname = tok.meta["fretboard_filename"]
                    alt = md_alt(fb.title or "Fretboard diagram")
                    attrs = self._attr_block(tok.attrs, set())
                    blocks.append(f"![{alt}]({fname}){attrs}")

        bib: dict[str, BibEntry] = env.get("bibliography", {})
        if bib:
            blocks.append(_bibliography_markdown(bib))

        return "\n\n".join(blocks).strip() + "\n"


class LaTeXRenderer(TokenStreamConverter):
    """Render token stream to a complete LaTeX document."""

    _ESCAPE = str.maketrans(
        {
            "&": r"\&",
            "%": r"\%",
            "$": r"\$",
            "#": r"\#",
            "_": r"\_",
            "{": r"\{",
            "}": r"\}",
            "^": r"\textasciicircum{}",
            "~": r"\textasciitilde{}",
            "\\": r"\textbackslash{}",
        }
    )

    def _esc(self, text: str) -> str:
        return text.translate(self._ESCAPE)

    def _render_inline(
        self, children: Sequence[Token], env: MutableMapping[str, Any] | None = None
    ) -> str:
        out: list[str] = []
        if env is None:
            env = {}

        for child in children:
            if child.type == "link_open":
                href = self._esc(child.attrGet("href") or "")
                out.append(rf"\href{{{href}}}{{")
            elif child.type == "link_close":
                out.append("}")
            elif child.type == "text":
                out.append(self._esc(child.content))
            elif child.type == "softbreak":
                out.append(" ")
            elif child.type == "hardbreak":
                out.append(r" \\ ")
            elif child.type == "em_open":
                out.append(r"\textit{")
            elif child.type in ("em_close", "strong_close"):
                out.append("}")
            elif child.type == "strong_open":
                out.append(r"\textbf{")
            elif child.type == "code_inline":
                out.append(rf"\texttt{{{self._esc(child.content)}}}")
            elif child.type == "image":
                asset = _image_asset(child, env)
                if asset and Path(asset).suffix in {".png", ".jpg", ".jpeg", ".pdf"}:
                    out.append(rf"\includegraphics[width=\linewidth]{{{asset}}}")
                else:
                    src = self._esc(child.attrGet("src") or "")
                    alt = self._esc(child.content or "Image")
                    out.append(rf"\href{{{src}}}{{{alt}}}")
            elif child.type == "poem_space":
                out.append(rf"\hspace*{{{len(child.content) * 0.5:g}em}}")
            elif child.type == "footnote_ref":
                out.append(rf"\footnotemark[{child.meta['id'] + 1}]")
            elif child.type in ("math_inline", "math_single"):
                out.append(f"${child.content}$")
            elif child.type == "citation":
                items = child.meta.get("items", [{"key": k} for k in child.meta.get("keys", [])])
                if not any(item.get("prefix") or item.get("suffix") for item in items):
                    out.append(r"\cite{" + ",".join(item["key"] for item in items) + "}")
                else:
                    pieces = []
                    for item in items:
                        prefix = self._esc(item.get("prefix", ""))
                        suffix = self._esc(item.get("suffix", ""))
                        locator = f"[{suffix}]" if suffix else ""
                        pieces.append(
                            (prefix + " " if prefix else "")
                            + rf"\cite{locator}{{{item['key']}}}"
                        )
                    out.append("; ".join(pieces))
            elif child.type == "xref":
                target = child.meta.get("target", "")
                resolved = child.meta.get("resolved", {})
                if resolved.get("kind") == "poem":
                    display = self._esc(resolved.get("display", target))
                    out.append(rf"\hyperlink{{{self._esc(target)}}}{{{display}}}")
                else:
                    out.append(rf"\ref{{{target}}}")
        return "".join(out)

    def render(self, tokens: Sequence[Token], env: MutableMapping[str, Any]) -> str:
        has_fretboard = any(t.type == "fretboard" for t in tokens) or has_engdiag(tokens)
        lines: list[str] = [
            r"\documentclass[12pt]{article}",
            r"\usepackage[utf8]{inputenc}",
            r"\usepackage{amsmath,amssymb}",
            r"\usepackage{hyperref}",
            r"\usepackage{verbatim}",
        ]
        if has_fretboard:
            lines.append(r"\usepackage{tikz}")
        if any(t.type == "chess_board" and "chess" in t.meta for t in tokens):
            lines.append(r"\usepackage{chessboard}")
        if any(c.type == "image" for t in tokens for c in (t.children or [])):
            lines.append(r"\usepackage{graphicx}")
        statement_kinds = sorted({t.meta["kind"] for t in tokens if t.type == "statement_title"})
        if statement_kinds:
            lines.append(r"\usepackage{amsthm}")
            for kind in statement_kinds:
                lines.append(rf"\newtheorem{{mm{kind}}}{{{kind.capitalize()}}}")
                lines.append(rf"\newtheorem*{{mm{kind}star}}{{{kind.capitalize()}}}")
        lines.extend(latex_packages(tokens))
        lines.append(r"\begin{document}")

        def render_inline(children: Sequence[Token]) -> str:
            return self._render_inline(children, env)

        fm: dict[str, Any] = env.get("front_matter", {})
        if fm.get("title"):
            fm_tokens: dict[str, Any] = env.get("front_matter_tokens", {})

            def fm_tex(key: str) -> str:
                children = fm_tokens.get(key)
                if children is not None:
                    return render_inline(children)
                return self._esc(str(fm.get(key, "")))

            title_tex = fm_tex("title")
            if fm.get("subtitle"):
                title_tex += rf"\\ \large {fm_tex('subtitle')}"
            lines.append(rf"\title{{{title_tex}}}")
            lines.append(r"\maketitle")
            if fm.get("abstract"):
                lines.extend([r"\begin{abstract}", fm_tex("abstract"), r"\end{abstract}"])

        sec_cmds = {1: "section", 2: "subsection", 3: "subsubsection", 4: "paragraph"}
        in_heading: int | None = None
        heading_id: str | None = None
        statements: list[str] = []
        figures: list[Token] = []

        stream = iter(tokens)
        for tok in stream:
            kind = tok.type.removesuffix("_open").removesuffix("_close")
            if tok.type == "poem_open":
                lines.append(render_poem(
                    "latex", take_poem(tok, stream), render_inline, self._esc,
                ))
                lines.append("")
            elif kind in STATEMENT_KINDS and tok.nesting == 1:
                ident = _target_id(tok)
                name = f"mm{kind}" + ("" if ident else "star")
                statements.append(name)
                title = self._esc(str(tok.meta.get("title", "")))
                title_arg = f"[{{{title}}}]" if title else ""
                lines.append(rf"\begin{{{name}}}{title_arg}")
                if ident:
                    lines.append(rf"\label{{{ident}}}")
            elif kind in STATEMENT_KINDS and tok.nesting == -1:
                lines.append(rf"\end{{{statements.pop()}}}")
            elif tok.type == "container_figure_open":
                figures.append(tok)
                lines.extend([r"\begin{figure}[htbp]", r"\centering"])
            elif tok.type == "container_figure_close":
                opener = figures.pop()
                caption = str(opener.meta.get("caption", ""))
                ident = _target_id(opener)
                if caption:
                    lines.append(rf"\caption{{{self._esc(caption)}}}")
                elif ident:
                    lines.append(r"\refstepcounter{figure}")
                if ident:
                    lines.append(rf"\label{{{ident}}}")
                lines.append(r"\end{figure}")
            elif tok.type == "heading_open":
                in_heading = int(tok.tag[1])
                heading_id = tok.attrGet("id")
            elif tok.type == "inline" and tok.children:
                rendered = render_inline(tok.children)
                if in_heading is not None:
                    cmd = sec_cmds.get(in_heading, "paragraph")
                    label_tex = rf"\label{{{heading_id}}}" if heading_id else ""
                    lines.append(rf"\{cmd}{{{rendered}}}{label_tex}")
                    in_heading = None
                    heading_id = None
                else:
                    lines.append(rendered)
                    lines.append("")
            elif tok.type == "bullet_list_open":
                lines.append(r"\begin{itemize}")
            elif tok.type == "footnote_open":
                lines.append(rf"\footnotetext[{tok.meta['id'] + 1}]{{")
            elif tok.type == "footnote_close":
                lines.append("}")
            elif tok.type == "bullet_list_close":
                lines.append(r"\end{itemize}")
            elif tok.type == "ordered_list_open":
                lines.append(r"\begin{enumerate}")
            elif tok.type == "ordered_list_close":
                lines.append(r"\end{enumerate}")
            elif tok.type == "blockquote_open":
                lines.append(r"\begin{quote}")
            elif tok.type == "blockquote_close":
                lines.append(r"\end{quote}")
            elif tok.type == "list_item_open":
                lines.append(r"\item ")
            elif tok.type in ("math_block", "math_block_eqno"):
                eq_id = tok.attrGet("id") or tok.info
                if eq_id and not str(eq_id).isdigit():
                    lines.append(
                        f"\\begin{{equation}}\\label{{{eq_id}}}\n{tok.content}\n\\end{{equation}}"
                    )
                else:
                    lines.append(f"\\[\n{tok.content}\n\\]")
            elif tok.type in ("fence", "code_block"):
                lines.append(f"\\begin{{verbatim}}\n{tok.content.rstrip()}\n\\end{{verbatim}}")
            elif tok.type == "mm_visual":
                lines.append(render_other("latex", tok, env))
                lines.append("")
            elif tok.type == "eng_diagram":
                lines.append(render_engdiag("latex", tok, env))
                lines.append("")
            elif tok.type == "chess_board":
                if "chess_error" in tok.meta:
                    lines.append(f"% chess error: {tok.meta['chess_error']}")
                else:
                    flip = ", inverse" if tok.meta.get("chess_orientation") == "black" else ""
                    caption = tok.meta.get("chess_caption")
                    body = f"\\chessboard[setfen={{{tok.meta['chess_fen']}}}{flip}]"
                    lines.append(_figure_tex(body, caption or "", _target_id(tok)))
                    if tok.meta.get("chess_moves"):
                        lines.append(self._esc(tok.meta["chess_moves"]) + "\n")
            elif tok.type == "fretboard":
                if "fretboard_error" in tok.meta:
                    message = " ".join(str(tok.meta["fretboard_error"]).split())
                    lines.append(f"% fretboard error: {message}")
                else:
                    fb = tok.meta["fretboard"]
                    lines.append(_figure_tex(to_tikz(fb), fb.title or "", _target_id(tok)))

        bib: dict[str, BibEntry] = env.get("bibliography", {})
        if bib:
            lines.append(r"\begin{thebibliography}{99}")
            for key, entry in bib.items():
                authors = self._esc(entry.fields.get("author", "Unknown").replace(" and ", ", "))
                title = self._esc(entry.title())
                year = self._esc(entry.year())
                lines.append(rf"  \bibitem{{{key}}} {authors} ({year}). \textit{{{title}}}.")
            lines.append(r"\end{thebibliography}")

        lines.append(r"\end{document}")
        return "\n".join(lines) + "\n"


class TypstRenderer(TokenStreamConverter):
    """Render token stream to Typst (.typ) markup."""

    _ESCAPE = str.maketrans({c: "\\" + c for c in "\\#$*_`@<>~[]=-+/"})

    def _esc(self, text: str) -> str:
        """Escape characters that Typst markup would interpret as syntax."""
        return text.translate(self._ESCAPE)

    def _render_inline(self, children: Sequence[Token], env: MutableMapping[str, Any]) -> str:
        out: list[str] = []
        bibliography = env.get("bibliography", {})
        for child in children:
            if child.type == "text":
                out.append(self._esc(child.content))
            elif child.type == "link_open":
                href = json.dumps(child.attrGet("href") or "")
                out.append(f"#link({href})[")
            elif child.type == "link_close":
                out.append("]")
            elif child.type == "softbreak":
                out.append(" ")
            elif child.type == "hardbreak":
                out.append(" \\\n")
            elif child.type in ("em_open", "em_close"):
                out.append("_")
            elif child.type in ("strong_open", "strong_close"):
                out.append("*")
            elif child.type == "code_inline":
                out.append(f"`{child.content}`")
            elif child.type == "image":
                asset = _image_asset(child, env)
                if asset and not asset.endswith(".pdf"):
                    out.append(f"#image({json.dumps(asset)}, width: 100%)")
                else:
                    src = json.dumps(child.attrGet("src") or "")
                    out.append(f"#link({src})[{self._esc(child.content or 'Image')}]")
            elif child.type == "poem_space":
                out.append(f"#h({len(child.content) * 0.5:g}em)")
            elif child.type == "footnote_ref":
                number = child.meta["id"] + 1
                out.append(f"#link(<fn-{number}>)[#super[{number}]]")
            elif child.type in ("math_inline", "math_single"):
                typ_math = child.meta.get("typst", child.meta.get("source", child.content))
                out.append(f"${typ_math}$")
            elif child.type == "citation":
                pieces = []
                for item in child.meta.get("items", []):
                    key = item["key"]
                    label = self._esc(_extract_author_year(bibliography.get(key), key))
                    link = f"#link(<ref-{key}>)[{label}]" if key in bibliography else label
                    prefix, suffix = item.get("prefix", ""), item.get("suffix", "")
                    sep = ", " if suffix[:1].isalnum() else ""
                    pieces.append(
                        (self._esc(prefix) + " " if prefix else "")
                        + link + sep + self._esc(suffix)
                    )
                out.append("(" + "; ".join(pieces) + ")")
            elif child.type == "xref":
                target = child.meta.get("target", "")
                resolved = child.meta.get("resolved", {})
                if resolved.get("kind") == "poem":
                    display = self._esc(resolved.get("display", target))
                    out.append(f"#link(<{target}>)[{display}]")
                else:
                    out.append(f"@{target}")
        return "".join(out)

    def render(self, tokens: Sequence[Token], env: MutableMapping[str, Any]) -> str:
        lines: list[str] = []
        in_heading: int | None = None
        heading_id: str | None = None
        containers: list[Token] = []

        stream = iter(tokens)
        for tok in stream:
            kind = tok.type.removesuffix("_open").removesuffix("_close")
            if tok.type == "poem_open":
                lines.append(render_poem(
                    "typst", take_poem(tok, stream),
                    lambda children: self._render_inline(children, env), self._esc,
                ))
                lines.append("")
            elif (kind in STATEMENT_KINDS and tok.nesting == 1) or (
                tok.type == "container_figure_open"
            ):
                containers.append(tok)
                lines.append("#figure([")
            elif (kind in STATEMENT_KINDS and tok.nesting == -1) or (
                tok.type == "container_figure_close"
            ):
                opener = containers.pop()
                ident = _target_id(opener)
                tag = f" <{ident}>" if ident else ""
                if kind in STATEMENT_KINDS:
                    title = self._esc(str(opener.meta.get("title", "")))
                    numbering = '"1"' if ident else "none"
                    lines.append(
                        f'], kind: "{kind}", supplement: [{kind.capitalize()}], '
                        f'numbering: {numbering}, '
                        f'caption: figure.caption(position: top, [{title}])){tag}'
                    )
                else:
                    caption = self._esc(str(opener.meta.get("caption", "")))
                    cap = f", caption: [{caption}]" if caption else ""
                    lines.append(f"], kind: image{cap}){tag}")
                lines.append("")
            elif tok.type == "heading_open":
                in_heading = int(tok.tag[1])
                heading_id = tok.attrGet("id")
            elif tok.type == "footnote_block_open":
                lines.extend(["= Notes", ""])
            elif tok.type == "footnote_open":
                footnote_number = tok.meta["id"] + 1
                lines.append(f"#block[#super[{footnote_number}] ")
            elif tok.type == "footnote_close":
                lines.append(f"] <fn-{footnote_number}>")
            elif tok.type == "blockquote_open":
                lines.append("#quote(block: true)[")
            elif tok.type == "blockquote_close":
                while lines and lines[-1] == "":
                    lines.pop()
                lines.append("]")
                lines.append("")
            elif tok.type == "inline" and tok.children:
                rendered = self._render_inline(tok.children, env)
                if in_heading is not None:
                    prefix = "=" * in_heading
                    lbl = f" <{heading_id}>" if heading_id else ""
                    lines.append(f"{prefix} {rendered}{lbl}")
                    lines.append("")
                    in_heading = None
                    heading_id = None
                else:
                    lines.append(rendered)
                    lines.append("")
            elif tok.type in ("math_block", "math_block_eqno"):
                typ_math = tok.meta.get("typst", tok.meta.get("source", tok.content))
                ident = _target_id(tok)
                number = tok.meta.get("number")
                if number:
                    tag = f" <{ident}>" if ident else ""
                    numbering = json.dumps(f"({number})")
                    lines.append(
                        f"#math.equation(block: true, numbering: n => {numbering}, "
                        f"$ {typ_math} $){tag}"
                    )
                else:
                    lines.append(f"$ {typ_math} $")
                lines.append("")
            elif tok.type in ("fence", "code_block"):
                lang = tok.info.strip() if tok.info else ""
                lines.append(f"```{lang}\n{tok.content.rstrip()}\n```")
                lines.append("")
            elif tok.type == "mm_visual":
                lines.append(render_other("typst", tok, env))
                lines.append("")
            elif tok.type == "eng_diagram":
                lines.append(render_engdiag("typst", tok, env))
                lines.append("")
            elif tok.type == "chess_board":
                if "chess_error" in tok.meta:
                    lines.append(f"// chess error: {tok.meta['chess_error']}")
                else:
                    cap = tok.meta.get("chess_caption")
                    body = "```\n" + tok.meta["chess_ascii"] + "\n```"
                    ident = _target_id(tok)
                    if cap or ident:
                        caption = f", caption: [{self._esc(cap)}]" if cap else ""
                        tag = f" <{ident}>" if ident else ""
                        lines.append(f"#figure([{body}], kind: image{caption}){tag}")
                    else:
                        lines.append(body)
                    if tok.meta.get("chess_moves"):
                        lines.append("")
                        lines.append(self._esc(tok.meta["chess_moves"]))
                lines.append("")
            elif tok.type == "fretboard":
                if "fretboard_error" in tok.meta:
                    message = " ".join(str(tok.meta["fretboard_error"]).split())
                    lines.append(f"// fretboard error: {message}")
                    lines.append("")
                else:
                    fb = tok.meta["fretboard"]
                    fname = tok.meta["fretboard_filename"]
                    cap = f", caption: [{self._esc(fb.title)}]" if fb.title else ""
                    fig_id = tok.attrGet("id")
                    # Typst references (`@id`) need a label on the figure.
                    label = f" <{fig_id}>" if fig_id and re.fullmatch(r"[\w.:-]+", fig_id) else ""
                    lines.append(f'#figure(image("{fname}"){cap}){label}')
                    lines.append("")

        bib: dict[str, BibEntry] = env.get("bibliography", {})
        if bib:
            lines.append("= References")
            lines.append("")
            for key, entry in bib.items():
                authors = self._esc(entry.fields.get("author", "Unknown").replace(" and ", ", "))
                title = self._esc(entry.title())
                lines.append(
                    f"- [{self._esc(key)}] {authors} ({self._esc(entry.year())}). _{title}_."
                    f" <ref-{key}>"
                )

        return "\n".join(lines).strip() + "\n"
