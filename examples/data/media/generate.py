"""Regenerate the original demo assets: Python + Node.js + ffmpeg. Run from any directory."""

from __future__ import annotations

import math
import shutil
import struct
import subprocess
import wave
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def main() -> None:
    rate = 22050
    pitches = [40, 43, 45, 43, 40, 43, 46, 45, 45, 48, 50, 48, 45, 43, 40, 40]
    samples = [0] * rate  # One second to get ready, followed by four bars at 120 BPM.
    for pitch in pitches:
        frequency = 440 * 2 ** ((pitch - 69) / 12)
        for i in range(rate // 2):
            t = i / rate
            attack = min(1, t / 0.008)
            tone = sum(
                math.sin(2 * math.pi * frequency * harmonic * t) / harmonic**2
                for harmonic in range(1, 5)
            )
            samples.append(int(11500 * attack * math.exp(-5 * t) * tone))
    with wave.open(str(HERE / "practice.wav"), "wb") as output:
        output.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        output.writeframes(struct.pack(f"<{len(samples)}h", *samples))
    node = shutil.which("node")
    ffmpeg = shutil.which("ffmpeg")
    if not node or not ffmpeg:
        raise SystemExit("Node.js and ffmpeg are needed to regenerate the GP and MP4 assets")
    script = r"""
const fs = require('node:fs');
const at = require('./src/mathmark/renderers/js/vendor/alphatab/alphaTab.min.js');
const importer = new at.importer.AlphaTexImporter();
const source = fs.readFileSync('examples/data/media/practice.atex', 'utf8');
importer.initFromString(source, new at.Settings());
const score = importer.readScore();
fs.writeFileSync('examples/data/media/practice.gp', new at.exporter.Gp7Exporter().export(score));
console.log('Exported original Guitar Pro score:', score.masterBars.length, 'measures');
"""
    subprocess.run([node, "-"], input=script, text=True, cwd=ROOT, check=True)
    font = Path("C:/Windows/Fonts/arial.ttf")
    font_path = str(font).replace(":", r"\:")
    font_option = f"fontfile='{font_path}':" if font.exists() else ""
    title = (
        f"drawtext={font_option}text='MathMark Guitar Practice':"
        "fontcolor=white:fontsize=38:x=50:y=65"
    )
    subtitle = (
        f"drawtext={font_option}text='4 measures at 120 BPM - one second lead-in':"
        "fontcolor=0x93c5fd:fontsize=24:x=50:y=145"
    )
    clock = f"drawtext={font_option}text='%{{pts\\:hms}}':fontcolor=white:fontsize=44:x=50:y=260"
    subprocess.run(
        [
            ffmpeg,
            "-y",
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            "color=c=0x172554:s=960x540:r=24:d=9",
            "-i",
            str(HERE / "practice.wav"),
            "-vf",
            ",".join((title, subtitle, clock)),
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "96k",
            "-movflags",
            "+faststart",
            "-shortest",
            str(HERE / "practice.mp4"),
        ],
        check=True,
    )
    subprocess.run(
        [
            ffmpeg,
            "-y",
            "-v",
            "error",
            "-i",
            str(HERE / "practice.mp4"),
            "-frames:v",
            "1",
            str(HERE / "poster.png"),
        ],
        check=True,
    )


if __name__ == "__main__":
    main()
