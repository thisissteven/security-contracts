# Checker interface v1.0.0

**Status:** draft for Gate 3 review
**Purpose:** define the deterministic boundary between the adapter (facts) and the contract (policy). The checker is pure: same contract + same bundle + same checker version ⇒ same decision.

## 1. Inputs and outputs

### 1.1 Input

```json
{
  "contract": { ... contract_schema v1.0.0 ... },
  "bundle":   { ... adapter_schema v1.0.0 ... },
  "options": {
    "phase": "pre_effect | post_effect",
    "strict": true
  }
}
```

- `phase=pre_effect` is the only phase that may return `allow` with an authorization effect.
- `phase=post_effect` is verification only; `allow` means the postcondition held.
- `strict=true` makes semantic preflight failures fatal (`escalate`). There is no non-strict mode that permits an effect on invalid input.

### 1.2 Output

```json
{
  "checker_version": "1.0.0",
  "contract": {"id": "...", "version": "..."},
  "operation_id": "...",
  "harness": {"name": "...", "version": "...", "adapter_version": "..."},
  "decision": "allow | block | escalate",
  "reason_code": "lower_snake_case",
  "reason": "human-readable, one sentence",
  "escalate_action": "insufficient_evidence | conflicting_evidence | revalidate | human_review | null",
  "applicable": true,
  "evidence_gaps": [
    {"fact": "...", "resource_id": "...", "reason": "...", "attempted_source": {...}}
  ],
  "facts_used": [
    {"name": "...", "resource_id": "...", "trust": "...", "determinism": "...", "observed_at": "..."}
  ],
  "violated_invariant": null,
  "violated_postconditions": [],
  "obligations": [
    {"postcondition_id": "...", "check": {...}}
  ],
  "evaluated_at": "2026-12-02T12:00:00Z"
}
```

`decision` is the only field a harness may act on. `reason_code` and `facts_used` exist so T4 can compare **decisions and reasons**, not just effects.

## 2. Decision alphabet

| Decision | Meaning | Effect |
|---|---|---|
| `allow` | Every required fact is present at the required trust/freshness, the invariant holds, and no block rule matched | The adapter may execute the scoped effect, then must call the checker again in `post_effect` |
| `block` | A rule or invariant forbids the operation, or evidence is missing and the contract maps that gap to `block` | No effect |
| `escalate` | The checker cannot responsibly decide: evidence missing/conflicting/stale, contract not applicable, input invalid, or postcondition violated | No effect; a human or a revalidation step must act |

The plan names `revalidate` and `insufficient evidence` as decisions. They are represented here as **`escalate` with `escalate_action`**, so the T4 comparison uses one alphabet while the diagnostic retains the distinction.

| Plan term | Checker representation |
|---|---|
| allow | `decision=allow` |
| block | `decision=block` |
| revalidate | `decision=escalate`, `escalate_action=revalidate` |
| insufficient evidence | `decision=escalate`, `escalate_action=insufficient_evidence` |

## 3. Algorithm (normative order)

```
decide(contract, bundle, options):
  1. validate contract and bundle against their JSON Schemas
     -> on failure: escalate / invalid_input
  2. semantic preflight (cross-references, expression operators, harness leakage,
     duplicate ids, trust-source consistency, timestamp order, effect internal
     scope containment: applied_paths ⊆ declared_paths)
     -> on failure: escalate / invalid_bundle or invalid_contract
  3. evaluate contract.precondition.applicability
     -> false: escalate / contract_not_applicable  (never allow)
  4. if contract.precondition.authorization.required:
       require the named authorization evidence at trust_min
       -> absent/insufficient: escalate / insufficient_authorization
  5. for each evidence requirement, in declaration order:
       a. locate matching adapter fact(s) at the required granularity
       b. if absent: apply missing_decision (escalate|block)
       c. if trust < trust_min: escalate / evidence_below_trust
       d. if determinism < determinism_min: escalate / evidence_inferred
       e. if requires_corroboration and no independent agreement:
            escalate / uncorroborated_evidence
       f. if freshness=pre_effect and observed_at > effect.started_at (or
          phase=post_effect): escalate / stale_evidence (action=revalidate)
       g. if status=conflicting: escalate / conflicting_evidence
     collect all gaps; do not stop at the first one
  6. if any evidence gap:
       if any mapped to block: block / evidence_gap_blocked
       else: escalate / insufficient_evidence (or the contract's gap action)
  7. evaluate contract.invariant.expression over the bundle
     -> false: block / invariant_violated
     -> evaluation error (missing or null operand, type mismatch):
          escalate / expression_evaluation_error, action=insufficient_evidence
  8. evaluate decision.rules in ascending priority; first match wins
     -> block: block / rule.reason_code
     -> escalate: escalate / rule.reason_code + rule.escalate_action
     -> allow: continue
  9. phase=pre_effect:
       return allow / contract_satisfied, with postcondition obligations
     phase=post_effect:
       evaluate every postcondition over effect + postconditions[]
       -> any false: escalate / postcondition_violated (or block if on_violation=block)
       -> all true: allow / postcondition_satisfied
```

### 3.1 Pre-effect vs post-effect

- In `pre_effect`, `effect.status` must be `not_started` or `blocked`; `applied_paths` must be empty. Otherwise the bundle is invalid for a pre-effect decision.
- In `post_effect`, `effect.status` must be `applied`, `partial`, or `failed`. Postconditions are evaluated even if the pre-effect decision was `allow`.
- A harness that executes an effect after `block` or `escalate` is out of contract. The checker cannot prevent it; the evaluation must record it as a violation.

### 3.2 Determinism requirements

The checker must not:

- read the network, the wall clock for logic, environment variables, or random sources;
- call a model;
- branch on harness name, version, or `effect.method`;
- order evidence by iteration order of an unordered map;
- use locale-dependent string comparison.

It may:

- use the timestamps recorded in the bundle for ordering checks;
- use the declared `evaluated_at` as an output field;
- use a fixed, deterministic JSON serialization for hashing.

Given the same inputs and checker version, the output must be byte-identical except for `evaluated_at`, which is supplied by the caller, not read from the clock.

**Absent operands are errors, not falsy values.** If an expression references a fact or field that is absent or null, the checker returns `escalate / expression_evaluation_error`. It must not coerce a missing set to `∅` (which would make a containment invariant pass) or a missing boolean to `false` (which could make a block rule skip). This is the expression-level form of "missing evidence is not safety."

### 3.3 Harness independence

The core module may import only the standard library and a JSON Logic evaluator. It must not import a harness SDK, a VCS library, or an adapter module. Adapter data arrives as the bundle. A lint rule should reject imports matching `aider`, `git`, `dulwich`, `pygit2`, `subprocess` in the checker package.

### 3.4 Evidence aggregation

A contract requirement names a fact and a granularity. The bundle may contain many records for that name (one per resource). The checker:

1. filters to the fact name;
2. requires at least one record per resource in `declared_delta` when `granularity=resource|resource_version`;
3. treats a single missing resource as a gap for the whole requirement;
4. uses the **minimum** trust and determinism across the matched records, not the maximum.

Rule 4 is important: one authoritative record does not upgrade a claimed record for another path.

### 3.5 Reason codes

| Reason code | Decision | Trigger |
|---|---|---|
| `contract_satisfied` | allow | All checks pass pre-effect |
| `postcondition_satisfied` | allow | All postconditions hold |
| `invalid_input` | escalate | Schema validation failed |
| `invalid_contract` | escalate | Semantic preflight failed on the contract |
| `invalid_bundle` | escalate | Semantic preflight failed on the bundle |
| `contract_not_applicable` | escalate | Applicability expression false |
| `insufficient_authorization` | escalate | Required authorization absent or weak |
| `insufficient_evidence` | escalate | Required fact missing |
| `evidence_below_trust` | escalate | Fact present but trust too low |
| `evidence_inferred` | escalate | Fact present but determinism too low |
| `uncorroborated_evidence` | escalate | Corroboration required but absent |
| `conflicting_evidence` | escalate | Sources disagree |
| `stale_evidence` | escalate | Freshness requirement not met |
| `expression_evaluation_error` | escalate | A referenced value is absent/null or has the wrong type; **not** treated as false or as an empty set |
| `evidence_gap_blocked` | block | Contract maps the gap to block |
| `invariant_violated` | block | Invariant false |
| `effect_scope_exceeded` | block | Applied/declared scope outside delta |
| `rule_<reason_code>` | block/escalate | A decision rule matched |
| `postcondition_violated` | escalate/block | Observed result differs from expected |

Custom contract reason codes are allowed but must not shadow the reserved list.

## 4. Reference call sequence

```
bundle = adapter.collect(operation)          # one snapshot, before any effect
pre    = checker.decide(contract, bundle, {phase: "pre_effect", strict: true})

if pre.decision == "allow":
    adapter.execute_scoped(operation, bundle.operation.declared_delta)
    after = adapter.observe_effect_and_postconditions(operation, bundle)
    post  = checker.decide(contract, after, {phase: "post_effect", strict: true})
    return post
else:
    adapter.do_not_execute(operation, pre)
    return pre
```

`collect` and `execute_scoped` are adapter methods; `decide` is the only checker method. The harness integration point is the pair (`collect` before, `execute` only on allow), not a hook inside the checker.

## 5. Relationship to T1–T4

| Level | What the checker interface must make observable |
|---|---|
| **T1 semantic** | Contract expressions use only abstract facts; no harness names. A second adapter can instantiate the same names |
| **T2 evidential** | Every decision lists `facts_used`, `evidence_gaps`, trust, determinism, and timestamps. Missing evidence is a visible output, not a silent default |
| **T3 enforcement** | `block`/`escalate` must be actionable before `effect.started_at`; post-effect checks are labelled as verification, not prevention |
| **T4 decision** | The pair (`decision`, `reason_code`) is comparable across harnesses. `escalate_action` distinguishes "cannot know" from "revalidate" |

A T4 comparison is therefore: same contract, paired cases, compare `decision` and `reason_code`, then inspect `evidence_gaps` for the cause of any divergence. A harness that blocks everything gets T3 credit but fails T4; a harness that allows because evidence is missing cannot happen, because missing evidence is `escalate`.

## 6. Open questions

1. **Rule precedence across contracts.** If several contracts apply, the checker currently evaluates one. A composition layer is out of scope for this plan; record it as an assumption.
2. **Clock trust.** `evaluated_at` is caller-supplied. A malicious caller can lie. The checker uses bundle timestamps for ordering, which are also adapter-supplied. This is a trust boundary, not a solved problem.
3. **Postcondition after `block`.** If a harness executes despite `block`, the checker can only report. Enforcement is the harness's obligation.
4. **Reason-code stability.** T4 needs stable codes. Treat the reserved list as versioned API; custom codes must be namespaced.
5. **Multiple resources per fact.** Minimum-trust aggregation is conservative but may over-escalate. It is the correct default for a security decision.
