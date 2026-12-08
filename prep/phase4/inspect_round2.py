import json
import subprocess
import sys

TARGETS = [
    ("cline/cline", 13550),
    ("cline/cline", 15067),
    ("QwenLM/qwen-code", 13737),
    ("QwenLM/qwen-code", 16926),
    ("QwenLM/qwen-code", 11408),
    ("RooCodeInc/Roo-Code", 9532),
    ("aaif-goose/goose", 12502),
    ("aaif-goose/goose", 13303),
]


def gh(args):
    out = subprocess.run(["gh"] + args, capture_output=True, timeout=120)
    if out.returncode != 0:
        return None, out.stderr.decode("utf-8", "replace")
    return out.stdout.decode("utf-8", "replace"), ""


def show(repo, num):
    print("=" * 90)
    print(f"{repo} #{num}")
    body, err = gh(["api", f"repos/{repo}/issues/{num}"])
    if not body:
        print("ERR", err[:300])
        return
    d = json.loads(body)
    print("TITLE:", d.get("title"))
    print("STATE:", d.get("state"), d.get("state_reason"), "closed:", d.get("closed_at"))
    print("PR:", bool(d.get("pull_request")), "url:", d.get("html_url"))
    print("LABELS:", ", ".join(l.get("name", "") for l in d.get("labels", [])))
    print("BODY:")
    print((d.get("body") or "")[:4000])
    c, _ = gh(["api", f"repos/{repo}/issues/{num}/comments", "--paginate"])
    if c:
        try:
            comments = json.loads(c)
        except Exception:
            comments = []
        print(f"--- COMMENTS ({len(comments)}) ---")
        for cm in comments[:8]:
            print(f"[{cm.get('user',{}).get('login')}] {cm.get('created_at')}")
            print((cm.get("body") or "")[:2500])
            print("~" * 40)


for repo, num in TARGETS:
    show(repo, num)
