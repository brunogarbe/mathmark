"""The `mathmark-authoring` skill: its examples and tables must be correct and pass the checker."""

from __future__ import annotations

import importlib.util
import re
from pathlib import Path

import pytest

from mathmark import parse_fretboard
from mathmark.check import check_source
from mathmark.plugins.fretboard.parser import (
    INTERVAL_LABELS,
    NOTE_TO_SEMITONE,
    STANDARD_TUNING_6,
)

SKILL_DIR = Path(__file__).resolve().parent.parent / "skills" / "mathmark-authoring"
REFERENCES = sorted((SKILL_DIR / "references").glob("*.md"))
BLOCK_RE = re.compile(r"<!-- check -->\n````markdown\n(.*?)\n````", re.DOTALL)


def example_blocks() -> list[tuple[str, str]]:
    blocks = []
    for path in REFERENCES:
        for index, match in enumerate(BLOCK_RE.finditer(path.read_text(encoding="utf-8")), 1):
            blocks.append((f"{path.stem}-{index}", match.group(1)))
    return blocks


def test_skill_metadata_is_valid() -> None:
    text = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
    front = re.match(r"---\n(.*?)\n---\n", text, re.DOTALL)
    assert front
    fields = dict(re.findall(r"^(\w+): (.*)$", front.group(1), re.MULTILINE))
    assert fields["name"] == "mathmark-authoring" == SKILL_DIR.name
    assert 50 < len(fields["description"]) <= 1024
    assert "mathmark check" in text


def test_every_reference_is_linked_from_the_skill() -> None:
    text = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
    linked = set(re.findall(r"references/(\w+)\.md", text))
    assert linked == {p.stem for p in REFERENCES}


def test_there_are_examples_for_every_extension() -> None:
    names = {name.rsplit("-", 1)[0] for name, _ in example_blocks()}
    assert names == {
        "math",
        "fretboard",
        "chess",
        "poetry",
        "code",
        "plot",
        "diagrams",
        "structure",
        "templates",
    }
    assert len(example_blocks()) >= 22


@pytest.mark.parametrize(("name", "source"), example_blocks(), ids=[n for n, _ in example_blocks()])
def test_every_marked_example_is_clean(name: str, source: str, tmp_path) -> None:
    problems = check_source(source, base_dir=tmp_path)
    assert problems == [], f"{name}: {problems}"


def test_local_media_reference_with_supplied_assets(tmp_path) -> None:
    text = (SKILL_DIR / "references/diagrams.md").read_text(encoding="utf-8")
    source = re.search(r"<!-- check-media -->\n````markdown\n(.*?)\n````", text, re.DOTALL)
    assert source
    bundled = SKILL_DIR.parents[1] / "examples/data/media"
    media = tmp_path / "media"
    media.mkdir()
    for original, target in (
        ("practice.gp", "lesson.gp"),
        ("practice.wav", "lesson.wav"),
        ("practice.sync.yaml", "lesson.sync.yaml"),
    ):
        (media / target).write_bytes((bundled / original).read_bytes())
    assert check_source(source[1], base_dir=tmp_path) == []


def chord_rows() -> list[tuple[str, str, str, set[str]]]:
    text = (SKILL_DIR / "references" / "fretboard.md").read_text(encoding="utf-8")
    rows = []
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) == 4 and re.fullmatch(r"[x0-9]{6}", cells[2]):
            rows.append((cells[0], cells[1], cells[2], set(cells[3].split())))
    return rows


def test_chord_table_is_complete() -> None:
    assert len(chord_rows()) >= 19


@pytest.mark.parametrize(("chord", "root", "shape", "tones"), chord_rows())
def test_verified_chord_shapes_spell_exactly_their_tones(
    chord: str, root: str, shape: str, tones: set[str]
) -> None:
    fb = parse_fretboard(f"root: {root}\nshape: {shape}")
    labels = {d.label for d in fb.dots}
    # Open strings carry no dot, so work out every sounding note from the tuning as well.
    sounding = set(labels)
    for position, digit in enumerate(shape):
        if digit != "x":
            string = 6 - position
            interval = (STANDARD_TUNING_6[string] + int(digit) - NOTE_TO_SEMITONE[root]) % 12
            sounding.add(INTERVAL_LABELS[interval])
    assert sounding == tones, f"{chord} {shape}: {sorted(sounding)}"
    assert labels <= tones
    assert len(fb.dots) + len(fb.mute_strings) + len(fb.open_strings) >= 4


def test_pentatonic_example_has_the_right_notes() -> None:
    text = (SKILL_DIR / "references" / "fretboard.md").read_text(encoding="utf-8")
    body = re.search(r"```fretboard \{#fig-pent\}\n(.*?)\n```", text, re.DOTALL).group(1)
    fb = parse_fretboard(body)
    assert {d.label for d in fb.dots} == {"R", "b3", "4", "5", "b7"}
    assert len(fb.dots) == 12


def load_builder():
    spec = importlib.util.spec_from_file_location(
        "build_guide", SKILL_DIR / "scripts/build_guide.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_portable_guide_contains_everything_in_one_file(tmp_path) -> None:
    builder = load_builder()
    guide = builder.build_guide()
    assert not guide.startswith("---") and "name: mathmark-authoring" not in guide
    for heading in (
        "Reference: Math",
        "Reference: Fretboard",
        "Reference: Chess",
        "Reference: Poetry",
        "Reference: Code blocks",
        "Reference: Plots and charts",
        "Reference: Diagrams, native plots and 3D models",
        "Reference: Document structure",
    ):
        assert heading in guide
    assert "<!-- check -->" not in guide and "references/" not in guide
    out = tmp_path / "guide.md"
    assert builder.main(["-o", str(out)]) == 0
    assert out.read_text(encoding="utf-8") == guide
