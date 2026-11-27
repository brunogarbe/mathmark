---
title: "Poetry: lines, stanzas and attribution"
subtitle: "Original example poems with preserved whitespace and bibliography citations"
lang: en
---

# A cited poem

The following poem, author and publication details are invented for this example.
The author credit comes from the bibliography entry, even though that entry is
declared later in the document. A blank line starts a new stanza; leading spaces
indent a verse line. The two spaces between “Rain” and “taps” are intentional.

::: poem #window title="At the Window" cite="[@vale2026, p. 12]"
Rain  taps the window.
  The room *keeps* its reply.
A small, **unhurried** light
    stays with the evening.

Outside, the branches gather
  what the daylight leaves.
:::

Refer to [[#window]] by its title. A critical discussion can cite a passage as
[@vale2026, ll. 1–4] or [@vale2026, stanza 2].

# An author credit without a bibliography

The author field provides a direct credit. Markdown block markers are ordinary
text inside the poem, so `#` and `-` do not start headings or lists.

::: poem #marks title="Marks on Paper" author="MathMark contributors"
# is a gate in a paper fence,
  - is a road that has no end.
I leave a [small opening](https://example.org/)
  where another voice may enter.
:::

# A long verse line

Reduce the browser window to see the first line wrap. Its continuation is
indented automatically; the intentional indentation of the second line remains
separate. Wrapping does not create extra verse lines or stanzas.

::: poem title="One Long Breath" author="MathMark contributors"
We carry the morning through the station, past the quiet clocks and shuttered rooms, until the city finds a place to set its light.
  Then we wait.
:::

# An explicit poet and a collection citation

An anthology's bibliographic author need not be the poet. Supply `author` to
control the displayed credit while `cite` identifies the source edition.

::: poem title="A Borrowed Page" author="Mara Vale" cite="[from @collection2026, pp. 12–13]"
Someone has left a corner turned,
  a little roof above the rain.
:::

For larger projects, store a complete poem block in its own Markdown file and
use `!include poems/window.md` from the main document. The include command and
external `bibliography: refs.bib` work without poetry-specific alternatives.

::: bibtex
@incollection{vale2026,
  author = {Vale, Mara},
  title = {At the Window},
  booktitle = {Small Weather},
  publisher = {Example Press},
  year = {2026},
  pages = {12--13}
}
@book{collection2026,
  author = {North, Rowan},
  title = {An Example Anthology},
  publisher = {Example Press},
  year = {2026}
}
:::
