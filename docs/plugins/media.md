# Local audio and video

`audio` and `video` fences are YAML blocks. MathMark exports their local assets
beside the HTML and enhances native media elements with bundled Video.js 10.7.0.
No media hosting service, CDN or npm installation is needed by the reader.
The existing [YouTube syntax](video.md) continues to work.

````markdown
```video {#performance}
src: media/performance.mp4
poster: media/performance.png
title: Guitar performance
caption: A local performance
text_tracks:
  - {src: media/english.vtt, kind: captions, lang: en, label: English, default: true}
```

```audio {#recording}
src: media/performance.mp3
start: 12.4
end: "0:28.5"
loop: true
```
````

See the ready-to-run [local media example](../../examples/29_local_media.md) and
the [synchronized guitar lesson](../../examples/31_synchronized_guitar.md).

## Options

| Property | Meaning |
| --- | --- |
| `src` | One relative local file. Mutually exclusive with `sources`. |
| `sources` | A list of `{src: ..., type: ...}` alternatives in preference order. `type` is optional and must match the extension if given. |
| `title`, `alt` | Accessible player/link text. Defaults to the caption, then the media kind. |
| `caption` | Figure caption; `{#id}` supports `[[#id]]` cross-references. |
| `poster` | Optional local PNG, JPEG or WebP; displayed by video players and in print fallbacks. |
| `start`, `end` | Absolute seconds, including fractions, or quoted clock times. `end` must exceed `start`. They select a playback interval without changing synchronization coordinates. |
| `loop`, `muted` | Booleans; both default to `false`. Loop repeats the selected interval. |
| `preload` | `metadata` (default), `none`, or `auto`. |
| `text_tracks` | Local WebVTT tracks: `src`, `kind`, `lang`, `label`, `default`. Kinds: `captions`, `subtitles`, `chapters`, `descriptions`. At most one track is default. |
| `engine` | `auto` / `videojs` (bundled Video.js), `native` (browser controls), or `link` (asset link only). |

Video formats: MP4, WebM, OGV. Audio formats: MP3, WAV, OGG/OGA, M4A, AAC,
FLAC, Opus. Playback still depends on the browser's codec support; the player
does not transcode media. Use `sources` for alternate encodings when needed.

The block setting wins over `--engine audio=native` / `--engine video=native`,
which wins over front matter `engines: {audio: native, video: native}`. The
default is `auto`. Playback is user-initiated; no autoplay option is exposed.

An entire standalone image reference can use the compact equivalent:

```markdown
![Performance](media/performance.mp4){as=video #performance}
![Recording](media/performance.mp3){as=audio engine=native}
```

`!include chapter.md` still inserts Markdown. Assets use `src:`; the include
processor never attempts to decode a video or score as Markdown text. Paths in
included chapters resolve beside the chapter, within the document's root.

## Export and local playback

```powershell
uv run mathmark examples/29_local_media.md -o output/29_local_media.html
uv run mathmark serve output --port 8000
```

Open [the local example](http://127.0.0.1:8000/29_local_media.html). The local
server supports HTTP byte ranges, which browsers need for reliable media seeking.
It binds to `127.0.0.1`. The server works offline; keep the exported asset files,
`css/` and `js/` beside the HTML when moving the output.

Direct `file://` pages use native media controls. Tablature embeds its score and
font data and supports direct-file playback and synchronization. Serve the folder
locally for enhanced Video.js controls and reliable external caption loading.
If Video.js fails to load on a served page,
MathMark keeps the browser's native controls and shows a status message.

HTML output contains the player and a permanent asset link. Printing hides
players and retains posters and links. LaTeX and Typst retain titles, captions,
posters and links and export their assets. Plain text lists the asset and time
interval. Markdown preserves the extension fences; its assets stay relative to
the original document. Fragments contain native elements; the embedding page
must supply the runtime to enable clipping and enhanced controls.

Assets are confined to the document directory after resolving symlinks. Network
URLs, absolute paths and escapes outside that directory are rejected. Media
files are limited to 256 MB each, posters to 8 MB and captions to 2 MB. Exported
names use content hashes, so repeated references share one asset. No arbitrary
HTML or JavaScript is accepted in the block.

The module is `mathmark.plugins.visual.media`, integrated with `visual_plugin`.
Tokens remain `mm_visual`; `visual.media_spec` carries the normalized options
and assets. `env["visual_assets"]` holds exported files; `env["mm_page"]` records
the required browser packs. `mathmark check` reports invalid options, missing
assets and invalid time intervals at the block's line.
