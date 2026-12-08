"""Tally the saved GitHub searches into a PRISMA-style count.

This is a discovery count. It does not claim that every retrieved record was
read in full. The title screen uses an explicit recovery-term + harm-term rule.
"""

import json
import re
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent

RECOVERY = re.compile(
    r"\b(undo|rewind|rollback|revert|restore|checkpoint|snapshot|resume|recovery)\b",
    re.I,
)
HARM = re.compile(
    r"(delet|lost|loss|data|overwrit|wipe|destroy|corrupt|inconsistent|"
    r"untracked|uncommitted|ignored|wrong|partial|atomic|silent|orphan|"
    r"traversal|leak|missing)",
    re.I,
)


def load_items(path):
    raw = path.read_bytes()
    data = None
    for enc in ("utf-8-sig", "utf-16", "utf-8"):
        try:
            data = json.loads(raw.decode(enc))
            break
        except Exception:
            continue
    if not isinstance(data, dict) or "items" not in data:
        return []
    return data["items"]


def repo_of(it):
    if it.get("repository", {}).get("nameWithOwner"):
        return it["repository"]["nameWithOwner"]
    url = it.get("repository_url", "")
    return "/".join(url.rstrip("/").split("/")[-2:])


def main():
    files = sorted(HERE.glob("search_*.json")) + sorted(HERE.glob("repo_*.json")) + sorted(HERE.glob("q_*.json"))
    seen = {}
    per_file = []
    for path in files:
        items = load_items(path)
        new = 0
        for it in items:
            repo = repo_of(it)
            key = f"{repo}#{it.get('number')}"
            if key not in seen:
                seen[key] = it
                new += 1
        per_file.append({"file": path.name, "records": len(items), "new_unique": new})

    short = []
    for key, it in seen.items():
        title = it.get("title", "")
        if RECOVERY.search(title) and HARM.search(title):
            short.append(
                {
                    "key": key,
                    "title": title,
                    "state": it.get("state"),
                    "url": it.get("html_url") or it.get("url"),
                }
            )

    out = {
        "search_files": per_file,
        "retrieved_records": sum(p["records"] for p in per_file),
        "unique_records": len(seen),
        "title_screen_shortlist": len(short),
        "shortlist": sorted(short, key=lambda x: x["key"]),
    }
    (HERE / "search_tally.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in out.items() if k != "shortlist"}, indent=2))
    print(f"\nShortlist ({len(short)}):")
    for s in short:
        print(f"- {s['key']} [{s['state']}] {s['title']}")


if __name__ == "__main__":
    main()
