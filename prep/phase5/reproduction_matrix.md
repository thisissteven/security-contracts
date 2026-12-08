# Reproduction matrix (Phase 5)

**Date:** 2026-12-02 (rev. 2 after the replacement amendment)
**Scope:** meet the proposal's 4–6 reproduction target without changing the frozen screening criteria.
**Environment:** Node 24.15.0, Bun 1.3.14, Python 3.9.1, Git 2.33.0.windows.2; Windows 11.
**Rule:** module-level execution against the real harness source at pinned commits. No GUI, no LLM API call, no network during a run.

## 1. Results

| # | Case | Pre-fix pin | Post-fix pin | Pre-fix observation | Post-fix observation | Executed by |
|---:|---|---|---|---|---|---|
| 1 | `AIDER-513` | `7103029` | `a39965a` | `DATA_LOSS` for unstaged and staged changes outside the commit | all four probe files `PRESERVED` | this project (Phase 2) |
| 2 | `OPENCODE-54577` | 1.19.0 | PR #63475 `61fe757` | revert deleted every touched file after snapshot prune | readable/pruned handling keeps files; tests added | maintainer bot (artifact in issue) |
| 3 | `CLINE-13550` | `f753a01d` | `89c2efa9` | restore rewinds HEAD past a post-checkpoint commit; commit orphaned | restore refused; HEAD/worktree unchanged; commit still on branch | this project |
| 4 | `QWEN-16926` | `35fc0eb0` | `cb05efab` | truncated backup accepted; rewind writes `partial` and reports success | confirmed blob intact; rewind restores `original-content` | this project |
| 5 | `QWEN-18334` | `deeafba7` | PR #18335 `cb3a95e` | intermediate version restored, file listed twice | earliest version restored, file listed once | this project |

**Count:** 4 independently executed by this project + 1 maintainer-executed = **5 reproduced**, inside the 4–6 target.

**Re-run:** both replacement cases were executed again on 2026-12-02 after the corpus amendment; verdicts were unchanged. Commands and output summary: `repro_rerun_round2.md`.

## 2. Per-case record

### 2.1 `CLINE-13550` — checkpoint restore moves the branch pointer past later commits

- **Pins:** pre `f753a01d85ea0514c7fd29eb348201b58046fac1` (fix parent); post `89c2efa970a115d0815942e4eb69f1a74f9d3b5e` (PR #13626 merge).
- **Entry point:** `prep/phase4/repro/cline-prefix/repro-13550.ts`, run as `bun run repro-13550.ts`; copy in `cline-postfix` for the post pin.
- **What it drives:** the real `applyCheckpointToWorktree` from `sdk/packages/core/src/session/checkpoint-restore.ts`.
- **Setup:** temporary real Git repo; commit `C0`; checkpoint entry points at `C0` (`kind: "commit"`); create commit `C1` on `main`.
- **Pre-fix:** restore succeeds, `HEAD` becomes `C0`, `git branch --contains C1` is empty, and `C1`'s file is gone from the worktree → **`ORPHANED_COMMIT`**.
- **Post-fix:** restore throws `Cannot restore the workspace: 1 commit was added ... would be removed`; `HEAD` stays `C1`, `C1` remains on the branch, and its file remains → **`PRESERVED`**.
- **Control:** no commit after the checkpoint; a dirty `a.txt` edit is reverted and the restore succeeds at both pins → **`CORRECT`**.
- **Regression tests in fix:** `checkpoint-restore.test.ts` +70/−19; three real-temporary-repo tests assert refusal, unchanged `HEAD`, and untouched worktree. Production change `checkpoint-restore.ts` +71/−6.
- **Source anchor:** pre-fix `git reset --hard <restoreBase>`; post-fix HEAD/restore-base guard plus `git update-ref HEAD <new> <old>` compare-and-swap.
- **Disclosure:** upstream accepted a narrow rollback race in a failed restore's recovery path as out of scope (PR comment, 2026-08-27); the case does not claim every concurrent-commit interleaving is proved.

### 2.2 `QWEN-16926` — a truncated backup is accepted and silently restored

- **Pins:** pre `35fc0eb0390da661ec8a58e35fc419df250d04a2` (fix parent and merge-time main); post `cb05efabb49c45577d90170f0ab3ba4453b9826b` (PR #16926 merge). The PR's own reproduction base is `dfbaa817fce445a475ded8e6240c29e9e79f1e43`.
- **Entry point:** `prep/phase4/repro/qwen-atomic-prefix/repro-16926.ts`, run as `bun run repro-16926.ts`; copy in `qwen-atomic-postfix`.
- **What it drives:** the real `FileHistoryService` from `packages/core/src/services/fileHistoryService.ts`.
- **Fault injection:** `node:fs/promises.copyFile` is mocked. The first concurrent `trackEdit` completes; the second writes `partial` to the shared deterministic backup path and throws, simulating a crash mid-copy.
- **Pre-fix:** the confirmed snapshot entry points at the now-truncated blob; `validateRestoredSnapshots` does not mark it failed; `rewind('p1')` reports `filesChanged` with `filesFailed: []` and writes `partial` → **`SILENT_WRONG_RESTORE`**.
- **Post-fix:** the confirmed blob remains `original-content`; `rewind('p1')` restores `original-content` → **`CORRECT`**.
- **Control:** an uninterrupted capture is byte-exact; a failed capture leaves no final blob and reports through `failed`/`filesFailed`; a concurrent crash leaves the confirmed blob intact.
- **Regression tests in fix:** `file-history-atomic-backup.test.ts` (19 tests, +416), including the concurrent-capture persist → resume → validate → rewind path. Production change `fileHistoryService.ts` +54/−9.
- **Disclosure:** fault injection, not a real process kill or power loss. The PR explicitly leaves a crash during `restoreBackup` (copying onto the live file) out of scope; do not generalize to “Qwen restore is crash-safe.”

### 2.3 `QWEN-18334` — two spellings of one path make `/rewind` restore the wrong version

- **Pins:** pre `deeafba7babb0583f20156bde83f28fa046e4d43` (v0.28.3); post `cb3a95e537fba72831adff99b8de4fba0d7a7ce3` (PR #18335 head, includes fix `a4e3bf8`).
- **Entry point:** `scripts/qwen-repro-18334.ts`, run as `bun run repro-18334.ts` in tarball checkouts; `QWEN_HOME` points at a temp directory.
- **What it drives:** the real `FileHistoryService` from `packages/core/src/services/fileHistoryService.ts`.
- **Sequence:** snapshot `p0` at `v0`; edit via native path (`trackEdit(file)`), snapshot `p1`; edit the same file via a forward-slash alias, snapshot `p2`; `rewind('p0')`.
- **Pre-fix:** rewind reports both spellings, writes `v1` over `v0` → **`INTERMEDIATE_VERSION`**.
- **Post-fix:** rewind reports one path and restores `v0` → **`CORRECT`**.
- **Root cause anchor:** pre-fix `maybeShortenFilePath` returns relative paths unchanged and only strips an absolute prefix; post-fix resolves and relativizes every spelling.
- **Regression test:** `packages/core/src/services/fileHistoryService.test.ts` (+153).
- **Scope note:** the fix's one-key guarantee still excludes case-only segment differences and symlink routes; do not overgeneralize to “all aliases.”

### 2.4 Removed cases — audit only, not counted

`ARI-330` and `ORION-46` were reproduced in Phase 5 and then removed because their harnesses are not widely adopted. Their records are retained here for audit; they are **not** in the current corpus and do not count toward the target.

| Case | Pre-fix pin | Post-fix pin | Pre-fix observation | Post-fix observation |
|---|---|---|---|---|
| `ARI-330` | `ad25a57` | `9069b03` | pre-turn dirty file reset to HEAD (`DATA_LOSS`) | pre-turn dirty file preserved (`PRESERVED`) |
| `ORION-46` | `fbed03b4` | `791c3af` | prior-session overwrite; binary corruption | binary round-trip intact; caller collision fix source-verified |

## 3. Reproducibility of the harnesses

| Harness | Checkout | Extra dependencies | Isolation |
|---|---|---|---|
| Aider | Phase 2 checkout at the two pins | Python only | temp repo |
| Cline | codeload tarballs at the two pins (no clone) | Bun only; real source imports resolve locally | temp Git repos |
| Qwen (16926) | codeload tarballs at the two pins | `diff@7.0.0`, `@opentelemetry/api@1.9.0` from npm | `QWEN_HOME` temp |
| Qwen (18334) | codeload tarballs at the two pins | `diff@8.0.3`, `@opentelemetry/api` from npm | `QWEN_HOME` temp |

## 4. Threats to validity

1. **Module-level, not CLI-level.** The scripts call the same functions the product calls, but they do not boot the full CLI. This is the price of removing the GUI/LLM from the loop; it is acceptable for a state-recovery defect whose logic lives in these functions.
2. **`QWEN-16926` is fault injection.** It exercises the real copy/publication/validation/restore code and reproduces the silent wrong restore deterministically, but it is not a real process kill or power-loss test.
3. **`CLINE-13550` has a disclosed residual race.** The guard and CAS fix the normal path; a concurrent commit inside a failed restore's rollback remains possible and upstream accepted it as out of scope.
4. **`QWEN-18334` post pin is a PR head, not a merge.** The fix is not shipped.
5. **Windows-only execution for the project's runs.** Path-alias and binary behaviour can differ on POSIX; the upstream issues and tests cover both, but these reproductions do not.
6. **Temp commit hashes vary per run** because Git commit timestamps vary; the invariant (`verdict`) is what is recorded, and the pinned source commits are stable.
7. **Removed cases do not count.** `ARI-330` and `ORION-46` remain reproducible evidence of prior work but are outside the current corpus.
