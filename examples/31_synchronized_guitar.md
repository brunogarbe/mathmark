---
title: Guitar notation synchronized with local media
---

# Follow the recording

Start the video or the score player. The score cursor follows the recording,
including its one-second lead-in. Clicking the score seeks the recording;
changing playback speed keeps both aligned. The anchors are absolute media
timestamps, so clipping a player does not shift them.

```video {#performance}
src: data/media/practice.mp4
poster: data/media/poster.png
title: Original practice performance
caption: Video synchronized to the score below
```

```tab {#video-score}
src: data/media/practice.gp
poster: data/media/score.png
notation: score-tab
playback: media
media: "#performance"
caption: Video follows this Guitar Pro score
sync:
  points:
    - {bar: 1, pass: 1, position: 0, time: 1}
    - {bar: 2, time: 3}
    - {bar: 3, time: 5}
    - {bar: 4, time: 7}
    - {bar: 4, position: 1, time: 9}
```

# Include a lesson chapter

The following Markdown chapter lives beside its score, audio and synchronization
file. Its paths resolve relative to that chapter, even after inclusion here.

!include data/media/audio-lesson.md

The score uses the recording as its sound source. Synthesized playback is a
separate mode; it is not mixed into the recording.
