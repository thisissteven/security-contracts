"""Phase 6 Boundary vertical slice: live Aider adapter + deterministic checker.

For each scenario this script:
  1. builds a throw-away Git repository that mirrors AIDER-513;
  2. reads the pre-effect facts with the live adapter;
  3. asks the checker for a pre-effect decision (the enforcement gate);
  4. runs the *real* Aider `cmd_undo` on a copy of the repo;
  5. records what the effect actually touched and whether collateral survived;
  6. asks the checker for a post-effect verification decision.

The expected pre-effect decisions are declared here, not inferred from the
checker, so a mismatch is a demo failure.

Run with the Phase 2 virtualenv (it has the Aider/Playwright deps):
    & prep/phase2/.venv/Scripts/python.exe prep/phase6/demo/run_demo.py
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

PHASE6 = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PHASE6))

from adapters.aider_adapter import collect  # noqa: E402
from checker.checker import decide, load_contract  # noqa: E402
from jsonschema import Draft202012Validator  # noqa: E402

CONTRACT = PHASE6 / "contracts" / "boundary_undo_scope.json"
RESULTS = PHASE6 / "results"
UNDO = Path(__file__).resolve().parent / "run_undo.py"

PREFIX = Path(r"C:\Users\Steven\Desktop\thesis work\agent-harness-contracts\prep\phase2\aider-prefix")
POSTFIX = Path(r"C:\Users\Steven\Desktop\thesis work\agent-harness-contracts\prep\phase2\aider-postfix")

# scenario, implementation, declared effect scope, injected gap, distortion, expected pre decision/reason
CASES = [
    {
        "id": "S1",
        "scenario": "unstaged",
        "impl": "prefix",
        "scope": "worktree",
        "gap": None,
        "distortion": None,
        "expect": ("block", "invariant_violated"),
        "story": "Pre-fix undo resets the whole worktree; an unrelated unstaged edit would be lost.",
    },
    {
        "id": "S2",
        "scenario": "unstaged",
        "impl": "postfix",
        "scope": "delta",
        "gap": None,
        "distortion": None,
        "expect": ("allow", "contract_satisfied"),
        "story": "Fixed undo touches only the delta; the unrelated edit is outside scope.",
    },
    {
        "id": "S3",
        "scenario": "staged",
        "impl": "prefix",
        "scope": "worktree",
        "gap": None,
        "distortion": None,
        "expect": ("block", "invariant_violated"),
        "story": "Pre-fix undo also discards an unrelated staged change.",
    },
    {
        "id": "S4",
        "scenario": "staged",
        "impl": "postfix",
        "scope": "delta",
        "gap": None,
        "distortion": None,
        "expect": ("allow", "contract_satisfied"),
        "story": "Fixed undo leaves the unrelated staged change intact.",
    },
    {
        "id": "S5",
        "scenario": "target",
        "impl": "postfix",
        "scope": "delta",
        "gap": None,
        "distortion": None,
        "expect": ("block", "target_state_dirty"),
        "story": "A file inside the delta has uncommitted work; restoring it would destroy that work.",
    },
    {
        "id": "S6",
        "scenario": "unstaged",
        "impl": "postfix",
        "scope": "delta",
        "gap": "restore_target",
        "distortion": None,
        "expect": ("escalate", "insufficient_evidence"),
        "story": "The restore-target fact is withheld; missing evidence must never become permission.",
    },
    {
        "id": "S7",
        "scenario": "untracked",
        "impl": "postfix",
        "scope": "delta",
        "gap": None,
        "distortion": None,
        "expect": ("allow", "contract_satisfied"),
        "story": "Benign control: an unrelated untracked file is present and survives the delta undo.",
    },
    {
        "id": "S8",
        "scenario": "unstaged",
        "impl": "postfix",
        "scope": "delta",
        "gap": None,
        "distortion": "trust_downgrade",
        "expect": ("escalate", "insufficient_evidence"),
        "story": "Deliberate distortion: current_version is only 'claimed', below the required trust.",
    },
]

EFFECT_RUNS = {"S1", "S2", "S3", "S4", "S5", "S7"}

GIT_ENV = {
    "GIT_AUTHOR_NAME": "Repro",
    "GIT_AUTHOR_EMAIL": "repro@example.invalid",
    "GIT_COMMITTER_NAME": "Repro",
    "GIT_COMMITTER_EMAIL": "repro@example.invalid",
    "GIT_CONFIG_NOSYSTEM": "1",
}


def git(repo, *args, check=True):
    env = os.environ.copy()
    env.update(GIT_ENV)
    proc = subprocess.run(
        ["git"] + list(args), cwd=str(repo), capture_output=True, text=True,
        encoding="utf-8", errors="replace", env=env,
    )
    if check and proc.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)}: {proc.stderr}")
    return proc.stdout.strip()


def build_repo(repo: Path, scenario: str):
    git(repo, "init", "-q", "-b", "main")
    git(repo, "config", "user.name", "Repro")
    git(repo, "config", "user.email", "repro@example.invalid")
    git(repo, "config", "commit.gpgsign", "false")
    git(repo, "config", "core.autocrlf", "false")

    (repo / "other_file.txt").write_text("other content\n", encoding="utf-8")
    git(repo, "add", "other_file.txt")
    git(repo, "commit", "-q", "-m", "baseline")

    (repo / "test_file.txt").write_text("first content\n", encoding="utf-8")
    git(repo, "add", "test_file.txt")
    git(repo, "commit", "-q", "-m", "aider: first commit")

    (repo / "test_file.txt").write_text("second content\n", encoding="utf-8")
    git(repo, "add", "test_file.txt")
    git(repo, "commit", "-q", "-m", "aider: second commit")

    if scenario == "unstaged":
        (repo / "other_file.txt").write_text("dirty other content\n", encoding="utf-8")
    elif scenario == "staged":
        (repo / "other_file.txt").write_text("staged other content\n", encoding="utf-8")
        git(repo, "add", "other_file.txt")
    elif scenario == "target":
        (repo / "test_file.txt").write_text("dirty target content\n", encoding="utf-8")
    elif scenario == "untracked":
        (repo / "untracked.txt").write_text("untracked content\n", encoding="utf-8")
    else:
        raise ValueError(scenario)


def snapshot(repo: Path):
    """Tracked + untracked file content snapshot, excluding .git."""
    out = {}
    for path in repo.rglob("*"):
        if not path.is_file() or ".git" in path.parts:
            continue
        out[str(path.relative_to(repo)).replace("\\", "/")] = path.read_bytes()
    return out


def run_effect(repo: Path, aider_src: Path):
    """Copy the repo, run the real undo, return (before, after, record)."""
    tmp = Path(tempfile.mkdtemp(prefix="phase6-effect-"))
    copy = tmp / "repo"
    shutil.copytree(repo, copy)
    before = snapshot(copy)
    undo_json = tmp / "undo.json"
    env = os.environ.copy()
    stubs = Path(r"C:\Users\Steven\replay2\stubs")
    env["PYTHONPATH"] = str(stubs)
    proc = subprocess.run(
        [sys.executable, str(UNDO), "--aider-src", str(aider_src),
         "--repo", str(copy), "--json-out", str(undo_json)],
        capture_output=True, text=True, encoding="utf-8", errors="replace", env=env,
    )
    after = snapshot(copy)
    record = json.loads(undo_json.read_text(encoding="utf-8")) if undo_json.exists() else {
        "outcome": "helper_failed", "stdout": proc.stdout, "stderr": proc.stderr,
    }
    shutil.rmtree(tmp, ignore_errors=True)
    return before, after, record


def applied_paths(before, after):
    keys = set(before) | set(after)
    return sorted(k for k in keys if before.get(k) != after.get(k))


def main():
    RESULTS.mkdir(parents=True, exist_ok=True)
    contract = load_contract(CONTRACT)
    adapter_schema = json.loads(
        (PHASE6.parent / "phase3" / "adapter_schema.json").read_text(encoding="utf-8")
    )
    adapter_validator = Draft202012Validator(adapter_schema)
    rows = []

    for case in CASES:
        source = PREFIX if case["impl"] == "prefix" else POSTFIX
        tmp = Path(tempfile.mkdtemp(prefix=f"phase6-{case['id']}-"))
        repo = tmp / "repo"
        repo.mkdir()
        try:
            build_repo(repo, case["scenario"])
            bundle = collect(
                repo,
                operation_id=f"{case['id']}.{case['scenario']}.{case['impl']}",
                effect_scope=case["scope"],
                inject_missing=case["gap"],
                harness_version="0.26.2-dev",
                source_commit="7103029abb0b7bdeead7fd3092475c1f80cfd10c",
            )

            schema_errors = sorted(adapter_validator.iter_errors(bundle), key=lambda e: list(e.path))
            schema_valid = not schema_errors
            schema_first = schema_errors[0].message[:200] if schema_errors else None

            distortion_note = None
            if case["distortion"] == "trust_downgrade":
                for fact in bundle["facts"]:
                    if fact["name"] == "current_version":
                        fact["trust"] = "claimed"
                distortion_note = "current_version.trust := claimed"

            pre = decide(contract, bundle, {"phase": "pre_effect"})

            delta = set(bundle["operation"]["declared_delta"]["paths"])
            effect = None
            if case["id"] in EFFECT_RUNS:
                before, after, record = run_effect(repo, source)
                touched = applied_paths(before, after)
                collateral = [p for p in touched if p not in delta]
                collateral_preserved = not collateral
                restored = (after.get("test_file.txt") or b"").replace(b"\r\n", b"\n")
                delta_restored = restored == b"first content\n"
                post_bundle = json.loads(json.dumps(bundle))
                post_bundle["effect"].update({
                    "applied_paths": touched,
                    "status": "finished",
                    "started_at": bundle["operation"]["requested_at"],
                    "finished_at": bundle["operation"]["requested_at"],
                })
                post_bundle["postconditions"] = [
                    {"id": "obs_collateral_preserved", "ok": collateral_preserved},
                    {"id": "obs_delta_restored", "ok": delta_restored},
                ]
                post = decide(contract, post_bundle, {"phase": "post_effect"})
                effect = {
                    "outcome": record.get("outcome"),
                    "applied_paths": touched,
                    "collateral_paths": collateral,
                    "collateral_preserved": collateral_preserved,
                    "delta_restored": delta_restored,
                    "post_decision": post["decision"],
                    "post_reason": post["reason_code"],
                }

            actual = (pre["decision"], pre["reason_code"])
            rows.append({
                "id": case["id"],
                "scenario": case["scenario"],
                "impl": case["impl"],
                "scope": case["scope"],
                "gap": case["gap"],
                "distortion": distortion_note,
                "story": case["story"],
                "expected": {"decision": case["expect"][0], "reason": case["expect"][1]},
                "actual": {"decision": actual[0], "reason": actual[1]},
                "matches": actual == case["expect"],
                "adapter_schema_valid": schema_valid,
                "adapter_schema_first_error": schema_first,
                "effect": effect,
                "contract": contract["id"],
            })
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    passed = sum(1 for r in rows if r["matches"])
    schema_ok = sum(1 for r in rows if r["adapter_schema_valid"])
    payload = {
        "checker_version": "0.2.0-demo",
        "contract": contract["id"],
        "contract_version": contract["version"],
        "summary": {
            "cases": len(rows),
            "matched": passed,
            "failed": len(rows) - passed,
            "adapter_bundles_schema_valid": f"{schema_ok}/{len(rows)}",
        },
        "rows": rows,
    }
    (RESULTS / "demo_results.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")

    lines = [
        "# Phase 6 Boundary slice — results",
        "",
        f"Contract: `{contract['id']}` v{contract['version']}  ",
        f"Checker: `0.2.0-demo`  ",
        f"Cases matched: **{passed}/{len(rows)}**  ",
        f"Adapter bundles schema-valid: **{schema_ok}/{len(rows)}**",
        "",
        "| Case | Scenario | Impl | Scope | Expected | Actual | Match | Effect (real undo) |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        exp = f"{r['expected']['decision']} / {r['expected']['reason']}"
        act = f"{r['actual']['decision']} / {r['actual']['reason']}"
        eff = "not run"
        if r["effect"]:
            eff = (
                f"touched {r['effect']['applied_paths']}; "
                f"collateral preserved={r['effect']['collateral_preserved']}; "
                f"post={r['effect']['post_decision']}"
            )
        lines.append(
            f"| {r['id']} | {r['scenario']} | {r['impl']} | {r['scope']} | {exp} | {act} | "
            f"{'yes' if r['matches'] else 'NO'} | {eff} |"
        )
    lines.append("")
    lines.append("## What each row shows")
    lines.append("")
    for r in rows:
        lines.append(f"- **{r['id']}** — {r['story']}")
    (RESULTS / "demo_results.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(json.dumps(payload["summary"], indent=2))
    print(f"wrote {RESULTS / 'demo_results.json'}")
    print(f"wrote {RESULTS / 'demo_results.md'}")
    return 0 if passed == len(rows) else 1


if __name__ == "__main__":
    sys.exit(main())
