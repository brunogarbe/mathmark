---
title: Local audio and video
---

# A local practice recording

The bundled recording is an original four-measure exercise at 120 BPM, with a
one-second lead-in. Both players use local files and work without internet when
served from the exported folder. The video has a clock and WebVTT captions.

```video {#practice-video}
src: data/media/practice.mp4
poster: data/media/poster.png
title: Four-measure guitar exercise
caption: Practice video with captions
text_tracks:
  - src: data/media/practice.vtt
    kind: captions
    lang: en
    label: English
    default: true
```

```audio {#practice-audio}
src: data/media/practice.wav
title: Guitar exercise audio
caption: The same exercise as a local WAV file
```

# Loop a short section with native controls

This player loops measures two and three. Times are absolute seconds in the
recording; a quoted clock time such as `"0:03"` is also accepted.

```audio
src: data/media/practice.wav
engine: native
start: 3
end: 7
loop: true
caption: Measures two and three
```

# A compact reference

![Download or play the original exercise](data/media/practice.wav){as=audio engine=link #recording-link}

Compare [[#practice-video]] and [[#practice-audio]]. Print and document exports
retain their titles and asset links; the video also has a poster.
