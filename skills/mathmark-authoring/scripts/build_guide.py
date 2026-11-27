"""Build one portable guide from SKILL.md and its references.

For AI projects that do not load Claude skills: paste the output into a system prompt, `AGENTS.md`
or `CLAUDE.md`.

    python skills/mathmark-authoring/scripts/build_guide.py -o mathmark-authoring-guide.md
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
ORDER = (
    "math", "fretboard", "chess", "poetry", "code", "plot", "diagrams", "structure", "templates",
)


def build_guide(skill_dir: Path = SKILL_DIR) -> str:
    """Return SKILL.md (without front matter) followed by every reference, as one document."""
    skill = (skill_dir / "SKILL.md").read_text(encoding="utf-8")
    body = re.sub(r"\A---\n.*?\n---\n", "", skill, count=1, flags=re.DOTALL).strip()
    # References become sections of the same file, so file links turn into section names.
    body = re.sub(r"`references/(\w+)\.md`", lambda m: f'the "{m.group(1)}" section', body)
    body = body.replace("`references/`", "the reference sections below")
    parts = [body]
    for name in ORDER:
        text = (skill_dir / "references" / f"{name}.md").read_text(encoding="utf-8")
        text = re.sub(r"^# ", "## Reference: ", text, count=1, flags=re.MULTILINE)
        text = re.sub(r"<!-- check(?:-media)? -->\n", "", text)
        parts.append(text.strip())
    return "\n\n".join(parts) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("-o", "--output", help="Write the guide to this file (default: stdout).")
    args = parser.parse_args(argv)
    guide = build_guide()
    if args.output:
        Path(args.output).write_text(guide, encoding="utf-8")
    else:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stdout.write(guide)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
