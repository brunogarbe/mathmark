"""Advanced token-morphing attribute plugin ({#id .class key=val}) for markdown-it-py."""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass

from markdown_it import MarkdownIt
from markdown_it.rules_core import StateCore
from markdown_it.token import Token

ATTR_BLOCK_RE = re.compile(r"\{([^{}]+)\}\s*$")

ATTR_PART_RE = re.compile(
    r"""
    (?:
        \#([A-Za-z_][\w\-:.]*)                      # 1: id
      | \.([A-Za-z_][\w\-:]*)                       # 2: class
      | ([A-Za-z_:][\w\-:.]*)                       # 3: key
        (?:=
            (?:
                \"([^\"]*)\"                        # 4: double quoted value
              | '([^']*)'                           # 5: single quoted value
              | ([^\s\"'=<>`]+)                     # 6: bare value
            )
        )?                                          # key-only boolean attr allowed
    )
    """,
    re.VERBOSE,
)

BLOCK_OPEN_TYPES = {
    "heading_open",
    "paragraph_open",
    "blockquote_open",
    "bullet_list_open",
    "ordered_list_open",
    "list_item_open",
    "table_open",
}

BLOCK_SINGLE_TYPES = {
    "fence",
    "code_block",
    "fretboard",
    "chess_board",
    "mm_visual",
    "eng_diagram",
    "hr",
}

BLOCK_CLOSE_TO_OPEN = {
    "blockquote_close": "blockquote_open",
    "bullet_list_close": "bullet_list_open",
    "ordered_list_close": "ordered_list_open",
    "table_close": "table_open",
}

INLINE_ATTR_CLOSE_TYPES = {
    "link_close",
    "em_close",
    "strong_close",
    "s_close",
}

URL_ATTRS = {"href", "src", "action", "formaction", "xlink:href", "data", "poster", "srcset"}
_UNSAFE_URL_RE = re.compile(r"^(?:javascript|vbscript|data):", re.IGNORECASE)


def is_safe_attr(name: str, value: str) -> bool:
    """Return False for event handlers (`on*`) and script-bearing URL attributes."""
    lowered = name.lower()
    if lowered.startswith("on"):
        return False
    if lowered in URL_ATTRS:
        compact = "".join(ch for ch in value if not ch.isspace() and ord(ch) >= 32)
        return not _UNSAFE_URL_RE.match(compact)
    return True


def sanitize_token_attrs(tokens: Sequence[Token]) -> None:
    """Remove unsafe attributes from *tokens* and their inline children, in place."""
    for token in tokens:
        if token.attrs:
            token.attrs = {k: v for k, v in token.attrs.items() if is_safe_attr(k, str(v))}
        if token.children:
            sanitize_token_attrs(token.children)


FENCE_INFO_ATTR_RE = re.compile(r"^(?P<lang>[^\s{]+)?(?:\s+(?P<rest>.*?))?\s*$")


@dataclass
class ParsedAttrs:
    """Container for parsed HTML attributes."""

    attrs: dict[str, str]


def parse_attrs(attr_text: str) -> ParsedAttrs:
    """Parse `#id .a .b key=value other="hello" disabled` into a dictionary."""
    attrs: dict[str, str] = {}
    classes: list[str] = []

    pos = 0
    length = len(attr_text)

    while pos < length:
        while pos < length and attr_text[pos].isspace():
            pos += 1
        if pos >= length:
            break

        match = ATTR_PART_RE.match(attr_text, pos)
        if not match:
            raise ValueError(f"Invalid attribute syntax near: {attr_text[pos:]!r}")

        attr_id, attr_class, key, v1, v2, v3 = match.groups()

        if attr_id:
            attrs["id"] = attr_id
        elif attr_class:
            if "class" not in attrs:
                attrs["class"] = ""
            classes.append(attr_class)
        else:
            value = v1 if v1 is not None else v2 if v2 is not None else v3
            attrs[key] = "" if value is None else value

        pos = match.end()

    if classes:
        existing = attrs.get("class", "").strip()
        attrs["class"] = f"{existing} {' '.join(classes)}".strip()

    return ParsedAttrs(attrs)


def extract_trailing_attr_block(text: str) -> tuple[str, ParsedAttrs | None]:
    """Strip a trailing `{...}` attribute block from *text*."""
    match = ATTR_BLOCK_RE.search(text)
    if not match:
        return text, None

    raw = match.group(1)
    try:
        parsed = parse_attrs(raw)
    except ValueError:
        return text, None
    cleaned = text[: match.start()].rstrip()
    return cleaned, parsed


def attr_join(token: Token, name: str, value: str) -> None:
    """Join class values, overwrite everything else."""
    if name == "class":
        token.attrJoin("class", value)
    else:
        token.attrSet(name, value)


def apply_attrs(token: Token, attrs: dict[str, str]) -> None:
    """Apply a dictionary of attributes onto *token*."""
    for key, value in attrs.items():
        attr_join(token, key, value)


def previous_opening_block_token(tokens: Sequence[Token], index: int) -> Token | None:
    """Find the closest preceding opening block token."""
    for i in range(index - 1, -1, -1):
        tok = tokens[i]
        if tok.type in BLOCK_OPEN_TYPES:
            return tok
    return None


def strip_final_empty_text_child(children: list[Token]) -> None:
    """Remove empty trailing text children created after stripping attrs."""
    while children and children[-1].type == "text" and children[-1].content == "":
        children.pop()


def rebuild_inline_content(token: Token) -> None:
    """Keep `token.content` in sync with its children."""
    if not token.children:
        return
    token.content = "".join(child.content or "" for child in token.children)


def find_matching_open(children: Sequence[Token], close_index: int) -> int | None:
    """Given an inline close token index, find its matching open token index."""
    close_type = children[close_index].type
    if not close_type.endswith("_close"):
        return None

    open_type = close_type[:-6] + "_open"
    level = 0

    for i in range(close_index, -1, -1):
        tok = children[i]
        if tok.type == close_type:
            level += 1
        elif tok.type == open_type:
            level -= 1
            if level == 0:
                return i
    return None


def _find_matching_block_open(tokens: Sequence[Token], close_index: int) -> int | None:
    """Find the matching block `*_open` token for `tokens[close_index]`."""
    close_type = tokens[close_index].type
    open_type = BLOCK_CLOSE_TO_OPEN.get(close_type)
    if not open_type:
        return None

    depth = 0
    for j in range(close_index, -1, -1):
        if tokens[j].type == close_type:
            depth += 1
        elif tokens[j].type == open_type:
            depth -= 1
            if depth == 0:
                return j
    return None


def process_inline_trailing_attrs(inline_token: Token) -> None:
    """Attach trailing `{...}` attributes to inline tokens (links, images, code, em, strong)."""
    children = inline_token.children
    if not children:
        return

    for i, tok in enumerate(children):
        if tok.type in {"image", "code_inline"}:
            target = tok
        elif tok.type in INLINE_ATTR_CLOSE_TYPES:
            opening = find_matching_open(children, i)
            if opening is None:
                continue
            target = children[opening]
        else:
            continue
        if i + 1 >= len(children) or children[i + 1].type != "text":
            continue
        # Only adjacent attributes belong to the inline element. A separating
        # space leaves trailing attributes available for the enclosing block.
        following = children[i + 1]
        match = re.match(r"\{([^{}]+)\}", following.content)
        if not match:
            continue
        try:
            parsed = parse_attrs(match.group(1))
        except ValueError:
            continue
        apply_attrs(target, parsed.attrs)
        following.content = following.content[match.end() :]
        # Keep the source text (markers, code spans) in `content`; drop only the attribute block.
        inline_token.content = inline_token.content.replace(match.group(0), "", 1)
    strip_final_empty_text_child(children)


def process_block_trailing_attrs(tokens: Sequence[Token], inline_index: int) -> None:
    """Attach trailing `{...}` attributes on block text to its opening block token."""
    inline_token = tokens[inline_index]
    if inline_token.meta.get("poem_role"):
        return  # Verse text must not attach attributes to an earlier prose paragraph.
    children = inline_token.children
    if not children:
        return

    last = children[-1]
    if last.type != "text":
        return

    cleaned, parsed = extract_trailing_attr_block(last.content)
    if parsed is None:
        return
    if cleaned == "" and not (len(children) > 1 and last.content[:1].isspace()):
        return

    target = previous_opening_block_token(tokens, inline_index)
    if target is None:
        return

    last.content = cleaned
    strip_final_empty_text_child(children)
    stripped_source, _ = extract_trailing_attr_block(inline_token.content)
    inline_token.content = stripped_source
    apply_attrs(target, parsed.attrs)


def process_fence_attributes(tokens: Sequence[Token]) -> None:
    """Attach `{...}` attributes from fenced code block info strings."""
    for token in tokens:
        if token.type not in {"fence", "code_block"}:
            continue

        info = (token.info or "").strip()
        if not info:
            continue

        match = FENCE_INFO_ATTR_RE.match(info)
        if not match:
            continue

        lang = (match.group("lang") or "").strip()
        rest = (match.group("rest") or "").strip()

        if lang.startswith("{") and not rest:
            rest = lang
            lang = ""

        if not rest:
            continue

        cleaned, parsed = extract_trailing_attr_block(rest)
        if parsed is None or cleaned != "":
            continue

        token.info = lang
        apply_attrs(token, parsed.attrs)


def process_attrs_only_paragraphs(tokens: list[Token]) -> None:
    """Allow an attrs-only paragraph `{.cls #id}` to annotate the immediately preceding block."""
    i = 0
    while i < len(tokens) - 2:
        if not (
            tokens[i].type == "paragraph_open"
            and tokens[i + 1].type == "inline"
            and tokens[i + 2].type == "paragraph_close"
        ):
            i += 1
            continue

        inline = tokens[i + 1]
        text = inline.content.strip()
        cleaned, parsed = extract_trailing_attr_block(text)
        if parsed is None or cleaned != "":
            i += 1
            continue

        target_index: int | None = None
        if i > 0:
            prev_tok = tokens[i - 1]
            if prev_tok.type in BLOCK_CLOSE_TO_OPEN:
                target_index = _find_matching_block_open(tokens, i - 1)
            elif prev_tok.type in BLOCK_SINGLE_TYPES:
                target_index = i - 1
            else:
                for j in range(i - 1, -1, -1):
                    if tokens[j].type in BLOCK_SINGLE_TYPES or tokens[j].type in BLOCK_OPEN_TYPES:
                        target_index = j
                        break

        if target_index is None:
            i += 1
            continue

        apply_attrs(tokens[target_index], parsed.attrs)
        del tokens[i : i + 3]


def advanced_attrs_plugin(md: MarkdownIt, *, allow_unsafe: bool = False) -> None:
    """Register the advanced attributes plugin (`{#id .class key=val}`) on *md*.

    Event-handler attributes (`onclick=...`) and `javascript:`/`vbscript:`/`data:` URLs in
    `href`/`src`-like attributes are dropped unless *allow_unsafe* is True.
    """

    def _attrs_core_rule(state: StateCore) -> None:
        tokens = state.tokens

        # Pass 1: inline + block trailing attrs
        for i, token in enumerate(tokens):
            if token.type != "inline":
                continue
            process_inline_trailing_attrs(token)
            process_block_trailing_attrs(tokens, i)

        # Pass 2: code fence info-string attrs
        process_fence_attributes(tokens)

        # Pass 3: attrs-only paragraphs after tables, blockquotes, lists, hr, etc.
        process_attrs_only_paragraphs(tokens)

        if not allow_unsafe:
            sanitize_token_attrs(tokens)

    md.core.ruler.after("inline", "advanced_attrs_plugin", _attrs_core_rule)
