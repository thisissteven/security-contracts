# Phase 3 schema review

**Question.** Are `contract_schema.json` and `adapter_schema.json` sufficient to express the candidate Aider #513 safety condition and every fact Phase 2 marked available, with missing evidence explicitly representable?

**Answer: yes, with recorded limitations.** All acceptance criteria pass. The limitations are about enforcement and trust, not about expressiveness.

## 1. Validation evidence

| Check | Method | Result |
|---|---|---|
| Contract schema is valid Draft 2020-12 | `Draft202012Validator.check_schema` | **valid** |
| Adapter schema is valid Draft 2020-12 | same | **valid** |
| Valid contract example | schema validation | **valid** |
| Five valid adapter examples | schema validation | **valid** |
| Invalid examples rejected | schema validation | **5/5 rejected for the intended reason** |
| Semantic preflight | cross-reference + leakage + scope checks | **ok** for contract and all four adapters |
| Decisions | minimal reference evaluator | `block`, `allow`, `block`, `escalate`, `escalate` — all as expected |
| Gate 3 example flag | `validation_results.json` | **`gate3_examples_pass: true`** |

Files: `prep/phase3/validate_schemas.py`, `prep/phase3/validation_results.json`, `prep/phase3/validation.log`.

## 2. Expressiveness tests

### 2.1 Candidate safety condition

The contract expresses "restore only the delta; preserve collateral state; escalate on missing evidence" using abstract facts. The invariant is one set-inclusion:

```
effect_scope_paths ⊆ restore_target.target_paths
```

The pre-fix adapter fails it; the post-fix adapter passes it. No Git term appears in any contract expression (checked by preflight).

### 2.2 All four required facts

| Fact | Expressible? | Where |
|---|---|---|
| Restore target | Yes | `facts.restore_target.value` |
| Operation record | Yes | `facts.operation_record.value` + `operation.declared_delta` |
| Current version | Yes | `resources[].versions` + `state` + `facts.current_version.value` |
| Subsequent modifications | Yes | `facts.subsequent_modifications.value` |
| Authorization | Yes (optional) | `operation.principal` + `facts.authorization` |
| Effect scope | Yes | `operation_record.value.effect_scope_paths`, `effect.declared_paths`, `effect.applied_paths` |
| Postcondition | Yes | `postconditions[]` + contract `postcondition[]` |

### 2.3 Missing evidence

Three representations, all exercised:

1. `facts[].status = "missing"` with no `value` (schema-enforced);
2. `gaps[]` with `reason`, `attempted_source`, `retryable`;
3. contract `evidence_gap_behavior` + per-requirement `missing_decision`, both excluding `allow`.

The missing-parent example yields `escalate / insufficient_evidence`.

### 2.4 Staged vs unstaged

The `state` object keeps `dirty` and `staged` separate and the `versions` object keeps index and worktree separately. The Phase 2 staged failure is therefore expressible without a schema change.

## 3. Ambiguities found

| # | Ambiguity | Why it matters | Resolution in v1.0.0 | Residual risk |
|---|---|---|---|---|
| 1 | **Two notions of scope**: `operation.declared_delta` (what the user asked to undo) vs `effect.declared_paths` (what the implementation will touch) | If they must be equal, the pre-fix failure looks like an invalid bundle instead of a policy violation | Kept distinct. Preflight requires only `applied ⊆ declared`; the invariant compares the predicted effect to the restore target. Documented in `adapter_schema.md` §3.6/§5.2 | A reviewer may still read them as one; the names should be documented in the thesis glossary |
| 2 | **`revalidate` vs `insufficient evidence`** | The plan names both as decisions; the proposal uses only allow/block/escalate | One alphabet (`allow/block/escalate`) plus `escalate_action` | T4 reason matching must compare the action, not only the decision |
| 3 | **Trust ordering of `observed` vs `derived`** | A deterministic derivation may be stronger than a single runtime read | Fixed order: claimed < inferred < derived < observed < authoritative | Debatable; a contract can require `authoritative` when needed |
| 4 | **Per-resource trust aggregation** | One strong fact could mask a weak one | Checker uses the minimum trust across matched records (interface §3.4) | Conservative, may over-escalate |
| 5 | **`effect_scope_paths` is a prediction** | Aider does not expose a planned effect | Adapter derives it from the implementation; trust is `observed` | The load-bearing trust assumption of the whole mapping |
| 6 | **Timestamps are adapter-supplied** | Freshness checks can be spoofed | Checker orders them; cannot verify | Trust boundary, not solved |
| 7 | **Contract applicability false → escalate** | An out-of-scope operation now escalates rather than falling back to harness default | Fail-closed | Could cause operational friction; deliberate |
| 8 | **`default: allow`** | A contract with no matching rule allows | Required `rules.minItems=1` and an invariant | A weak contract can still be weak; schema cannot measure quality |
| 9 | **Applicability may use a required evidence fact** | If `operation_record` is missing, the applicability expression evaluates to non-true and the checker escalates `contract_not_applicable` before it reports `insufficient_evidence` | Still fail-closed, but the reason is less precise | T4 reason comparison could see a spurious `contract_not_applicable`; checker should prefer evidence gaps when applicability is indeterminate |

## 4. What the schema cannot represent

These are recorded as limitations, not patched in this plan.

1. **Enforcement of timing.** The schema can require `freshness=pre_effect`; it cannot make the adapter read atomically or prevent a concurrent writer between check and effect. This is an assumption.
2. **Adapter honesty.** `effect_scope_paths`, timestamps, and `trust` are claims. The checker can cross-check some (applied paths, corroboration) but not all. A malicious adapter can under-declare scope and pass the pre-effect check.
3. **Multi-resource atomicity.** One bundle per operation; no field expresses "these resources change together or not at all". Recorded as an assumption for now.
4. **Cross-contract composition.** The interface evaluates one contract. `prep/phase1/paper_notes_ref25_compositional.md` shows that individually safe policies can compose unsafely, so this is a real limitation for the corpus phase, not just a schema nicety.
5. **Non-file resources.** `resource_kinds` is open, but the only worked example is a file. A checkpoint/record binding may need fields for opaque handles; `content_kind: opaque` and `version.algorithm: opaque` are the current escape hatch.
6. **Authorization model.** `required_roles` is a flat list, not a lattice. Phase 1 ref26 shows authority-lattice mismatches are a real transfer failure; the schema can record roles but not compare lattices.
7. **Recovery after a violated postcondition.** `on_violation` says `block` or `escalate`; it does not say how to recover. That is intentionally out of scope for Gate 3.

## 5. Schema changes made during the review

| Change | Reason |
|---|---|
| Added `requires_corroboration` + `corroborated_by` | F2's session hash is a claim; the contract needs to require a second source |
| Added `staged` next to `dirty` | Phase 2's staged case is a distinct failure the pre-fix guard missed |
| Added four version slots (`worktree`, `index`, `head`, `restore_base`, `operation_post`) | One hash per path cannot express the staged case or the restore target |
| Added `status` + `if/then` on `facts[]` | Prevents a missing fact from carrying a fabricated value |
| Added `gaps[]` separate from facts | Allows a gap to be reported even when no fact record exists |
| Added `escalate_action` | Preserves the plan's `revalidate` / `insufficient evidence` without expanding the T4 alphabet |
| Added `on_violation` enum without `allow` | A failed postcondition must never be treated as success |
| Added `never_allow_on_gap` const | Makes "missing evidence is not safety" machine-checkable |
| Added `metadata.derived_from` | Traceability from contract to graded case is a thesis requirement |
| Added semantic preflight rules | JSON Schema cannot express cross-references or harness leakage |
| Treat absent operands as evaluation errors | A missing set coerced to `∅` would make a containment invariant vacuously true; the checker now escalates `expression_evaluation_error` |

## 6. Review of the invalid examples

| Example | Intended failure | Actual failure | Correct? |
|---|---|---|---|
| `contract_missing_allow.json` | `missing_decision: allow` rejected | enum violation | Yes |
| `contract_gap_false.json` | `never_allow_on_gap: false` rejected | const violation | Yes |
| `contract_postcondition_allow.json` | `on_violation: allow` rejected | enum violation | Yes |
| `adapter_missing_with_value.json` | missing fact carries a value | `if/then` violation | Yes |
| `adapter_present_without_value.json` | present fact lacks a value | required-property violation | Yes |

The errors are the intended ones, not incidental schema failures.

## 7. Fit with the proposal's HEM and T1–T4

| Proposal element | Schema support | Gap |
|---|---|---|
| **HEM worksheet** (what facts, granularity, when, source) | `evidence[]` (fact, granularity, freshness, sources) + adapter `source`/`trust`/`determinism` | No field for "why the harness cannot expose it"; `gaps[].reason` is the closest |
| **T1 semantic** | Abstract contract expressions; harness-leakage check | No automatic equivalence checker between two adapters' fact names; must be manual/structural |
| **T2 evidential** | `facts_used`, `evidence_gaps`, trust, determinism | No metric field; the evaluation layer computes completeness from these |
| **T3 enforcement** | `block`/`escalate` before `effect.started_at`; post-effect verification | Cannot prove the harness obeyed; only records |
| **T4 decision** | `decision` + `reason_code` + `escalate_action` | No tolerance field; T4 tolerance is an evaluation design choice, not a schema field |

## 8. Verdict

The schemas pass Gate 3:

- both validate;
- the contract expresses the candidate condition;
- the adapter represents every Phase 2 available fact and explicitly represents missing facts;
- the checker interface is deterministic and harness-independent;
- the illustrative mapping exposes no conceptual blocker.

The limitations in §4 are real but belong to the corpus/evaluation phase (composition, authorization lattice, adapter honesty, atomicity), not to Gate 3's expressiveness question. They should be carried into the thesis as stated assumptions and threats to validity.
