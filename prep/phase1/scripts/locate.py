"""Locate regex matches in a page-marked paper text and report the PDF page.

Usage:
  python prep/phase1/scripts/locate.py <text-file> <regex> [max_hits]

The text files produced by fetch_papers.py contain "===== PAGE n =====" markers,
so a match can be attributed to a page without guessing.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except AttributeError:
        pass
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    path = Path(sys.argv[1])
    pattern = re.compile(sys.argv[2], re.IGNORECASE)
    max_hits = int(sys.argv[3]) if len(sys.argv) > 3 else 30

    page = 0
    hits = 0
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    for i, line in enumerate(lines, start=1):
        m = re.match(r"===== PAGE (\d+) =====", line.strip())
        if m:
            page = int(m.group(1))
            continue
        if pattern.search(line):
            hits += 1
            snippet = line.strip()
            if len(snippet) > 180:
                snippet = snippet[:180] + "..."
            print(f"p{page:>2} L{i:<5} {snippet}")
            if hits >= max_hits:
                break
    print(f"-- {hits} hit(s) in {path.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
