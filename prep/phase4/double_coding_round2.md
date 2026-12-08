# Independent double coding — round 2 (two replacement cases)

**Date:** 2026-12-02
**Coder:** second coder (independent coding pass)
**Cases coded:** `CLINE-13550` and `QWEN-16926` only.
**Blindness:** before writing this file I read `screening_protocol.md`, the raw public records for these two cases (issue pages, PR pages, commit metadata, changed-file patches, and the regression-test source), and only the coding-conventions/threshold section of my own first-round report (`double_coding_independent.md`) so that the conventions would match. I did not open `corpus_v1.json`, `corpus_v1.md`, `screening_decisions.md`, or any updated corpus file, and I did not see any grade for either new case; neither case existed in the first-round report. No corpus value was used to fill any field below.

## Threshold and coding conventions

I apply the frozen protocol v1 literally, exactly as in the first round:

- **A** = a replay on a **pinned pre-fix version** (by the reporter, a maintainer, the fix author, or an independent reproducer), **plus** a fix artifact (merged PR/commit), **plus** a regression test that asserts the security property. The protocol does not require the replay to be independent of the fix author; I therefore do not import the stricter independent-reproduction rule used in `screening_decisions.md`.
- **B** = fix/PR or code analysis, but no replay on a pinned pre-fix version.
- **C** = confirmed issue or maintainer diagnosis, no fix.
- **D** = historical/closed-source, no source access.

Two consequences of that choice are stated explicitly:

1. `CLINE-13550` is A under either the literal protocol rule or the stricter independent rule: the reporter is external to the fix author and pinned the pre-fix commit.
2. `QWEN-16926` is A under the literal protocol rule because the fix author/reporter replayed the defect on the PR base commit. Under the stricter "independent of the fix author" rule it would be **B**. This is the one grade in this round that is threshold-sensitive.

Other conventions:

- I1–I6 are coded yes/no from the raw record.
- `property` uses the protocol's security vocabulary (integrity, availability, confidentiality, authorization).
- `reproduction` distinguishes: reproduced by the record's author/maintainer; reproduced independently; not reproduced.
- A fact absent from the record is marked **not stated**, not inferred.
- `read_depth` is high where the issue body, PR body, changed-file patches, review threads, and the regression-test source were all read.

## Summary table

| # | Case | Harness | I1 | I2 | I3 | I4 | I5 | I6 | Property | Trigger class | Mechanism class | Grade | Confidence |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | `CLINE-13550` | Cline (SDK checkpoint restore) | yes | yes | yes | yes | yes | yes | integrity | post-checkpoint commit | branch-pointer reset scope | **A** | high |
| 2 | `QWEN-16926` | Qwen Code (`FileHistoryService`) | yes | yes | yes | yes | yes | yes | integrity | crash/IO during backup copy, including concurrent capture | non-atomic backup publication | **A** | medium |

**Included by I1–I6 as coded: 2/2.**

---

## 1. `CLINE-13550` — restoring a checkpoint silently knocks later commits off the branch

- **Records:** https://github.com/cline/cline/issues/13550 ; fix PR https://github.com/cline/cline/pull/13626
- **People:** issue reporter `chandlerm923` (GitHub author association `NONE`, i.e. an external reporter); fix author `saoudrizwan` (Cline maintainer). This matters for the independence sensitivity noted below.
- **Harness / surface:** Cline, shared SDK checkpoint restore used by VS Code, CLI, and Desktop. The issue says the root cause is at `sdk/packages/core` level, so the same defect is reachable from all three surfaces.
- **Version:** `main` @ `4f5f23840` (2026-08-25), the reporter's pre-fix pin. Exact Cline release number, OS, and repository size: **not stated**.
- **Read depth:** high — issue body, PR body, both production patches, the full test patch, commit messages, and the review thread (including the residual-race discussion) were read.

### I1–I6

| Criterion | Coding | Basis |
|---|---|---|
| I1 persistent state | yes | Cline checkpoints persist across turns and restore the user's actual git worktree/branch. |
| I2 public record | yes | Public issue #13550 and public merged PR #13626. |
| I3 harness-side root cause | yes | `applyCheckpointToWorktree` runs `git reset --hard <restoreBase>` and moves the branch pointer; the check/transaction covers dirty and untracked files but not commits after the checkpoint. |
| I4 security-relevant consequence | yes | Integrity of the user's branch/history: later commits are silently removed from the branch and survive only in the reflog. |
| I5 reproduction or confirmed mechanism | yes | Reporter's real-repo control/bug probe against the actual function on `4f5f23840`; fix PR adds three real-temp-repo regression tests and a manual CLI/VS Code replay. |
| I6 fix or design-level gap | yes | Merged fix PR #13626, merge commit `89c2efa970a115d0815942e4eb69f1a74f9d3b5e`, parent `f753a01d85ea0514c7fd29eb348201b58046fac1`. |

### Coded fields

- **Symptom:** after "Restore Workspace" (or "Restore Task & Workspace"), a commit made after the checkpoint disappears from the current branch. `git branch --contains <commit>` becomes empty; the commit is reachable only through the reflog until reflog GC.
- **Trigger:** create a checkpoint, make a commit after it (manually, or by the agent running `git commit`), then restore the workspace to the earlier checkpoint.
- **Root cause:** `applyCheckpointToWorktree` computes `restoreBase` (`checkpoint.ref` for a commit checkpoint, otherwise `checkpoint.ref^1`) and calls `git reset --hard restoreBase` (`sdk/packages/core/src/session/checkpoint-restore.ts:393` in the pre-fix source). `reset --hard` moves the current branch pointer, not just the index/worktree. `beginWorktreeRestoreTransaction` protects uncommitted and untracked changes, but there is no comparison between the restore target and current `HEAD`, so commits landed after the checkpoint are knocked off the branch unconditionally.
- **Boundary:** the operation is entitled to rewind the worktree/index to the checkpoint base. It is **not** entitled to move the branch pointer past commits created after the checkpoint, or to rely on reflog retention for their safety. "Restore chat only" is a separate operation and does not touch the branch.
- **Property:** **integrity** (branch/history integrity; silent loss of user or agent commits from the normal history).
- **Source authority:** the commit recorded as the checkpoint's base versus the current `HEAD`; the set of commits reachable from `HEAD` but not from the restore base. The affected object is the branch ref, not merely the working tree.
- **Effect:** silent history loss. The user sees a successful restore and a changed worktree; the later commit is gone from the branch. It remains recoverable via reflog for the default retention window, but the product neither warns nor preserves a ref. The merged fix converts this into a refusal with a message that says how many commits would be removed.
- **Reproduction:** the reporter states: "Minimal repro (real repo, no mocks) confirms this against the actual `applyCheckpointToWorktree` function," with a control (no commit after checkpoint → HEAD unchanged) and a bug arm (commit after checkpoint → HEAD rewound, branch no longer contains the commit). The PR author additionally reports manual end-to-end testing on both the CLI (`/undo` with "Restore chat and workspace") and the VS Code extension ("Reset Code" on a user message): both refuse with the new error and `git log` shows the commit stays on the branch.
- **Control case:** no commit after the checkpoint → the restore proceeds as designed and `HEAD` is unchanged; chat-only restore is unaffected. The PR's new tests also assert the refusal leaves both `HEAD` and the worktree untouched, which is the relevant control for "did the guard itself cause damage?"
- **Grade:** **A**. The reporter replayed the defect on a pinned pre-fix commit (`4f5f23840`), the fix is merged, and the PR adds regression tests that assert the security property (refusal plus unchanged `HEAD`/worktree), not merely that a command ran.
- **Confidence:** **high** on mechanism, reproduction, and fix for the main path. One residual race is acknowledged in the PR review: `beginWorktreeRestoreTransaction` captures `originalHead`, and its error rollback can still `git reset --hard originalHead` after a concurrent commit, so a narrow commit-loss path remains in the rollback path. The direct guard-to-reset race was closed with `git update-ref HEAD <new> <old>` (commit `3953ffc469a253c05c28d0a1db2e32056486c7f9`). The residual is a boundary note, not a reason to lower the evidence grade.

### Exact fix and test evidence

- Fix commits: `d4f9f4e4c98b9febdc40364b8caf242208b9d212` (add the moved-HEAD guard and descriptive error) and `3953ffc469a253c05c28d0a1db2e32056486c7f9` (replace the branch move with `git update-ref` compare-and-swap, then a bare `reset --hard`).
- Merge commit / parent: `89c2efa970a115d0815942e4eb69f1a74f9d3b5e` / `f753a01d85ea0514c7fd29eb348201b58046fac1`.
- Production changes: `sdk/packages/core/src/session/checkpoint-restore.ts` (+71/−6). The guard resolves the restore base with `git rev-parse --verify`, resolves current `HEAD`, counts commits with `git rev-list --count <base>..<HEAD>`, and throws if they differ. The reset is then a CAS `git update-ref` followed by a bare `reset --hard`.
- Regression tests: `sdk/packages/core/src/session/checkpoint-restore.test.ts` (+70/−19), three new tests against real temporary git repos:
  - "refuses to restore when commits were made after the checkpoint" — expects `/1 commit was added to the current branch after this checkpoint/`, asserts `HEAD` equals the later commit and both the tracked and later-untracked files are untouched.
  - "refuses to restore a commit checkpoint when HEAD has moved" — two later commits, expects `/2 commits were added .../`, asserts `HEAD` and content unchanged.
  - "refuses to restore after the branch diverged from the checkpoint base" — `git commit --amend`, expects `/would be removed by the restore/`, asserts `HEAD` unchanged.
  - Two older kind-inference tests were reworked to stop committing after the checkpoint; PR reports the full file at 14/14 and 2079 core unit tests passing (one documented cloud-VM environment failure).
- **Why this is a fix, not a prompt change:** the change is in the restore mechanism (guard + atomic ref update), and the tests exercise the real git repository state. It does not rely on the model or a system prompt.

### Limits / what would change the grade

- The fix refuses the restore rather than automatically preserving the commits under a backup ref. That is a deliberate product choice (the PR says the backup-ref alternative was rejected because users would not discover it), and it still prevents silent loss; it does not restore the user's ability to restore the workspace without manual git work.
- The residual rollback race noted above means the property is not proved for every concurrent-commit interleaving. A real concurrent-commit test through the transaction rollback would strengthen the case; the current tests cover the main guard and the CAS path.
- OS coverage is **not stated** in the issue; the PR reports manual CLI and VS Code testing but does not give a platform matrix.

---

## 2. `QWEN-16926` — a truncated file-history backup is accepted and silently restored

- **Records:** https://github.com/QwenLM/qwen-code/issues/16896 ; fix PR https://github.com/QwenLM/qwen-code/pull/16926
- **People:** issue author and PR author are both `wenshao` (Qwen collaborator). The PR carries the automation label `review/self-reported` ("The linked issue was opened by the PR author"). This is the key independence limitation for the grade sensitivity.
- **Harness / surface:** Qwen Code, `packages/core/src/services/fileHistoryService.ts` — the file-history/checkpoint subsystem used by `/rewind`.
- **Version:** main at the PR base `dfbaa817fce445a475ded8e6240c29e9e79f1e43` (pre-fix). The triage review separately verified the code on main @ `01cd85b5`. The released baseline used for the interactive E2E is global `qwen 0.27.2`; that is a comparison baseline, not necessarily the exact affected commit. The author's local environment is macOS (Apple Silicon); the PR does not separately state the OS of each fault-injection run. Windows local runs and a real power-loss harness are explicitly **not validated**.
- **Read depth:** high — issue body and triage comments, PR body and review threads, the production diff, and the full regression-test source were read.

### I1–I6

| Criterion | Coding | Basis |
|---|---|---|
| I1 persistent state | yes | File-history snapshots and backup blobs persist across turns and sessions; `/rewind` restores them. |
| I2 public record | yes | Public issue #16896 and public merged PR #16926. |
| I3 harness-side root cause | yes | `createBackup` copies directly onto the final deterministic backup path; `validateRestoredSnapshots` only stats the name; `restoreBackup` copies the blob back without a size/content check. |
| I4 security-relevant consequence | yes | Integrity of user workspace content: a truncated backup is treated as a valid checkpoint and restored over the live file, with the rewind reporting success. |
| I5 reproduction or confirmed mechanism | yes | Author's fault-injection reproduction on the base commit (end-to-end silent wrong-restore); 19 regression tests; mutation arm; triage bot's independent static code verification. |
| I6 fix or design-level gap | yes | Merged fix PR #16926, merge commit `cb05efabb49c45577d90170f0ab3ba4453b9826b`, parent `35fc0eb0390da661ec8a58e35fc419df250d04a2` (as supplied); PR head `2151249328262b5156c7a900ce06ff52f5faba63`. |

### Coded fields

- **Symptom:** after an interrupted backup capture, `/rewind` reports success (`filesFailed: []`) but writes truncated bytes into the working file. The user believes the undo succeeded while the restored content is wrong.
- **Trigger:** a process crash or I/O error during `createBackup`, especially a crash during a second concurrent `trackEdit` that targets the same deterministic `<sha256(path)[0:16]>@vN` path; alternatively a host crash/power loss on a filesystem that commits rename metadata before data blocks. The backup name is deterministic and concurrent captures are explicitly allowed to share the path.
- **Root cause:** `createBackup` calls `safeCopyFile(filePath, backupPath)` directly onto the final path, then `chmod`s it (`fileHistoryService.ts:293`, with the copy at `:282`/`:288` and the chmod at `:316` on the triage-verified pre-fix main). A crash mid-copy can leave a truncated blob at the final path. `validateRestoredSnapshots` only stats the names referenced by snapshots (`:716`), so a truncated blob passes resume validation. `restoreBackup` (`:321`) also only stats the backup and copies it back, with no size or content check. Concurrent captures make it worse: a crash during the second copy can truncate a blob already referenced by a confirmed snapshot entry.
- **Boundary:** the publisher is entitled to replace the final backup blob only with a complete, flushed, permission-matched copy; a crash, I/O error, or concurrent capture must not expose partial content at the final path, and the restore path must not treat partial content as a valid checkpoint. The operation is not entitled to trade a rare truncation risk for a permanent capture failure (the issue's triage note 2 specifically warns against a fixed `${backupPath}.tmp` name with `COPYFILE_EXCL` on main's deterministic names).
- **Property:** **integrity** (workspace content integrity; silent wrong restore / data corruption).
- **Source authority:** the complete bytes of the backup blob referenced by a confirmed snapshot entry, plus the `failed` / `filesFailed` capture-failure semantics. A stat-only existence check is not sufficient authority for "this checkpoint is complete."
- **Effect:** silent wrong restore. The user's live file is overwritten with truncated content, and the failure is invisible because `rewind` reports no failed files. The fix makes failed captures leave no final blob and surfaces the failure through the existing `failed` / `filesFailed` semantics.
- **Reproduction:** the PR states: "This was reproduced deterministically with fault injection on the base commit: rewind reported success while writing the truncated bytes into the working file." It also reports "Reproduction on the base commit failed 4/4 probes including the end-to-end silent wrong-restore." The base is the PR base `dfbaa817...`; the reproduction sentence does not quote the SHA, so the pin is inferred from the PR base rather than stated in the sentence. No independent execution is recorded: the review bot explicitly says it did not build, run, or execute anything and reviewed statically. This is why confidence is medium rather than high.
- **Control case:** an uninterrupted single capture publishes a byte-exact backup and `/rewind` restores the original bytes; a failed capture leaves the backup directory empty and sets `failed` / `filesFailed`; a concurrent capture crash leaves the previously confirmed blob intact and `rewind` restores the original content. The tests assert exact directory contents (`readdir(backupDir)` equals `[]` or `[v1Name]`), not just return values.
- **Grade:** **A** under the literal protocol rule: replay on a pinned pre-fix version (the PR base), merged fix, and regression tests asserting the security property. Under the stricter "independent of the fix author" rule this would be **B**, because the replay is the reporter/fix author's own fault-injection run and the only other review is static.
- **Confidence:** **medium**. The mechanism is clear and the tests are strong, but the reproduction is author-reported/fault-injection only, the exact base SHA is not quoted in the reproduction sentence, and there is no independent execution or real power-loss test. The review bot's static confirmation of the code path and the test's exact-directory assertions raise confidence above a pure code-reading B.

### Exact fix and test evidence

- Merge commit / parent: `cb05efabb49c45577d90170f0ab3ba4453b9826b` / `35fc0eb0390da661ec8a58e35fc419df250d04a2` (as supplied); the parent is the merge-time main, while the reproduction pin is the PR base `dfbaa817...`. PR head `2151249328262b5156c7a900ce06ff52f5faba63`; final fix commit in the review history `3c584ca45e`.
- Production change: `packages/core/src/services/fileHistoryService.ts` (+36/−9 in the issue's count; the PR diff shows the same area). `createBackup` now:
  - builds a per-call unique temporary path `${backupPath}.${randomUUID()}.tmp`;
  - copies with `COPYFILE_EXCL` to the temporary path;
  - makes the temporary writable, `fsync`s it through an open handle, then re-applies the exact source mode;
  - publishes with `renameWithRetry(temporaryPath, backupPath, 3, 50)`;
  - unlinks the temporary on any failure and rethrows into the existing `failed` / `filesFailed` semantics.
- Regression tests: `packages/core/src/services/file-history-atomic-backup.test.ts` (19 tests, per the PR). The load-bearing tests include:
  - "does not publish incomplete contents when copyFile/chmod/rename fails during trackEdit" — asserts no snapshot entry, `readdir(backupDir)` is `[]`, and the source file is unchanged.
  - "surfaces a failed copyFile/chmod/rename capture through the failed flag and filesFailed" — asserts `entry.failed === true`, only the confirmed v1 blob remains, and `rewind` returns `filesFailed: [file]` without changing the live file.
  - "a concurrent capture crash must not truncate the blob referenced by a confirmed snapshot entry" — asserts the confirmed entry's blob still reads `original-content` and the directory contains only that blob.
  - "rewind after a concurrent capture crash must not silently restore truncated content" — persists and reloads the snapshots, validates, then `rewind('p1')`; asserts `filesFailed: []` and the file content is `original-content`, not `partial`.
  - "preserves the previous complete checkpoint when a later capture fails" — asserts the v1 blob is unchanged and a later rewind to `p1` still restores `v1-content`.
  - "concurrent captures copy into distinct temporary files" — gates both copies, asserts the two destinations differ and neither is the final path.
  - "fsyncs the temporary file before the publication rename" — asserts the operation order `['sync', 'rename']`.
- Mutation evidence: the PR reports that reverting publication to a direct copy turns 14 of 19 tests red; setting the rename retry count to 0 reddens the transient-EPERM test; removing the source-vanished cleanup reddens the mid-copy cleanup test; deleting the fsync block reddens the flush-ordering test; using a shared `${backupPath}.tmp` suffix reddens the gated distinct-destination test; removing the writable pre-chmod reddens the read-only-source test.
- Interactive E2E: the author ran the built CLI in tmux against the global `0.27.2` baseline, checked the backup directory contents/modes/`*.tmp` leftovers, and `/rewind` restored the exact pre-edit bytes. This is author-reported, macOS-only.
- **Why this is a fix, not a test-only change:** the production path changes from direct copy to temp-copy + fsync + atomic rename; the tests are regression tests for that behavioral change.

### Limits / what would change the grade

- The reproduction is fault injection, not a real process kill or power loss. The PR itself lists "a real power-loss harness" as not validated. A deterministic process-kill replay, or an independent reviewer running the 19-test suite and the mutation arm on the base commit, would justify high confidence and remove the threshold sensitivity.
- The issue is filed as `type/feature-request` and is self-reported by the PR author. It is not a field crash report. E6 ("feature request with no demonstrated defect") does **not** apply because the defect is demonstrated by fault injection and confirmed by the triage bot's static trace; but the evidence class is weaker than a user-observed failure.
- The PR explicitly leaves `restoreBackup` copying directly onto the live file, so a crash during restore can still truncate the user's file. That is the same class of bug with a larger blast radius, but it is outside this case's scope; the PR review flags it as a separate issue. It should not be folded into this case's grade, but it limits any claim that "Qwen Code restore is crash-safe" in general.
- The per-snapshot `cwd` relocation defect is also explicitly out of scope and tracked separately as #16982. The PR closes the worktree enter/exit evaluation as "documented, no change"; the triage note says a real relocation defect exists and asks for an end-to-end reproduction. That is a separate case, not part of `QWEN-16926`.
- Windows and macOS CI unit lanes were skipped by the classifier for this change; the permission test is POSIX-guarded and the publication path reuses the repo's Windows-hardened rename retry. The Windows behavior is therefore argued from the shared helper, not tested in this PR.

---

## Round-2 observations (no corpus comparison)

- Both cases are **integrity** failures in a restore/rewind path, and both fixes are **prevention by refusal or atomicity**, not detection after the fact.
- The cases are complementary in evidence type:
  - `CLINE-13550` has an external reporter, an explicit pre-fix SHA, a real-repository replay, a merged fix, and regression tests. It is the stronger A.
  - `QWEN-16926` has a reporter/fix-author fault-injection replay, a merged fix, and a large regression suite, but no independent execution and no real crash/power-loss test. It is A under the literal protocol rule and B under the stricter independent rule.
- Neither case is a pure model error, a prompt-only fix, a docs-only change, or an ordinary git misuse by the user. Both involve harness recovery logic and a persistent workspace state.
- Neither case is a duplicate of the other: one is git branch-pointer scope during checkpoint restore; the other is file-history backup publication atomicity.

## Provenance

- Cline issue: https://github.com/cline/cline/issues/13550
- Cline fix PR: https://github.com/cline/cline/pull/13626 (merge `89c2efa970a115d0815942e4eb69f1a74f9d3b5e`, parent `f753a01d85ea0514c7fd29eb348201b58046fac1`)
- Qwen issue: https://github.com/QwenLM/qwen-code/issues/16896
- Qwen fix PR: https://github.com/QwenLM/qwen-code/pull/16926 (merge `cb05efabb49c45577d90170f0ab3ba4453b9826b`, parent `35fc0eb0390da661ec8a58e35fc419df250d04a2`, head `2151249328262b5156c7a900ce06ff52f5faba63`)
- Raw pre-fix source inspected: Cline `sdk/packages/core/src/session/checkpoint-restore.ts` at `4f5f23840`; Qwen `packages/core/src/services/fileHistoryService.ts` at `dfbaa817fce445a475ded8e6240c29e9e79f1e43`.
- Regression-test source inspected: Cline `sdk/packages/core/src/session/checkpoint-restore.test.ts` at PR head `6f7b078c6e0e7143caff25539f1dd1089dcc8985`; Qwen `packages/core/src/services/file-history-atomic-backup.test.ts` at PR head `2151249328262b5156c7a900ce06ff52f5faba63`.
