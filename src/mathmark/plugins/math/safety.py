r"""Neutralise LaTeX control sequences that are unsafe in untrusted documents.

Math is passed to MathJax (HTML) or to a LaTeX compiler as written, so a document author could
reach commands that are not math at all:

* ``\href``, ``\url``, ``\mmlToken`` ... create links, so ``\href{javascript:...}{x}`` runs a script
  when the reader clicks the rendered formula;
* ``\class``, ``\style``, ``\cssId``, ``\bbox`` set class names and CSS (page overlays, tracking
  requests through ``url(...)``);
* ``\require`` loads MathJax extensions;
* ``\input``, ``\write``, ``\openout``, ``\catcode``, ``\csname`` ... read and write files or build
  arbitrary control sequences when the LaTeX output is compiled.

`neutralize_latex` replaces those names with literal text, so the formula still renders (showing the
command) and nothing is executed. It is applied to every math expression unless the parser was
created with ``allow_html=True`` (trusted input).
"""

from __future__ import annotations

import re

__all__ = ["UNSAFE_COMMANDS", "neutralize_latex"]

UNSAFE_COMMANDS = frozenset(
    """
    href url class style cssId require mmlToken bbox
    input include includeonly InputIfFileExists openin openout read readline write immediate
    closein closeout newread newwrite special catcode makeatletter csname endcsname expandafter
    noexpand string detokenize scantokens uppercase lowercase
    usepackage RequirePackage documentclass includegraphics lstinputlisting verbatiminput
    directlua luaexec pdfliteral pdfshellescape ShellEscape
    """.split()
)

# A backslash followed by a control word, or by any other single character. Consuming the escaped
# character in the same match keeps ``\\href`` (a line break followed by the word) intact.
_CONTROL = re.compile(r"\\(?:([A-Za-z]+)|.)", re.DOTALL)


def neutralize_latex(latex: str) -> tuple[str, list[str]]:
    r"""Replace unsafe control words in *latex* by literal text; return the text and the names."""
    blocked: list[str] = []

    def replace(match: re.Match[str]) -> str:
        name = match.group(1)
        if name in UNSAFE_COMMANDS:
            blocked.append(name)
            return "\\text{$\\backslash$" + name + "}"
        return match.group(0)

    return _CONTROL.sub(replace, latex), list(dict.fromkeys(blocked))
