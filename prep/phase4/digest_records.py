"""Turn fetched screening records into a compact, traceable digest."""

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
REC = HERE / "records"


def clip(s, n):
    s = s or ""
    s = s.replace("\r\n", "\n")
    return s if len(s) <= n else s[:n] + f"\n…[{len(s) - n} chars omitted]"


def main():
    out = []
    for path in sorted(REC.glob("*.json")):
        if path.name == "index.json":
            continue
        r = json.loads(path.read_text(encoding="utf-8"))
        if "main" not in r:
            continue
        m = r["main"]
        if "_error" in m:
            out.append(f"## {r['repo']}#{r['number']} — FETCH ERROR\n{m['_error']}\n")
            continue
        out.append(f"## {r['repo']}#{r['number']} ({r['kind']}) — {m.get('title')}\n")
        out.append(
            f"- state: **{m.get('state')}**  created: {m.get('created_at')}  "
            f"closed: {m.get('closed_at')}  merged: {m.get('merged_at')}\n"
            f"- url: {m.get('html_url')}\n"
            f"- author: {m.get('user', {}).get('login')}  comments: {m.get('comments')}  "
            f"labels: {[l.get('name') for l in m.get('labels', [])]}\n"
        )
        if r["kind"] == "pr":
            out.append(
                f"- base: {m.get('base', {}).get('ref')}  head: {m.get('head', {}).get('ref')}  "
                f"merge_commit: {m.get('merge_commit_sha')}\n"
            )
        out.append("\n### Body\n\n" + clip(m.get("body"), 2600) + "\n")
        comments = r.get("comments")
        if isinstance(comments, list) and comments:
            out.append("\n### Comments\n")
            for c in comments:
                out.append(
                    f"\n**{c.get('user', {}).get('login')}** ({c.get('created_at')}):\n\n"
                    + clip(c.get("body"), 1200)
                    + "\n"
                )
        timeline = r.get("timeline")
        if isinstance(timeline, list):
            lines = []
            for e in timeline:
                ev = e.get("event")
                if ev in ("cross-referenced", "connected", "referenced", "closed", "merged", "committed"):
                    src = e.get("source", {}).get("issue", {})
                    lines.append(
                        f"- {ev}: {src.get('html_url') or e.get('commit_url') or ''} "
                        f"{src.get('title') or ''}"
                    )
            if lines:
                out.append("\n### Timeline links\n\n" + "\n".join(lines[:30]) + "\n")
        if r["kind"] == "pr":
            files = r.get("files")
            if isinstance(files, list):
                out.append("\n### Files\n\n")
                for f in files:
                    out.append(f"- `{f.get('filename')}` +{f.get('additions')}/-{f.get('deletions')}\n")
            commits = r.get("commits")
            if isinstance(commits, list):
                out.append("\n### Commits\n\n")
                for c in commits:
                    out.append(f"- `{c.get('sha')}` {clip(c.get('commit', {}).get('message'), 200)}\n")
        out.append("\n---\n")
    (HERE / "records_digest.md").write_text("\n".join(out), encoding="utf-8")
    print(f"wrote {HERE / 'records_digest.md'} ({len(out)} blocks)")


if __name__ == "__main__":
    main()
