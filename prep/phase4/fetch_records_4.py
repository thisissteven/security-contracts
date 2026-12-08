"""Fetch one additional candidate: Copilot CLI rewind secret backup."""

import json
import subprocess
from pathlib import Path

OUT = Path(__file__).resolve().parent / "records"


def gh(*args):
    p = subprocess.run(["gh", *args], capture_output=True, text=True, encoding="utf-8")
    if p.returncode != 0:
        return {"_error": p.stderr.strip()}
    return json.loads(p.stdout)


repo, number = "github/copilot-cli", 5172
rec = {
    "repo": repo,
    "number": number,
    "kind": "issue",
    "main": gh("api", f"repos/{repo}/issues/{number}"),
    "comments": gh("api", "--paginate", f"repos/{repo}/issues/{number}/comments"),
    "timeline": gh(
        "api", "--paginate", "-H", "Accept: application/vnd.github+json",
        f"repos/{repo}/issues/{number}/timeline",
    ),
}
(OUT / f"{repo.replace('/', '_')}_{number}.json").write_text(json.dumps(rec, indent=2), encoding="utf-8")
print(rec["main"].get("title"), rec["main"].get("_error"))
