# Phase 3 gate decision

**Date:** 2026-12-02
**Scope:** contract schema, adapter schema, checker interface, illustrative Aider mapping, schema review. No corpus screening, no full contract construction, no Harness B integration.

## Decision

**PASS**

Both schemas validate, the contract expresses the candidate Aider #513 safety condition, the adapter represents every fact Phase 2 marked available and every missing-evidence case, and the checker interface is deterministic and harness-independent. The illustrative mapping produces the expected `block` / `allow` / `block` / `escalate` decisions.

## Criterion-by-criterion check

| # | Criterion (plan.md Phase 3) | Evidence | Result |
|---|---|---|---|
| 1 | Both JSON schemas validate | `validation_results.json`: `schema_checks.contract=valid`, `schema_checks.adapter=valid` (Draft 2020-12 `check_schema`) | **PASS** |
| 2 | Contract schema can express the Aider #513 candidate safety condition | `examples/contract_aider_513.json`: scope containment invariant, target-dirty rule, version-drift rule, stale-record escalation, postconditions, gap behavior. Validated by schema and semantic preflight | **PASS** |
| 3 | Adapter schema can represent every fact marked available in Phase 2, and explicitly represent unavailable facts | `examples/adapter_*`: restore target, operation record, current version (four version slots, staged/dirty), subsequent modifications, authorization, effect scope, postconditions; `missing_parent` uses `status=missing` + `gaps[]` | **PASS** |
| 4 | Checker interface is deterministic and harness-independent | `checker_interface.md`: pure inputs, fixed decision order, one alphabet, no network/model/clock/harness branch, import ban, minimum-trust aggregation | **PASS** |
| 5 | Illustrative mapping exposes no conceptual blocker | `aider_mapping_example.md`: all seven mapping categories clean; six limitations recorded as trust/enforcement issues, not expressiveness failures | **PASS** |
| 6 | Missing evidence is explicitly representable and cannot allow | Three mechanisms: fact `status=missing` (no value allowed by schema), `gaps[]`, and `missing_decision`/`evidence_gap_behavior`/`never_allow_on_gap` all excluding `allow`. Missing-parent example → `escalate / insufficient_evidence` | **PASS** |
| 7 | Invalid contracts are rejected for the right reason | 5/5 invalid examples rejected (`missing_decision=allow`, `never_allow_on_gap=false`, `on_violation=allow`, missing-with-value, present-without-value) | **PASS** |
| 8 | Reference decisions match expectations | `prefix_unstaged → block (invariant_violated)`, `postfix_unstaged → allow`, `target_dirty → block (target_state_dirty)`, `missing_parent → escalate (insufficient_evidence)`, `missing_effect_scope → escalate (expression_evaluation_error)`; `gate3_examples_pass: true` | **PASS** |

## What Phase 3 established

1. **The schemas are expressive enough for the case.** The candidate contract is stated without Git terms; the Aider binding maps commits, paths, and status into abstract facts without changing the contract.
2. **The failure is representable before the effect.** The pre-fix adapter's predicted effect scope is wider than the restore target; the invariant blocks it before `effect.started_at`.
3. **Missing evidence has a first-class, non-safe representation.** A missing parent produces `escalate`, not `allow`, through three independent schema mechanisms.
4. **The decision alphabet is T4-ready.** `allow` / `block` / `escalate` plus `reason_code` and `escalate_action` lets a later comparison ask whether two harnesses decided the same thing for the same reason.
5. **The invalid examples fail for the intended reason**, so the schema is not merely permissive.

## Recorded limitations (carried forward, not Gate 3 failures)

| Limitation | Consequence | Where recorded |
|---|---|---|
| `effect_scope_paths` is an adapter prediction | A malicious adapter could under-declare and pass the pre-effect check; post-effect verification catches but does not prevent | `schema_review.md` §4.2, `aider_mapping_example.md` §6 |
| Timestamps and trust are adapter-supplied | Freshness and trust cannot be independently verified by the checker | `checker_interface.md` §6.2 |
| No multi-resource atomicity | Concurrent or transactional operations are an assumption | `contract_schema.md` §5, `schema_review.md` §4.3 |
| No cross-contract composition | Individually safe contracts may compose unsafely (ref25) | `schema_review.md` §4.4 |
| Authorization is a flat role list, not a lattice | Authority-lattice transfer failure cannot be fully expressed (ref26) | `schema_review.md` §4.6 |
| Postcondition violation has no recovery procedure | The contract can detect and escalate; it cannot restore | `contract_schema.md` §2.8 |

These are threats to validity for the thesis, not reasons to change the schema before the corpus exists. Changing them now would encode assumptions from a single case.

## Final gate

All three gates pass:

| Gate | Decision | Evidence |
|---|---|---|
| Gate 1 — not pre-empted; Aider evidence sufficient | **PASS** | `prep/phase1/gate_decision.md` |
| Gate 2 — deterministic reproduction; facts extractable | **PASS** | `prep/phase2/gate_decision.md`, `repro_combined.json` |
| Gate 3 — schemas validated | **PASS** | this document, `validation_results.json` |

Per `plan.md`, the next permitted step is failure-case screening (15–20 cases). **It is not started here.** This plan stops at the gate and hands the decision to the human.

## Next action (outside this plan)

1. Human review of the narrowed novelty claim in `prep/phase1/gap_memo.md` §4.
2. Human review of the Phase 3 limitations, especially adapter honesty and `effect_scope_paths`.
3. If approved, begin corpus screening with the contract schema fixed; do not modify the schema to fit individual cases without a versioned review.
