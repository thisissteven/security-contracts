# Phase 2 — adapter feasibility (Aider #513)

**Purpose.** Determine the minimal adapter surface that can feed an evidence-bound recovery contract from Aider's actual state, distinguish what already exists from what must be instrumented, and record the failure modes that Phase 3's adapter schema must be able to express.

The adapter is not the checker. It only **collects and annotates facts**; the checker decides. The adapter must never be able to turn "I could not read fact X" into "fact X is fine."

## 1. Minimal adapter surface

Eight operations are sufficient for this case. Names are generic on purpose; Aider is one binding.

| # | Adapter operation | Returns | Aider source (existing) | Must be instrumented? |
|---|---|---|---|---|
| A1 | `describe_operation(op)` | `OperationRecord{kind, id, requested_at, principal, declared_delta}` | The `/undo` command invocation; `Commands.cmd_undo`; `coder.last_aider_commit_hash` | **Partly.** Kind and session hash exist; `requested_at`, `principal`, and an explicit `declared_delta` do not. The delta is currently an internal local variable. |
| A2 | `restore_target(op)` | `RestoreTarget{base_commit, parent_commit, target_paths[], snapshot_ref}` | `repo.head.commit`, `last_commit.parents[0]`, `last_commit.diff(parent)` | **No** for commit/parent/paths; **yes** for a stable `snapshot_ref` if one wants the facts and the effect to share a snapshot. |
| A3 | `path_state(op, paths[])` | `PathState{path, exists, worktree_hash, index_version, head_version, parent_version, in_delta, dirty, staged, untracked, source, trust, determinism}` | `is_dirty(path=…)`, `repo.index.diff(None)`, `git status --porcelain`, `git rev-parse :0:<p>` / `HEAD:<p>` / `HEAD~1:<p>` | **Yes** for `worktree_hash` and for a single consistent status read; blob IDs already exist. |
| A4 | `subsequent_modifications(op)` | `Modification{path, kind: dirty|staged|untracked|ignored, version, outside_delta, source, trust}` | `git status --porcelain`; set difference from A2's delta | **Yes** — compute and return the **complement**, not the intersection. The pre-fix code computed the intersection and discarded the complement. |
| A5 | `missing(fact, reason, attempted_source)` | `EvidenceGap{fact, reason, attempted_source, timestamp}` | n/a — new | **Yes.** Required so "could not read" is explicit. |
| A6 | `execute_scoped(op, delta)` | `EffectResult{applied_paths[], method, started_at, finished_at}` | Post-fix uses `git checkout HEAD~1 -- <path>` per path + `git reset --soft HEAD~1`; pre-fix uses `git reset --hard HEAD~1` | **Yes** — the effect must be constrained to `delta` and must report the paths it actually touched. |
| A7 | `verify(op, expected)` | `PostconditionCheck{path, expected_version, observed_version, ok, checked_at}` | `git status`, blob IDs, worktree hashes after the effect | **Yes** — nothing currently verifies the postcondition. |
| A8 | `identity()` | `HarnessIdentity{name, version, commit, adapter_version}` | Aider `__version__` (`0.26.2-dev` at the pinned commits), source commit | **Yes** — record both the reported version and the exact commit. |

### 1.1 Why these fields and not others

- **Version/hash per path (A3)** is required because a path-only contract cannot tell whether the user changed the file after the operation's post-state. The `staged` scenario proves the point: the path `other_file.txt` is the same, but its index version differs from `HEAD`, and the pre-fix guard missed it.
- **Declared delta (A1/A2)** is required so the effect can be checked against what it said it would do. In Aider the delta is implicit in the code path; the contract needs it as a value.
- **Complement (A4)** is required because the failure is precisely "dirty files outside the delta were destroyed." A contract that only receives "the delta is clean" cannot detect it.
- **Gap (A5)** is required because the thesis's differentiator is `escalate` on missing evidence. A schema without a gap type cannot express the differentiator.
- **Postcondition (A7)** is required because the pre-fix regression test passed while the bug occurred. A test that checks only HEAD movement is not a postcondition check.

## 2. What Aider/Git already supplies

| Fact | Already available | API / command |
|---|---|---|
| Operation kind and session identity | Yes | `cmd_undo`, `coder.last_aider_commit_hash` |
| HEAD commit and parent | Yes | `repo.head.commit`, `commit.parents[0]`, `git rev-parse HEAD`, `HEAD~1` |
| Changed paths in the last commit | Yes | `commit.diff(parent)` |
| Dirty / staged / untracked status | Yes | `git status --porcelain`; `is_dirty(path=…)`; `index.diff(None)` |
| Content identity | Yes | `git rev-parse :0:<p>`, `HEAD:<p>`, `HEAD~1:<p>`; file hash |
| Branch / remote state | Yes | `repo.active_branch.name`, `git rev-parse origin/<branch>` |
| Commit authorship / message | Yes | `commit.message`, `commit.author` |
| Reflog / recovery point | Yes (not used) | `git reflog`, `ORIG_HEAD` |
| Exact harness version | Yes | `aider.__version__`, source commit |

## 3. What must be instrumented

1. **Single-snapshot read.** Read status + blob IDs + worktree hashes once, immediately before the effect, and pass the same snapshot to the checker and the effect. Otherwise the check and the effect can disagree (TOCTOU).
2. **Explicit declared delta.** Capture `changed_files_last_commit` as a value and pass it to `execute_scoped`. Do not recompute it inside the effect after the decision.
3. **Complement computation.** `outside_delta = status_paths − delta`, including staged and untracked categories, with the category retained.
4. **Scope enforcement.** The effect must be incapable of touching a path outside `delta`. The post-fix `checkout HEAD~1 -- <path>` loop is a working pattern; `reset --hard` is not, because it has whole-tree scope.
5. **Postcondition verification.** After the effect, compare observed versions to the expected restore result and to the preserved versions of outside-delta paths.
6. **Evidence-gap plumbing.** A read that fails (missing parent, detached HEAD, unreadable submodule) must produce an `EvidenceGap`, not an exception that the caller swallows.
7. **Session-field cross-check.** `last_aider_commit_hash` must be compared with the actual `HEAD`; disagreement is an evidence gap, not an authorization.

## 4. Failure modes and evidence gaps

| ID | Failure mode | Where it appears | Adapter behaviour | Schema requirement it implies |
|---|---|---|---|---|
| AF1 | **Stale session hash** | `last_aider_commit_hash` differs from `HEAD` (user committed, amended, or switched branch) | Return an `EvidenceGap` for F2; do not authorize | `trust` and `source` per fact; gap type |
| AF2 | **Staged-only unrelated change** | Pre-fix `index.diff(None)` ignores staged changes; empirically destroyed | Include `staged` category; do not collapse to "dirty" | `kind` enum with `staged` |
| AF3 | **Detached HEAD** | `repo.active_branch.name` raises; the pre-fix push check is skipped/errors | Record branch as `null` with a gap; do not infer "no origin" | Nullable identity fields + gap |
| AF4 | **Merge commit** | `parents[0]` is only one parent; diff against it may not represent the operation's change | Either refuse with a gap or require an explicit base | `base_commit` must be explicit, not implicit `parents[0]` |
| AF5 | **Rename / copy** | `diff` may report `a_path`/`b_path` inconsistently; a rename can hide a deletion+addition | Normalize to old and new path, mark both | Path record needs `path` plus optional `previous_path` |
| AF6 | **Case-insensitive filesystem / path normalization** | Windows comparisons can merge `File.txt` and `file.txt` | Canonicalize and record the original | `path` plus `path_normalization` note |
| AF7 | **Line-ending / filter normalization** | Worktree SHA-256 differs from blob ID under CRLF or clean/smudge filters | Record both; compare like with like | Separate `worktree_hash` and `object_id`, with algorithm labels |
| AF8 | **Large files / LFS / submodules** | Blob is a pointer; submodule has its own HEAD | Mark as `opaque` with a gap rather than hash the pointer as content | `content_kind` enum + gap |
| AF9 | **Concurrent writer (TOCTOU)** | File changes between check and effect | Re-read after effect; if changed, postcondition fails | `checked_at` / `applied_at` timestamps; postcondition check |
| AF10 | **Non-Git harness** | No commit/parent/index concepts | Adapter must map to abstract facts or emit gaps | Facts must not be named `git_*`; schema is harness-independent |
| AF11 | **Commit-message spoofing** | Any commit can start with `aider:` | Cross-check hash with session record; treat message alone as `inferred` | `trust` level; "message prefix" is not authoritative |
| AF12 | **Effect wider than delta** | Pre-fix `reset --hard` | `execute_scoped` must refuse a delta/effect mismatch | Contract postcondition compares `applied_paths` to `declared_delta` |

## 5. Feasibility verdict

| Question | Answer |
|---|---|
| Can the four facts be collected before the effect? | **Yes** (Phase 2 matrix; all four present in all scenarios). |
| Can they be collected deterministically? | **Yes** for F1, F3, F4; F2 is deterministic for commit metadata and a claim for the session field. |
| Does any core fact require agent self-report? | **No.** |
| Is a new Aider API required? | **No.** All facts come from existing GitPython / `git` state; the added code is instrumentation (snapshot, complement, scope, verify). |
| Does the adapter need to understand Aider's internals beyond the command boundary? | Only `coder.last_aider_commit_hash` and the commit-message convention. Both are replaceable by an explicit operation record in a cleaner binding. |
| Is the surface small enough to port to a second harness? | The eight operations are generic; the Aider binding is ~a few hundred lines. Porting cost is the Phase 2+ question, not this plan's. |

## 6. Residual risks carried into Phase 3

1. **The schema may overfit Git.** Terms like "commit", "index", "worktree" must not appear in the contract. They may appear only in the adapter binding.
2. **Postcondition verification needs an oracle.** Aider's own state is the oracle here. For a second harness the oracle may be weaker, which is exactly the T2/T3 question.
3. **Timing is assumed, not enforced.** The contract can require a single snapshot; the adapter can approximate it; only a transactional harness can guarantee it. Record this as an assumption.
4. **"Declared delta" is a design addition.** Aider does not expose it. The adapter can derive it, but a malicious or buggy adapter could declare a narrow delta and then act widely. The checker must verify `applied_paths ⊆ declared_delta` after the fact, and the contract must state that the adapter is trusted only for fact collection, not for scope enforcement.
5. **Aider's fix is not a contract.** It hard-codes the correct scope for this one operation. It does not generalize, does not report evidence gaps, and does not verify the postcondition. This is the space the thesis occupies.
