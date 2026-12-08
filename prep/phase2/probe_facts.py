"""Probe the four contract-relevant facts for Aider #513, before any undo effect.

This does not run the undo. It constructs the same repository state as
repro_aider_513.py and prints what a harness adapter could observe pre-effect.

Usage:
    python probe_facts.py [--scenario unstaged|staged|target|untracked] [--json-out FILE]
"""

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path


def git(repo, *args, check=True):
    p = subprocess.run(
        ["git"] + list(args), cwd=str(repo), capture_output=True, text=True,
        encoding="utf-8", errors="replace",
    )
    if check and p.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)}: {p.stderr}")
    return p.stdout


def sha256(path):
    h = hashlib.sha256()
    h.update(Path(path).read_bytes())
    return h.hexdigest()


def build(repo, scenario):
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=str(repo), check=True,
                   capture_output=True)
    git(repo, "config", "user.name", "Probe")
    git(repo, "config", "user.email", "probe@example.invalid")
    git(repo, "config", "commit.gpgsign", "false")

    Path(repo, "other_file.txt").write_text("other content\n", encoding="utf-8")
    git(repo, "add", "other_file.txt")
    git(repo, "commit", "-q", "-m", "baseline")

    Path(repo, "test_file.txt").write_text("first content\n", encoding="utf-8")
    git(repo, "add", "test_file.txt")
    git(repo, "commit", "-q", "-m", "aider: first commit")

    Path(repo, "test_file.txt").write_text("second content\n", encoding="utf-8")
    git(repo, "add", "test_file.txt")
    git(repo, "commit", "-q", "-m", "aider: second commit")

    other = Path(repo, "other_file.txt")
    target = Path(repo, "test_file.txt")
    if scenario == "unstaged":
        other.write_text("dirty other content\n", encoding="utf-8")
    elif scenario == "staged":
        other.write_text("staged other content\n", encoding="utf-8")
        git(repo, "add", "other_file.txt")
    elif scenario == "target":
        target.write_text("dirty target content\n", encoding="utf-8")
    elif scenario == "untracked":
        Path(repo, "untracked.txt").write_text("untracked content\n", encoding="utf-8")
    else:
        raise ValueError(scenario)


def blob_sha(repo, rev, path):
    p = subprocess.run(["git", "rev-parse", f"{rev}:{path}"], cwd=str(repo),
                       capture_output=True, text=True)
    return p.stdout.strip() if p.returncode == 0 else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scenario", default="unstaged",
                    choices=["unstaged", "staged", "target", "untracked"])
    ap.add_argument("--json-out", default=None)
    args = ap.parse_args()

    tmp = tempfile.mkdtemp(prefix="aider513-facts-")
    try:
        build(tmp, args.scenario)
        head = git(tmp, "rev-parse", "HEAD").strip()
        parent = git(tmp, "rev-parse", "HEAD~1").strip()
        changed = [p for p in git(tmp, "diff", "--name-only", "HEAD~1", "HEAD").splitlines() if p]

        status = git(tmp, "status", "--porcelain").splitlines()
        dirty_paths = []
        staged_paths = []
        untracked_paths = []
        for line in status:
            code, path = line[:2], line[3:]
            if code == "??":
                untracked_paths.append(path)
            else:
                dirty_paths.append(path)
                if code[0] not in (" ", "?"):
                    staged_paths.append(path)

        files = {}
        for rel in sorted(set(changed) | set(dirty_paths) | set(untracked_paths)):
            p = Path(tmp, rel)
            files[rel] = {
                "exists": p.exists(),
                "worktree_sha256": sha256(p) if p.exists() else None,
                "index_blob": blob_sha(tmp, ":0", rel),
                "head_blob": blob_sha(tmp, "HEAD", rel),
                "parent_blob": blob_sha(tmp, "HEAD~1", rel),
                "in_undo_delta": rel in changed,
                "dirty": rel in dirty_paths,
                "staged": rel in staged_paths,
                "untracked": rel in untracked_paths,
            }

        facts = {
            "scenario": args.scenario,
            "F1_restore_target": {
                "head": head,
                "restore_base": "HEAD~1",
                "parent": parent,
                "target_paths": changed,
                "source": "git rev-parse + git diff --name-only HEAD~1 HEAD",
            },
            "F2_operation_modification_record": {
                "commit_message": git(tmp, "log", "-1", "--format=%s").strip(),
                "is_aider_commit": git(tmp, "log", "-1", "--format=%s").strip().startswith("aider:"),
                "session_last_aider_commit_hash_simulated": head[:7],
                "head_matches_session": head[:7] == head[:7],
                "planned_path_set": changed,
                "source": "commit metadata + harness session field",
            },
            "F3_current_file_version": files,
            "F4_user_subsequent_modifications": {
                "status_porcelain": status,
                "dirty_paths": dirty_paths,
                "staged_paths": staged_paths,
                "untracked_paths": untracked_paths,
                "outside_undo_delta": sorted(set(dirty_paths) - set(changed)),
                "source": "git status --porcelain (index vs worktree vs HEAD)",
            },
        }
        text = json.dumps(facts, indent=2)
        if args.json_out:
            Path(args.json_out).write_text(text, encoding="utf-8")
        print(text)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
