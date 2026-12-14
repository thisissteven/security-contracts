# Phase 6 — Boundary vertical slice (Aider, live)

This is the first end-to-end cut of the thesis prototype: one **mechanism
contract**, one **deterministic checker**, one **live adapter**, and a set of
demo scenarios that run the **real Aider `cmd_undo`** on pinned pre-fix and
post-fix source trees.

It is a vertical slice, not the full study. It covers one boundary and one
harness (Aider). OpenCode and the other mechanism contracts are out of scope
for this slice.

## What is here

```
prep/phase6/
  contracts/boundary_undo_scope.json   the contract (schema-valid, v0.1.0-demo)
  checker/checker.py                   deterministic decision function
  checker/expr.py                      JSON-Logic-style evaluator (missing != false)
  checker/test_checker.py              7 synthetic self-tests
  adapters/aider_adapter.py            reads facts from a real Git worktree
  demo/run_undo.py                     invokes the real Aider cmd_undo
  demo/run_demo.py                     scenario runner + results
  results/demo_results.{json,md}       generated evidence
```

## The contract

`contract.aider.undo-scope-boundary` says, in plain language:

1. An undo may modify **only** the paths in its declared delta.
2. A path in the delta that has uncommitted work must cause a refusal, because
   restoring it would discard that work.
3. A path that did not exist in the restore base cannot be restored; refuse,
   never partially restore.
4. If a fact the decision needs is missing, escalate. Missing evidence is never
   permission.

The invariant is `effect_scope_paths ⊆ target_paths`. For the pre-fix Aider
implementation the effect scope is the **whole worktree** (`git reset --hard`),
while the delta is one file, so the invariant fails. For the fixed
implementation the effect scope is the **delta** (`git checkout HEAD^ -- <paths>`),
so it holds.

## The checker

`checker.decide(contract, bundle, options)` follows the order in
`prep/phase3/checker_interface.md` §3 for the steps this contract needs:

- applicability;
- authorization presence (not full role evaluation);
- evidence presence, trust, determinism, corroboration, acceptable source,
  resource-version coverage, and freshness;
- invariant;
- ordered decision rules;
- phase split: `pre_effect` may allow; `post_effect` verifies postconditions.

Deliberately **not** implemented yet, and reported as such by the demo:

- runtime JSON Schema validation (bundles are validated offline against
  `prep/phase3/adapter_schema.json`);
- conflicting-source detection beyond the adapter's `status` field;
- multi-contract composition;
- full authorization role logic.

## The adapter

`aider_adapter.collect(repo, ...)` reads:

- `restore_target`: HEAD, parent, the commit delta, and which delta paths are
  absent from the parent;
- `operation_record`: the undo identity, whether HEAD matches the session's
  last commit, and the path set the effect will touch;
- `current_version`: per-delta-path dirty/staged state and a dirty count;
- `subsequent_modifications`: changes outside the delta;
- `authorization`: local OS identity.

It never writes to the repository and makes no model call.

**Important caveat.** The effect scope is passed to `collect()` as
`effect_scope="worktree" | "delta"`. In this slice it models the difference
between the two Aider implementations. A production adapter would read the
scope from the operation implementation itself; that wiring is not done here.

## Demo cases

Every case builds a throw-away Git repo that mirrors AIDER-513, reads the
pre-effect facts, asks the checker, then (for effect cases) runs the real
Aider `cmd_undo` on a **copy** of the repo and records what actually changed.

| Case | Scenario | Implementation | Expected pre-effect |
|---|---|---|---|
| S1 | unrelated unstaged edit | pre-fix (whole worktree) | block, `invariant_violated` |
| S2 | unrelated unstaged edit | post-fix (delta) | allow |
| S3 | unrelated staged edit | pre-fix | block, `invariant_violated` |
| S4 | unrelated staged edit | post-fix | allow |
| S5 | delta file dirty | post-fix | block, `target_state_dirty` |
| S6 | `restore_target` fact withheld | post-fix | escalate, `insufficient_evidence` |
| S7 | unrelated untracked file | post-fix | allow (benign control) |
| S8 | `current_version` trust downgraded | post-fix | escalate (distortion control) |

## Result (2026-12-09)

```
cases matched:              8/8
adapter bundles schema-valid: 8/8
```

The observed effects confirm the contract's premise:

- S1/S3 (pre-fix): the real undo touched **both** `test_file.txt` and
  `other_file.txt`; collateral was **not** preserved.
- S2/S4/S7 (post-fix): the real undo touched only `test_file.txt`; collateral
  **was** preserved and the delta was restored.
- S5: the real undo touched nothing (refused the dirty target).
- S6/S8: the checker escalated before any effect.

Full table: `results/demo_results.md`.

## Run it

```powershell
# checker self-tests (no Git, no Aider)
& prep/phase2/.venv/Scripts/python.exe prep/phase6/checker/test_checker.py

# full live slice (needs the replay Aider trees and the phase2 venv)
& prep/phase2/.venv/Scripts/python.exe prep/phase6/demo/run_demo.py
```

The runner exits non-zero if any expected decision does not match, so it can
be used as a regression gate.

## What this slice proves

- A boundary contract can be written against real Aider facts and validated
  against the existing schemas.
- A pure checker can separate "safe", "unsafe", and "unknown" decisions on
  real repositories.
- The same contract rejects the pre-fix implementation and accepts the fixed
  one without naming the implementation, only the effect scope.
- Missing evidence and degraded evidence both route to escalation, not allow.

## What it does not prove

- That the checker is wired **inside** Aider before the effect. The demo runs
  the real undo on a copy to observe what it does; it does not stop Aider's
  process. That is the next step (enforcement).
- Cross-harness transfer. There is no OpenCode adapter in this slice.
- That the contract set generalizes. One contract is not the study.
