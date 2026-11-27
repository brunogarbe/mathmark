# Original media examples

`practice.atex`, the exported `practice.gp`, the synthesized `practice.wav`,
the clock video `practice.mp4`, the poster, captions and synchronization map
were created for MathMark. They contain an original four-measure exercise,
not a recording or score taken from another artist. These example assets are
dedicated to the public domain under CC0 1.0.

Run `python examples/data/media/generate.py` from the repository to regenerate
the binary assets. This requires Python, Node.js and ffmpeg; it uses the bundled
alphaTab exporter. Regeneration is optional: the ready-to-use files are included.

The video and WAV last nine seconds. The first second is silent. Each following
measure lasts two seconds at 120 BPM. All synchronization timestamps refer to the
original media timeline.

`score.png` is a static alphaTab rendering of the supplied score, captured from
the `gp-score` notation host in example 30 with print media enabled. It supplies
the score-image fallback for non-browser exports; `generate.py` leaves it intact.
