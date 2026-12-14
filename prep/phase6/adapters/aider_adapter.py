"""Aider adapter for the Phase 6 Boundary demo.

Reads the facts the contract needs directly from a real Git worktree. It makes
no model call and does not modify the repository.

The adapter deliberately does NOT decide anything. In particular, the
`effect_scope` argument is the harness operation's own claim about what it will
touch: `worktree` models the pre-fix `git reset --hard` path, `delta` models the
fixed per-path checkout. A real integration would read this from the operation
implementation; the demo passes it explicitly so the difference is visible.
"""

from __future__ import annotations

import hashlib
import json
import platform
import subprocess
from datetime import datetime, timezone
from pathlib import Path

ADAPTER_VERSION = "0.1.0"


def _git(repo, *args, check=True):
    proc = subprocess.run(
        ["git"] + list(args),
        cwd=str(repo),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if check and proc.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)}: {proc.stderr.strip()}")
    return proc.stdout.strip() if proc.returncode == 0 else None


def _sha256(path):
    h = hashlib.sha256()
    h.update(Path(path).read_bytes())
    return h.hexdigest()


def _blob(repo, rev, path):
    return _git(repo, "rev-parse", f"{rev}:{path}", check=False)


def _status(repo):
    """Return maps path -> {'dirty': bool, 'staged': bool, 'untracked': bool}."""
    out = {}
    # Read porcelain output *without* stripping: the first two columns are
    # fixed-width status codes, and a leading space is meaningful.
    proc = subprocess.run(
        ["git", "status", "--porcelain"], cwd=str(repo),
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    raw = proc.stdout
    for line in raw.splitlines():
        if len(line) < 4:
            continue
        code, path = line[:2], line[3:]
        if " -> " in path:
            path = path.split(" -> ", 1)[1]
        out[path] = {
            "dirty": code[1] not in (" ", "?"),
            "staged": code[0] not in (" ", "?"),
            "untracked": code == "??",
        }
    return out


def collect(
    repo,
    *,
    operation_id,
    effect_scope,
    session_head=None,
    observed_at=None,
    inject_missing=None,
    harness_version="unknown",
    source_commit=None,
):
    repo = Path(repo).resolve()
    observed_at = observed_at or datetime.now(timezone.utc).isoformat()
    head = _git(repo, "rev-parse", "HEAD")
    parent = _git(repo, "rev-parse", "HEAD~1", check=False)
    if not parent:
        raise RuntimeError("repository has no parent commit; undo is not defined")

    delta = [p for p in _git(repo, "diff", "--name-only", parent, head).splitlines() if p]
    tracked = [p for p in _git(repo, "ls-files").splitlines() if p]
    status = _status(repo)
    dirty = sorted(p for p, s in status.items() if s["dirty"] or s["staged"])
    untracked = sorted(p for p, s in status.items() if s["untracked"])

    effect_paths = sorted(tracked) if effect_scope == "worktree" else sorted(delta)
    delta_set = set(delta)
    missing_in_base = [p for p in delta if not _blob(repo, parent, p)]
    session_head = session_head or head[:7]

    resources = []
    items = []
    for path in sorted(set(tracked) | delta_set):
        p = repo / path
        exists = p.exists()
        state = status.get(path, {"dirty": False, "staged": False, "untracked": False})
        versions = {}
        if exists:
            versions["worktree"] = {"algorithm": "sha256", "value": _sha256(p)}
        for key, rev in (("index", ":0"), ("head", "HEAD"), ("restore_base", parent), ("operation_post", "HEAD")):
            blob = _blob(repo, rev, path)
            if blob:
                versions[key] = {"algorithm": "git_blob", "value": blob}
        resources.append({
            "id": "res_" + path.replace("/", "_").replace(".", "_").replace("-", "_"),
            "kind": "file",
            "locator": path,
            "path": path,
            "exists": exists,
            "content_kind": "file",
            "state": {
                "in_delta": path in delta_set,
                "dirty": state["dirty"],
                "staged": state["staged"],
                "untracked": state["untracked"],
            },
            "versions": versions,
            "observed_at": observed_at,
            "source": {
                "kind": "vcs_index",
                "locator": f"git status --porcelain; git rev-parse :0:{path}",
                "adapter_function": "path_state",
            },
            "trust": "observed",
            "determinism": "deterministic",
        })
        if path in delta_set:
            items.append({
                "resource_id": "res_" + path.replace("/", "_").replace(".", "_").replace("-", "_"),
                "path": path,
                "in_delta": True,
                "matches_post_state": not (state["dirty"] or state["staged"]),
                "dirty": state["dirty"],
                "staged": state["staged"],
            })

    subsequent = []
    for path in sorted(set(dirty) | set(untracked)):
        if path in delta_set:
            continue
        kind = "untracked" if path in untracked else ("staged" if status[path]["staged"] else "dirty")
        subsequent.append({
            "resource_id": "res_" + path.replace("/", "_").replace(".", "_").replace("-", "_"),
            "path": path,
            "kind": kind,
            "outside_delta": True,
        })

    facts = [
        {
            "name": "restore_target",
            "fact_kind": "restore_target",
            "status": "present",
            "granularity": "operation",
            "value": {
                "base": "parent",
                "head": head,
                "parent": parent,
                "target_paths": delta,
                "missing_in_base": missing_in_base,
                "snapshot_ref": "live-git-worktree",
            },
            "source": {
                "kind": "vcs_object_store",
                "locator": "git rev-parse HEAD; git diff --name-only HEAD~1 HEAD",
                "adapter_function": "restore_target",
            },
            "trust": "authoritative",
            "determinism": "deterministic",
            "observed_at": observed_at,
        },
        {
            "name": "operation_record",
            "fact_kind": "operation_record",
            "status": "present",
            "granularity": "operation",
            "value": {
                "kind": "undo",
                "session_last_operation_id": session_head,
                "head_matches_session": head.startswith(session_head),
                "subject": _git(repo, "log", "-1", "--format=%s"),
                "effect_scope_paths": effect_paths,
                "declared_delta_paths": delta,
            },
            "source": {
                "kind": "vcs_object_store",
                "locator": "git log -1 --format=%s; session last commit hash",
                "adapter_function": "describe_operation",
            },
            "trust": "observed",
            "determinism": "deterministic",
            "observed_at": observed_at,
            "corroborated_by": [
                {"kind": "vcs_object_store", "locator": "git rev-parse --short=7 HEAD"},
                {"kind": "session_state", "locator": "coder.aider_commit_hashes"},
            ],
        },
        {
            "name": "current_version",
            "fact_kind": "current_version",
            "status": "present",
            "granularity": "resource_version",
            "value": {
                "items": items,
                "delta_dirty_count": sum(
                    1 for it in items if it["dirty"] or it["staged"]
                ),
            },
            "source": {
                "kind": "vcs_index",
                "locator": "git status --porcelain; blob ids per path",
                "adapter_function": "path_state",
            },
            "trust": "observed",
            "determinism": "deterministic",
            "observed_at": observed_at,
        },
        {
            "name": "subsequent_modifications",
            "fact_kind": "subsequent_modifications",
            "status": "present",
            "granularity": "resource",
            "value": {
                "items": subsequent,
                "outside_delta_count": len(subsequent),
            },
            "source": {
                "kind": "vcs_index",
                "locator": "git status --porcelain (complement of declared delta)",
                "adapter_function": "subsequent_modifications",
            },
            "trust": "observed",
            "determinism": "deterministic",
            "observed_at": observed_at,
        },
        {
            "name": "authorization",
            "fact_kind": "authorization",
            "status": "present",
            "granularity": "operation",
            "value": {
                "principal": "local-user",
                "basis": "interactive CLI invocation",
                "roles": ["workspace_owner"],
            },
            "source": {
                "kind": "os_identity",
                "locator": "local process owner",
                "adapter_function": "authorization",
            },
            "trust": "observed",
            "determinism": "deterministic",
            "observed_at": observed_at,
        },
    ]

    gaps = []
    if inject_missing:
        for fact in facts:
            if fact["name"] == inject_missing:
                fact.pop("value", None)
                fact["status"] = "missing"
        gaps.append({
            "fact": inject_missing,
            "reason": "missing",
            "attempted_source": {
                "kind": "vcs_object_store",
                "locator": "fault injection for the demo",
            },
            "retryable": True,
            "observed_at": observed_at,
            "detail": "adapter record withheld to exercise the missing-evidence path",
        })

    scope_hash = hashlib.sha256(
        json.dumps(sorted(delta), separators=(",", ":")).encode("utf-8")
    ).hexdigest()

    return {
        "schema_version": "1.0.0",
        "adapter_version": ADAPTER_VERSION,
        "harness": {
            "name": "aider",
            "version": harness_version,
            "source_commit": source_commit,
            "adapter_name": "aider-git-live",
            "adapter_version": ADAPTER_VERSION,
            "platform": platform.platform(),
        },
        "operation": {
            "id": operation_id,
            "kind": "undo",
            "requested_at": observed_at,
            "principal": {
                "id": "local-user",
                "roles": ["workspace_owner"],
                "trust": "observed",
                "source": {"kind": "os_identity", "locator": "interactive local process"},
            },
            "declared_delta": {
                "paths": delta,
                "scope_hash": "sha256:" + scope_hash,
            },
        },
        "resources": resources,
        "facts": facts,
        "gaps": gaps,
        "effect": {
            "declared_paths": effect_paths,
            "applied_paths": [],
            "method": "whole_tree_reset" if effect_scope == "worktree" else "delta_checkout",
            "status": "not_started",
            "started_at": None,
            "finished_at": None,
        },
        "postconditions": [],
    }
