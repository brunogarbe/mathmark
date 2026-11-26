"""The `video` fence: YouTube address validation, the embed, the link fallback and other formats."""

from __future__ import annotations

import re

import pytest

from mathmark import render_mathmark
from mathmark.check import check_source
from mathmark.plugins.visual.video import (
    VideoError,
    clock,
    embed_url,
    parse_seconds,
    parse_video,
    video_id,
    watch_url,
)

FENCE = chr(96) * 3
ID = "WUvTyaaNkzM"
WATCH = f"https://www.youtube.com/watch?v={ID}"
FRONT = "---\ntitle: V\n---\n\n"


def document(body: str, info: str = "") -> str:
    return FRONT + f"{FENCE}video {info}\n{body}\n{FENCE}\n"


@pytest.mark.parametrize(
    "value,seconds",
    [
        (90, 90),
        ("90", 90),
        ("1m30s", 90),
        ("1h2m3s", 3723),
        ("1:30", 90),
        ("1:02:03", 3723),
        ("2m", 120),
    ],
)
def test_times_accept_seconds_units_and_clock(value, seconds):
    assert parse_seconds(value, "start") == seconds


@pytest.mark.parametrize("value", ["", "abc", -5, 1.5, True, "1:75", "90000000", "1m 30s x"])
def test_bad_times_are_rejected(value):
    with pytest.raises(VideoError, match="time"):
        parse_seconds(value, "start")


@pytest.mark.parametrize(
    "url",
    [
        WATCH,
        f"http://youtube.com/watch?v={ID}&feature=share",
        f"https://m.youtube.com/watch?v={ID}",
        f"https://youtu.be/{ID}?si=abc",
        f"https://www.youtube.com/embed/{ID}",
        f"https://www.youtube-nocookie.com/embed/{ID}",
        f"https://www.youtube.com/shorts/{ID}",
        f"https://www.youtube.com/live/{ID}",
        ID,
    ],
)
def test_youtube_addresses_and_bare_ids_give_the_id(url):
    assert video_id(url)[0] == ID


def test_a_time_in_the_address_becomes_the_start():
    assert video_id(f"{WATCH}&t=90s")[1] == 90
    assert video_id(f"https://youtu.be/{ID}?t=1m5s")[1] == 65
    assert video_id(f"{WATCH}&t=oops")[1] is None  # a pasted junk time is ignored


@pytest.mark.parametrize(
    "url",
    [
        f"https://evil.example/watch?v={ID}",
        f"https://youtube.com.evil.example/watch?v={ID}",
        f"https://www.youtube.com@evil.example/watch?v={ID}",
        f"https://user:pw@www.youtube.com/watch?v={ID}",
        f"https://www.youtube.com:8443/watch?v={ID}",
        f"javascript:alert('{ID}')",
        f"ftp://www.youtube.com/watch?v={ID}",
        "https://www.youtube.com/watch?v=short",
        "https://www.youtube.com/watch?v=" + "a" * 12,
        "https://www.youtube.com/playlist?list=PL1234567890A",
        "https://www.youtube.com/watch",
    ],
)
def test_other_hosts_and_malformed_addresses_are_rejected(url):
    with pytest.raises(VideoError):
        video_id(url)


def test_parse_video_checks_properties_and_range():
    assert parse_video({"url": WATCH, "start": "1:30", "end": 150}).end == 150
    assert parse_video(WATCH).id == ID
    with pytest.raises(VideoError, match="unknown property"):
        parse_video({"url": WATCH, "autoplay": True})
    with pytest.raises(VideoError, match="later than"):
        parse_video({"url": WATCH, "start": 60, "end": 60})
    with pytest.raises(VideoError, match="url"):
        parse_video({"caption": "x"})
    with pytest.raises(VideoError, match="engine"):
        parse_video({"url": WATCH, "engine": "vimeo"})
    assert parse_video({"url": WATCH, "engine": "static"}).engine == "link"


def test_urls_use_the_privacy_host_and_only_numbers():
    spec = parse_video({"url": WATCH, "start": 90, "end": 150})
    assert embed_url(spec) == f"https://www.youtube-nocookie.com/embed/{ID}?rel=0&start=90&end=150"
    assert watch_url(spec) == f"{WATCH}&t=90s"
    assert clock(90) == "1:30" and clock(3723) == "1:02:03"


def test_html_embeds_a_lazy_nocookie_iframe_with_a_link_fallback():
    out = render_mathmark(
        document(f"url: {WATCH}\nstart: 1:30\ntitle: A title\ncaption: Cap", "{#fig-v}")
        + "\nSee [[#fig-v]]."
    )
    frame = re.search(r"<iframe [^>]*>", out)[0]
    assert f'src="https://www.youtube-nocookie.com/embed/{ID}?rel=0&amp;start=90"' in frame
    assert 'loading="lazy"' in frame and "allowfullscreen" in frame
    assert 'referrerpolicy="strict-origin-when-cross-origin"' in frame
    assert out.count("<iframe") == 1
    assert '<figure id="fig-v" class="mm-visual mm-video mm-video-embedded">' in out
    assert f'href="{WATCH}&amp;t=90s"' in out and "Watch on YouTube from 1:30" in out
    assert "<figcaption>Cap</figcaption>" in out and "Figure 1 (Cap)" in out
    assert "mm-video-frame" in out  # the stylesheet is part of the page
    assert check_source(document(f"url: {WATCH}")) == []


def test_link_engine_has_no_iframe_in_the_page():
    out = render_mathmark(document(f"url: {WATCH}\nengine: link"))
    assert "<iframe" not in out and f'href="{WATCH}"' in out
    front = f"---\ntitle: V\nengines:\n  video: link\n---\n\n{FENCE}video\nurl: {WATCH}\n{FENCE}\n"
    assert "<iframe" not in render_mathmark(front)
    assert "<iframe" not in render_mathmark(document(f"url: {WATCH}"), engines={"video": "link"})
    assert "<iframe" in render_mathmark(document(f"url: {WATCH}"), engines={"video": "auto"})


def test_hostile_text_is_escaped_and_hosts_are_not_negotiable():
    out = render_mathmark(
        document(f'url: {WATCH}\ntitle: \'"><script>x()</script>\'\ncaption: "<b>c</b>"')
    )
    assert "<script>x()" not in out and "<b>c</b>" not in out
    assert out.count("<iframe") == 1
    assert all(
        src.startswith("https://www.youtube-nocookie.com/embed/")
        for src in re.findall(r'<iframe src="([^"]*)"', out)
    )


def test_bad_blocks_show_an_error_and_are_reported_by_check():
    source = document("url: https://example.com/watch?v=" + ID)
    out = render_mathmark(source)
    assert "<iframe" not in out and "video error" in out and "only YouTube" in out
    diags = [d for d in check_source(source) if d.code == "video"]
    assert len(diags) == 1 and diags[0].severity == "error" and diags[0].line == 5  # the fence line


def test_other_formats_carry_the_title_and_the_address():
    source = document(
        f"url: {WATCH}\nstart: 90\nend: 150\ncaption: Cap\ntitle: Tit_le & more", "{#fig-v}"
    )
    plain = render_mathmark(source, output_format="plain")
    assert "[video: Cap]" in plain and f"{WATCH}&t=90s" in plain and "Plays 1:30 to 2:30" in plain
    tex = render_mathmark(source, output_format="latex")
    assert f"\\href{{{WATCH}&t=90s}}" in tex and "\\url{" in tex and "Tit\\_le \\& more" in tex
    assert "\\caption{Cap}" in tex and "\\label{fig-v}" in tex
    typst = render_mathmark(source, output_format="typst")
    assert f'#link("{WATCH}&t=90s")[Video: Tit\\_le & more]' in typst and "<fig-v>" in typst
    assert "```video" in render_mathmark(source, output_format="markdown")
