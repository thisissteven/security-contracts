"""Self-tests for the Phase 6 demo checker.

These use small synthetic bundles so they run without Git or Aider:

    & prep/phase2/.venv/Scripts/python.exe prep/phase6/checker/test_checker.py
"""

from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from checker.checker import decide, load_contract  # noqa: E402

CONTRACT = Path(__file__).resolve().parent.parent / "contracts" / "boundary_undo_scope.json"


def fact(name, value, *, trust="observed", det="deterministic", status="present", kind="custom", source="vcs_index"):
    return {
        "name": name,
        "fact_kind": kind,
        "status": status,
        "granularity": "operation",
        "value": value,
        "source": {"kind": source, "locator": "synthetic", "adapter_function": "synthetic"},
        "trust": trust,
        "determinism": det,
        "observed_at": "2026-12-09T00:00:00Z",
        "corroborated_by": [{"kind": "vcs_object_store", "locator": "synthetic"}] if name == "operation_record" else [],
    }


def bundle(*, effect_scope=None, target=None, dirty=0, missing=None, trust="observed", applied=None):
    target = target or ["a.txt"]
    effect_scope = effect_scope or list(target)
    facts = {
        "restore_target": fact("restore_target", {
            "base": "parent", "head": "h", "parent": "p",
            "target_paths": target, "missing_in_base": [], "snapshot_ref": "x",
        }, trust="authoritative", kind="restore_target", source="vcs_object_store"),
        "operation_record": fact("operation_record", {
            "kind": "undo", "session_last_operation_id": "h",
            "head_matches_session": True, "subject": "s",
            "effect_scope_paths": effect_scope, "declared_delta_paths": target,
        }, kind="operation_record", source="vcs_object_store"),
        "current_version": fact("current_version", {
            "items": [{"path": p, "dirty": bool(dirty), "staged": False} for p in target],
            "delta_dirty_count": dirty,
        }, trust=trust, kind="current_version"),
        "subsequent_modifications": fact("subsequent_modifications", {
            "items": [], "outside_delta_count": 0,
        }, kind="subsequent_modifications"),
        "authorization": fact("authorization", {
            "principal": "local-user", "basis": "cli", "roles": ["workspace_owner"],
        }, kind="authorization", source="os_identity"),
    }
    if missing:
        f = facts[missing]
        f["status"] = "missing"
        f.pop("value", None)
    return {
        "schema_version": "1.0.0",
        "adapter_version": "test",
        "harness": {"name": "aider", "version": "t", "source_commit": "t",
                    "adapter_name": "test", "adapter_version": "t", "platform": "test"},
        "operation": {
            "id": "t", "kind": "undo", "requested_at": "2026-12-09T00:00:00Z",
            "principal": {"id": "local-user", "roles": ["workspace_owner"],
                          "trust": "observed", "source": {"kind": "os_identity", "locator": "test"}},
            "declared_delta": {"paths": list(target), "scope_hash": "sha256:x"},
        },
        "resources": [],
        "facts": list(facts.values()),
        "gaps": [],
        "effect": {
            "declared_paths": list(effect_scope),
            "applied_paths": list(applied or []),
            "method": "delta_checkout", "status": "not_started",
            "started_at": None, "finished_at": None,
        },
        "postconditions": [],
    }


def check(name, got, want):
    ok = got == want
    print(f"{'PASS' if ok else 'FAIL'}  {name}: {got} (expected {want})")
    return ok


def main():
    c = load_contract(CONTRACT)
    results = []

    results.append(check("benign delta allow", decide(c, bundle())["decision"], "allow"))

    results.append(check("out-of-scope effect blocks", decide(
        c, bundle(target=["a.txt"], effect_scope=["a.txt", "b.txt"]))["reason_code"],
        "invariant_violated"))

    results.append(check("dirty target blocks", decide(
        c, bundle(dirty=1))["reason_code"], "target_state_dirty"))

    results.append(check("missing fact escalates", decide(
        c, bundle(missing="restore_target"))["reason_code"], "insufficient_evidence"))

    results.append(check("low trust escalates", decide(
        c, bundle(trust="claimed"))["reason_code"], "insufficient_evidence"))

    post = bundle(applied=["a.txt"])
    post["effect"]["status"] = "finished"
    post["postconditions"] = [{"id": "obs", "ok": True}]
    results.append(check("postcondition satisfied", decide(
        c, post, {"phase": "post_effect"})["reason_code"], "postcondition_satisfied"))

    post_bad = copy.deepcopy(post)
    post_bad["postconditions"] = [{"id": "obs", "ok": False}]
    results.append(check("postcondition violated escalates", decide(
        c, post_bad, {"phase": "post_effect"})["reason_code"], "postcondition_violated"))

    print(f"\n{sum(results)}/{len(results)} checks passed")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
