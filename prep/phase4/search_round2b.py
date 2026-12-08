import json
import subprocess

QUERIES = [
    'repo:openai/codex "undo" in:title',
    'repo:openai/codex checkpoint in:title',
    'repo:openai/codex rewind in:title',
    'repo:openai/codex rollback in:title',
    'repo:openai/codex "data loss" in:title,body',
    'repo:OpenHands/OpenHands "git reset" in:title,body',
    'repo:OpenHands/OpenHands revert in:title',
    'repo:OpenHands/OpenHands restore in:title',
    'repo:OpenHands/OpenHands undo in:title',
    'repo:charmbracelet/crush undo in:title,body',
    'repo:charmbracelet/crush revert in:title,body',
    'repo:charmbracelet/crush checkpoint in:title,body',
    'repo:continuedev/continue undo in:title',
    'repo:continuedev/continue revert in:title',
    'repo:continuedev/continue "data loss" in:title,body',
    'repo:aaif-goose/goose revert in:title',
    'repo:aaif-goose/goose undo in:title',
    'repo:aaif-goose/goose checkpoint in:title',
]


def run(q):
    cmd = [
        "gh", "api", "-X", "GET", "search/issues",
        "-f", "q=" + q,
        "-f", "per_page=20",
        "--jq", '.items[] | [.number, .state, .title, (if .pull_request then "PR" else "issue" end)] | @tsv',
    ]
    out = subprocess.run(cmd, capture_output=True, timeout=90)
    return out.stdout.decode("utf-8", "replace").strip(), out.stderr.decode("utf-8", "replace").strip()


for q in QUERIES:
    out, err = run(q)
    print("###", q)
    if out:
        for line in out.splitlines():
            print("  ", line)
    if err:
        print("   ERR:", err[:160])
    print()
