"""Fetch screening records for candidate harness recovery failures.

Uses the authenticated `gh` CLI. Saves raw JSON so every later claim can be
traced to the API response. No interpretation happens here.
"""

import json
import subprocess
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent / "records"
OUT.mkdir(parents=True, exist_ok=True)

# repo, number, kind (issue|pr)
TARGETS = [
    ("Aider-AI/aider", 513, "issue"),
    ("RooCodeInc/Roo-Code", 9307, "issue"),
    ("RooCodeInc/Roo-Code", 9532, "pr"),
    ("cline/cline", 14367, "issue"),
    ("cline/cline", 15023, "issue"),
    ("cline/cline", 15761, "pr"),
    ("cline/cline", 15758, "pr"),
    ("github/copilot-cli", 1675, "issue"),
    ("anomalyco/opencode", 54026, "issue"),
    ("anomalyco/opencode", 54577, "issue"),
    ("openai/codex", 30214, "issue"),
    ("google-gemini/gemini-cli", 29654, "issue"),
    ("google-gemini/gemini-cli", 29191, "issue"),
    ("QwenLM/qwen-code", 16982, "issue"),
    ("QwenLM/qwen-code", 18334, "issue"),
    ("QwenLM/qwen-code", 17400, "pr"),
    ("zed-industries/zed", 28676, "issue"),
    ("Kilo-Org/kilocode", 14217, "pr"),
    ("Kilo-Org/kilocode", 12587, "pr"),
    ("orion-agents/orion-code", 46, "issue"),
    ("j35dev/Ari", 330, "issue"),
    ("buchenberg/yaah", 453, "issue"),
    ("continuedev/continue", 2245, "issue"),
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
    index = []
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
        (OUT / f"{stem}.json").write_text(json.dumps(rec, indent=2), encoding="utf-8")
        main = rec["main"]
        index.append(
            {
                "repo": repo,
                "number": number,
                "kind": kind,
                "title": main.get("title"),
                "state": main.get("state"),
                "created_at": main.get("created_at"),
                "closed_at": main.get("closed_at"),
                "html_url": main.get("html_url"),
                "comments": main.get("comments"),
                "error": main.get("_error"),
            }
        )
        print(f"{repo}#{number}: {main.get('title', main.get('_error', '?'))}")
    (OUT / "index.json").write_text(json.dumps(index, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
