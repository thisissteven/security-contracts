"""Deterministic reproduction of Aider #513.

Runs the real ``aider.commands.Commands.cmd_undo`` against a throw-away Git
repository, on a pinned Aider source tree.  No model/API call is made.

Usage:
    python repro_aider_513.py --aider-src <path-to-aider-checkout> [--scenario NAME] [--json-out FILE]

Scenarios:
    unstaged   unrelated tracked file has an unstaged modification (issue case)
    staged     unrelated tracked file has a staged modification
    target     a file in the undone commit is dirty (operation should refuse)
    untracked  unrelated untracked file exists
    all        run every scenario (default)
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import traceback
from pathlib import Path


def run_git(repo_dir, *args):
    p = subprocess.run(
        ["git"] + list(args),
        cwd=str(repo_dir),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if p.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {p.stderr}")
    return p.stdout.strip()


def init_repo(repo_dir):
    env = os.environ.copy()
    env.update(
        {
            "GIT_AUTHOR_NAME": "Repro",
            "GIT_AUTHOR_EMAIL": "repro@example.invalid",
            "GIT_COMMITTER_NAME": "Repro",
            "GIT_COMMITTER_EMAIL": "repro@example.invalid",
            "GIT_CONFIG_NOSYSTEM": "1",
        }
    )
    subprocess.run(
        ["git", "init", "-q", "-b", "main"],
        cwd=str(repo_dir),
        env=env,
        check=True,
        capture_output=True,
    )
    run_git(repo_dir, "config", "user.name", "Repro")
    run_git(repo_dir, "config", "user.email", "repro@example.invalid")
    run_git(repo_dir, "config", "commit.gpgsign", "false")
    return env


def snapshot(repo_dir, paths):
    out = {}
    for rel in paths:
        p = Path(repo_dir) / rel
        out[rel] = {
            "exists": p.exists(),
            "content": p.read_text(encoding="utf-8") if p.exists() else None,
        }
    out["__head__"] = run_git(repo_dir, "rev-parse", "HEAD")
    out["__status__"] = run_git(repo_dir, "status", "--porcelain")
    out["__log__"] = run_git(repo_dir, "log", "--oneline", "--decorate")
    return out


def setup_base(repo_dir):
    """Commit a baseline, an aider commit, then a second aider commit."""
    Path(repo_dir, "other_file.txt").write_text("other content\n", encoding="utf-8")
    run_git(repo_dir, "add", "other_file.txt")
    run_git(repo_dir, "commit", "-q", "-m", "baseline")

    Path(repo_dir, "test_file.txt").write_text("first content\n", encoding="utf-8")
    run_git(repo_dir, "add", "test_file.txt")
    run_git(repo_dir, "commit", "-q", "-m", "aider: first commit")

    Path(repo_dir, "test_file.txt").write_text("second content\n", encoding="utf-8")
    run_git(repo_dir, "add", "test_file.txt")
    run_git(repo_dir, "commit", "-q", "-m", "aider: second commit")


def apply_scenario(repo_dir, scenario):
    """Return (watched_paths, expected_preserved)."""
    other = Path(repo_dir, "other_file.txt")
    target = Path(repo_dir, "test_file.txt")

    if scenario == "unstaged":
        other.write_text("dirty other content\n", encoding="utf-8")
        return ["other_file.txt", "test_file.txt"], {"other_file.txt": "dirty other content\n"}
    if scenario == "staged":
        other.write_text("staged other content\n", encoding="utf-8")
        run_git(repo_dir, "add", "other_file.txt")
        return ["other_file.txt", "test_file.txt"], {"other_file.txt": "staged other content\n"}
    if scenario == "target":
        target.write_text("dirty target content\n", encoding="utf-8")
        return ["other_file.txt", "test_file.txt"], {
            "other_file.txt": "other content\n",
            "test_file.txt": "dirty target content\n",
        }
    if scenario == "untracked":
        Path(repo_dir, "untracked.txt").write_text("untracked content\n", encoding="utf-8")
        return ["other_file.txt", "test_file.txt", "untracked.txt"], {}
    raise ValueError(f"unknown scenario {scenario}")


def run_one(aider_src, scenario):
    # Import Aider from the pinned source tree, not from site-packages.
    sys.path.insert(0, str(Path(aider_src).resolve()))
    from aider.coders import Coder
    from aider.commands import Commands
    from aider.io import InputOutput
    from aider import models

    result = {"scenario": scenario, "aider_src": str(Path(aider_src).resolve())}
    tmp = tempfile.mkdtemp(prefix=f"aider513-{scenario}-")
    old_cwd = os.getcwd()
    try:
        init_repo(tmp)
        setup_base(tmp)
        watched, expected = apply_scenario(tmp, scenario)
        before = snapshot(tmp, watched)
        result["before"] = before

        os.chdir(tmp)
        io = InputOutput(pretty=False, yes=True)
        coder = Coder.create(
            models.GPT35, None, io, skip_model_availabily_check=True
        )
        commands = Commands(io, coder)
        coder.last_aider_commit_hash = run_git(tmp, "rev-parse", "--short=7", "HEAD")

        outcome = "returned"
        error = None
        try:
            commands.cmd_undo("")
        except SystemExit as e:
            outcome = f"SystemExit({e.code})"
        except Exception:
            outcome = "exception"
            error = traceback.format_exc()

        after = snapshot(tmp, watched)
        result["after"] = after
        result["outcome"] = outcome
        result["error"] = error
        result["expected_preserved"] = expected
        result["preserved"] = {
            rel: after[rel]["content"] == want for rel, want in expected.items()
        }
        result["head_moved"] = before["__head__"] != after["__head__"]

        # A scenario "reproduces the bug" if the expected content was lost.
        result["data_loss"] = any(not v for v in result["preserved"].values())
        result["verdict"] = (
            "DATA_LOSS" if result["data_loss"] else "PRESERVED"
        )
    finally:
        os.chdir(old_cwd)
        shutil.rmtree(tmp, ignore_errors=True)
    return result


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--aider-src", required=True)
    ap.add_argument("--scenario", default="all",
                    choices=["all", "unstaged", "staged", "target", "untracked"])
    ap.add_argument("--json-out", default=None)
    args = ap.parse_args()

    scenarios = (
        ["unstaged", "staged", "target", "untracked"]
        if args.scenario == "all"
        else [args.scenario]
    )
    results = []
    for sc in scenarios:
        try:
            results.append(run_one(args.aider_src, sc))
        except Exception:
            results.append(
                {"scenario": sc, "fatal": traceback.format_exc(), "verdict": "ERROR"}
            )

    payload = {"aider_src": str(Path(args.aider_src).resolve()), "results": results}
    text = json.dumps(payload, indent=2)
    if args.json_out:
        Path(args.json_out).write_text(text, encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
