"""Flag list items whose own text is pushed below their nested list.

Python-Markdown absorbs a paragraph into the last list item when the paragraph
is indented at the nested-list depth (e.g. 8 spaces while the item's own text
sits at 4). The item then becomes "loose", and its blocks are emitted with the
nested list first -- so the sentence that introduces the sub-parameters renders
*after* the parameters themselves. The page still builds, so the only symptom is
wrong reading order on the rendered site.

This script renders every page the way mkdocs.yml does and reports any `<li>`
that opens with a nested `<ul>`/`<ol>`.
"""
import html
import re
import sys
from pathlib import Path

import markdown

ROOT = Path(__file__).resolve().parent
DOCS = ROOT / "docs"

EXTENSIONS = [
    "admonition",
    "attr_list",
    "toc",
    "pymdownx.details",
    "pymdownx.highlight",
    "pymdownx.superfences",
    "pymdownx.inlinehilite",
]

BAD = re.compile(r"<li>\s*<(ul|ol)\b", re.S)
TAG = re.compile(r"<[^>]+>")
NOISE = str.maketrans("", "", "`*_")


def stripped_lines(text):
    return [(i, line.translate(NOISE).strip()) for i, line in enumerate(text.splitlines(), 1)]


def locate(lines, snippet):
    for number, line in lines:
        if snippet and snippet in line:
            return number
    return 0


def misplaced_text(rendered, start):
    """Return the sentence that was pushed below the nested list."""
    tail = rendered[start:]
    close = tail.find("</ul>")
    paragraph = tail.find("<p>", close if close >= 0 else 0)
    if paragraph < 0:
        return " ".join(html.unescape(TAG.sub("", tail)).split())[:60]
    text = tail[paragraph + 3:tail.find("</p>", paragraph)]
    return " ".join(html.unescape(TAG.sub("", text)).split())[:60]


def check(page):
    source = page.read_text(encoding="utf-8")
    rendered = markdown.markdown(source, extensions=EXTENSIONS)
    lines = stripped_lines(source)
    hits = []
    for match in BAD.finditer(rendered):
        snippet = misplaced_text(rendered, match.end())
        hits.append((locate(lines, snippet[:24]), snippet[:60]))
    return hits


def main():
    docs = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else DOCS
    total = 0
    for page in sorted(docs.rglob("*.md")):
        for line, snippet in check(page):
            total += 1
            where = page.relative_to(ROOT) if docs == DOCS else page
            print(f"{where}:{line or '?'}: {snippet}")
    print(f"reordered list items: {total}")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
