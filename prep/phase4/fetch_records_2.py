"""Second fetch pass: linked issues/PRs discovered while reading the first digest."""

import json
import subprocess
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent / "records"

TARGETS = [
    ("RooCodeInc/Roo-Code", 9530, "issue"),
    ("google-gemini/gemini-cli", 30034, "pr"),
    ("QwenLM/qwen-code", 18335, "pr"),
    ("Kilo-Org/kilocode", 11864, "issue"),
    ("orion-agents/orion-code", 91, "pr"),
    ("j35dev/Ari", 335, "pr"),
    ("anomalyco/opencode", 54578, "pr"),
    ("anomalyco/opencode", 63475, "pr"),
    ("github/copilot-cli", 1675, "issue"),
]


def gh(*args):
    p = subprocess.run(["gh", *args], capture_output=True, text=True, encoding="utf-8")
    if p.returncode != 0:
        return {"_error": p.stderr.strip(), "_args": list(args)}
    try:
        return json.loads(p.stdout)
    except json.JSONDecodeError:
        return {"_raw": p.stdout}


def main():
    for repo, number, kind in TARGETS:
        stem = f"{repo.replace('/', '_')}_{number}"
        dest = OUT / f"{stem}.json"
        if dest.exists():
            print(f"skip existing {stem}")
            continue
        base = "pulls" if kind == "pr" else "issues"
        rec = {
            "repo": repo,
            "number": number,
            "kind": kind,
            "main": gh("api", f"repos/{repo}/{base}/{number}"),
            "comments": gh("api", "--paginate", f"repos/{repo}/issues/{number}/comments"),
            "timeline": gh(
                "api",
                "--paginate",
                "-H",
                "Accept: application/vnd.github+json",
                f"repos/{repo}/issues/{number}/timeline",
            ),
        }
        if kind == "pr":
            rec["files"] = gh("api", "--paginate", f"repos/{repo}/pulls/{number}/files")
            rec["commits"] = gh("api", "--paginate", f"repos/{repo}/pulls/{number}/commits")
        dest.write_text(json.dumps(rec, indent=2), encoding="utf-8")
        print(f"{repo}#{number}: {rec['main'].get('title', rec['main'].get('_error'))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
