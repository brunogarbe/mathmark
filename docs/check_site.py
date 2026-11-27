"""Check local links and anchors in a built Sphinx site, excluding the demonstration corpus.

Usage: python docs/check_site.py docs/_build/html
"""

from __future__ import annotations

import argparse
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit


class Page(HTMLParser):
    def __init__(self, text: str):
        super().__init__()
        self.ids: set[str] = set()
        self.links: list[str] = []
        self.feed(text)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        if values.get("id"):
            self.ids.add(values["id"])
        for key in ("href", "src"):
            if values.get(key):
                self.links.append(values[key])


def check_site(directory: Path) -> list[str]:
    root = directory.resolve()
    pages = {
        path.resolve(): Page(path.read_text(encoding="utf-8"))
        for path in root.rglob("*.html")
        if "_examples" not in path.relative_to(root).parts
    }
    if root / "index.html" not in pages:
        return ["The built site has no index.html"]
    failures = []
    for path, page in pages.items():
        for href in page.links:
            url = urlsplit(href)
            if url.scheme or url.netloc:
                continue
            target = (path.parent / unquote(url.path)).resolve() if url.path else path
            if target.is_dir():
                target /= "index.html"
            if not target.is_relative_to(root) or not target.exists():
                failures.append(f"{path.relative_to(root)}: missing target {href}")
            elif (
                url.fragment and target in pages and unquote(url.fragment) not in pages[target].ids
            ):
                failures.append(f"{path.relative_to(root)}: missing anchor {href}")
    return sorted(set(failures))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", nargs="?", type=Path, default=Path("docs/_build/html"))
    args = parser.parse_args()
    failures = check_site(args.directory)
    for failure in failures:
        print(failure)
    if not failures:
        print("Documentation links and anchors passed")
    return int(bool(failures))


if __name__ == "__main__":
    raise SystemExit(main())
