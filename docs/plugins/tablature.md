# Guitar tablature with alphaTab

MathMark bundles `@coderline/alphatab` 1.9.0 for interactive score and tablature
rendering. Use `tab` for external files and `alphatex` for literal notation.
See [the tablature example](../../examples/30_tablature.md) and
[the synchronized lesson](../../examples/31_synchronized_guitar.md).

````markdown
```tab {#riff}
src: scores/riff.gp
tracks: [1]
notation: score-tab
layout: page
playback: synth
caption: A guitar riff
```

```alphatex {#exercise notation=tab playback=off caption="Quarter notes"}
\title "Exercise"
\tempo 120
.
:4 0.6 3.6 5.6 3.6
```
````

The alphaTex body passes unchanged to alphaTab. MathMark options belong to the
fence attributes, not to a YAML header inside the notation. Native alphaTex
features, including `\sync`, remain available. The [alphaTex reference](https://alphatab.net/docs/alphatex/introduction/)
describes its notation.

## Files and options

Supported score files: Guitar Pro 3–5 (`.gp3`, `.gp4`, `.gp5`), Guitar Pro 6
(`.gpx`), Guitar Pro 7/8 (`.gp`), and alphaTex (`.atex`, `.alphatex`). Guitar Pro
imports use alphaTab's supported subset of the format; they do not reproduce
every Guitar Pro engraving or sound-engine feature. [Import documentation](https://alphatab.net/docs/introduction)

| Property | Meaning |
| --- | --- |
| `src` | Relative score file for a `tab` block. Inline `alphatex` cannot also have `src`. |
| `tracks` | One-based displayed track numbers; omitted means all tracks. A fence attribute can use `tracks=1,2`. This controls displayed notation, not muting the other instruments. |
| `notation` | `tab`, `score`, or `score-tab` (default). |
| `layout` | `page` (default) or `horizontal`. |
| `playback` | `synth` (default), `off`, `backing`, or `media`. All playback is user-initiated. |
| `media` | For `playback: media`, the quoted ID of a local audio/video figure, e.g. `"#performance"`. Forward references work. |
| `sync` | Optional explicit timing anchors or a YAML sidecar, described below. Replaces imported anchors when supplied. |
| `title`, `alt`, `caption` | Accessible text and figure caption. `{#id}` enables cross-references. |
| `poster` | Optional PNG/JPEG/WebP score image for static and non-browser output. |
| `engine` | `auto` / `alphatab`, or `static` / `none` / `off` to retain the fallback without loading alphaTab. |

The compact form is `![Riff](scores/riff.gp){as=tab #riff notation=tab}`.
`--engine tab=static` or front matter `engines: {tab: static}` chooses the
fallback globally; block options take precedence.

HTML provides play/pause, stop, playback speed, loop-selection and displayed
track controls in one bar above the score: a **Play** button (it becomes **Pause** and
turns solid while playing), icon buttons for Stop and Loop selection (the loop button
stays highlighted while on; every icon also has a text name for screen readers and a
tooltip), then the speed menu. A **Track** menu appears at the right end only when the
score has more than one track. The bar follows the page's `--mm-*` colours (light and dark),
wraps on narrow screens, and is hidden when printing. Drag on the score to select a range,
then toggle Loop selection. The bar's styles are in `themes/css/visual.css`
(`.mm-score-toolbar`).
The SoundFont supplies synthesized audio. `backing` uses embedded Guitar Pro 8
backing audio and imported synchronization. A file must actually contain that
audio; importing any GP8 file does not guarantee a backing track. alphaTab plays
either synthesized audio or the backing track; it does not mix the two.
[Backing-track documentation](https://docs.alphatab.net/docs/features/play-sync/backing-track-audio)

## Synchronize with audio or video

Define a [local media block](media.md), then reference it from the score:

````markdown
```tab
src: scores/performance.gp
playback: media
media: "#performance"
sync:
  points:
    - {bar: 1, time: 1.0}
    - {bar: 2, time: 3.0}
    - {bar: 3, time: 5.0}
    - {bar: 4, time: 7.0}
    - {bar: 4, position: 1, time: 9.0}
```
````

`bar` and `pass` are one-based; `pass` defaults to one and distinguishes repeated
occurrences. `position` is the fraction through the measure, from zero (default)
to one. `time` is absolute seconds in the original recording, including any
lead-in. Times must increase in performance order; each score position may occur
only once per pass. Include anchors at the beginning and end of the played music
and at tempo changes, adding more when the performance drifts.

For a sidecar, replace the inline `points` with `sync: {src: performance.sync.yaml}`.
The file contains `points:` with the same list. Its path resolves beside the
Markdown chapter. An explicit list replaces all imported synchronization points;
omitting `sync` preserves embedded GP/alphaTex synchronization.

The native media element provides the clock. Its play, pause, seek, volume and
rate events update alphaTab; score controls and score clicks control that same
element through `IExternalMediaHandler`. The cursor receives position updates
every 50 ms during playback. Human coordinates convert to alphaTab's zero-based
bar/pass indices and millisecond timestamps. This supports synchronized lesson
playback; a waveform editor is not part of MathMark. Author anchors manually or
with alphaTab's [Media Sync Editor](https://alphatab.net/docs/guides/media-sync-editor/).

Existing YouTube iframe blocks remain independent. Connecting them to scores
would require a YouTube IFrame API adapter; `media:` currently accepts playable
local audio/video blocks only. Several scores can reference a shared media block;
independent media blocks keep their own playback clocks.

## Export and diagnostics

Generated HTML supports direct `file://` opening as well as `mathmark serve output`.
Scores, the notation font and any synthesis resources are embedded once per page
for direct-file loading. Rendering uses the main thread in this mode; the audio
worker loads the bundled library from an embedded data URL. Keep the exported
`js/`, `css/` and media files beside the HTML. No internet connection is needed.
Local video/audio uses browser controls when opened directly; serve the folder
for enhanced Video.js controls. Browser print retains rendered notation and
hides player controls; lazy score unloading
is disabled so offscreen measures remain printable.

Before JavaScript starts, inline/external alphaTex shows literal source and
binary scores show a download link. A supplied `poster` replaces source with a
score image. LaTeX and Typst use that poster when provided; otherwise they retain
source or an asset link. They do not automatically engrave a Guitar Pro score.
Markdown preserves the fences; plain text retains source/asset and media reference.

`mathmark check` validates properties, local paths, positive track numbers,
timing-point shape, and media references. The Python checker does not execute
alphaTab: notation syntax, imported file validity, track/measure bounds and
browser codec errors are reported in the HTML runtime instead. Score files are
limited to 20 MB; inline alphaTex to 2 MB. Paths follow the same confinement and
included-chapter rules as local media.

The plugin emits `mm_visual` tokens. `visual.media_spec` contains normalized
options and assets. It uses the same figure IDs, `visual_assets`, resource packs
and five output renderers as the other visual extensions.
