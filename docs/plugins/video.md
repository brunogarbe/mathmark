# `video` fence

For local MP4/WebM/OGV files, use `src:` and the [local media options](media.md).
The YouTube forms documented below retain their existing behavior. A block must
choose either local `src:`/`sources:` or YouTube `url:`/`id:`.

A YouTube video in a document. It is part of `visual_plugin` (`mathmark.plugins.visual`, code in
`video.py`). Example: [`examples/12_video.md`](../../examples/12_video.md).

````markdown
```video {#fig-essence}
url: https://www.youtube.com/watch?v=WUvTyaaNkzM
title: The essence of calculus, chapter 1 (3Blue1Brown)
start: 1:30
caption: "The essence of calculus, chapter 1, by 3Blue1Brown"
```
````

The block is YAML; a single line with just the address also works (`url` only).

| Property | Meaning |
| --- | --- |
| `url` | A YouTube address: `youtube.com/watch?v=ID`, `youtu.be/ID`, `/embed/ID`, `/shorts/ID` or `/live/ID`. A `t=` time in the address becomes the start. |
| `id` | The 11-character video id, instead of `url`. |
| `start`, `end` | Where to start and stop: seconds (`90`), `1m30s` or `1:30` (under 24 h). `end` must be later than `start`. |
| `caption` | Figure caption; numbered and usable as `[[#fig-essence]]` like any figure. |
| `title`, `alt` | Text for the frame title (screen readers) and the link. Default: the title, then the caption. |
| `engine` | `iframe` (default) or `link`. |

## Output

- **HTML:** a 16:9 `iframe` on `www.youtube-nocookie.com` (no cookies until the visitor plays the video),
  `loading="lazy"`, plus a "Watch on YouTube" link under the caption. Printing hides the frame and shows the
  title and link instead. With `engine: link` the page has only the link and never contacts YouTube.
- **LaTeX:** a figure with a `\href` to the video, the address (`\url`) and the time span. **Typst:** a figure
  with a `#link`. **Plain text:** `[video: caption]`, the address and `Plays 1:30 to 2:30`. **Markdown:** the
  fence is kept.

The page never contains a copy of the video, so playing it needs an internet connection and a network that
allows YouTube.

## Choosing the engine

In order: `engine:` in the block, `--engine video=link` (or `engines={"video": "link"}` in Python), then
`engines: {video: link}` in the front matter, then `iframe`. `link`, `static`, `none` and `off` all mean the
link only.

## Safety

Only YouTube hosts are accepted, the id must be exactly 11 letters, digits, `-` or `_`, and times are plain
numbers, so a document from someone else cannot point the frame at another site or add markup. Addresses with
credentials or ports, playlists and other hosts are errors: the page shows the message in place of the video
and `mathmark check` reports it with the line of the block.
