import subprocess

QUERIES = [
    'repo:openai/codex is:pr is:merged checkpoint',
    'repo:openai/codex is:pr is:merged rollback',
    'repo:openai/codex is:pr is:merged "workspace" restore',
    'repo:openai/codex is:pr is:merged undo',
    'repo:OpenHands/OpenHands is:pr is:merged revert "changes"',
    'repo:OpenHands/OpenHands is:pr is:merged restore workspace',
    'repo:OpenHands/OpenHands is:pr is:merged discard',
    'repo:OpenHands/OpenHands is:pr is:merged "git" "reset"',
    'repo:charmbracelet/crush is:pr is:merged undo',
    'repo:charmbracelet/crush is:pr is:merged "restore"',
    'repo:continuedev/continue is:pr is:merged checkpoint',
    'repo:continuedev/continue is:pr is:merged restore',
    'repo:aaif-goose/goose is:pr is:merged checkpoint',
    'repo:aaif-goose/goose is:pr is:merged rollback',
    'repo:google-gemini/gemini-cli is:pr is:merged "session resume"',
]


def run(q):
    cmd = [
        "gh", "api", "-X", "GET", "search/issues",
        "-f", "q=" + q,
        "-f", "per_page=15",
        "--jq", '.items[] | [.number, .title, .closed_at] | @tsv',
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
