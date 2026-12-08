"""One-command Gate 2 check: reproduce on pre-fix, confirm on post-fix, compare.

Usage:
    python run_repro.py [--json-out repro_combined.json]

Runs repro_aider_513.py in a child process for each pinned worktree (a fresh
interpreter per tree, so the two Aider imports cannot collide), then prints and
records a scenario-by-scenario comparison.
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PREFIX = HERE / "aider-prefix"
POSTFIX = HERE / "aider-postfix"


def run(src, out):
    cmd = [
        sys.executable,
        str(HERE / "repro_aider_513.py"),
        "--aider-src",
        str(src),
        "--json-out",
        str(out),
    ]
    p = subprocess.run(cmd, cwd=str(HERE), capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    if p.returncode != 0:
        raise RuntimeError(f"{src} failed ({p.returncode}):\n{p.stdout}\n{p.stderr}")
    return json.loads(out.read_text(encoding="utf-8"))["results"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json-out", default=str(HERE / "repro_combined.json"))
    args = ap.parse_args()

    pre = {r["scenario"]: r for r in run(PREFIX, HERE / "repro_prefix.json")}
    post = {r["scenario"]: r for r in run(POSTFIX, HERE / "repro_postfix.json")}

    rows = []
    ok = True
    for scenario in ["unstaged", "staged", "target", "untracked"]:
        p, q = pre[scenario], post[scenario]
        expected_pre = "DATA_LOSS" if scenario in ("unstaged", "staged") else "PRESERVED"
        expected_post = "PRESERVED"
        good = p["verdict"] == expected_pre and q["verdict"] == expected_post
        ok = ok and good
        rows.append({
            "scenario": scenario,
            "pre_fix": p["verdict"],
            "post_fix": q["verdict"],
            "expected_pre": expected_pre,
            "expected_post": expected_post,
            "pass": good,
        })

    print(f"{'scenario':<12}{'pre-fix':<12}{'post-fix':<12}{'pass'}")
    for r in rows:
        print(f"{r['scenario']:<12}{r['pre_fix']:<12}{r['post_fix']:<12}{r['pass']}")

    payload = {"gate2_pass": ok, "rows": rows}
    Path(args.json_out).write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(json.dumps(payload, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
