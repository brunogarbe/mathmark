"""Themes: one TOML file per theme in the project's ``themes/`` folder, sheets in ``themes/css``.

A theme file says everything that gives a page its look::

    title = "tufte"                      # shown by `mathmark --list-themes`
    description = "cream paper, 55% text column"
    extends = "default"                  # optional: start from another theme

    [base]                               # the page itself
    css = "tufte.css"                    # one sheet or a list, in the order they load
    mathjax_font = "pagella"             # the font MathJax draws equations with
    template = "page.html"               # the HTML page the document is put into

    [code]                               # one section per extension (all optional)
    css = "code.css"                     # layout of the extension, loaded only when a page uses it
    prism = "github"                     # colours of highlighted code
    line_numbers = false                 # number the lines of every code block
    [chess]
    css = "chess.css"
    board = "brown"                      # default board colours
    # [visual], [fretboard], [engdiag], [poetry]: css only
    [toc]                                # the table of contents sidebar
    css = "toc.css"
    position = "none"                    # right, left or none
    depth = 4                            # levels of nesting listed
    collapsed = true                     # only the branch being read is unfolded
    numbers = true                       # show section numbers
    min = 2                              # fewest headings that get one
    title = "Contents"

With ``extends`` the ``css`` lists are *added* to the parent's (parent first) and every other
value replaces the parent's. A theme that extends nothing gets the standard layout of each
extension it does not mention (the one of ``default.toml``); write ``css = []`` to switch one off.

The page template is a file in ``templates/`` with ``{{name}}`` placeholders (see
`TEMPLATE_FIELDS`); it is checked when the theme is loaded.
"""

from __future__ import annotations

import html
import re
import shutil
from collections.abc import Iterable, Mapping, MutableMapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

try:
    import tomllib
except ModuleNotFoundError:  # Python 3.10
    import tomli as tomllib

from .resources import PRISM_THEMES

DEFAULT_THEME = "default"

#: The extensions that bring their own layout, in the order their sheets load.
EXTENSIONS = ("code", "visual", "chess", "fretboard", "engdiag", "poetry", "toc")

MATHJAX_DEFAULT_FONT = "mathjax-newcm"  # MathJax's own font (New Computer Modern)

#: The MathJax 4 fonts (https://docs.mathjax.org/en/v4.1/output/fonts.html) and their sources.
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

#: The ``[chess]`` options of a theme and what each accepts: a tuple is the list of allowed
#: words, ``(low, high)`` ints a range, ``bool`` true/false. ``board`` is checked by the chess
#: plugin, which owns the board colour names. Options marked (viewer) only reach the interactive
#: board of a standalone page; the rest also shape the static board and its move list.
CHESS_OPTIONS: dict[str, Any] = {
    "size": (150, 600),  # board width in pixels
    "coordinates": bool,  # file and rank labels
    "movelist": bool,  # show the moves under or beside the board
    "layout": ("bottom", "side"),  # where the moves go: under the board, or to its right
    "moves_width": (120, 500),  # width of the move column when the layout is ``side``
    "viewer": bool,  # upgrade boards with moves to the interactive viewer
    "piece_style": (  # (viewer) the pieces
        "merida",
        "wikipedia",
        "alpha",
        "uscf",
        "case",
        "condal",
        "maya",
        "leipzig",
        "beyer",
    ),  # fmt: skip
    "notation": ("short", "long"),  # (viewer) Nf3 or Ng1-f3
    "notation_layout": ("auto", "inline", "list"),  # (viewer) auto: a list at the side, else inline
    "figurine": ("none", "alpha", "merida", "berlin", "noto", "cachess"),  # (viewer) piece glyphs
    "show_result": bool,  # (viewer) the result after the last move
    "autoplay": (100, 5000),  # (viewer) milliseconds between moves when playing
}

POSITIONS = ("right", "left", "none")

#: The ``[toc]`` options of a theme and what each accepts (same notation as `CHESS_OPTIONS`; ``str``
#: is any non-empty text). ``position = "none"`` gives pages no table of contents.
TOC_OPTIONS: dict[str, Any] = {
    "position": POSITIONS,  # which side the sidebar is on
    "depth": (1, 6),  # levels of nesting listed
    "collapsed": bool,  # only the branch being read is unfolded
    "numbers": bool,  # show the section numbers
    "min": (1, 50),  # fewest headings that get a table of contents
    "title": str,  # the heading of the sidebar
}

#: The ``{{name}}`` placeholders of a page template and what each is replaced with. ``css``,
#: ``head``, ``header``, ``bibliography`` and ``scripts`` are HTML built by MathMark; ``lang``,
#: ``title`` and ``fm.<key>`` are text from the front matter, escaped.
TEMPLATE_FIELDS: dict[str, str] = {
    "lang": "the language of the page (front matter `lang`, default en)",
    "title": "the title as plain escaped text, for <title>",
    "css": "the <style> or <link> tags of the theme, front-matter css and --css",
    "head": "resource tags, the MathJax configuration and script (needed for equations)",
    "header": "the title block (title, subtitle, authors, abstract); empty without a title",
    "toc": "the table of contents sidebar (empty when the page has none); put it in <body>",
    "content": "the rendered document",
    "bibliography": "the bibliography, when the document has citations",
    "scripts": "the scripts that run after the page (code bar, interactive chess and so on)",
    "fm.<key>": "any scalar front-matter value, escaped (empty when absent), e.g. fm.subtitle",
}
#: A template without these cannot work: no document, no MathJax, no viewers.
TEMPLATE_REQUIRED = ("content", "head", "scripts")
TEMPLATE_MAX_CHARS = 100_000
DEFAULT_TEMPLATE = "page.html"
_PLACEHOLDER = re.compile(r"\{\{\s*([^{}]*?)\s*\}\}")  # anything between braces is a placeholder
_FRONT_KEY = re.compile(r"fm\.[A-Za-z_][\w-]*")

#: What each section of a theme file may contain (``css`` is a string or a list of strings).
_SECTIONS: dict[str, frozenset[str]] = {
    "base": frozenset({"css", "mathjax_font", "template"}),
    "code": frozenset({"css", "prism", "line_numbers"}),
    "chess": frozenset({"css", "board", *CHESS_OPTIONS}),
    "toc": frozenset({"css", *TOC_OPTIONS}),
    **{name: frozenset({"css"}) for name in ("visual", "fretboard", "engdiag", "poetry")},
}
_TOP_KEYS = frozenset({"title", "description", "extends"})


class ThemeError(ValueError):
    """A theme file that cannot be used (the message names the file and the key)."""


@dataclass(frozen=True)
class Theme:
    """A loaded theme: everything the HTML output needs to look the way its file says."""

    name: str
    title: str
    description: str
    css: tuple[str, ...]  # the sheets of the page itself, in load order
    mathjax_font: str  # ``mathjax-<name>``
    prism: str  # a key of `resources.PRISM_THEMES`
    chess: Mapping[str, Any]  # defaults of chess boards: ``board`` plus the CHESS_OPTIONS
    extension_css: Mapping[str, tuple[str, ...]]  # extension -> its layout sheets
    search: tuple[Path, ...] = ()  # folders the sheets are looked up in, before the bundled ones
    files: tuple[Path, ...] = ()  # the TOML files this theme is made of, parents first
    line_numbers: bool = False  # number the lines of code blocks unless a block or document says
    template: str = DEFAULT_TEMPLATE  # the page template: a file of ``templates/``
    toc: Mapping[str, Any] = field(default_factory=dict)  # ``[toc]``: the TOC_OPTIONS

    @property
    def chess_board(self) -> str:
        """The default board colours (``board`` in ``[chess]``)."""
        return str(self.chess["board"])

    def sheets(self, used: Iterable[str] | None = None) -> list[str]:
        """The sheets of a page: the theme's own, then those of the extensions in *used*.

        With ``used=None`` every extension counts (the full set, for exporting).
        """
        wanted = set(EXTENSIONS if used is None else used)
        out = list(self.css)
        for name in EXTENSIONS:
            if name in wanted:
                out.extend(self.extension_css.get(name, ()))
        return list(dict.fromkeys(out))

    def find(self, sheet: str, base_dir: str | Path | None = None) -> Path:
        """The file of *sheet*: beside the theme file, then the bundled ones, then in *base_dir*."""
        for folder in (*self.search, bundled_css_dir()):
            candidate = folder / sheet
            if candidate.is_file():
                return candidate
        path = Path(sheet)
        if not path.is_absolute() and base_dir is not None:
            path = Path(base_dir) / path
        return path

    def find_template(self) -> Path:
        """The template file: ``templates/`` beside the theme file, then the bundled ones."""
        return _find_template(self.template, self.search)

    def page_template(self) -> str:
        """The text of the page template (already checked when the theme was loaded)."""
        return _read_template(self.find_template(), self.template)


# --- where the files are ----------------------------------------------------------------------


def theme_dir() -> Path:
    """The folder of the bundled ``*.toml`` themes (``themes/``, or ``themes_data/`` in a wheel)."""
    here = Path(__file__).resolve().parent
    for candidate in (here / "themes_data", here.parents[1] / "themes"):
        if (candidate / "default.toml").is_file():
            return candidate
    raise FileNotFoundError("the bundled theme folder (themes/default.toml) was not found")


def bundled_css_dir() -> Path:
    return theme_dir() / "css"


def bundled_template_dir() -> Path:
    return theme_dir() / "templates"


# --- page templates ---------------------------------------------------------------------------


def _find_template(name: str, search: Iterable[Path]) -> Path:
    folders = [folder / "templates" for folder in search if folder.name != "css"]
    for folder in (*folders, bundled_template_dir()):
        if (folder / name).is_file():
            return folder / name
    return bundled_template_dir() / name


def _read_template(path: Path, name: str, where: str | None = None) -> str:
    where = where or name
    try:
        if path.stat().st_size > TEMPLATE_MAX_CHARS * 4:
            raise ThemeError(f"{where}: template {name!r} is over {TEMPLATE_MAX_CHARS} chars")
        text = path.read_text(encoding="utf-8")
    except OSError:
        raise ThemeError(f"{where}: template {name!r} was not found (looked for {path})") from None
    except UnicodeDecodeError:
        raise ThemeError(f"{where}: template {name!r} is not UTF-8 text") from None
    if len(text) > TEMPLATE_MAX_CHARS:
        raise ThemeError(f"{where}: template {name!r} is over {TEMPLATE_MAX_CHARS} chars")
    return text


def _placeholder_ok(name: str) -> bool:
    return name in TEMPLATE_FIELDS or bool(_FRONT_KEY.fullmatch(name))


def check_template(text: str, where: str) -> None:
    """Raise `ThemeError` for an unknown placeholder or one of `TEMPLATE_REQUIRED` that is missing.

    *where* names the file and key in the message, e.g. ``my.toml: [base] template 'page.html'``.
    """
    used = {m.group(1) for m in _PLACEHOLDER.finditer(text)}
    for name in sorted(used):
        if not _placeholder_ok(name):
            known = ", ".join(f"{{{{{key}}}}}" for key in TEMPLATE_FIELDS)
            raise ThemeError(f"{where} uses unknown {{{{{name}}}}} (use {known})")
    missing = [name for name in TEMPLATE_REQUIRED if name not in used]
    if missing:
        listed = ", ".join(f"{{{{{name}}}}}" for name in missing)
        raise ThemeError(f"{where} needs {listed} (the page does not work without it)")


def fill_template(text: str, values: Mapping[str, str], front_matter: Mapping[str, Any]) -> str:
    """Replace every ``{{name}}`` of *text* from *values* (HTML kept as it is) in one pass.

    ``{{fm.key}}`` takes a scalar of *front_matter*, escaped; anything else gives an empty string.
    The inserted text is never searched for placeholders again, so a document that contains
    ``{{content}}`` is shown as written.
    """

    def value(match: re.Match[str]) -> str:
        name = match.group(1)
        if name in values:
            return values[name]
        scalar = front_matter.get(name.removeprefix("fm."))
        if isinstance(scalar, (str, int, float)) and not isinstance(scalar, bool):
            return html.escape(str(scalar), quote=True)
        return ""

    return _PLACEHOLDER.sub(value, text)


# --- reading a theme file ---------------------------------------------------------------------


def mathjax_font_name(value: str) -> str:
    """``stix2`` or ``mathjax-stix2`` -> ``mathjax-stix2``; ``default`` -> MathJax's own font."""
    short = value.strip().lower().removeprefix("mathjax-")
    if short in ("", "default"):
        return MATHJAX_DEFAULT_FONT
    if short not in MATHJAX_FONTS:
        raise ValueError(f"{value!r} is not default or one of {', '.join(MATHJAX_FONTS)}")
    return f"mathjax-{short}"


def _sheets(value: Any, where: str) -> tuple[str, ...]:
    if isinstance(value, str):
        return (value,)
    if isinstance(value, list) and all(isinstance(v, str) for v in value):
        return tuple(value)
    raise ThemeError(f"{where}: css must be a file name or a list of file names")


def _text(value: Any, where: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ThemeError(f"{where} must be a non-empty string")
    return value.strip()


def _read_file(path: Path) -> dict[str, Any]:
    """Parse one theme file and check its keys against the schema."""
    try:
        with path.open("rb") as handle:
            data = tomllib.load(handle)
    except tomllib.TOMLDecodeError as exc:
        raise ThemeError(f"{path.name}: {exc}") from None
    for key, value in data.items():
        if key in _TOP_KEYS:
            _text(value, f"{path.name}: {key}")
        elif key in _SECTIONS:
            if not isinstance(value, dict):
                raise ThemeError(f"{path.name}: [{key}] must be a table")
            unknown = sorted(set(value) - _SECTIONS[key])
            if unknown:
                allowed = ", ".join(sorted(_SECTIONS[key]))
                raise ThemeError(f"{path.name}: [{key}] has no key {unknown[0]!r} (use {allowed})")
        else:
            known = ", ".join(sorted((*_TOP_KEYS, *_SECTIONS)))
            raise ThemeError(f"{path.name}: unknown key or section {key!r} (use {known})")
    return data


def _chess_options(section: Mapping[str, Any], where: str) -> dict[str, Any]:
    """The checked ``board`` and CHESS_OPTIONS a ``[chess]`` section sets (nothing else)."""
    out: dict[str, Any] = {}
    if "board" in section:
        out["board"] = _text(section["board"], f"{where}: [chess] board").lower()
    out.update(_checked(section, CHESS_OPTIONS, where, "chess"))
    return out


def _toc_options(section: Mapping[str, Any], where: str) -> dict[str, Any]:
    """The checked options a ``[toc]`` section sets (nothing else)."""
    return _checked(section, TOC_OPTIONS, where, "toc")


def _checked(
    section: Mapping[str, Any], rules: Mapping[str, Any], where: str, name: str
) -> dict[str, Any]:
    """The options of *section* that are in *rules*, each checked against its rule."""
    out: dict[str, Any] = {}
    for key, rule in rules.items():
        if key not in section:
            continue
        value, label = section[key], f"{where}: [{name}] {key}"
        if rule is str:
            value = _text(value, label)
        elif rule is bool:
            if not isinstance(value, bool):
                raise ThemeError(f"{label} must be true or false")
        elif rule and isinstance(rule[0], int):
            low, high = rule
            if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
                raise ThemeError(f"{label} must be a whole number from {low} to {high}")
        else:
            value = _text(value, label).lower()
            if value not in rule:
                raise ThemeError(f"{label} {value!r} is not one of {', '.join(rule)}")
        out[key] = value
    return out


def _build(
    name: str,
    data: Mapping[str, Any],
    parent: Theme | None,
    *,
    search: tuple[Path, ...] = (),
    file: Path | None = None,
) -> Theme:
    """Merge the parsed *data* onto *parent* (or onto the default theme when there is none)."""
    where = file.name if file else name
    base = data.get("base", {})
    css = (*(parent.css if parent else ()), *_sheets(base.get("css", []), f"{where}: [base]"))

    extension_css: dict[str, tuple[str, ...]] = dict(parent.extension_css) if parent else {}
    for ext in EXTENSIONS:
        if "css" in data.get(ext, {}):
            added = _sheets(data[ext]["css"], f"{where}: [{ext}]")
            extension_css[ext] = (*extension_css.get(ext, ()), *added)

    font = prism = None
    chess = _chess_options(data.get("chess", {}), where)
    toc = _toc_options(data.get("toc", {}), where)
    if "mathjax_font" in base:
        try:
            font = mathjax_font_name(_text(base["mathjax_font"], f"{where}: [base] mathjax_font"))
        except ValueError as exc:
            raise ThemeError(f"{where}: [base] mathjax_font {exc}") from None
    if "prism" in data.get("code", {}):
        prism = _text(data["code"]["prism"], f"{where}: [code] prism").lower()
        if prism not in PRISM_THEMES:
            options = ", ".join(PRISM_THEMES)
            raise ThemeError(f"{where}: [code] prism {prism!r} is not one of {options}")
    numbers = data.get("code", {}).get("line_numbers")
    if numbers is not None and not isinstance(numbers, bool):
        raise ThemeError(f"{where}: [code] line_numbers must be true or false")
    template = None
    if "template" in base:
        template = _text(base["template"], f"{where}: [base] template")
        if Path(template).name != template or template.startswith("."):
            raise ThemeError(
                f"{where}: [base] template {template!r} must be a file name of templates/"
            )
        folders = (*search, *(parent.search if parent else ()))
        check_template(
            _read_template(_find_template(template, folders), template, f"{where}: [base]"),
            f"{where}: [base] template {template!r}",
        )

    # What the file leaves out comes from the parent, then from the standard (default) theme.
    standard = parent or (None if name == DEFAULT_THEME else _bundled(DEFAULT_THEME))
    if standard is not None:
        for ext in EXTENSIONS:
            extension_css.setdefault(ext, standard.extension_css.get(ext, ()))
    elif (
        None in (font, prism, template)
        or "board" not in chess
        or set(CHESS_OPTIONS) - set(chess)
        or set(TOC_OPTIONS) - set(toc)
    ):
        missing = (
            "mathjax_font, template, prism and, under [chess], board and every option "
            "and, under [toc], every option"
        )
        raise ThemeError(f"{where}: the default theme must set {missing}")
    base_theme = standard or Theme(name, "", "", (), font or "", prism or "", chess, {}, toc=toc)
    return Theme(
        name=name,
        title=str(data.get("title") or name),
        description=str(data.get("description") or data.get("title") or name),
        css=css,
        mathjax_font=font or base_theme.mathjax_font,
        prism=prism or base_theme.prism,
        chess={**base_theme.chess, **chess},
        extension_css=extension_css,
        search=(*search, *(parent.search if parent else ())),
        files=(*(parent.files if parent else ()), *((file,) if file else ())),
        line_numbers=base_theme.line_numbers if numbers is None else numbers,
        template=template or base_theme.template,
        toc={**base_theme.toc, **toc},
    )


_cache: dict[str, Theme] = {}


def _bundled(name: str, chain: tuple[str, ...] = ()) -> Theme:
    """A theme of the project's ``themes/`` folder, by name (loaded once)."""
    if name not in _cache:
        path = theme_dir() / f"{name}.toml"
        if not path.is_file():
            raise ThemeError(f"unknown theme {name!r}")
        _cache[name] = load_theme_file(path, chain)
    return _cache[name]


def _parent(file: Path, wanted: str, chain: tuple[str, ...]) -> Theme:
    """The theme *file* extends: a file next to it, else a bundled or registered theme."""
    wanted = wanted.removesuffix(".toml")
    if wanted in chain:
        loop = " -> ".join(chain)
        raise ThemeError(f"{file.name}: themes extend each other in a circle ({loop})")
    sibling = file.parent / f"{wanted}.toml"
    if sibling.is_file():
        if sibling.parent == theme_dir():
            return _bundled(wanted, chain)
        return load_theme_file(sibling, chain)
    if wanted in THEMES:
        return THEMES[wanted]
    try:
        return _bundled(wanted, chain)
    except ThemeError:
        raise ThemeError(f"{file.name}: extends unknown theme {wanted!r}") from None


def load_theme_file(path: str | Path, _chain: tuple[str, ...] = ()) -> Theme:
    """Load the theme file *path*; its name is the file name without ``.toml``."""
    file = Path(path).resolve()
    data = _read_file(file)
    chain = (*_chain, file.stem)
    parent = _parent(file, str(data["extends"]), chain) if "extends" in data else None
    return _build(file.stem, data, parent, search=(file.parent / "css", file.parent), file=file)


# --- the registry -----------------------------------------------------------------------------

#: The themes that can be picked by name: the bundled ones plus `register_theme` calls.
THEMES: dict[str, Theme] = {}


def register_theme(
    name: str,
    *stylesheets: str | Path,
    description: str = "",
    extends: str | None = None,
) -> Theme:
    """Add a theme made of *stylesheets* (loaded after those of *extends*, when given).

    Relative sheet names are read from the document's ``base_dir``. The theme exists for this
    Python process only; registering an existing name replaces it.
    """
    if not name or not name.replace("-", "").replace("_", "").isalnum():
        raise ValueError(f"Invalid theme name {name!r}; use letters, digits, '-' and '_'")
    parent = None
    if extends:
        parent = THEMES.get(extends)
        if parent is None:
            raise ValueError(f"Unknown theme {extends!r}; choose from {', '.join(sorted(THEMES))}")
    data = {"description": description or name, "base": {"css": [str(s) for s in stylesheets]}}
    THEMES[name] = _build(name, data, parent)
    return THEMES[name]


def list_themes() -> dict[str, str]:
    """The theme names mapped to their description, sorted by name."""
    return {name: THEMES[name].description for name in sorted(THEMES)}


def resolve_theme(
    spec: str | Path | None, base_dir: str | Path | None = None, *, allow_file: bool = False
) -> Theme:
    """The theme called *spec* (a name; with *allow_file* also the path of a ``.toml`` file).

    Paths are only accepted from the caller (command line or Python), never from a document's
    front matter, because a theme file names stylesheets that would be read and embedded.
    """
    text = str(spec or DEFAULT_THEME).strip()
    if text in THEMES:
        return THEMES[text]
    if allow_file and text.lower().endswith(".toml"):
        path = Path(text)
        if not path.is_absolute() and base_dir is not None:
            path = Path(base_dir) / path
        if path.is_file():
            return load_theme_file(path)
    raise ValueError(f"Unknown theme {text!r}; choose from {', '.join(sorted(THEMES))}")


def active(env: MutableMapping[str, Any]) -> Theme:
    """The theme of the document being rendered: the call's ``theme``, else the front matter's."""
    given = (env.get("mm_settings") or {}).get("theme")
    front = env.get("front_matter")
    spec = given or (front.get("theme") if isinstance(front, dict) else None) or DEFAULT_THEME
    key = (str(spec), bool(given))
    cached = env.get("mm_theme")
    if cached and cached[0] == key:
        return cached[1]
    theme = resolve_theme(spec, env.get("base_dir"), allow_file=bool(given))
    env["mm_theme"] = (key, theme)
    return theme


def use_extension(env: MutableMapping[str, Any], name: str) -> None:
    """Record that the page uses extension *name*, so its layout sheets are loaded."""
    env.setdefault("mm_extensions", set()).add(name)


def used_extensions(env: Mapping[str, Any]) -> set[str]:
    """The extensions whose layout the page needs."""
    used = set(env.get("mm_extensions") or ())
    page = env.get("mm_page") or {}
    if page.get("code"):
        used.add("code")
    if page.get("visual") or page.get("visual_styles"):
        used.add("visual")
    if env.get("has_poetry"):
        used.add("poetry")
    return used


# --- copying files ----------------------------------------------------------------------------


def export_theme(theme: Theme, dest_dir: str | Path) -> list[Path]:
    """Copy the theme file(s) and every sheet into *dest_dir*, a folder to start a new theme from.

    The layout mirrors ``themes/``: the ``.toml`` files in *dest_dir*, the sheets in ``css/``.
    ``--theme DIR/<name>.toml`` then uses the copy.
    """
    dest = Path(dest_dir)
    (dest / "css").mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for file in theme.files:
        shutil.copyfile(file, dest / file.name)
        written.append(dest / file.name)
    for sheet in theme.sheets():
        source = theme.find(sheet)
        if source.is_file():
            shutil.copyfile(source, dest / "css" / source.name)
            written.append(dest / "css" / source.name)
    template = theme.find_template()
    target = dest / "templates" / template.name
    if template.is_file() and not (target.exists() and template.samefile(target)):
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(template, target)
        written.append(target)
    return written


def export_page_css(
    theme: Theme,
    dest_dir: str | Path,
    used: Iterable[str],
    *,
    base_dir: str | Path | None = None,
    skip_first: bool = False,
) -> list[Path]:
    """Copy the sheets a linked page uses into *dest_dir* (the ``css/`` its links point to)."""
    dest = Path(dest_dir)
    dest.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for index, sheet in enumerate(theme.sheets(used)):
        source = theme.find(sheet, base_dir)
        if (index == 0 and skip_first) or not source.is_file():
            continue
        target = dest / source.name
        if not target.exists() or not source.samefile(target):
            shutil.copyfile(source, target)
        written.append(target)
    return written


for _name in sorted(p.stem for p in theme_dir().glob("*.toml")):
    THEMES[_name] = _bundled(_name)
