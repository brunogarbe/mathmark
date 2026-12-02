---
title: "Poetry: lines, stanzas and attribution"
subtitle: "Original and published poems with preserved whitespace and attribution"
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

# Published poems in their original languages

Shakespeare and Goethe appear in full. The remaining selections are brief
excerpts from copyrighted works, with links to their sources. Excerpt labels
are editorial; they are not part of the original titles.

## William Shakespeare: Sonnet 18

::: poem #shakespeare-sonnet-18 title="Sonnet 18" author="William Shakespeare"
Shall I compare thee to a summer's day?
Thou art more lovely and more temperate:
Rough winds do shake the darling buds of May,
And summer's lease hath all too short a date;
Sometime too hot the eye of heaven shines,
And often is his gold complexion dimm'd;
And every fair from fair sometime declines,
By chance or nature's changing course untrimm'd;
But thy eternal summer shall not fade,
Nor lose possession of that fair thou ow'st;
Nor shall death brag thou wander'st in his shade,
When in eternal lines to time thou grow'st:
  So long as men can breathe or eyes can see,
  So long lives this, and this gives life to thee.
:::

Source: [Sonnet 18, University of Toronto Libraries](https://rpo.library.utoronto.ca/content/shakespeares-sonnets-shall-i-compare-thee-summers-day).

## Johann Wolfgang von Goethe: Ein gleiches

Also known as “Wandrers Nachtlied II”; the spelling follows the 1827 edition.

::: poem #goethe-nachtlied title="Ein gleiches" author="Johann Wolfgang von Goethe"
Ueber allen Gipfeln
Ist Ruh’,
In allen Wipfeln
Spürest du
Kaum einen Hauch;
Die Vögelein schweigen im Walde.
Warte nur, balde
Ruhest du auch.
:::

Source: [Ein Gleiches, Wikisource](https://de.wikisource.org/wiki/Ein_Gleiches).

## Pablo Neruda: Poema 20

::: poem #neruda-poema-20 title="Poema 20 (excerpt)" author="Pablo Neruda"
Puedo escribir los versos más tristes esta noche.
:::

Source: [Poema 20, Portal Pablo Neruda](https://pabloneruda.com/poemas/poema-20/).

## Pablo Neruda: Soneto XVII

This excerpt stops within the opening line.

::: poem #neruda-soneto-17 title="Soneto XVII (excerpt)" author="Pablo Neruda"
No te amo como si fueras rosa de sal,
:::

Source: [Soneto XVII, Portal Pablo Neruda](https://pabloneruda.com/poemas/soneto-xvii/).

## Vinicius de Moraes: Soneto de fidelidade

::: poem #vinicius-fidelidade title="Soneto de fidelidade (excerpt)" author="Vinicius de Moraes"
De tudo, ao meu amor serei atento
:::

Source: [Soneto de fidelidade, Vinicius de Moraes](https://www.viniciusdemoraes.com.br/poesia/texto/106/soneto-de-fidelidade).

## Manuel Bandeira: Poética

::: poem #bandeira-poetica title="Poética (excerpt)" author="Manuel Bandeira"
Estou farto do lirismo comedido
:::

Source: [Poética, Estúdio Raposa](https://www.estudioraposa.com/2014/09/30/manuel-bandeira-poetica/).

## Carlos Drummond de Andrade: No meio do caminho

::: poem #drummond-caminho title="No meio do caminho (excerpt)" author="Carlos Drummond de Andrade"
No meio do caminho tinha uma pedra
:::

Source: [Há 90 anos no caminho do poeta, Instituto Moreira Salles](https://ims.com.br/por-dentro-acervo/ha-90-anos-no-caminho-poeta/).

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
