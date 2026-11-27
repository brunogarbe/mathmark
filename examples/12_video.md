---
title: "Watch, Then Derive"
subtitle: "A YouTube video inside a MathMark document"
lang: en
abstract: >
  Embed a video with the native `video` fence, start it at a chosen time, keep a
  plain link for print and other formats, and tie it to a short derivation.
---

# Why embed a video

A good explanation sometimes moves, and a document can still carry the written
argument beside it. The `video` fence names one YouTube video; MathMark checks the
address, builds a privacy-enhanced embed and keeps a link for everything that
cannot play it.

```video {#fig-essence}
url: https://www.youtube.com/watch?v=WUvTyaaNkzM
title: The essence of calculus, chapter 1 (3Blue1Brown)
caption: "The essence of calculus, chapter 1, by 3Blue1Brown"
```

Play [[#fig-essence]] in the page. The frame loads lazily and uses the
`youtube-nocookie.com` host, so YouTube sets no cookies until you press play. In
the printed page, in LaTeX, Typst and plain text, the figure becomes the title and
the address of the video instead.

# The idea, in one line of mathematics

The video begins with the area of a circle: cut the disk into thin rings. A ring at
radius $\rho$ and thickness $d\rho$ is almost a rectangle of length $2\pi\rho$, so

$$ A(r) = \int_0^r 2\pi\rho \, d\rho = \pi r^2 $$ {#eq-area}

and differentiating [[#eq-area]] returns the ring: $\dfrac{dA}{dr} = 2\pi r$, the
circumference. That round trip between accumulating and rate of change is the
fundamental theorem of calculus, which the series develops. The lesson page is at
[3blue1brown.com](https://www.3blue1brown.com/lessons/essence-of-calculus/).

**Check yourself:** use the same rings for a sphere of radius $R$ (thin shells of
area $4\pi\rho^2$) and recover its volume before you look it up.

# Start and stop at chosen times

`start` and `end` accept seconds, `1m30s` or `1:30`. The block below starts the same
video at 1:30 and stops at 2:30; the caption says so, because the frame does not.

```video {#fig-clip}
url: https://www.youtube.com/watch?v=WUvTyaaNkzM
start: 1:30
end: 2:30
caption: "The same video, from 1:30 to 2:30"
```

A pasted address that already carries a time (`...&t=90s`) starts there without
writing `start`.

# A link instead of a frame

Set `engine: link` when the page must not contact YouTube at all, for example in an
offline course pack or an archive. The figure is then a plain link to the video.

```video {#fig-link}
url: https://youtu.be/WUvTyaaNkzM
engine: link
caption: "The same video as a link only (no connection to YouTube until you click)"
```

The same choice can be made for a whole document with
`engines: {video: link}` in the front matter, or with
`mathmark --engine video=link` on the command line.

# What is accepted

- YouTube only: `youtube.com/watch?v=...`, `youtu.be/...`, `/embed/...`, `/shorts/...`
  and `/live/...` addresses, or a bare 11-character `id:`.
- Other hosts, playlists, credentials in the address or an invalid time are reported
  by `mathmark check` with the line of the block, and the page shows the message.

Render and validate:

```bash
uv run mathmark examples/12_video.md -o output/12_video.html
uv run mathmark check --strict examples/12_video.md
```

An internet connection is needed to play the video: the page holds only the address,
never a copy of the video.
