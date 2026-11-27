"""Local asset export, score configuration, timing maps, and included-chapter provenance."""

from __future__ import annotations

import base64
import json
import re
from pathlib import Path

import pytest

from mathmark import create_mathmark_parser, render_mathmark
from mathmark.check import check_source
from mathmark.cli import main
from mathmark.plugins.visual.media import MediaError, parse_media, parse_score, seconds
from mathmark.resources import PACKS, VENDOR, export_resources

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "examples" / "data" / "media"
FRONT = "---\ntitle: Media test\n---\n\n"
FENCE = "`" * 3


def block(kind, body, attrs=""):
    return f"{FENCE}{kind} {attrs}\n{body}\n{FENCE}\n"


def test_local_video_has_native_fallback_captions_and_exported_assets():
    env = {}
    source = (
        FRONT
        + block(
            "video",
            "src: practice.mp4\nposter: poster.png\n"
            "text_tracks:\n - {src: practice.vtt, lang: en, default: true}",
            "{#clip caption=Practice}",
        )
        + "\n[[#clip]]"
    )
    output = render_mathmark(source, base_dir=DATA, env=env)
    assert "<video controls" in output and " playsinline" in output
    assert "<track " in output and 'kind="captions"' in output
    assert "Figure 1 (Practice)" in output
    assets = env["visual_assets"]
    assert {Path(name).suffix for name in assets} == {".mp4", ".png", ".vtt"}
    assert all(".." not in name and "/" not in name for name in assets)
    assert set(env["mm_page"]["packs"]) == {"videojs"}
    assert check_source(source, base_dir=DATA) == []


def test_media_assets_are_deduplicated_and_native_and_link_need_no_vendor():
    env = {}
    source = (
        FRONT
        + block("audio", "src: practice.wav\nengine: native")
        + block("audio", "src: practice.wav\nengine: link")
    )
    output = render_mathmark(source, base_dir=DATA, env=env)
    assert output.count("<audio controls") == 1
    assert len(env["visual_assets"]) == 1
    assert not env["mm_page"]["packs"]


@pytest.mark.parametrize(
    "value,expected", [(1.25, 1.25), ("1:30.5", 90.5), ("1:02:03", 3723), ("0.75", 0.75)]
)
def test_fractional_media_timestamps(value, expected):
    assert seconds(value, "time") == expected


@pytest.mark.parametrize("value", [True, float("inf"), float("nan"), -1, "1:65", "bad"])
def test_invalid_media_timestamps(value):
    with pytest.raises(MediaError):
        seconds(value, "time")


@pytest.mark.parametrize(
    "raw",
    [
        {"src": "https://example.com/practice.mp4"},
        {"src": "../practice.mp4"},
        {"src": "C:/private.mp4"},
        {"src": "//host/share/private.mp4"},
        {"src": "missing.mp4"},
        {"src": "practice.wav"},
        {"src": "practice.mp4", "url": "https://youtube.com"},
        {"src": "practice.mp4", "sources": []},
        {"src": "practice.mp4", "start": 3, "end": 1},
        {"src": "practice.mp4", "loop": "yes please"},
        {"src": "practice.mp4", "poster": "practice.atex"},
        {"sources": [{"src": "practice.mp4", "type": 'video/mp4" onclick="evil'}]},
    ],
)
def test_media_rejects_bad_assets_and_configuration(raw):
    with pytest.raises(MediaError):
        parse_media(raw, "video", DATA, DATA)


def test_score_input_tracks_off_and_inline_native_text():
    score = parse_score({"src": "practice.gp", "tracks": [1], "playback": False}, DATA, DATA)
    assert score.data["tracks"] == [0] and score.data["playback"] == "off"
    source = FRONT + block(
        "alphatex",
        '\\title "A"\n.\n:4 0.6 3.6 5.6 3.6',
        '{#riff notation=tab playback=off caption="A riff"}',
    )
    env = {}
    output = render_mathmark(source + "\n[[#riff]]", env=env)
    assert "Figure 1 (A riff)" in output and 'data-mm-score="true"' in output
    payload = json.loads(re.search(r'class="mm-spec">(.*?)</script>', output, re.S)[1])
    assert payload["source"].startswith('\\title "A"')
    assert payload["playback"] == "off" and payload["notation"] == "tab"
    assert check_source(source) == []


@pytest.mark.parametrize(
    "raw",
    [
        {"src": "practice.gp", "tracks": [0]},
        {"src": "practice.gp", "tracks": [True]},
        {"src": "practice.gp", "tracks": [1, 1]},
        {"src": "practice.gp", "playback": "media"},
        {"src": "practice.gp", "media": "#audio"},
        {"src": "practice.mp4"},
    ],
)
def test_invalid_score_configuration(raw):
    with pytest.raises(MediaError):
        parse_score(raw, DATA, DATA)


def test_sync_sidecar_converts_human_units_and_preserves_end_anchor():
    score = parse_score(
        {
            "src": "practice.gp",
            "playback": "media",
            "media": "#performance",
            "sync": {"src": "practice.sync.yaml"},
        },
        DATA,
        DATA,
    )
    first, last = score.data["sync"][0], score.data["sync"][-1]
    assert first == {"barIndex": 0, "barOccurence": 0, "barPosition": 0, "millisecondOffset": 1000}
    assert last["barIndex"] == 3 and last["barPosition"] == 1
    assert last["millisecondOffset"] == 9000


@pytest.mark.parametrize(
    "points",
    [
        [],
        [{"bar": 1, "time": 1}],
        [{"bar": 0, "time": 1}, {"bar": 2, "time": 2}],
        [{"bar": 1, "time": 2}, {"bar": 2, "time": 1}],
        [{"bar": 1, "time": 1}, {"bar": 1, "time": 2}],
        [{"bar": 1, "time": 1}, {"bar": 2, "position": 2, "time": 2}],
    ],
)
def test_invalid_sync_maps(points):
    with pytest.raises(MediaError):
        parse_score(
            {"src": "practice.gp", "playback": "media", "media": "#x", "sync": {"points": points}},
            DATA,
            DATA,
        )


def test_media_references_resolve_forwards_and_reject_nonmedia_targets():
    score = block("tab", 'src: practice.gp\nplayback: media\nmedia: "#a"')
    good = FRONT + score + block("audio", "src: practice.wav", "{#a}")
    assert check_source(good, base_dir=DATA) == []
    bad = FRONT + score + "\n# A heading {#a}"
    diags = check_source(bad, base_dir=DATA)
    assert any(d.code == "tab" and "media reference" in d.message and d.line == 5 for d in diags)


def test_nested_include_resolves_assets_and_shorthand_at_their_origin(tmp_path):
    chapter = tmp_path / "chapters" / "nested"
    chapter.mkdir(parents=True)
    (chapter / "sound.wav").write_bytes((DATA / "practice.wav").read_bytes())
    (chapter.parent / "inner.md").write_text("!include nested/part.md", encoding="utf-8")
    (chapter / "part.md").write_text(
        block("audio", "src: sound.wav", "{#first}")
        + "\n![Compact](sound.wav){as=audio engine=native #second}",
        encoding="utf-8",
    )
    source = FRONT + "!include chapters/inner.md\n\n[[#first]] [[#second]]"
    env = {}
    out = render_mathmark(source, base_dir=tmp_path, env=env)
    assert out.count("<audio controls") == 2
    assert len(env["visual_assets"]) == 1
    assert check_source(source, base_dir=tmp_path) == []
    # Code examples remain literal, including the shorthand.
    literal = render_mathmark(FRONT + block("markdown", "![A](sound.wav){as=audio}"))
    assert "<audio" not in literal


def test_cli_copies_media_and_runtime_dependencies(tmp_path):
    output = tmp_path / "lesson.html"
    assert main([str(ROOT / "examples/31_synchronized_guitar.md"), "-o", str(output)]) == 0
    html = output.read_text(encoding="utf-8")
    assert (tmp_path / "js/mm-media.js").is_file()
    assert (tmp_path / "js/vendor/alphatab/font/Bravura.woff2").is_file()
    for name in set(re.findall(r"asset-[a-f0-9]+\.[a-z0-9]+", html)):
        assert (tmp_path / name).is_file(), name
    for module in (tmp_path / "js/vendor/videojs").rglob("*.js"):
        for dependency in re.findall(
            r'["\'](\.{1,2}/[^"\']+\.js)["\']', module.read_text(encoding="utf-8")
        ):
            assert (module.parent / dependency).is_file(), dependency


@pytest.mark.parametrize("fmt", ["plain", "latex", "typst", "markdown"])
def test_media_and_score_exports_remain_meaningful(fmt):
    source = (
        FRONT
        + block("audio", "src: practice.wav\ncaption: Recording", "{#audio}")
        + block("tab", "src: practice.gp\ncaption: Guitar score", "{#score}")
    )
    output = render_mathmark(source, base_dir=DATA, output_format=fmt)
    assert "Recording" in output and "Guitar score" in output
    assert "practice.wav" in output if fmt == "markdown" else ".wav" in output
    assert "practice.gp" in output if fmt == "markdown" else ".gp" in output


def test_inline_text_cannot_escape_scripts_or_latex_verbatim():
    source = FRONT + block(
        "alphatex", "</script><script>evil()</script>\n\\end{verbatim}", "{playback=off}"
    )
    output = render_mathmark(source)
    assert "</script><script>evil()" not in output
    tex = render_mathmark(source, output_format="latex")
    assert tex.count("\\end{verbatim}") == 1


def test_only_used_packs_are_exported(tmp_path):
    env = {}
    create_mathmark_parser(base_dir=DATA).render(block("audio", "src: practice.wav"), env)
    export_resources(env, tmp_path)
    assert (tmp_path / "vendor/videojs/audio.js").is_file()
    assert not (tmp_path / "vendor/alphatab").exists()
    assert all((VENDOR / name).is_file() for name in PACKS["videojs"].also)


@pytest.mark.parametrize("name", ["29_local_media", "30_tablature", "31_synchronized_guitar"])
def test_new_examples_validate(name):
    path = ROOT / "examples" / (name + ".md")
    assert check_source(path.read_text(encoding="utf-8"), base_dir=path.parent) == []


def test_shorthand_does_not_shift_later_diagnostic_lines():
    source = FRONT + "![A](practice.wav){as=audio}\n\n" + block("audio", "src: missing.wav")
    diagnostics = check_source(source, base_dir=DATA)
    assert any(d.code == "audio" and d.line == 7 for d in diagnostics)


@pytest.mark.parametrize("fmt", ["html", "latex", "typst"])
def test_score_poster_is_exported_as_an_image(fmt):
    env = {}
    source = FRONT + block("tab", "src: practice.gp\nposter: score.png\nplayback: off")
    output = render_mathmark(source, base_dir=DATA, output_format=fmt, env=env)
    assert any(name.endswith(".png") for name in env["visual_assets"])
    assert {"html": "<img src=", "latex": "\\includegraphics", "typst": "#image("}[fmt] in output
    if fmt == "latex":
        assert "\\usepackage{graphicx}" in output


def _page_config(output):
    return json.loads(
        re.search(r'id="mm-config" type="application/json">(.*?)</script>', output, re.S)[1]
    )


def test_direct_file_score_resources_are_embedded_once_and_keep_original_bytes():
    source = FRONT + block("tab", "src: practice.gp") * 2
    output = render_mathmark(source, base_dir=DATA)
    data = _page_config(output)["score"]
    assert len(data["files"]) == 1
    assert (
        base64.b64decode(next(iter(data["files"].values()))) == (DATA / "practice.gp").read_bytes()
    )
    assert (
        base64.b64decode(data["font"].split(",", 1)[1])
        == (VENDOR / "alphatab/font/Bravura.woff2").read_bytes()
    )
    assert (
        base64.b64decode(data["soundFont"])
        == (VENDOR / "alphatab/soundfont/sonivox.sf2").read_bytes()
    )
    assert base64.b64decode(data["worker"]) == (VENDOR / "alphatab/alphaTab.min.js").read_bytes()
    assert output.count('id="mm-config"') == 1


def test_notation_only_score_does_not_embed_synthesis_resources():
    source = FRONT + block("alphatex", ".\n:4 0.6 3.6 5.6 3.6", "{playback=off}")
    data = _page_config(render_mathmark(source))["score"]
    assert data["files"] == {}
    assert "font" in data and "soundFont" not in data and "worker" not in data


def test_media_and_static_scores_do_not_embed_unused_score_runtime():
    source = (
        FRONT
        + block("audio", "src: practice.wav")
        + block("tab", "src: practice.gp\nengine: static")
    )
    assert "score" not in _page_config(render_mathmark(source, base_dir=DATA))
