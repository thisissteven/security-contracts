"""Fetch release notes and the remaining linked records used by the corpus."""

import json
import subprocess
from pathlib import Path

OUT = Path(__file__).resolve().parent / "records"
OUT.mkdir(parents=True, exist_ok=True)


def gh(*args):
    p = subprocess.run(["gh", *args], capture_output=True, text=True, encoding="utf-8")
    if p.returncode != 0:
        return {"_error": p.stderr.strip(), "_args": list(args)}
    try:
        return json.loads(p.stdout)
    except json.JSONDecodeError:
        return {"_raw": p.stdout}


TARGETS = [
    ("google-gemini/gemini-cli", 29876, "pr"),
    ("Kilo-Org/kilocode", 11963, "issue"),
    ("RooCodeInc/Roo-Code", 9530, "issue"),
    ("github/copilot-cli", 1675, "issue"),
]

for repo, number, kind in TARGETS:
    stem = f"{repo.replace('/', '_')}_{number}"
    base = "pulls" if kind == "pr" else "issues"
    rec = {
        "repo": repo,
        "number": number,
        "kind": kind,
        "main": gh("api", f"repos/{repo}/{base}/{number}"),
        "comments": gh("api", "--paginate", f"repos/{repo}/issues/{number}/comments"),
        "timeline": gh(
            "api", "--paginate", "-H", "Accept: application/vnd.github+json",
            f"repos/{repo}/issues/{number}/timeline",
        ),
    }
    if kind == "pr":
        rec["files"] = gh("api", "--paginate", f"repos/{repo}/pulls/{number}/files")
        rec["commits"] = gh("api", "--paginate", f"repos/{repo}/pulls/{number}/commits")
    (OUT / f"{stem}.json").write_text(json.dumps(rec, indent=2), encoding="utf-8")
    print(f"{repo}#{number}: {rec['main'].get('title', rec['main'].get('_error'))}")

release = gh("release", "view", "v1.0.78", "-R", "github/copilot-cli")
(OUT / "copilot_cli_release_v1.0.78.json").write_text(json.dumps(release, indent=2), encoding="utf-8")
print("release:", release.get("name"), release.get("publishedAt") or release.get("_error"))
