import json
import subprocess
import sys

QUERIES = [
    "repo:openai/codex rollback checkpoint",
    "repo:openai/codex rewind restore",
    "repo:OpenHands/OpenHands revert restore",
    "repo:All-Hands-AI/OpenHands revert restore",
    "repo:block/goose checkpoint restore",
    "repo:aaif-goose/goose checkpoint restore",
    "repo:continuedev/continue checkpoint restore",
    "repo:charmbracelet/crush rewind restore",
    "repo:charmbracelet/crush checkpoint undo",
    "repo:google-gemini/gemini-cli checkpoint restore",
    "repo:QwenLM/qwen-code rewind checkpoint",
    "repo:cline/cline restore checkpoint",
    "repo:RooCodeInc/Roo-Code restore rollback",
    "repo:Kilo-Org/kilocode restore rollback",
]


def run(q):
    cmd = [
        "gh", "api", "-X", "GET", "search/issues",
        "-f", "q=" + q + " state:closed",
        "-f", "per_page=20",
        "--jq", ".items[] | [.number, .title, .closed_at, (if .pull_request then \"PR\" else \"issue\" end)] | @tsv",
    ]
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
        return out.stdout.strip(), out.stderr.strip()
    except Exception as e:  # noqa: BLE001
        return "", str(e)


for q in QUERIES:
    out, err = run(q)
    print("###", q)
    if out:
        for line in out.splitlines():
            print("  ", line)
    if err:
        print("   ERR:", err[:200])
    print()
