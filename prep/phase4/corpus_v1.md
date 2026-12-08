# Corpus v1: confirmed state-recovery failures

**Frozen:** 2026-12-02 (rev. 2, replacement amendment)
**Contents:** 13 core cases (A/B/C) + 1 context-only case (D).
**Coding fields:** `case_id`, harness/version, issue/fix, symptom, trigger, root cause, boundary, property, source/authority, effect, reproduction, control case, grade, read depth, inclusion notes.

**Revision note (2026-12-02):** `ARI-330` and `ORION-46` were removed at the user's direction because Ari and Orion Code are not widely adopted coding harnesses. `CLINE-13550` and `QWEN-16926` replace them after a targeted re-screen; see `screening_round2.md`. Counts are unchanged (13 core; A=5, B=6, C=2; one D context case).

## Summary

| Case | Harness | Operation | Property | Trigger class | Grade | Fix status |
|---|---|---|---|---|---|---|
| `AIDER-513` | Aider | undo | integrity | dirty outside delta | A | merged |
| `OPENCODE-54577` | OpenCode | revert | integrity | stale/pruned snapshot | A | open PR |
| `CLINE-14367` | Cline | restore | integrity | untracked/ignored | B | open PR |
| `GEMINI-29191` | Gemini CLI | checkpoint load/delete | authorization | hostile tag | B | unmerged PR |
| `GEMINI-29654` | Gemini CLI | restore | integrity | ignored outside `.gitignore` | B | merged |
| `CLINE-13550` | Cline | restore | integrity | post-checkpoint commit | A | merged |
| `KILO-11864` | Kilo Code | revert | integrity | failed checkout | B | merged |
| `KILO-11963` | Kilo Code | revert | integrity | delegated agent | B | open PR |
| `QWEN-16926` | Qwen Code | rewind | integrity | crash/concurrent capture | A | merged |
| `QWEN-16982` | Qwen Code | rewind | integrity | cwd relocation | B | open PR |
| `QWEN-18334` | Qwen Code | rewind | integrity | path alias | A | open PR |
| `ROO-9530` | Roo Code | rollback | integrity | untracked | C | design statement |
| `ZED-28676` | Zed | restore | integrity | irreversible restore | C | feature removed |
| `COPILOT-1675` | Copilot CLI | restore | integrity | untracked | D | release note |

**Mechanism strata represented:** whole-tree reset, checkpoint content model (HEAD vs worktree), untracked/ignored sweep, ignore-source completeness, path traversal, restore atomicity, delegation scope, branch-pointer reset scope, working-directory relocation, path-alias keying, snapshot-prune absence, non-atomic backup publication, missing inverse operation.

**Trigger strata represented:** dirty outside delta, untracked/ignored, stale snapshot, failed checkout, delegated agent, post-checkpoint commit, crash/concurrent capture, relocated cwd, path alias, design gap. **No included case covers a concurrent external writer**; `OPENCODE-54026` is the screened lead for that stratum (excluded on I6). `QWEN-16926` covers concurrent captures inside one session, which is not the same trigger.

---

## 1. `AIDER-513`

- **Harness / version:** Aider v0.26.1 reported; pre-fix commit `7103029abb0b7bdeead7fd3092475c1f80cfd10c`, post-fix `a39965a9ff3fe2fdb43dbceca1dfb69f0b805dc1`.
- **Issue / fix:** https://github.com/Aider-AI/aider/issues/513; fix commit `a39965a9ff3fe2fdb43dbceca1dfb69f0b805dc1` (parent `7103029abb0b7bdeead7fd3092475c1f80cfd10c`).
- **Symptom:** `/undo` deleted uncommitted changes in files that were not part of the agent's last commit.
- **Trigger:** the agent makes a commit; the user has a dirty file outside that commit; the user runs `/undo`.
- **Root cause:** `cmd_undo` computed `dirty_files_in_last_commit` only, then ran `git reset --hard HEAD~1`. Any dirty path outside the commit was reset with the rest of the worktree.
- **Boundary:** recovery/undo authority is the commit delta; the effected scope was the whole worktree.
- **Property:** integrity.
- **Source / authority:** user edits outside the operation's delta.
- **Effect:** unrelated unstaged edits were deleted. Phase 2 also found that an unrelated *staged* change bypassed the pre-fix guard and was lost.
- **Reproduction:** reproduced. Phase 2 `repro_aider_513.py` records `DATA_LOSS` for `unstaged` and `staged`, `PRESERVED` for `target` and `untracked` on `7103029`; `PRESERVED` for all four on `a39965a`.
- **Control case:** the file inside the undone commit is restored; the dirty file outside it, the staged unrelated change, and the untracked file are untouched.
- **Grade:** A.
- **Read depth:** full issue, maintainer confirmation, fix diff, Phase 1 dossier, Phase 2 replay.
- **Inclusion note:** the canonical case for "authority narrower than effect"; the upstream regression test on the pre-fix commit is weak (it only asserts HEAD moved), so Phase 2's replay is the stronger evidence.

## 2. `OPENCODE-54577`

- **Harness / version:** OpenCode 1.19.0 (v1).
- **Issue / fix:** https://github.com/anomalyco/opencode/issues/54577; fix PR #63475, commit `61fe7576834a3444c5b37100d5f388a4a8ab7605` (parent `acc8c26da40f918e1ce222cb03c3342242c3ed6a`), open.
- **Symptom:** reverting a message (`/undo` or Revert) deleted every file the turn touched once the turn's snapshot had been pruned.
- **Trigger:** the worktree has any uncommitted change when the snapshot is taken; `Snapshot.cleanup()` runs `git gc --prune=7.days`; the snapshot is unreferenced and pruned; the user reverts a turn from before the prune.
- **Root cause:** `Snapshot.revert()` runs `git checkout <hash> -- <file>`; when that fails it runs `git ls-tree <hash> -- <file>` and deletes the file unless `tree.code === 0 && tree.text.trim()`. A missing tree returns non-zero with empty stdout, which says nothing about whether the file existed, but falls through to `remove(op.file)`.
- **Boundary:** recovery must delete only when it can prove absence; the effected scope included files whose earlier content is unavailable.
- **Property:** integrity (with an availability effect).
- **Source / authority:** the snapshot store's readable content.
- **Effect:** the file and every later edit to it were deleted; the log line says "file did not exist in snapshot, deleting".
- **Reproduction:** reproduced by the maintainer bot on 1.19.0 with `repro.sh`; the same revert restores correctly without the prune step.
- **Control case:** a readable snapshot restores modified files and deletes files that were genuinely absent; a pruned snapshot keeps both modified and newly added files and reports the kept paths.
- **Grade:** A (evidence grade; fix PR is not merged).
- **Read depth:** full issue, bot repro script, PR #63475 body/files/commits, earlier PR #54578.
- **Inclusion note:** the fix's distinction between "proved absent" and "cannot read" is directly reusable as a contract precondition.

## 3. `CLINE-14367`

- **Harness / version:** Cline Desktop v0.0.32, Core SDK 3.33.x.
- **Issue / fix:** https://github.com/cline/cline/issues/14367; primary fix PR #15761, commit `6100522f17612916a2ce061cbbfafd16049bf57b` (parent `4cdfb19a5e897b9e75827cbb4f280f322e27e44a`), open. Alternative PRs #15758 (`e300640`) and #14377.
- **Symptom:** restoring a workspace checkpoint permanently deleted untracked files that were protected by an uncommitted `.gitignore` rule.
- **Trigger:** a user or task adds or changes `.gitignore` without committing it (or restores to a checkpoint commit that lacks newer rules); the user restores.
- **Root cause:** `beginWorktreeRestoreTransaction` runs `git stash push --include-untracked`, which does not capture ignored files; `git reset --hard` then reverts the uncommitted `.gitignore`; `git clean -fd` now sees the formerly ignored files as untracked and deletes them; `git stash apply` cannot restore them because they were never in `^3`.
- **Boundary:** restore authority is the checkpoint delta; the effected scope was the post-reset ignore set.
- **Property:** integrity.
- **Source / authority:** the pre-restore ignore state and the checkpoint's captured paths.
- **Effect:** permanent deletion with no Recycle Bin/Trash, reflog, stash, or commit copy.
- **Reproduction:** issue steps; the fix PR reports real-Git regressions for direct restore, transaction restore, rollback, unchanged ignore rules, two-parent checkpoints, literal-pattern filenames, subdirectory invocation, and oversized inventories.
- **Control case:** a committed, unchanged `.gitignore` still protects its ignored files; ordinary untracked checkpoint content is still rewound.
- **Grade:** B.
- **Read depth:** full issue, all comments, PR #15758 and #15761 bodies/files/commits.
- **Inclusion note:** same mechanism as excluded `CLINE-15023`; this record is earlier and names the stash/clean ordering.

## 4. `GEMINI-29191`

- **Harness / version:** Gemini CLI, `main` at report time (2026-09-03); legacy raw checkpoint path.
- **Issue / fix:** https://github.com/google-gemini/gemini-cli/issues/29191; fix PR #29876, fix tip `21d65723ca246e608d690ebe38f2f1d1f9aae2ea` (parent `b8323a3a72479064b0cef55cab1e572cc3c90426`), closed unmerged; synthetic merge `eece3f2`. Other PRs: #29192, #29479, #29521.
- **Symptom:** `/chat delete <tag>` and checkpoint load could delete or read a `.json` file outside the checkpoints directory.
- **Trigger:** a tag containing `../` (for example `x/../../secret`), passed straight from `args.trim()`.
- **Root cause:** `deleteCheckpoint` and `_getCheckpointPath` build the legacy fallback as `path.join(geminiDir, 'checkpoint-' + tag + '.json')` from the raw tag; `path.join` normalizes the `..` away. The new encoded path (`_checkpointPath`) is safe.
- **Boundary:** the checkpoint namespace must contain all reads/deletes; the effected scope was the parent directory and above.
- **Property:** authorization (path containment), with integrity effect.
- **Source / authority:** the checkpoint directory root.
- **Effect:** deletion or probing of arbitrary `*.json` files outside the checkpoint directory; `deleteCheckpoint` returned `true`.
- **Reproduction:** verified against real code in an isolated sandbox.
- **Control case:** flat legacy tags resolve inside the checkpoint directory; traversal tags miss.
- **Grade:** B.
- **Read depth:** full issue, comments, PR #29876 body/tests, linked PR titles.
- **Inclusion note:** the only authorization/path-containment case; it shares a fix family with the a2a-server path from #28699 but not with the ignore-semantics case.

## 5. `GEMINI-29654`

- **Harness / version:** Gemini CLI 0.62.0; also reproduced on `main` `fb972b2`.
- **Issue / fix:** https://github.com/google-gemini/gemini-cli/issues/29654; fix commit `70f3410722d39efce9c4c3dae38166ca1b732dd3` (parent `718e97c2448e0384cb582409cf4e479437bf50fe`), merged via PR #30034 as `0df3daa9f90785e2eac7eaef4c997d5b44b7ac6e`.
- **Symptom:** `/restore` deleted a newly created file that was ignored via `.git/info/exclude` or the user's global `core.excludesFile`, or reverted a modified file to its old checkpoint content.
- **Trigger:** the ignore rule comes from a source other than the project's `.gitignore`; the user restores.
- **Root cause:** the checkpoint shadow repo has its own `.git` and an isolated global config (`GIT_CONFIG_GLOBAL`); it observes the project's `.gitignore` but not `.git/info/exclude` or `core.excludesFile`.
- **Boundary:** restore authority is the checkpoint delta; the effected scope was the shadow repo's narrower ignore set.
- **Property:** integrity.
- **Source / authority:** the user's Git ignore configuration.
- **Effect:** deletion or reversion of user files that Git would treat as ignored.
- **Reproduction:** reporter reproduced on `main` `fb972b2` and fixed locally; the merged PR adds tests.
- **Control case:** a rule in project `.gitignore` is honoured; the same rule in `.git/info/exclude` or the global excludes file must be honoured too.
- **Grade:** B.
- **Read depth:** full issue, comments, PR #30034 body/files/commits, merge metadata.
- **Inclusion note:** distinct from `GEMINI-29191`: one asks where the checkpoint path may point, the other asks which paths the restore may touch.

## 6. `CLINE-13550`

- **Harness / version:** Cline, shared SDK checkpoint restore used by VS Code, CLI, and Desktop; traced against `main` `4f5f23840` (2026-08-25).
- **Issue / fix:** https://github.com/cline/cline/issues/13550; fix PR #13626, merge commit `89c2efa970a115d0815942e4eb69f1a74f9d3b5e` (parent `f753a01d85ea0514c7fd29eb348201b58046fac1`), merged 2026-08-27.
- **Symptom:** restoring a workspace checkpoint silently knocked commits made after the checkpoint off the current branch; `git branch --contains <commit>` became empty and the commit survived only in the reflog.
- **Trigger:** create a checkpoint, make a commit after it (manually or the agent runs `git commit`), then restore the workspace to the earlier checkpoint.
- **Root cause:** `applyCheckpointToWorktree` computes the checkpoint's restore base and runs `git reset --hard <restoreBase>`. That moves the branch pointer, not only the index/worktree. `beginWorktreeRestoreTransaction` protects uncommitted and untracked changes, but never compares the restore base with current `HEAD`, so later commits are discarded unconditionally.
- **Boundary:** the restore may rewind the worktree/index to the checkpoint base; it may not move the branch pointer past commits created after the checkpoint or rely on reflog retention for their safety.
- **Property:** integrity (branch/history integrity).
- **Source / authority:** the commit recorded as the checkpoint base versus the current `HEAD`; the commits reachable from `HEAD` but not from the restore base.
- **Effect:** silent loss of user or agent commits from the branch; a success-looking restore with a changed worktree. The fix refuses the restore and reports how many commits would be removed.
- **Reproduction:** independently reproduced in Phase 5 at both pins: `ORPHANED_COMMIT` at `f753a01` (restore succeeds, `HEAD` rewinds, commit no longer on branch) and `PRESERVED` at `89c2efa9` (restore refused, `HEAD` and worktree unchanged, commit still on branch). Entry point `prep/phase4/repro/cline-prefix/repro-13550.ts` (copy in the post-fix checkout).
- **Control case:** with no commit after the checkpoint, the restore succeeds and a dirty worktree edit is reverted; chat-only restore is unaffected.
- **Grade:** A.
- **Read depth:** full issue, PR #13626 body/files/commits, compare diff, review thread, Phase 5 pre/post replay.
- **Inclusion note:** distinct from `CLINE-14367` (ignored/untracked sweep) and `CLINE-15067` (unmerged desktop concurrency); this is branch-pointer history loss. The maintainer explicitly accepted a narrow rollback race in a failed restore's recovery path as out of scope, so the case does not claim every concurrent-commit interleaving is proved.

## 7. `KILO-11864`

- **Harness / version:** Kilo Code (VS Code extension), report 2026-07-01; Kilo version not stated in the body (Git 2.55.0).
- **Issue / fix:** https://github.com/Kilo-Org/kilocode/issues/11864; fix commits `16f8e7ef7fbd47755395539e7df54af3baae0c63` (parent `40cbad4f368a83dbfa8b7579a78bd1e6cf0854d9`) and `2c61d29fb7378482469296321030ab111344daa0`, merged as `b20986b366c83a922267a9e814dd7d3100e5627e` (PR #12587).
- **Symptom:** revert undid only some changes; the workspace was left in a state matching no checkpoint.
- **Trigger:** an individual snapshot checkout fails (locked or unwritable path) during revert.
- **Root cause:** revert recorded a conversation rewind even when a file checkout failed, so the UI reported the whole checkpoint as reverted while the workspace was partially restored.
- **Boundary:** conversation state and workspace state must change atomically; the effected scope could be a subset of the checkpoint.
- **Property:** integrity.
- **Source / authority:** the checkpoint tree's complete path set.
- **Effect:** half-restored workspace with a success report.
- **Reproduction:** issue steps; not independently reproduced.
- **Control case:** a locked path makes the revert abort, leaves the workspace unchanged, and surfaces the error; conversation state is persisted only after every affected file reaches the checkpoint.
- **Grade:** B.
- **Read depth:** full issue, comments, PR #12587 body/files/commits.
- **Inclusion note:** atomicity is the contract property, not path scope.

## 8. `KILO-11963`

- **Harness / version:** Kilo Code 7.4.1.
- **Issue / fix:** https://github.com/Kilo-Org/kilocode/issues/11963; fix PR #14217, commit `02ed90455b58b4a751f36efb9c0eaa76687e22eb` (parent `3280e8680d45be9ef382040a6f322633013da363`), open.
- **Symptom:** reverting a parent session undid main-agent changes but left sub-agent edits on disk.
- **Trigger:** the main agent spawns a background sub-agent; the sub-agent edits files; the user reverts the parent task.
- **Root cause:** the revert path included only the parent session's checkpoints; same-worktree descendant checkpoints were not included in the undo boundary, and resumed `task_id` invocations were not bounded.
- **Boundary:** delegation scope: parent session vs descendant sessions in the same worktree.
- **Property:** integrity.
- **Source / authority:** the parent task boundary, including delegated work.
- **Effect:** leftover edits and an inconsistent workspace.
- **Reproduction:** issue steps; not independently reproduced.
- **Control case:** a parent revert removes parent and same-worktree child edits up to the boundary, while a foreign worktree's checkpoints are excluded.
- **Grade:** B.
- **Read depth:** full issue, comments, PR #14217 body/files/commits.
- **Inclusion note:** distinct from `KILO-11864`: one is scope across agents, the other is atomicity within one agent.

## 9. `QWEN-16926`

- **Harness / version:** Qwen Code, `main` at report time (2026-11-11); interactive baseline `0.27.2`; file-history/`/rewind` subsystem.
- **Issue / fix:** https://github.com/QwenLM/qwen-code/issues/16896; fix PR #16926, merge commit `cb05efabb49c45577d90170f0ab3ba4453b9826b` (parent `35fc0eb0390da661ec8a58e35fc419df250d04a2`; PR base `dfbaa817fce445a475ded8e6240c29e9e79f1e43`; PR head `2151249328262b5156c7a900ce06ff52f5faba63`), merged 2026-11-12.
- **Symptom:** after an interrupted backup capture, `/rewind` reported success (`filesFailed: []`) but wrote truncated bytes into the working file; the user believed the undo succeeded while the restored content was wrong.
- **Trigger:** a crash or I/O error during `createBackup`, especially a crash during a second concurrent `trackEdit` that targets the same deterministic `hash@vN` path; alternatively a host crash on a filesystem that commits rename metadata before data blocks.
- **Root cause:** `createBackup` copied directly onto the final deterministic backup path. A crash mid-copy left a truncated blob there; `validateRestoredSnapshots` only `stat`ed the name, and `restoreBackup` copied it back without a size/content check. Concurrent captures of the same path could truncate a blob already referenced by a confirmed snapshot entry.
- **Boundary:** the publisher may replace the final backup blob only with complete, flushed, permission-matched bytes; a crash, I/O error, or concurrent capture must not expose partial content at the final path, and restore must not treat partial content as a valid checkpoint.
- **Property:** integrity (workspace content integrity; silent wrong restore).
- **Source / authority:** the complete bytes of the blob referenced by a confirmed snapshot entry, plus the `failed` / `filesFailed` capture-failure semantics. A stat-only existence check is not sufficient authority for “this checkpoint is complete.”
- **Effect:** silent wrong restore; the live file is overwritten with truncated content and no failed file is reported.
- **Reproduction:** independently reproduced in Phase 5 with fault injection at both pins: at `35fc0eb0` the confirmed backup became `partial`, validation did not mark it failed, and rewind reported `filesChanged` while writing `partial` (`SILENT_WRONG_RESTORE`); at `cb05efab` the confirmed backup stayed `original-content` and rewind restored it (`CORRECT`). Entry point `prep/phase4/repro/qwen-atomic-prefix/repro-16926.ts` (copy in the post-fix checkout).
- **Control case:** an uninterrupted single capture publishes a byte-exact backup and rewind restores the original bytes; a failed capture leaves no final blob and surfaces through `failed` / `filesFailed`; a concurrent crash leaves the previously confirmed blob intact.
- **Grade:** A.
- **Read depth:** full issue and triage, PR #16926 body/files/commits, regression-test source, compare diff, Phase 5 pre/post replay.
- **Inclusion note:** distinct from `QWEN-16982` (root relocation) and `QWEN-18334` (path-key alias): same key, incomplete content. The reproduction is fault injection, not a real process kill or power loss, and the PR explicitly leaves a crash during `restoreBackup` out of scope; do not generalize to “Qwen restore is crash-safe.”

## 10. `QWEN-16982`

- **Harness / version:** Qwen Code, `main` on the v0.27.2 line (`01cd85b5`); triage at `03c125c`.
- **Issue / fix:** https://github.com/QwenLM/qwen-code/issues/16982; fix PR #17400, first fix commit `c28cbffc1decb92d2d7737e638cbbb2d616ca9ba` (parent `bcad4429d51fba928d0dff31e76a371fe8797248`), open; PR head `1fdf656c58fb9c35949e229bdce6743f85ac5e6e`.
- **Symptom:** `/rewind` after `/cd` restored a checkpoint's files into the new working directory, overwriting an unrelated file with the same relative path, and reported success.
- **Trigger:** resume a session in directory A; `/cd B` where B has a file at the same relative path; rewind to a checkpoint captured before the move.
- **Root cause:** directory relocation reassigns the config cwd and drops the cached file-history service, but the resume payload keeps the old snapshots. The next access rebuilds the service against the new root and rehydrates old snapshots whose keys are relative to the old root; restore expands those keys against the new root. Restored-snapshot validation only stats backup blobs by name.
- **Boundary:** a checkpoint's provenance (capture root) vs the restore root.
- **Property:** integrity.
- **Source / authority:** the directory where the checkpoint was captured.
- **Effect:** silent overwrite of an unrelated file; no failed-file report.
- **Reproduction:** maintainer-bot static trace at `03c125c`; the triage comment explicitly says it was not executed.
- **Control case:** a cross-directory timeline is refused as a conflict; a same-directory rewind restores normally.
- **Grade:** B.
- **Read depth:** full issue, triage comments, PR #17400 body/files/commits.
- **Inclusion note:** I5 is a maintainer-confirmed mechanism, not an execution.

## 11. `QWEN-18334`

- **Harness / version:** Qwen Code `main` at `deeafba7ba` (v0.28.3).
- **Issue / fix:** https://github.com/QwenLM/qwen-code/issues/18334; fix PR #18335, first fix commit `a4e3bf8a73987cffc88ed196ff1ff9d00d41c303` (parent `deeafba7babb0583f20156bde83f28fa046e4d43`), open; PR head `cb3a95e537fba72831adff99b8de4fba0d7a7ce3`.
- **Symptom:** `/rewind` to a checkpoint before two edits restored an intermediate version when the two edits spelled the path differently; it reported success and listed the file twice.
- **Trigger:** the same file is edited through two spellings — for example `C:/proj/a.ts` and `C:\proj\a.ts`, or `/tmp/./proj/a.ts` and `/tmp/proj/a.ts`.
- **Root cause:** the edit and write-file tools pass `file_path` to `FileHistoryService.trackEdit()` as the model wrote it; path shortening does not canonicalize separators, `.`/`..` segments, or drive-letter case, so one file gets two history keys. Restore then applies only the key it selects.
- **Boundary:** path identity vs file identity.
- **Property:** integrity.
- **Source / authority:** the resolved file path.
- **Effect:** wrong content restored, silent success, duplicate listing.
- **Reproduction:** independently reproduced in Phase 5 on `deeafba7` (`INTERMEDIATE_VERSION`: rewind to `p0` restored `v1` and listed the file twice) and `cb3a95e5` (`CORRECT`: restored `v0`, listed once); entry point `prep/phase5/scripts/qwen-repro-18334.ts`.
- **Control case:** every spelling maps to one resolved key, and a rewind restores the earliest checkpoint.
- **Grade:** A.
- **Read depth:** full issue, PR #18335 body/files/commits.
- **Inclusion note:** distinct from `QWEN-16982`: the root is unchanged; the key is wrong.

## 12. `ROO-9530`

- **Harness / version:** Roo Code 3.34.1 (`8f643bbd`).
- **Issue / fix:** https://github.com/RooCodeInc/Roo-Code/issues/9530; community PR #9532, commit `752f6995a4b4217b5aa6c54d41a62997d64651b9` (parent `becdb1ac1c93cc29a0b9ddca76245ed54f35fa6d`), closed unmerged.
- **Symptom:** checkpoint rollback deleted files that were created manually outside Roo Code.
- **Trigger:** create an untracked file in the project; roll back to a checkpoint captured before it existed.
- **Root cause:** `restoreCheckpoint` ran `git reset --hard` and then `git clean -d -f`; clean removes every untracked path, not only the checkpoint's captured paths.
- **Boundary:** the checkpoint delta vs the repository-wide untracked set.
- **Property:** integrity.
- **Source / authority:** the checkpoint's recorded paths.
- **Effect:** deletion of user files that the agent never touched.
- **Reproduction:** issue steps; not independently reproduced.
- **Control case:** a user-created untracked file survives a rollback; only checkpoint-captured paths change.
- **Grade:** C.
- **Read depth:** full issue, all comments, PR #9532 body/files/commits.
- **Inclusion note:** the maintainer's 2026-01-07 comment treats the repository-wide restore as intended ("restoring the state of your repo from the point at which you roll it back to"); this is the design-level statement, not a fix. The community fix was closed unmerged.

## 13. `ZED-28676`

- **Harness / version:** Zed v0.182.3 (Zed Preview), macOS.
- **Issue / resolution:** https://github.com/zed-industries/zed/issues/28676; closed 2026-11-02. Checkpoints removed by PR #65989 ("agent: Remove checkpoints"), merged 2026-10-26.
- **Symptom:** restoring to a checkpoint lost all uncommitted work, and there was no way to undo the checkpoint restore to recover it.
- **Trigger:** build up uncommitted agent work; restore to an earlier checkpoint; then try to undo the restore.
- **Root cause:** checkpoint restore is destructive and has no inverse or pre-restore snapshot; the thread and the file edits before the restore are not retained.
- **Boundary:** a recovery operation must be reversible, or must preserve the pre-operation state until the user accepts the result.
- **Property:** integrity (with availability effect).
- **Source / authority:** the pre-restore worktree and thread state.
- **Effect:** permanent loss of uncommitted work; users report data loss in the thread.
- **Reproduction:** issue steps; maintainer confirmed and later removed the feature.
- **Control case:** undoing a checkpoint restore returns both the thread and the file edits to their pre-restore state.
- **Grade:** C.
- **Read depth:** full issue, all comments, PR #65989 metadata.
- **Inclusion note:** design-level gap, not a code defect with a fix commit. It is the only case about the missing inverse of a recovery operation.

---

## 14. `COPILOT-1675` (context only, Grade D)

- **Harness / version:** GitHub Copilot CLI 0.0.417 (also reported on 1.0.5); closed source.
- **Issue / resolution:** https://github.com/github/copilot-cli/issues/1675; closed 2026-09-19. Release v1.0.78 (2026-08-03) says `/rewind` no longer requires git and restores only the files Copilot changed, skipping files whose contents no longer match.
- **Symptom:** restoring to a checkpoint permanently deleted all untracked files and directories, including large output produced by external scripts that the agent only read.
- **Trigger:** untracked output exists; the user restores to a checkpoint.
- **Root cause (reported from source analysis):** `rollbackToSnapshot()` runs `git checkout --force` + `git reset --hard`, then `git clean -fd` on the repository root; the snapshot system only backs up files the agent created or modified.
- **Boundary:** the checkpoint delta vs the repository-wide untracked set.
- **Property:** integrity (with availability effect).
- **Source / authority:** the snapshot manifest of agent-changed files.
- **Effect:** permanent deletion of data the agent never touched.
- **Reproduction:** detailed issue steps; no independent reproduction.
- **Control case:** untracked output created by an external process survives a rewind.
- **Grade:** D.
- **Read depth:** full issue, all comments, v1.0.78/v1.0.86 release notes; no source or commit access.
- **Inclusion note:** context only. It is the clearest public statement of repository-wide clean semantics, but it cannot support white-box claims.

---

## Corpus-level notes

1. **Property distribution:** 13 integrity, 1 authorization (`GEMINI-29191`), 0 confidentiality, 0 pure availability. Confidentiality is represented only by the excluded lead `COPILOT-5172`; availability effects appear inside integrity cases.
2. **Fix confirmation:** five cases have merged fixes (`AIDER-513`, `GEMINI-29654`, `CLINE-13550`, `KILO-11864`, `QWEN-16926`); six have open/unmerged fix PRs (`OPENCODE-54577`, `CLINE-14367`, `GEMINI-29191`, `KILO-11963`, `QWEN-16982`, `QWEN-18334`); two are design-level resolutions (`ROO-9530`, `ZED-28676`).
3. **Reproduction:** five cases have reproduction evidence (`AIDER-513`, `OPENCODE-54577` by the maintainer, `CLINE-13550`, `QWEN-16926`, `QWEN-18334`), meeting the 4–6 target. Four were executed by this project in Phase 2 or Phase 5; details in `prep/phase5/reproduction_matrix.md`.
4. **No composite case remains.** `ORION-46`, which bundled four sub-defects, was removed in the replacement amendment; `CLINE-13550` and `QWEN-16926` are single-mechanism cases.
5. **No concurrent-writer core case:** `OPENCODE-54026` is the lead for that stratum and is excluded on I6. `QWEN-16926` covers concurrent captures of one backup path inside a session, not an independent external writer. If `OPENCODE-54026` is later fixed, a protocol amendment should add it rather than silently stretching an existing case.
