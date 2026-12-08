# Phase 2 — fact availability matrix (Aider #513)

**Purpose.** For the recovery operation `Commands.cmd_undo`, record for each contract-required fact: where it comes from, whether it is available **before** the harmful effect, its trust/provenance, whether it is deterministic or inferred, what instrumentation is needed, and the cases in which it is missing or unreliable.

The four facts are the ones fixed in `prep/phase1/aider_513_dossier.md` §9. "Available before effect" is verified empirically by `prep/phase2/probe_facts.py`, which builds the same repository states and reads the facts **without calling** `cmd_undo`; raw output is in `prep/phase2/facts_*.json`.

## 1. Summary matrix

| Fact | Definition at this boundary | Source / API / file | Available before side effect? | Trust / provenance | Deterministic or inferred? | Instrumentation needed | Unavailable / unreliable cases |
|---|---|---|---|---|---|---|---|
| **F1. Restore target** | The commit and path set the undo will revert, and the base it restores to | `GitRepo.repo.head.commit`; `last_commit.parents[0]`; `last_commit.diff(parent)`; `HEAD~1` (`aider/repo.py`, `aider/commands.py`) | **Yes.** `probe_facts.py` derives `head`, `parent`, `target_paths` from the repo before any mutation (e.g. `head=0f29f38…`, `parent=ee02af2…`, `target_paths=["test_file.txt"]`) | Git object store — authoritative for commit identity and tree diff | **Deterministic** | Wrap `head.commit`, `parents`, `diff`; expose parent SHA and changed-path list | Root commit (no parent); merge commit with >1 parent (which parent is "the" base?); shallow/partial clone missing parent; reflog-expired commit; bare repo; submodule path semantics |
| **F2. Operation modification record** | The record that this is a recovery operation, its identity, and the exact path set it intends to modify | `coder.last_aider_commit_hash` (session field); commit subject prefix `aider:`; `changed_files_last_commit` | **Yes.** The pre-fix guard already reads the commit and computes the path set; the session hash is set before the call | **Mixed:** Git commit metadata is authoritative; `last_aider_commit_hash` is in-memory session state and can be stale | **Deterministic for commit metadata; inferred/lossy for the session field** | Record session claim + verify against commit metadata; do not trust the session field alone | Aider session restarted (field lost); commit amended/rebased; commit made outside aider; two aider sessions in one repo; non-aider harness with no equivalent field |
| **F3. Current file version** | The content/version of every path in the operation delta and of candidate collateral paths, across worktree, index, and `HEAD` | `repo.is_dirty(path=…)`; `index.diff(None)`; `git status --porcelain`; `git rev-parse :0:<path>`, `HEAD:<path>`, `HEAD~1:<path>`; file hash | **Yes.** `probe_facts.py` records worktree SHA-256 plus index/HEAD/parent blob IDs for all relevant paths before the undo | Git index/worktree — authoritative for tracked content; worktree hash authoritative for bytes on disk | **Deterministic** (given a quiet repository) | Adapter reads status + blob IDs + content hash; snapshot immediately before the effect | Non-Git harness; Git LFS pointer vs content; CRLF/`.gitattributes` normalization makes blob IDs differ from worktree hash; path is a symlink or submodule; concurrent writer between check and effect (TOCTOU); very large files |
| **F4. User subsequent modifications** | Changes made after the operation's target commit, outside its delta, that must be preserved | `index.diff(None)` (pre-fix, unstaged only); `git status --porcelain`; `is_dirty(path=…)`; set difference `dirty_paths − delta` | **Yes.** Pre-fix code computed `dirty_files` and intersected it with the delta; the complement (`outside_undo_delta`) is computed in `probe_facts.py` | Git index/worktree — authoritative for tracked paths | **Deterministic** | Compute the complement, not the intersection; include staged state; report untracked separately | **Staged-only change** (pre-fix `index.diff(None)` misses it — empirically confirmed below); ignored files (not in status by default); submodule dirty state; intent-to-add entries; concurrent modification |

## 2. Empirical check per scenario

`probe_facts.py` was run for all four scenarios. The relevant columns:

| Scenario | F1 `target_paths` | F3 dirty / staged / untracked | F4 `outside_undo_delta` | All four facts present pre-effect? |
|---|---|---|---|---|
| `unstaged` (issue case) | `["test_file.txt"]` | dirty `["other_file.txt"]`; staged `[]`; untracked `[]` | `["other_file.txt"]` | **Yes** |
| `staged` | `["test_file.txt"]` | dirty `["other_file.txt"]`; staged `["other_file.txt"]`; untracked `[]` | `["other_file.txt"]` | **Yes** (with correct status parsing; the pre-fix code's `index.diff(None)` is the failure) |
| `target` (control) | `["test_file.txt"]` | dirty `["test_file.txt"]`; staged `[]`; untracked `[]` | `[]` | **Yes** |
| `untracked` | `["test_file.txt"]` | dirty `[]`; staged `[]`; untracked `["untracked.txt"]` | `[]` | **Yes** |

Raw files: `facts_unstaged.json`, `facts_staged.json`, `facts_target.json`, `facts_untracked.json`.

## 3. Pre-fix versus post-fix: same facts, different query

The fix does not add new data sources. It changes which query is asked and which effect is applied.

| Fact | Pre-fix acquisition | Post-fix acquisition | Did the fix need a new source? |
|---|---|---|---|
| F1 | `last_commit.diff(last_commit.parents[0])` | Same | No |
| F2 | `coder.last_aider_commit_hash` + commit subject | Same | No |
| F3 | `index.diff(None)` (unstaged only) | `is_dirty(path=fname)` for each path in the delta (staged + unstaged) | **No — broader query over the same Git state** |
| F4 | `dirty_files ∩ changed_files_last_commit` → only guards files *inside* the delta | No explicit F4 check; safety comes from scoping the **effect** to the delta (`checkout HEAD~1 -- <path>`) | No — the complement is derivable from the same `status` data |

**Consequence for the thesis.** The Aider case is a *decision/scope* failure, not a *missing-evidence* failure. This is the cleanest possible support for the Gate 2 premise: evidence-bound contracts are feasible here because the facts already exist. It does **not** prove that other harnesses expose them, which is why missing-evidence representation is still required in Phase 3.

## 4. Determinism and trust notes

1. **Authoritative vs session.** F2's commit metadata is authoritative; the session field is a claim. The adapter must carry both and mark which is which (`source`, `trust`). A stale session hash must not be able to authorize an undo of a different commit.
2. **Timing.** All four facts were read before the effect in the probe. In a real adapter they must be read **immediately** before the effect and the effect must be executed against the same snapshot, otherwise a concurrent write turns a correct decision into a stale one (TOCTOU). This is a contract assumption to state, not a solved problem.
3. **Granularity.** F1/F2 are path-level; F3/F4 are path + content-version level. A contract that only has path-level evidence could still allow a destructive overwrite of a path whose content changed after the check. The schema must therefore require a version/hash field, not only a path.
4. **Staged changes.** Empirically, the pre-fix code destroys a **staged** unrelated change as well as an unstaged one, because `index.diff(None)` does not see staged changes. This is an extra finding beyond the issue report and a concrete argument that "the harness has a dirty-check" is not sufficient evidence of coverage.
5. **Untracked files.** `git reset --hard` does not delete untracked files, and the reproduction confirms `untracked.txt` survives pre-fix. The data-loss claim is therefore about **tracked** dirty/staged files. The contract should still record untracked state because a different harness's restore primitive may delete them.

## 5. Facts the contract needs that this case does **not** supply

These are recorded now so Phase 3 can represent them as optional/required-with-gap rather than silently omitting them:

| Fact | Why needed | Status in Aider #513 |
|---|---|---|
| **Authorization / principal** | Who requested the undo and whether they may discard the delta | Not modelled by `cmd_undo`; the local user is implicitly authorized |
| **Operation timestamp / ordering** | Distinguish "user edited after the commit" from "user edited before" | Derivable from reflog/mtime but not used by the code; mtime is not authoritative |
| **Backup / recovery point** | If the effect is blocked, can the user still recover the commit? | The commit is in reflog; not exposed as a contract fact |
| **Effect-scope declaration** | The exact set of paths the effect will touch, stated before execution | Implicit in the code path; not a returned value |
| **Post-effect verification** | Did the actual result match the intended restore? | Not checked; Phase 2 asserts it externally in the reproduction |

## 6. Gate 2 relevance

The Phase 2 acceptance criterion requires that at least **restore target, modified paths, and pre/post versions** are obtainable deterministically before harmful side effects. The matrix shows all four facts (F1–F4) are obtainable, with F1/F3/F4 fully deterministic and F2 deterministic for commit metadata (the session field is a claim to be cross-checked). No core fact depends on agent self-report. The premise holds; see `prep/phase2/gate_decision.md`.
