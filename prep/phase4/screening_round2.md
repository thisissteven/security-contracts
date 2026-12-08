# Screening round 2: replacing two low-profile cases

**Date:** 2026-12-02
**Protocol:** `prep/phase4/screening_protocol.md` (frozen 2026-12-02; I1–I6 and E1–E8 unchanged)
**Trigger:** the user asked to remove `ARI-330` and `ORION-46` because Ari and Orion Code are not widely adopted coding harnesses, and to screen replacements rather than let the corpus fall below its floor.
**Nature of this document:** a **targeted protocol amendment**, not a silent corpus edit and not a new full PRISMA population. The original 21-candidate freeze remains the round-1 record; this round adds a bounded set of replacement candidates, screened with the same criteria.

## 1. What was removed and why

| Removed case | Harness | Reason | Evidence retained |
|---|---|---|---|
| `ARI-330` | Ari | Not a widely adopted coding harness; user instruction. Removal is **not** an evidence failure. | Full coding sheet and Phase 5 replay remain in git history / this artifact set; removed from the current corpus. |
| `ORION-46` | Orion Code | Not a widely adopted coding harness; user instruction. Removal is **not** an evidence failure. | Same; the composite-case warning is retired with the case. |

Removing both without replacement would leave **11 core cases**, below the proposal's 12-case floor, and **3 reproduced cases**, below the 4–6 target. Replacements were therefore required.

## 2. Candidate set and decision

Round 2 used the existing repo-scoped queries in `search_round2.py`, `search_round2b.py`, and `search_round2c.py`, plus manual follow-ups on the strongest merged fixes. It did not re-run all 734 round-1 records. Five replacement candidates were assessed at full-record depth.

| Candidate | Harness | Operation | I1 | I2 | I3 | I4 | I5 | I6 | Decision |
|---|---|---|---|---|---|---|---|---|---|
| [`CLINE-13550`](https://github.com/cline/cline/issues/13550) | Cline | checkpoint restore | ✓ | ✓ | ✓ | ✓ | ✓ external replay + our module replay | ✓ merged PR #13626 | **include** |
| [`QWEN-16926`](https://github.com/QwenLM/qwen-code/issues/16896) | Qwen Code | `/rewind` after backup capture | ✓ | ✓ | ✓ | ✓ | ✓ author fault injection + our module replay | ✓ merged PR #16926 | **include** |
| [`QWEN-13729`](https://github.com/QwenLM/qwen-code/pull/13729) | Qwen Code | resume + conversation-only rewind | ✓ | ✓ | ✓ | ✓ | ✓ author tmux/loopback replay | ✓ merged PR #13729 | eligible alternate; not selected |
| [`CLINE-15067`](https://github.com/cline/cline/issues/15067) | Cline Desktop | concurrent workspace restore | ✓ | ✓ | ✓ | ✓ | partial | ✗ unmerged; no fix/design statement | exclude (I6) |
| [`CLINE-14415`](https://github.com/cline/cline/issues/14415) + [#14496](https://github.com/cline/cline/pull/14496) | Cline | reset with checkpoints disabled | ✓ | ✓ | ✓ | marginal | ✓ | ✓ merged PR #14496 | exclude (claim disputed; not a clean state-loss property) |

### 2.1 Included: `CLINE-13550`

- **Issue:** https://github.com/cline/cline/issues/13550 — “Restoring a checkpoint can silently knock user commits off the branch.”
- **Fix:** PR #13626, merged 2026-08-27; merge commit `89c2efa970a115d0815942e4eb69f1a74f9d3b5e`; parent `f753a01d85ea0514c7fd29eb348201b58046fac1`.
- **Version / surface:** Cline `main` at `4f5f23840` (2026-08-25) at report time; shared `sdk/packages/core` restore used by VS Code, CLI, and Desktop.
- **Mechanism:** `applyCheckpointToWorktree` runs `git reset --hard <restoreBase>`, which moves the current branch pointer. The restore transaction protects uncommitted/untracked work, but never compares the restore base with current `HEAD`. Commits made after the checkpoint are silently knocked off the branch and survive only in the reflog.
- **Fix:** refuse the workspace restore when `HEAD` differs from the checkpoint base, report how many commits would be removed, and use `git update-ref HEAD <new> <old>` compare-and-swap before the bare reset.
- **Tests:** `checkpoint-restore.test.ts` +70/−19; three real-temporary-repo tests assert refusal, unchanged `HEAD`, and untouched worktree. Production change `checkpoint-restore.ts` +71/−6. PR reports 14/14 file tests and 2079 core unit tests passing.
- **Why included:** widely adopted harness; external reporter; merged fix; real-repo replay and regression tests; distinct branch-pointer/history-loss mechanism not otherwise represented.
- **Residual boundary:** the maintainer explicitly accepted a narrow rollback race in a failed restore’s recovery path as out of scope (PR comment, 2026-08-27). The case does not claim every concurrent-commit interleaving is proved.

### 2.2 Included: `QWEN-16926`

- **Issue:** https://github.com/QwenLM/qwen-code/issues/16896 — port atomic file-history backup capture to main.
- **Fix:** PR #16926, merged 2026-11-12; merge commit `cb05efabb49c45577d90170f0ab3ba4453b9826b`; parent `35fc0eb0390da661ec8a58e35fc419df250d04a2`; PR base `dfbaa817fce445a475ded8e6240c29e9e79f1e43`; PR head `2151249328262b5156c7a900ce06ff52f5faba63`.
- **Version / surface:** Qwen Code main at report time (2026-11-11); file-history/`/rewind` subsystem in `packages/core/src/services/fileHistoryService.ts`; interactive baseline `0.27.2`.
- **Mechanism:** `createBackup` copied directly onto the final deterministic backup path. A crash or I/O error mid-copy left a truncated blob at that path; `validateRestoredSnapshots` only `stat`ed it, and `restoreBackup` copied it back without a size/content check. Concurrent captures of the same `hash@vN` path made this worse: an interrupted second copy could truncate a blob already referenced by a confirmed snapshot entry. `/rewind` then reported success while writing partial bytes into the working file.
- **Fix:** per-call unique temporary file, exclusive copy, permission preservation, fsync, atomic rename through the shared retry helper, cleanup on failure; unchanged `failed` / `filesFailed` semantics.
- **Tests:** `file-history-atomic-backup.test.ts` (19 tests, +416) covers copyFile/chmod/rename failure, concurrent-capture crash across persist → resume → validate → rewind, old-checkpoint preservation, permission preservation, source-vanished races, rename retry, fsync ordering, and read-only sources. Production change `fileHistoryService.ts` +54/−9.
- **Why included:** widely adopted harness; merged fix; the only case about **publication atomicity of the recovery artifact itself**; distinct from `QWEN-16982` (root relocation) and `QWEN-18334` (path-key alias).
- **Residual boundary:** the reproduction is fault injection, not a real process kill or power loss; the PR explicitly leaves a crash during `restoreBackup` (copying onto the live file) out of scope. Do not generalize to “Qwen restore is crash-safe.”

### 2.3 Eligible alternate, not selected: `QWEN-13729`

- **Record:** https://github.com/QwenLM/qwen-code/pull/13729 — “fix(session): reserve retained snapshot prompt identities on resume”; merged 2026-10-11; merge commit `543f03e5b1340db42208081d22dcac7a80019e82`, parent `ca08a3d1522dd936c30e597014cb0c4f22a9572e`; base `5ddd43815bf141ad448a546aeba768b0bc90820d`.
- **Mechanism:** a retained file checkpoint can outlive a conversation-only rewind. `computeResumedPromptCountSeed` short-circuited on `userTurnCount === 0`, re-minting the retained snapshot’s ordinal. A text-only replacement turn then offered that old checkpoint as its own code restore; executing it undid unrelated edits.
- **Why eligible:** all I1–I6 hold; merged fix; core and CLI regression tests; author reports real tmux/loopback before/after.
- **Why not selected:** the case would give Qwen Code three of thirteen core cases; its trigger class (identity reuse) is adjacent to the removed `ORION-46`, while `QWEN-16926` adds a genuinely new mechanism (atomic publication of the backup artifact) with stronger fault-injection evidence. Keep as a lead for a future amendment if identity collisions become a required stratum.

## 3. Widely adopted harnesses checked without a surviving case

The user's concern was adoption profile, so round 2 specifically rechecked the largest harnesses that were not already represented.

| Harness | What was checked | Outcome |
|---|---|---|
| `openai/codex` | rollback/checkpoint/rewind issues and merged PRs; #30214 (turn-diff corruption) as the strongest lead | No case with I6. #30214 is open with no fix or maintainer diagnosis; merged PRs found in the search are conversation/composer undo, not persisted workspace recovery. |
| `OpenHands/OpenHands` | revert/restore/discard/`git reset` issues and merged PRs | No harness-side file-state recovery defect with a fix. Revert/discard behavior is either git-worktree reset by design or lacks a demonstrated mechanism. |
| `aaif-goose/goose` | checkpoint/restore/undo/rollback issues and merged PRs | `#12502` is session-database loss with an **unproven** mechanism (I5 fails); `#13303` is a feature request for snapshots (E6). |
| `continuedev/continue` | checkpoint/restore/undo/revert issues and merged PRs | `#2245` is IDE undo-stack exhaustion (I3/I6); `#6813` has no reproduction or mechanism and was stale-closed (I5/I6). |
| `charmbracelet/crush` | undo/revert/checkpoint issues and merged PRs | No stable undo/redo recovery operation; open PRs only, no defect record with a fix. |

This is a bounded recheck, not a claim that these repositories contain nothing else. The exclusion reason is recorded per harness so the choice is auditable.

## 4. Effect on the corpus

| Measure | Round 1 | Round 2 (current) |
|---|---:|---:|
| Core cases | 13 | **13** |
| Context-only (D) | 1 | **1** |
| Grade A | 5 | **5** |
| Grade B | 6 | **6** |
| Grade C | 2 | **2** |
| Reproduced by this project | 4 | **4** |
| Reproduced by any executor | 5 | **5** |

The counts are unchanged; the **membership** changed. Both replacements are Grade A because each has a pinned pre-fix replay, a merged fix, and regression tests asserting the property. Round 2 added independent module-level replays for both:

- `CLINE-13550`: `ORPHANED_COMMIT` at `f753a01`, `PRESERVED` at `89c2efa9`; control restore still succeeds when no commit intervened.
- `QWEN-16926`: `SILENT_WRONG_RESTORE` (rewind `filesChanged`, truncated bytes) at `35fc0eb0`, `CORRECT` at `cb05efab`; control capture/restore is byte-exact.

## 5. What this round changes in the corpus record

1. `ARI-330` and `ORION-46` are removed from `corpus_v1.md`, `corpus_v1.json`, `build_corpus_json.py`, `screening_decisions.md`, and `candidate_inventory.md`.
2. `CLINE-13550` and `QWEN-16926` are added with full coding fields.
3. The composite-case warning attached to `ORION-46` is retired; no current case is a composite.
4. The “identity collision” mechanism/trigger label is replaced by **branch-pointer reset scope** and **non-atomic backup publication**. The corpus still has no concurrent **external** writer case; `OPENCODE-54026` remains the lead.
5. The independent second coder coded the two replacements blind in `double_coding_round2.md`; the first-round report remains the historical record for the other eleven cases.
6. No contract derivation, Harness B port, or transfer experiment was performed in this round.
