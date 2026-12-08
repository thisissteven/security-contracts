# Phase 2 gate decision

**Date:** 2026-12-02
**Scope:** Aider #513 deterministic reproduction, fact availability, adapter feasibility. No corpus screening, no contract construction, no Harness B work.

## Decision

**PASS**

The evidence-availability premise holds: the failure reproduces deterministically on the pinned pre-fix commit, the fix commit corrects it, and all four contract-required facts are observable before the destructive effect without agent self-report.

## Criterion-by-criterion check

| # | Criterion (plan.md Phase 2) | Evidence | Result |
|---|---|---|---|
| 1 | A single command reproduces the bug on pre-fix and shows corrected behaviour on post-fix | `prep/phase2/run_repro.py` → pre-fix `DATA_LOSS` for `unstaged` and `staged`, `PRESERVED` for `target` and `untracked`; post-fix `PRESERVED` for all four; `gate2_pass: true`, exit 0 (`repro_combined.json`) | **PASS** |
| 2 | Fact matrix covers all four required facts | `prep/phase2/fact_availability_matrix.md` §1: F1 restore target, F2 operation modification record, F3 current file version, F4 user subsequent modifications — each with source, pre-effect availability, trust, determinism, instrumentation, missing cases | **PASS** |
| 3 | At least restore target, modified paths, and pre/post versions are obtainable deterministically before harmful effects | `probe_facts.py` output: F1 `target_paths`; F3 worktree SHA-256 + index/HEAD/parent blob IDs; F4 status + complement. All read before `cmd_undo` was ever called. F1/F3/F4 deterministic; F2 deterministic for commit metadata | **PASS** |
| 4 | No reliance on unverifiable agent self-report for core facts | Every core fact comes from Git object store / index / worktree. The only session claim (`last_aider_commit_hash`) is cross-checked against `HEAD`, and the adapter matrix marks it as a claim (AF1, AF11) | **PASS** |
| 5 | Post-fix behaviour confirmed, not inferred from the issue | `a39965a` worktree run: unrelated dirty/staged content preserved, `git status` unchanged, target-dirty control still refuses | **PASS** |
| 6 | Environment pinned and reproducible | Python 3.9.1, Git 2.33.0.windows.2, GitPython 3.1.40, pytest 7.4.4; Aider `7103029…` / `a39965a…`; `setup.sh` + exact Windows commands in `repro_report.md` §2 | **PASS** |

## What the reproduction established

1. **The failure is deterministic and model-free.** The real `Commands.cmd_undo` path is executed against a throw-away repository; no LLM or API key is used.
2. **Pre-fix effect scope exceeds checked scope.** The guard reasons over the commit's files; `git reset --hard HEAD~1` rewrites the whole tracked working tree and index.
3. **The staged case is a new finding.** A staged unrelated change bypasses the pre-fix guard (`index.diff(None)` sees unstaged changes only) and is then destroyed. This is not in the issue report.
4. **A passing test can be vacuous.** `test_cmd_undo_with_dirty_files_not_in_last_commit` passes on the pre-fix commit because it asserts only that HEAD moved, not that the unrelated file survived. The fix added the content assertions.
5. **The facts existed before the effect.** The pre-fix code already computes `changed_files_last_commit` and `dirty_files`; the fix asks a broader dirty query over the same Git state and narrows the effect. The failure is ignored evidence, not missing evidence.

## Conditions carried into Phase 3

1. The contract must express **effect scope** distinct from **checked scope**. A contract that only says "the delta is clean" cannot express this failure.
2. The adapter schema must carry **per-fact trust, source, determinism, and timestamp**, plus an explicit **evidence-gap** type. F2's session hash is the concrete case of a claim that needs cross-checking.
3. Path records need **version/hash** fields, not just paths, because the staged scenario differs only in version/index state.
4. Postcondition verification must compare **observed versions** after the effect to the expected restore and to the preserved outside-delta versions.
5. Core contract vocabulary must not use Git terms (`commit`, `index`, `worktree`); those belong only in the Aider binding.
6. Preserve the four scenarios as the illustrative mapping's test vectors in Phase 3.

## What this gate does not establish

- It does not show that a **second** harness exposes the same facts. Missing-evidence behaviour is therefore still a design requirement, not an empirically validated one.
- It does not validate the contract or adapter schemas; that is Gate 3.
- It does not begin corpus screening, contract construction, or Harness B porting.

## Next action

Phase 3 — draft and validate `contract_schema.{md,json}`, `adapter_schema.{md,json}`, `checker_interface.md`, the Aider mapping example, `schema_review.md`, and the Gate 3 decision.
