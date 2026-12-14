"""Run one real Aider `cmd_undo` against an existing repository.

This is the "live" part of the Phase 6 demo: it imports the pinned Aider source
tree given by ``--aider-src`` and invokes the real command, without any model
call. It prints a small JSON record; the caller diffs the worktree before and
after to learn what the effect actually touched.

Usage:
    python run_undo.py --aider-src <tree> --repo <dir> --json-out <file>
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import traceback
from pathlib import Path


STUBS = Path(r"C:\Users\Steven\replay2\stubs")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--aider-src", required=True)
    ap.add_argument("--repo", required=True)
    ap.add_argument("--json-out", default=None)
    args = ap.parse_args()

    if STUBS.exists():
        sys.path.insert(0, str(STUBS))
    sys.path.insert(0, str(Path(args.aider_src).resolve()))

    from aider import models
    from aider.coders import Coder
    from aider.commands import Commands
    from aider.io import InputOutput

    record = {"aider_src": str(Path(args.aider_src).resolve()), "outcome": "returned", "error": None}
    old_cwd = os.getcwd()
    try:
        os.chdir(args.repo)
        io = InputOutput(pretty=False, yes=True)
        coder = Coder.create(models.GPT35, None, io, skip_model_availabily_check=True)
        commands = Commands(io, coder)
        import subprocess

        head = subprocess.run(
            ["git", "rev-parse", "--short=7", "HEAD"],
            capture_output=True, text=True, check=True,
        ).stdout.strip()
        coder.last_aider_commit_hash = head
        try:
            commands.cmd_undo("")
        except SystemExit as exc:
            record["outcome"] = f"SystemExit({exc.code})"
        except Exception:
            record["outcome"] = "exception"
            record["error"] = traceback.format_exc()
    finally:
        os.chdir(old_cwd)

    text = json.dumps(record, indent=2)
    if args.json_out:
        Path(args.json_out).write_text(text, encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
