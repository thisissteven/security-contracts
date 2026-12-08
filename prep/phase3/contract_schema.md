# Contract schema v1.0.0

**File:** `prep/phase3/contract_schema.json` (JSON Schema, draft 2020-12)
**Status:** draft for Gate 3 review
**Scope:** a harness-independent **state-recovery security contract**. It is declarative: required facts, an invariant, a decision policy, a postcondition. It must contain no harness API names; those belong to an adapter binding.

## 1. Object model

A contract answers five questions, in this order:

1. **Does this contract apply?** `precondition.applicability`
2. **Is the caller allowed to request the operation?** `precondition.authorization`
3. **What must be known before deciding?** `evidence[]`
4. **What must be true about the operation?** `invariant`
5. **What decision follows, and what must hold afterwards?** `decision`, `postcondition`

The decision is *derived* from the evidence and the invariant. It is not a field the adapter can set.

## 2. Field semantics

### 2.1 Identity and scope

| Field | Meaning | Rule |
|---|---|---|
| `schema_version`, `contract_version` | Version of the schema and of the contract document format | Both `"1.0.0"` in this draft |
| `id` | Stable contract id | `[a-z0-9][a-z0-9._-]{2,127}` |
| `version` | Semantic version of this contract | SemVer; a weakening edit must bump the major or minor part and be reviewed |
| `title`, `description` | Human documentation | Non-empty |
| `scope.operation_kinds` | Abstract operation kinds the contract governs (`undo`, `rollback`, `restore`, `resume`) | Must use abstract names, never harness verbs |
| `scope.resource_kinds` | Abstract resource kinds (`file`, `record`, `checkpoint`) | No harness-specific kinds |
| `scope.harness_classes` | Optional classes the contract was validated on | Informational; does not restrict applicability by itself |
| `scope.exclusions` | Explicit non-goals | Required to be non-empty in a reviewed contract |

### 2.2 Assumptions and failure modes

`assumptions` is a non-empty list of conditions the contract relies on but does not enforce (for example "single writer between evidence snapshot and effect"). A contract whose assumption is violated is not thereby safe; the checker must treat a violated assumption as a gap if it can observe it.

`failure_modes` uses the five modes from the proposal plus `none_observed`:

- `missing_fact` — the harness cannot supply a required fact;
- `granularity_mismatch` — the harness supplies the fact at a coarser level than required;
- `effect_point_mismatch` — the effect happens at a different point than the check;
- `authority_lattice_mismatch` — a fact trusted in one harness is untrusted in another;
- `timing_mismatch` — the fact is read too early or too late.

### 2.3 Precondition

```json
"precondition": {
  "applicability": {"language": "jsonlogic/1.0+sets", "expression": {...}},
  "authorization": {"required": true, "required_roles": ["workspace_owner"], "evidence": "authorization"}
}
```

- `applicability` is a pure expression over the operation and resource identity. **If it is false, the checker does not return `allow`** — it returns `escalate` with reason `contract_not_applicable`, because no contract authorizes the effect. See `checker_interface.md` §3.
- `authorization.required = false` is allowed for local interactive harnesses where the operating-system user is the principal. The reason must be in `assumptions`.

### 2.4 Evidence requirements

Each entry names a fact the adapter must supply:

| Field | Meaning |
|---|---|
| `fact` | Canonical fact name; must match an adapter `facts[].name` |
| `fact_kind` | One of the canonical kinds (restore target, operation record, current version, subsequent modifications, authorization, resource identity, timing, postcondition observation, custom) |
| `required` | If true, absence forces the contract's `missing_decision` |
| `granularity` | `operation`, `resource`, `resource_version`, or `global`. The adapter must supply at least the named granularity; coarser is a `granularity_mismatch` gap |
| `trust_min` | Minimum rung on the trust lattice |
| `determinism_min` | `deterministic` or `inferred` |
| `freshness` | `pre_effect`, `at_decision`, or `post_effect`. A fact observed after the effect cannot satisfy a `pre_effect` requirement |
| `requires_corroboration` | If true, one source is a claim; a second independent source must agree |
| `missing_decision` | `escalate` or `block`. **`allow` is not in the enum** — missing evidence can never authorize an effect |
| `acceptable_sources` | Source kinds that count as independent for this fact |

**Trust lattice (ordered):**

```
claimed  <  inferred  <  derived  <  observed  <  authoritative
```

- `claimed` — an agent or user assertion with no independent check;
- `inferred` — a heuristic conclusion from other facts;
- `derived` — a deterministic computation over authoritative facts;
- `observed` — read directly from harness state at the boundary;
- `authoritative` — an external source of truth that can be re-read (object store, manifest).

Agent self-report can never satisfy a requirement with `trust_min` above `claimed`, and a core recovery contract should set `trust_min >= observed`.

### 2.5 Invariant

The condition that must hold for the operation to proceed. It is expressed in a restricted, pure language and may reference only adapter facts, resources, effect, and postconditions. It must not reference harness classes or call harness functions.

The reference subset:

| Operator | Meaning |
|---|---|
| `and`, `or`, `not` | Boolean |
| `==`, `!=`, `<`, `<=`, `>`, `>=` | Comparison |
| `in` | Membership |
| `subset` | `left ⊆ right` (custom set operator) |
| `disjoint` | `left ∩ right = ∅` (custom set operator) |
| `all`, `some` | Predicate over an array; item fields referenced with `var` |
| `count_where` | Count items satisfying a predicate (custom) |
| `var` | Read a value from the evidence bundle |

Unknown operators are a **schema-review failure**, not a runtime surprise: the checker preflight rejects them.

### 2.6 Decision

```json
"decision": {
  "default": "allow",
  "precedence": "first_match_by_priority",
  "evidence_gap": "escalate",
  "rules": [
    {"id": "D1", "priority": 10, "when": {...}, "decision": "block", "reason_code": "collateral_state_at_risk", "reason": "..."}
  ]
}
```

- `rules` are evaluated in ascending `priority`; the first match wins.
- The primary decision enum is **`allow` / `block` / `escalate`**, matching the proposal.
- The plan's `revalidate` and `insufficient evidence` are represented as `escalate` plus `escalate_action` (`revalidate`, `insufficient_evidence`, `conflicting_evidence`, `human_review`). This keeps one decision alphabet across T4 comparisons while preserving the reason.
- A rule with `decision: escalate` **must** carry `escalate_action` (enforced by `if/then`).
- `default` may be `allow` or `block`; it may not be `escalate` because the gap path already handles absence.
- `evidence_gap` is `escalate` or `block`; it may not be `allow`.

### 2.7 Evidence-gap behavior

A required block that maps each gap class to `escalate` or `block`, plus `never_allow_on_gap: true` (a `const`, so a contract that tries to set it false is invalid). This is the machine-checkable form of "missing evidence is not safety."

### 2.8 Postcondition

A list of checks evaluated **after** the effect, against `effect` and `postconditions` in the adapter bundle. `on_violation` is `block` or `escalate`, never `allow`. Because the effect has already happened, `escalate` is the normal response: the checker records the violation and requires recovery; `block` is only meaningful for harnesses that can still roll back.

### 2.9 Metadata

`derived_from` is the traceability link to the corpus: `case_id`, evidence `grade` A–D, issue URL, fix commit, reproduction reference. A contract derived only from a C/D case may be `draft`; a reviewed contract requires at least one A/B case.

## 3. Validation rules

### 3.1 JSON Schema (machine)

All of the following are enforced by `contract_schema.json`:

1. Required top-level blocks are present.
2. `missing_decision`, `evidence_gap`, `on_violation`, and every gap behavior exclude `allow`.
3. `never_allow_on_gap` is `true`.
4. A rule with `decision: escalate` has an `escalate_action`.
5. `derived_from[].grade` is A–D; `fix_commit` is hex.
6. No additional properties at any level (typos fail).

### 3.2 Semantic preflight (checker, not JSON Schema)

JSON Schema cannot check cross-references or expression meaning. The checker must reject a contract before use if any of these hold:

1. **Duplicate evidence id** or duplicate rule id.
2. **Undefined fact reference:** a `var` path in any expression names a fact not declared in `evidence[]` (except `resources`, `effect`, `postconditions`, `operation`).
3. **Harness leakage:** an expression or scope value contains a harness API name (`git`, `commit`, `index`, `checkout`, `aider`, `repo`). The contract must be expressible without them.
4. **Non-total rule order:** duplicate priorities, or a gap in the intended ordering that the author cannot explain.
5. **Unreachable rule:** a rule whose `when` is literally `true` after a higher-priority rule with the same decision.
6. **Weakening edit:** a version bump that removes an evidence requirement, lowers `trust_min`, or changes `missing_decision` from `block` to `escalate` without a major version change and review note.
7. **Unknown operator** in any expression.

## 4. Invalid contract examples

### 4.1 Missing evidence may not authorize (schema-invalid)

```json
{
  "evidence": [{
    "id": "E1", "fact": "restore_target", "fact_kind": "restore_target",
    "description": "x", "required": true, "granularity": "operation",
    "trust_min": "observed", "determinism_min": "deterministic",
    "freshness": "pre_effect", "missing_decision": "allow",
    "acceptable_sources": ["vcs_object_store"]
  }]
}
```

Rejected: `missing_decision` enum is `escalate|block`.

### 4.2 Gap flag disabled (schema-invalid)

```json
"evidence_gap_behavior": {"never_allow_on_gap": false, ...}
```

Rejected: `const: true`.

### 4.3 Harness-specific invariant (semantic-invalid)

```json
"invariant": {"expression": {"eq": [{"var": "git_head"}, "abc123"]}}
```

Rejected by preflight rule 3: the contract names a harness mechanism, so it cannot be harness-independent. The Aider mapping must express the same condition over `restore_target`/`current_version` facts.

### 4.4 Postcondition that allows (schema-invalid)

```json
"postcondition": [{"id": "P1", "description": "x", "check": {...}, "on_violation": "allow"}]
```

Rejected: `on_violation` enum is `block|escalate`.

### 4.5 Default allow with no rules (schema-invalid)

```json
"decision": {"default": "allow", "precedence": "first_match_by_priority", "evidence_gap": "escalate", "rules": []}
```

Rejected: `rules` has `minItems: 1`. A contract that always allows is not a security contract.

## 5. Design decisions and open questions

| Decision | Rationale | Open question |
|---|---|---|
| One decision alphabet `allow/block/escalate` | T4 compares decisions across harnesses; more labels make equivalence reporting noisy | Should `revalidate` be a first-class fourth label for T4? Current answer: no, it is `escalate` + action |
| Trust lattice with five rungs | Mirrors PACT L0–L3 and ref20's evidence contract, but makes "claimed" explicit | Is `observed` always stronger than `derived`? A deterministic derivation from authoritative facts may be stronger than a single runtime read |
| Evidence requirements are per fact, not per field | Keeps the schema small and lets adapters map many resources to one fact name | A contract may need per-resource trust; currently expressed through `granularity` + adapter records |
| Postcondition is separate from invariant | Invariant is pre-effect; postcondition is the actual result | A harness that cannot observe post-state will always escalate; this is intended |
| `derived_from` is required | Every contract must be traceable to a graded case | A purely top-down contract would need a synthetic `case_id`; future schema may allow `derivation: "principle"` |

## 6. What this schema deliberately does not express

- **Harness API calls.** No `git`, no `checkpoint()`, no `restore()`.
- **Timing enforcement.** It can require `pre_effect` freshness; it cannot guarantee the adapter reads atomically.
- **Trust elevation.** It cannot say "trust this adapter"; trust is per fact.
- **Effect execution.** The contract constrains and checks; the adapter executes.
- **A policy language for arbitrary code.** The expression subset is intentionally small and pure.
