"""Check authored MathMark source without rewriting it or exporting assets."""

from __future__ import annotations

import argparse
import sys
import warnings
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument(
        "--require",
        action="append",
        default=[],
        choices=("fretboard", "math", "chess", "poetry", "engdiag"),
    )
    args = parser.parse_args()
    try:
        from mathmark import create_mathmark_parser
        from mathmark.plugins.containers import STATEMENT_KINDS
    except ImportError:
        print("Install the intended MathMark checkout in this Python environment.", file=sys.stderr)
        return 2
    try:
        source = args.source.read_text(encoding="utf-8-sig")
        env: dict = {"base_dir": args.source.resolve().parent}
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            tokens = create_mathmark_parser().parse(source, env)
        problems = [str(w.message) for w in caught]
        if env.get("front_matter_error"):
            problems.append(str(env["front_matter_error"]))
        problems.extend(f"Missing citation: {key}" for key in env.get("missing_citations", []))
        seen = set()
        pending = list(tokens)
        while pending:
            token = pending.pop()
            pending.extend(token.children or [])
            for key in ("fretboard_error", "chess_error", "engdiag_error"):
                if key in token.meta:
                    problems.append(str(token.meta[key]))
            if token.type == "poem_open":
                problems.extend(f"Poetry: {message}" for message in token.meta.get("errors", []))
            if token.type == "include_comment" and token.content.startswith(
                ("Error:", "Circular reference detected:")
            ):
                problems.append(token.content)
            if token.type == "fretboard" and "fretboard" in token.meta:
                seen.add("fretboard")
            elif token.type in {"math_inline", "math_block", "math_block_eqno"}:
                seen.add("math")
            elif token.type == "chess_board" and "chess_error" not in token.meta:
                seen.add("chess")
            elif token.type == "eng_diagram" and "engdiag" in token.meta:
                seen.add("engdiag")
                problems.extend(
                    f"Engineering diagram: {note}" for note in token.meta["engdiag"].diagram.notes
                )
            elif token.type == "poem_line_open":
                seen.add("poetry")
            elif token.type.endswith("_open") and token.meta.get("kind") in STATEMENT_KINDS:
                seen.add("statement")
            if token.type == "xref" and not token.meta.get("resolved", {}).get("exists"):
                problems.append(f"Unresolved reference: {token.meta.get('target')}")
            if token.type == "citation":
                problems.extend(
                    f"Missing citation: {item['key']}"
                    for item in token.meta.get("resolved_items", [])
                    if not item.get("exists")
                )
        problems.extend(
            f"Missing required feature: {name}" for name in args.require if name not in seen
        )
        if not seen:
            problems.append(
                "Missing MathMark extension: use a relevant diagram, equation, poem or statement"
            )
    except (OSError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    if problems:
        for problem in dict.fromkeys(problems):
            print(problem, file=sys.stderr)
        return 1
    print(
        "Valid MathMark source; detected features: "
        + (", ".join(sorted(seen)) or "ordinary Markdown")
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
