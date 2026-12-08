import json
import subprocess

TARGETS = [
    ("cline/cline", 13626),
    ("cline/cline", 13551),
    ("cline/cline", 15067),
    ("QwenLM/qwen-code", 16926),
    ("QwenLM/qwen-code", 13729),
    ("cline/cline", 14496),
    ("cline/cline", 14415),
    ("continuedev/continue", 6813),
]


def gh(args):
    out = subprocess.run(["gh"] + args, capture_output=True, timeout=120)
    if out.returncode != 0:
        return None, out.stderr.decode("utf-8", "replace")
    return out.stdout.decode("utf-8", "replace"), ""


def show(repo, num):
    print("=" * 100)
    print(f"{repo} #{num}")
    body, err = gh(["api", f"repos/{repo}/issues/{num}"])
    if not body:
        print("ERR", err[:300])
        return
    d = json.loads(body)
    print("TITLE:", d.get("title"))
    print("STATE:", d.get("state"), d.get("state_reason"), "closed:", d.get("closed_at"))
    print("URL:", d.get("html_url"))
    pr = d.get("pull_request")
    if pr:
        p, _ = gh(["api", f"repos/{repo}/pulls/{num}"])
        if p:
            pd = json.loads(p)
            print("MERGED:", pd.get("merged"), "merge_commit:", pd.get("merge_commit_sha"))
            print("BASE:", (pd.get("base") or {}).get("sha"), "HEAD:", (pd.get("head") or {}).get("sha"))
        f, _ = gh(["api", f"repos/{repo}/pulls/{num}/files", "--paginate"])
        if f:
            files = json.loads(f)
            print(f"FILES ({len(files)}):")
            for x in files[:40]:
                print(f"  {x.get('filename')}  +{x.get('additions')} -{x.get('deletions')}")
    print("BODY:")
    print((d.get("body") or "")[:2500])
    c, _ = gh(["api", f"repos/{repo}/issues/{num}/comments", "--paginate"])
    if c:
        try:
            comments = json.loads(c)
        except Exception:
            comments = []
        print(f"--- COMMENTS ({len(comments)}) ---")
        for cm in comments[:6]:
            print(f"[{cm.get('user',{}).get('login')}] {cm.get('created_at')}")
            print((cm.get("body") or "")[:1200])
            print("~" * 40)


for repo, num in TARGETS:
    show(repo, num)
