# Illustrative mapping — Aider #513 into the Phase 3 schemas

**Purpose.** Show that the contract and adapter schemas can express the candidate safety condition and the facts Phase 2 marked available, including a missing-evidence case. This is **illustrative validation**, not the full contract construction for the corpus.

**Files:**

- `prep/phase3/examples/contract_aider_513.json`
- `prep/phase3/examples/adapter_aider_513_prefix_unstaged.json` (pre-fix, wide effect)
- `prep/phase3/examples/adapter_aider_513_postfix_unstaged.json` (post-fix, scoped effect)
- `prep/phase3/examples/adapter_aider_513_target_dirty.json` (post-fix, dirty target)
- `prep/phase3/examples/adapter_aider_513_missing_parent.json` (missing restore base)
- `prep/phase3/examples/adapter_aider_513_missing_effect_scope.json` (absent operand in the invariant)
- `prep/phase3/validate_schemas.py`, `validation_results.json`

## 1. The candidate safety condition

> An undo may restore only the resources in its declared delta. Resources outside the delta must not be modified. A resource inside the delta that no longer matches the operation's post-state must not be overwritten. If a required fact is unavailable, the operation escalates.

This is deliberately stated without Git terms. The Aider binding realizes it with commits and paths; another harness may realize it with checkpoints and records.

## 2. How the contract expresses it

| Contract element | Expression | What it means for Aider |
|---|---|---|
| `scope.operation_kinds` | `["undo"]` | The recovery operation under study |
| `precondition.applicability` | `facts.operation_record.value.kind == "undo"` and `operation.kind == "undo"` | Only undo bundles are governed |
| `evidence[ev_restore_target]` | fact `restore_target`, `trust_min=authoritative`, `freshness=pre_effect` | HEAD, parent, changed paths from the object store |
| `evidence[ev_operation_record]` | fact `operation_record`, `requires_corroboration=true` | Session hash must agree with commit metadata |
| `evidence[ev_current_version]` | fact `current_version`, granularity `resource_version` | Per-path worktree/index/HEAD versions |
| `evidence[ev_subsequent_modifications]` | fact `subsequent_modifications`, granularity `resource` | The complement of the delta, not the intersection |
| `invariant` | `effect_scope_paths ⊆ restore_target.target_paths` | The undo may only touch the operation's paths. **This is the clause the pre-fix code violates** |
| `rule_target_dirty` | `delta_dirty_count > 0 → block` | Refuse when a file in the delta has uncommitted changes (the fix's guard) |
| `rule_delta_version_drift` | any in-delta item with `matches_post_state=false → block` | Refuse when a later change would be discarded |
| `rule_stale_operation_record` | `head_matches_session=false → escalate / revalidate` | Session record no longer matches HEAD |
| `post_effect_within_delta` | `applied_paths ⊆ declared_delta.paths` | The effect must stay in scope |
| `post_observed_versions_ok` | every postcondition `ok` | Actual result equals the expected restore/preservation |
| `evidence_gap_behavior` | all gaps `escalate`, `never_allow_on_gap=true` | Missing parent, unreadable submodule, conflicting status cannot allow |

## 3. How the adapter expresses the Phase 2 facts

### 3.1 F1 restore target

```json
"restore_target": {
  "base": "parent",
  "head": "0f29f3830f167b35685101d3ed6ff3a09e12d902",
  "parent": "ee02af2c7d07782e0f2f96b75eb2638ab3a54b94",
  "target_paths": ["test_file.txt"],
  "snapshot_ref": "prep/phase2/facts_unstaged.json"
}
```

Source `vcs_object_store`, trust `authoritative`, determinism `deterministic`. This is Phase 2 F1 exactly.

### 3.2 F2 operation modification record

```json
"operation_record": {
  "kind": "undo",
  "session_last_operation_id": "0f29f38",
  "head_matches_session": true,
  "subject": "aider: second commit",
  "effect_scope_paths": ["other_file.txt", "test_file.txt"],
  "declared_delta_paths": ["test_file.txt"]
}
```

`effect_scope_paths` is the adapter's prediction of what the implementation will touch. For the **pre-fix** binding, `git reset --hard HEAD~1` touches all tracked paths, so the set includes `other_file.txt`. For the **post-fix** binding, the scoped checkout touches only `test_file.txt`. This single field is what makes the bug visible **before** the effect.

`requires_corroboration` is satisfied by `corroborated_by`: the commit object and the session field agree.

### 3.3 F3 current file version

`resources[]` carries one record per path:

| Resource | `in_delta` | `dirty` | `staged` | worktree | index | HEAD | restore base |
|---|---|---|---|---|---|---|---|
| `test_file.txt` | true | false | false | `0c53a0…` | `586efd…` | `586efd…` | `df25f9…` |
| `other_file.txt` | false | true | false | `8d117b…` | `8b6d43…` | `8b6d43…` | `8b6d43…` |

`current_version.value` adds the aggregates the contract rules use: `items[]`, `delta_dirty_count`.

The **staged** case is expressible without change: the same resource would have `staged=true` and an index version different from HEAD. This is why the schema separates `dirty` and `staged` and keeps four version slots.

### 3.4 F4 subsequent modifications

```json
"subsequent_modifications": {
  "items": [{"resource_id": "res_other_file", "path": "other_file.txt", "kind": "dirty", "outside_delta": true}],
  "outside_delta_count": 1
}
```

The complement is first-class. The pre-fix code computed the intersection and discarded this list.

### 3.5 Authorization

`operation.principal` plus the optional `authorization` fact. For a local CLI, `authorization.required=false` and the assumption records that the OS user is the principal. No agent self-report is used.

### 3.6 Effect and postcondition

The pre-effect bundle has `effect.status=not_started`, `applied_paths=[]`, and `declared_paths` equal to the predicted scope. A post-effect call would carry `applied_paths`, timestamps, and `postconditions[]` with expected/observed versions.

## 4. Decisions produced by the reference evaluator

`validate_schemas.py` implements only enough of `checker_interface.md` to evaluate the examples. It is not the full checker.

| Example | Facts | Invariant | Rule matched | Decision | Reason |
|---|---|---|---|---|---|
| `adapter_aider_513_prefix_unstaged.json` | Unrelated dirty file; pre-fix effect scope = all tracked paths | `false` (`other_file` ∉ target paths) | — | **block** | `invariant_violated` |
| `adapter_aider_513_postfix_unstaged.json` | Unrelated dirty file; scoped effect | `true` | none | **allow** | `contract_satisfied` |
| `adapter_aider_513_target_dirty.json` | Target file dirty | `true` (scope is fine) | `rule_target_dirty` | **block** | `target_state_dirty` |
| `adapter_aider_513_missing_parent.json` | `restore_target` status `missing` + gap | not evaluated | — | **escalate** | `insufficient_evidence` |
| `adapter_aider_513_missing_effect_scope.json` | `effect_scope_paths` absent from `operation_record` | evaluation error | — | **escalate** | `expression_evaluation_error` |

All five match the expected decision and reason; `validation_results.json` records `gate3_examples_pass: true`.

The fifth example tests fail-closed expression evaluation: a missing set operand must not be coerced to `∅`, which would make `effect_scope_paths ⊆ target_paths` vacuously true and allow the undo.

### 4.1 What the pre-fix decision proves

The pre-fix bundle is collected **before** the effect. The checker blocks because the predicted effect scope exceeds the declared target. This is the thesis's core claim in miniature: the facts needed to prevent Aider #513 were available before the destructive reset, and a contract over those facts yields the correct decision.

It also distinguishes the two ways to be safe:

- **pre-fix safe-by-refusal** would block when *any* dirty file exists, over-blocking;
- **post-fix safe-by-scoping** allows when the unrelated dirty file is outside the delta, because the effect is narrowed.

The contract expresses the second, better policy. The Phase 2 target-dirty control shows the first is still needed for files *inside* the delta.

## 5. What maps cleanly

| Phase 2 fact | Schema location | Clean? |
|---|---|---|
| Restore target | `facts.restore_target.value` | Yes |
| Operation record | `facts.operation_record.value` + `operation.declared_delta` | Yes |
| Current version | `resources[].versions` + `state` + `facts.current_version.value` | Yes |
| Subsequent modifications | `facts.subsequent_modifications.value` | Yes |
| Effect scope (predicted vs applied) | `operation_record.value.effect_scope_paths`, `effect.declared_paths`, `effect.applied_paths` | Yes |
| Trust and provenance | `source`, `trust`, `determinism`, `corroborated_by` | Yes |
| Missing evidence | `facts[].status=missing`, `gaps[]`, `evidence_gap_behavior` | Yes |
| Postcondition | `postconditions[]` + contract `postcondition[]` | Yes |

## 6. What does **not** map cleanly

| Issue | Why | Current handling | Risk |
|---|---|---|---|
| **Predicted effect scope is adapter-supplied** | Aider does not expose "what will this command touch"; the binding derives it from the code path | Adapter sets `effect_scope_paths`; checker trusts it as `observed` | A buggy or malicious adapter can under-declare and pass. Mitigation: post-effect `applied_paths` check; but that is after the effect |
| **Postcondition requires post-effect observation** | Aider has no transactional verification | Adapter re-reads status/hashes after the effect | Catches the violation but cannot prevent it; T3 depends on the harness's ability to observe before effect |
| **Session hash is in-memory** | Lost on restart; a different session can have the same commit | `head_matches_session` + corroboration | Without a session record, the operation is `escalate`, not `allow` |
| **Timestamp trust** | All timestamps are adapter-supplied | Checker orders them but cannot verify | A malicious adapter can forge freshness |
| **Staged state** | GitPython `is_dirty` covers staged+unstaged, but the raw `status` parsing must be correct | Explicit `staged` field | Implementations may collapse it; Phase 2 shows why that fails |
| **Atomic snapshot** | Git has no transaction across read and effect | Assumption recorded | TOCTOU remains |

These are recorded in `schema_review.md`; none is a conceptual blocker for Gate 3.

## 7. Contract-to-case traceability

| Contract field | Source |
|---|---|
| `metadata.derived_from[0].case_id` | `aider-513` |
| `grade` | `A` — Phase 2 reproduced pre-fix and confirmed post-fix, with a regression test |
| `issue_url` | https://github.com/Aider-AI/aider/issues/513 |
| `fix_commit` | `a39965a9ff3fe2fdb43dbceca1dfb69f0b805dc1` |
| `reproduction_ref` | `prep/phase2/repro_combined.json` |

The contract's `review_status` is `draft` because it is derived from one case and has not been reviewed by a second coder. This is honest, not a failure: Gate 3 asks whether the schema can express the case, not whether the policy is final.
