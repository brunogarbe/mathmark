"""Code blocks: Prism.js highlighting plus Copy and Download buttons.

````markdown
```python {.numberLines startFrom=10 hl=3,5-7 title="solver.py"}
print("hello")
```
````

* ``.numberLines`` (also ``numbers=true``) shows line numbers; ``startFrom`` sets the first number.
* ``hl=3,5-7`` highlights lines (numbered from 1 in the block, as Prism's line-highlight plugin).
* ``title`` is shown in the bar and used as the download file name when it looks like one.
* ``highlighter=none`` keeps one block uncoloured. The document-wide choice is the front-matter key
  ``highlighter: prism | none`` (or ``--highlighter``), and the colours ``highlight_theme``.

Only HTML changes: LaTeX, Typst and Markdown keep their plain code blocks. The page needs no
internet connection; Prism and its language files ship with MathMark.
"""

from __future__ import annotations

import html
import re
from collections.abc import MutableMapping, Sequence
from typing import Any

from markdown_it import MarkdownIt
from markdown_it.token import Token

from ... import settings, themes
from ...resources import prism_language, use_code

_TRUE = {"", "true", "yes", "on", "1"}
_CONSUMED = {"startfrom", "start", "hl", "lines", "title", "numbers", "highlighter", "filename"}
_LINES_RE = re.compile(r"^\d+(-\d+)?(,\s*\d+(-\d+)?)*$")
_SAFE_LANG = re.compile(r"^[A-Za-z0-9_+#.\-]{1,32}$")
_FILE_RE = re.compile(r"^[\w][\w .\-]*\.[A-Za-z0-9]{1,8}$")


def _attr(token: Token, name: str) -> str | None:
    for key, value in token.attrs.items():
        if key.lower() == name:
            return str(value)
    return None


def render_code_block(
    self: Any,
    tokens: Sequence[Token],
    idx: int,
    options: Any,
    env: MutableMapping[str, Any],
) -> str:
    """HTML for one ``fence`` token (the renderer rule the plugin installs)."""
    tok = tokens[idx]
    line = tok.map[0] + 1 if tok.map else None
    words = tok.info.strip().split()
    word = words[0] if words else ""
    canonical = prism_language(word)
    chosen = settings.highlighter(env, _attr(tok, "highlighter"), line)
    theme = settings.highlight_theme(env)
    classes = set(str(tok.attrs.get("class", "")).split())
    numbers_attr = _attr(tok, "numbers")
    if numbers_attr is not None:  # ``numbers=true`` or ``numbers=false`` on the block decides
        numbers = numbers_attr.lower() in _TRUE
    elif classes & {"numberLines", "number-lines", "line-numbers"}:
        numbers = True
    else:  # the document (front matter), else the theme's ``line_numbers``
        numbers = settings.flag(env, "code_line_numbers", themes.active(env).line_numbers)
    start = _attr(tok, "startfrom") or _attr(tok, "start")
    if start is not None and not re.fullmatch(r"\d{1,6}", start.strip()):
        settings.warn(env, "code", f"startFrom must be a number, got {start!r}", line)
        start = None
    marked = _attr(tok, "hl") or _attr(tok, "lines")
    if marked is not None and not _LINES_RE.match(marked.replace(" ", "")):
        settings.warn(env, "code", f"hl must look like 3,5-7, got {marked!r}", line)
        marked = None
    title = (_attr(tok, "title") or "").strip()
    filename = _attr(tok, "filename") or (title if _FILE_RE.match(title) else "")

    use_code(
        env,
        canonical,
        highlighter=chosen,
        theme=theme,
        numbers=numbers and chosen == "prism",
        highlight_lines=bool(marked) and chosen == "prism",
    )

    lang_class = ""
    if chosen == "prism" and canonical:
        lang_class = f' class="language-{canonical}"'
    elif word and _SAFE_LANG.match(word):
        lang_class = f' class="language-{html.escape(word.lower())}"'
    # The language class goes on <pre> as well (Prism adds it anyway) so the theme's colours apply
    # before, or without, the script: its light text must never land on a light page.
    pre_classes = [f"language-{canonical}"] if chosen == "prism" and canonical else []
    if numbers and chosen == "prism":
        pre_classes.append("line-numbers")
    pre_attrs = f' class="{" ".join(pre_classes)}"' if pre_classes else ""
    if start and numbers:
        pre_attrs += f' data-start="{int(start)}"'
    if marked and chosen == "prism":
        pre_attrs += f' data-line="{html.escape(marked.replace(" ", ""), quote=True)}"'
    if filename:
        pre_attrs += f' data-filename="{html.escape(filename, quote=True)}"'

    wrapper = Token("div", "div", 0)
    for key, value in tok.attrs.items():
        if key.lower() in _CONSUMED:
            continue
        if key == "class":
            value = " ".join(
                c
                for c in str(value).split()
                if c not in {"numberLines", "number-lines", "line-numbers"}
            )
            if not value:
                continue
        wrapper.attrs[key] = value
    wrapper.attrJoin("class", "mm-code-block")
    label = word or "text"
    bar = ['<div class="mm-code-bar">']
    if title:
        bar.append(f'<span class="mm-code-title">{html.escape(title)}</span>')
    bar.append(f'<span class="mm-code-lang">{html.escape(label)}</span>')
    bar.append(
        '<span class="mm-code-actions" hidden>'
        '<button type="button" class="mm-code-btn" data-mm-action="copy" '
        'aria-label="Copy code">Copy</button>'
        '<button type="button" class="mm-code-btn" data-mm-action="download" '
        'aria-label="Download code">Download</button></span></div>'
    )
    data_lang = html.escape(canonical or word, quote=True)
    return (
        f'<div{self.renderAttrs(wrapper)} data-lang="{data_lang}">{"".join(bar)}'
        f"<pre{pre_attrs}><code{lang_class}>{html.escape(tok.content)}</code></pre></div>\n"
    )


def code_plugin(md: MarkdownIt) -> None:
    """Render fenced code as highlighted blocks with Copy and Download buttons (HTML only)."""
    md.add_render_rule("fence", render_code_block, fmt="html")
