import json, re

terms = re.compile(
    r"checkpoint|rewind|rollback|restore|revert|undo|snapshot|git clean|untracked|deleted files|data loss",
    re.I,
)
files = [
    "repo_openai_codex.json",
    "repo_OpenHands_OpenHands.json",
    "repo_aaif-goose_goose.json",
    "repo_continuedev_continue.json",
    "repo_charmbracelet_crush.json",
]
for f in files:
    try:
        raw = open(f, "rb").read()
        if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
            d = json.loads(raw.decode("utf-16"))
        elif raw[:3] == b"\xef\xbb\xbf":
            d = json.loads(raw.decode("utf-8-sig"))
        else:
            d = json.loads(raw.decode("utf-8"))
    except Exception as e:
        print(f, "ERR", e)
        continue
    items = d.get("items") if isinstance(d, dict) else d
    print("###", f, "items", len(items))
    for it in items:
        t = it.get("title", "")
        if terms.search(t):
            kind = "PR" if it.get("pull_request") else "issue"
            print(f"  #{it.get('number')} [{it.get('state')}] {kind} {t[:115]}")
