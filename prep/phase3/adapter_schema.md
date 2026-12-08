# Adapter schema v1.0.0

**File:** `prep/phase3/adapter_schema.json` (JSON Schema, draft 2020-12)
**Status:** draft for Gate 3 review
**Scope:** the evidence bundle a harness adapter produces for one recovery operation. It carries facts and provenance; it **does not decide**. The checker consumes it together with a contract.

## 1. Why a separate schema

The contract must be portable; the harness must not be. Keeping the two apart gives three properties:

1. the contract can be frozen before a second harness is touched (the thesis's transfer design);
2. the adapter can be changed without re-validating the security logic;
3. a missing or low-trust fact has a concrete place to live, so "the adapter could not tell" is representable rather than silently absent.

The adapter schema therefore contains **no decision field** and **no contract id**.

## 2. Bundle structure

```
{
  schema_version, adapter_version,
  harness,          # which harness, which version, which adapter
  operation,        # what was requested, by whom, with what declared delta
  resources[],      # every resource in scope, with versions and state
  facts[],          # operation-level and derived facts
  gaps[],           # explicit missing/unreadable/conflicting/stale evidence
  effect,           # declared vs applied paths, status, timing
  postconditions[]  # observed results after the effect
}
```

## 3. Field semantics

### 3.1 `harness`

| Field | Meaning |
|---|---|
| `name`, `version` | The harness's own identity |
| `source_commit` | Exact source revision, if open source |
| `adapter_name`, `adapter_version` | The binding's identity |
| `platform` | OS/architecture, because path and file semantics differ |

The pair (`version`, `source_commit`) is required practice: a reported version can be a development string (`0.26.2-dev`), while the commit is exact. Phase 1's ref27 shows why an unpinned harness identity is a security problem.

### 3.2 `operation`

| Field | Meaning |
|---|---|
| `id` | Unique operation instance |
| `kind` | Abstract kind (`undo`, `rollback`, `restore`, `resume`) |
| `requested_at` | When the user or agent requested it |
| `principal` | Who requested it, roles, trust of the identity claim, source |
| `declared_delta.paths` | The paths the operation says it will modify |
| `declared_delta.scope_hash` | A digest binding the declaration to the evidence snapshot |
| `parameters` | Operation-specific parameters, opaque to the checker |

`declared_delta` is the adapter's **claim** about scope. The checker compares it with `effect.applied_paths` after the effect; the claim alone never authorizes anything.

### 3.3 `resources[]`

One record per resource the contract may reason about. Required:

| Field | Meaning |
|---|---|
| `id` | Stable resource id within the bundle |
| `kind` | Abstract kind (file, record, checkpoint) |
| `locator` | Harness-level address (path, record key) |
| `path`, `previous_path` | Path form, when the resource is a filesystem object; `previous_path` supports renames |
| `exists` | Whether the resource exists at observation time |
| `content_kind` | `file`, `symlink`, `submodule`, `lfs_pointer`, `opaque` |
| `state` | `in_delta`, `dirty`, `staged`, `untracked`, optional `ignored` |
| `versions` | Any of `worktree`, `index`, `head`, `restore_base`, `operation_post`, each `{algorithm, value}` |
| `observed_at` | When this record was read |
| `source` | Where it was read from (`kind`, `locator`, optional `adapter_function`) |
| `trust` | Trust rung for this record |
| `determinism` | `deterministic` or `inferred` |

A present resource must have at least one version (`if exists=true then versions.minProperties=1`), because a path without a version cannot support a preservation claim.

**Why both `dirty` and `staged`:** Phase 2 shows the pre-fix Aider guard used an unstaged-only query and therefore missed a staged unrelated change. Collapsing both into "dirty" would lose the exact distinction that caused the failure. `kind` is not an enum because a resource can be staged *and* dirty; the booleans compose.

**Why separate version slots:** the same path can have four different contents at once (worktree, index, HEAD, restore base). The staged scenario differs only in the index slot. A single `hash` field cannot express it.

### 3.4 `facts[]`

Operation-level facts that are not per-resource state. Required: `name`, `fact_kind`, `status`, `granularity`, `source`, `trust`, `determinism`, `observed_at`.

| Field | Meaning |
|---|---|
| `name` | Canonical name the contract references |
| `fact_kind` | Same enum as the contract's evidence requirements |
| `status` | `present`, `missing`, `conflicting`, `stale` |
| `granularity` | Must be at least the contract's required granularity |
| `resource_id` | Set when the fact is about one resource |
| `value` | Present iff `status = present` (enforced) |
| `corroborated_by` | Independent sources that agree; used when a contract sets `requires_corroboration` |

The `if/then` pair enforces the key discipline:

- `status: present` → `value` is required;
- `status: missing|conflicting|stale` → `value` is **forbidden**.

A "missing" fact that still carries a value is a contradictory bundle and fails schema validation. This prevents the common failure mode where an adapter fills a default and the checker treats it as evidence.

### 3.5 `gaps[]`

Explicit evidence gaps, separate from facts, so the checker can report **why** something is missing even when the fact record is absent entirely.

| Field | Meaning |
|---|---|
| `fact` | The fact name that could not be supplied |
| `resource_id` | Optional resource |
| `reason` | `missing`, `unreadable`, `conflicting`, `stale`, `unsupported`, `ambiguous` |
| `attempted_source` | The source that was tried, with a concrete locator |
| `retryable` | Whether a retry could plausibly succeed |
| `observed_at` | When the attempt happened |
| `detail` | Free text for the operator |

### 3.6 `effect`

| Field | Meaning |
|---|---|
| `declared_paths` | What the operation said it would touch |
| `applied_paths` | What it actually touched |
| `method` | Adapter-local label (`scoped_restore`, `whole_tree_reset`); the checker must not branch on it |
| `status` | `not_started`, `blocked`, `applied`, `partial`, `failed` |
| `started_at`, `finished_at` | Null before execution; strings when applied/partial |

The checker's pre-effect scope rule is `effect.declared_paths ⊆ restore_target.target_paths`; the post-effect rule is `effect.applied_paths ⊆ effect.declared_paths`. `effect.declared_paths` may legitimately exceed `operation.declared_delta.paths` — that is exactly the pre-fix Aider #513 case, and the invariant must block it rather than the bundle being declared invalid.

### 3.7 `postconditions[]`

One record per checked resource:

`expected_version`, `observed_version` (nullable), `expected_state`, `observed_state`, `ok`, `checked_at`, `source`, `trust`, `determinism`.

A null `observed_version` with `ok: false` is the correct representation of "the resource cannot be read after the effect"; it must not be encoded as `ok: true`.

## 4. Mapping required facts to fields

| Contract fact | Adapter representation | Aider source |
|---|---|---|
| Restore target | `facts[name=restore_target].value` with base, parent, target paths, snapshot ref | `HEAD`, `HEAD~1`, `diff` |
| Operation record | `facts[name=operation_record].value` + `operation.declared_delta` | session field + commit metadata |
| Current version | `resources[].versions` + `state` | `status`, `rev-parse`, file hash |
| Subsequent modifications | `facts[name=subsequent_modifications].value` (complement list) or per-resource `state` | `status --porcelain` |
| Authorization | `operation.principal` + `facts[name=authorization]` | local CLI session |
| Effect scope | `operation.declared_delta` before; `effect` after | command implementation |
| Postcondition | `postconditions[]` | post-effect `status` + hashes |

## 5. Validation rules

### 5.1 JSON Schema (machine)

1. All top-level blocks present.
2. `facts[].status=present` requires `value`; non-present forbids it.
3. Present resources have at least one version.
4. `effect.status=applied|partial` requires timestamps.
5. `version.algorithm` is from a fixed enum; `trust` and `determinism` from fixed enums.
6. Unknown properties are rejected.

### 5.2 Semantic preflight (checker, not JSON Schema)

1. **Every resource id referenced by a fact, gap, or postcondition exists.**
2. **No duplicate resource ids, fact names per resource, or postcondition ids.**
3. **Coverage:** every path in `operation.declared_delta` has a resource with `state.in_delta=true` and a version; if `effect.applied_paths` is non-empty, every applied path has a resource.
4. **Gap consistency:** a `missing` fact has a matching `gaps[]` entry; a present fact has no gap for the same fact/resource.
5. **Timestamp order:** `operation.requested_at ≤ facts[].observed_at ≤ effect.started_at ≤ effect.finished_at ≤ postconditions[].checked_at` where the fields exist. A pre-effect fact observed after `effect.started_at` is stale.
6. **Scope containment:** `effect.applied_paths ⊆ effect.declared_paths`. A `declared_paths` set wider than `operation.declared_delta.paths` is **not** a bundle error; it is the fact the contract's invariant evaluates. The checker blocks on the invariant, so the block reason is `invariant_violated`, not `invalid_bundle`.
7. **Trust is not inferred:** a fact with `source.kind=agent_claim` cannot carry `trust` above `claimed`, and a fact without an independent source cannot carry `authoritative`.
8. **No decision leakage:** the adapter schema has no decision field; if a future adapter adds one, the checker ignores it.

## 6. Invalid bundle examples

### 6.1 Missing evidence with a fabricated value (schema-invalid)

```json
{"name": "restore_target", "status": "missing", "value": {"parent": "unknown"}, ...}
```

Rejected: a non-present fact may not have `value`.

### 6.2 Present fact with no value (schema-invalid)

```json
{"name": "current_version", "status": "present", ...}
```

Rejected: present requires `value`.

### 6.3 Resource without a version (schema-invalid when `exists=true`)

```json
{"id": "R1", "exists": true, "versions": {}, ...}
```

Rejected: `minProperties: 1`.

### 6.4 Untrusted claim marked authoritative (semantic-invalid)

```json
{"source": {"kind": "agent_claim", "locator": "assistant message"}, "trust": "authoritative"}
```

Rejected by preflight rule 7: agent self-report cannot be authoritative.

### 6.5 Effect wider than declaration (semantic-invalid)

`operation.declared_delta.paths = ["a.txt"]` but `effect.applied_paths = ["a.txt","b.txt"]`.

Rejected by preflight rule 6; the checker escalates and reports `effect_scope_exceeded`.

## 7. Open questions

| Question | Current position |
|---|---|
| Should the adapter declare the **planned** effect scope before execution, or only the **applied** scope after? | Both: `declared_delta` and `effect.declared_paths` before, `effect.applied_paths` after. Aider #513 needs the planned scope to block *before* the effect |
| Should versions be content hashes or opaque handles? | Either; the `algorithm` enum makes the choice explicit. Opaque handles are weaker evidence and should lower trust |
| How are multi-resource atomic operations represented? | One bundle per operation; resources share `operation.id`. Cross-resource atomicity is a contract assumption, not yet a field |
| Should `facts[]` allow multiple records with the same name? | Yes, distinguished by `resource_id`. The checker aggregates per contract granularity |
| Is a `gaps[]` entry required for every missing fact? | Yes by preflight; the schema alone cannot enforce the cross-reference |
