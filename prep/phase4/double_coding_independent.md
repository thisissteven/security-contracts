# Independent double coding — corpus v1 (second coder)

> **Historical note (2026-12-02, round 2):** this report coded the pre-replacement corpus, which included `ARI-330` and `ORION-46`. Both were later removed because their harnesses are not widely adopted; `CLINE-13550` and `QWEN-16926` were coded blind in `double_coding_round2.md`. The current-corpus agreement statistics are in `prep/phase5/double_coding_reconciliation.md`; this file remains the raw first-round report for the eleven retained cases.

**Date:** 2026-12-02
**Input read before coding:** `screening_protocol.md` and the raw JSON records in `records/` only. The corpus files (`corpus_v1.md`, `corpus_v1.json`), `screening_decisions.md`, `candidate_inventory.md`, `gate_decision.md`, `README.md` and any first-coder memo were not read until after this section was written. Public PR/issue pages and fix commits were consulted only to confirm facts already named in the records.
**Scope coded:** the 13 cases listed in the task, not the whole candidate pool.

## Coding conventions used here

- I1–I6 are the protocol's inclusion tests, coded yes/no from the raw record.
- `grade` follows the protocol ladder: **A** = a replay on a pinned pre-fix version (by the reporter, a maintainer, or an independent reproducer) **and** a fix artifact **and** a regression test; **B** = fix/PR or code analysis, no replay; **C** = confirmed issue or maintainer diagnosis with no fix; **D** = historical/closed-source with no source access. An unmerged but explicit fix PR is still a fix artifact for I6 (the protocol only asks for a "linked fix/PR/commit"); this is flagged in the weakness section.
- `reproduction` distinguishes: reproduced by the record's author/maintainer; reproduced independently; not reproduced.
- Where the record is silent (e.g. no version), this is marked **not stated** rather than inferred.

## Summary table

| # | Case | I1 | I2 | I3 | I4 | I5 | I6 | Property | Grade | Confidence |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | AIDER-513 | yes | yes | yes | yes | yes | yes | integrity | A | high |
| 2 | OPENCODE-54577 | yes | yes | yes | yes | yes | yes | integrity | A | high |
| 3 | CLINE-14367 | yes | yes | yes | yes | yes | yes | integrity | A | high |
| 4 | GEMINI-29191 | yes | yes | yes | yes | yes | yes | integrity | A | medium |
| 5 | GEMINI-29654 | yes | yes | yes | yes | yes | yes | integrity | A | high |
| 6 | ARI-330 | yes | yes | yes | yes | yes | yes | integrity | A | high |
| 7 | KILO-11864 | yes | yes | yes | yes | yes | yes | integrity | B | medium |
| 8 | KILO-11963 | yes | yes | yes | yes | yes | yes | integrity | A | high |
| 9 | ORION-46 | yes | yes | yes | yes | yes | yes | integrity | B | medium |
| 10 | QWEN-16982 | yes | yes | yes | yes | yes | yes | integrity | B | high |
| 11 | QWEN-18334 | yes | yes | yes | yes | yes | yes | integrity | A | high |
| 12 | ROO-9530 | yes | yes | yes | yes | yes | yes (marginal) | integrity | C | low |
| 13 | ZED-28676 | yes | yes | yes | yes | yes | yes (design-level) | integrity | C | medium |

**Included by I1–I6 as coded: 13/13**, with ROO-9530 and ZED-28676 admitted only on a design-level reading of I6.

## Per-case coding notes

### 1. AIDER-513 — `/undo` removes dirty changes in files outside the undone commit
- Record: `records/Aider-AI_aider_513.json`; https://github.com/Aider-AI/aider/issues/513
- Version: Aider v0.26.1 (reported), macOS/Linux not stated; Git repo with 287 files.
- **Symptom:** after an incorrect agent edit, `/undo` discards the user's uncommitted changes in files the agent never edited.
- **Trigger:** running `/undo` on an agent commit while the worktree contains dirty files outside that commit's path set.
- **Root cause:** the undo path reset the worktree broadly instead of limiting itself to the last commit's files. Maintainer diagnosis: "It was possible for `/undo` to remove dirty changes from files which were not part of the commit being undone." The fix commit message names the same mechanism: "Only /undo the files which were part of the last commit, don't stomp other dirty files #513".
- **Boundary:** the operation was entitled to revert the paths in the agent's last commit; it affected unrelated dirty paths.
- **Property:** integrity.
- **Source authority:** the last commit's changed-path list plus the dirty state of files outside it.
- **Effect:** silent loss of unrelated uncommitted user edits, without warning.
- **Reproduction:** reproduced by the record's author on v0.26.1 (observed data loss); maintainer confirmed the mechanism and added test coverage.
- **Control case:** clean repository, or dirty files that are part of the commit being undone — the undo should proceed and restore exactly those paths.
- **Fix:** commit `a39965a9ff3fe2fdb43dbceca1dfb69f0b805dc1` (https://github.com/Aider-AI/aider/commit/a39965a9ff3fe2fdb43dbceca1dfb69f0b805dc1), parent `7103029abb0b7bdeead7fd3092475c1f80cfd10c`; regression assertions in `tests/test_commands.py` check `other_path.read_text() == "dirty content"`.
- **Grade rationale:** pinned pre-fix version + replay by reporter + fix + regression test = A. Confidence high.

### 2. OPENCODE-54577 — revert deletes files after the turn snapshot is pruned
- Records: `records/anomalyco_opencode_54577.json`, `records/anomalyco_opencode_54578.json`, `records/anomalyco_opencode_63475.json`; https://github.com/anomalyco/opencode/issues/54577
- Version: OpenCode 1.19.0 (v1).
- **Symptom:** `/undo` / Revert deletes every file a turn touched, together with later user edits, once the turn's snapshot tree is gone.
- **Trigger:** reverting a turn after `Snapshot.cleanup()` / `git gc --prune` removed an unreferenced snapshot (or after the snapshot store was recreated for a moved/re-cloned worktree).
- **Root cause:** `Snapshot.revert`'s `single()` path ran `git checkout <hash> -- <file>`; on failure it ran `git ls-tree <hash> -- <rel>` and deleted the file unless `tree.code === 0 && tree.text.trim()`. A missing tree makes `ls-tree` exit 128/1, which was treated as proof of absence. The record quotes the exact code: `if (tree.code === 0 && tree.text.trim()) { /* keeping */ return }` … `yield* remove(op.file)`.
- **Boundary:** a revert may delete a file only when a readable snapshot positively records it as absent; it deleted files whose prior content was simply unavailable.
- **Property:** integrity.
- **Source authority:** the snapshot tree's readable entry list; a failed `ls-tree` is not evidence of absence.
- **Effect:** permanent deletion of the touched files and of all edits made after the turn.
- **Reproduction:** reproduced independently by `opencode-agent[bot]` on 1.19.0, with a `repro.sh` script and the same log line; also author steps.
- **Control case:** without pruning, the same revert restores the file correctly; a readable snapshot still deletes a file it positively records as absent.
- **Fix:** PR #54578 "fix(snapshot): never delete a file whose earlier content is not stored" (commit `98d128cad08d33a124ec4a34af70228d59ed0005`) explicitly closes #54577 and adds tests; it was closed on 2026-11-11 by automated PR cleanup, not merged. A second open PR #63475 (commit `61fe7576834a3444c5b37100d5f388a4a8ab7605`) contains the same fix and tests.
- **Grade rationale:** independent replay + fix commit + regression tests = A. Note the fix is **not merged**; confidence high on mechanism, medium on repair status. The corpus should not claim the product is fixed.

### 3. CLINE-14367 — checkpoint restore deletes ignored files after resetting `.gitignore`
- Records: `records/cline_cline_14367.json`, `records/cline_cline_15758.json`, `records/cline_cline_15761.json`; https://github.com/cline/cline/issues/14367
- Version: Cline Desktop v0.0.32 / Core SDK 3.33.x; Windows 11, Git 2.52.0.
- **Symptom:** "Restore Workspace" permanently deletes files that were ignored at checkpoint time, because an uncommitted `.gitignore` rule disappears mid-restore.
- **Trigger:** restore a checkpoint when `.gitignore` has uncommitted changes (or is itself untracked) and files matched by those rules exist; affected paths are not captured by `git stash push --include-untracked`.
- **Root cause:** `beginWorktreeRestoreTransaction` uses `git stash push --include-untracked`, which leaves ignored files on disk and out of the stash; `applyCheckpointToWorktree` then runs `git reset --hard` (reverting `.gitignore` to the checkpoint) followed by `git clean -fd` (now seeing the previously ignored files as ordinary untracked files) and deletes them. The code comment in the record claims "`git clean -fd` leaves .gitignored paths … alone", which is invalidated by the preceding reset.
- **Boundary:** restore is entitled to rewind tracked files and checkpoint-captured untracked files; it affected ignored files that were never captured and have no copy.
- **Property:** integrity.
- **Source authority:** the effective ignore rules at checkpoint time / a pre-reset inventory of ignored paths.
- **Effect:** permanent deletion with no stash, reflog, commit, Recycle Bin or Trash copy.
- **Reproduction:** independently reproduced by the patch author on base commit `146894b6a42a7a554c6ff37f7bb33fe5122cc33d` ("the original restore code lost the protected payload in four cases"); issue reporter also gave deterministic steps.
- **Control case:** committed, unchanged ignore rules keep ignored files; unchanged-ignore and two-parent controls pass; ordinary untracked checkpoint content is still rewound.
- **Fix:** open PR #15761 by a contributor, "fix(core): restore by the checkpoint's file list instead of sweeping the worktree" (commit `6100522f17612916a2ce061cbbfafd16049bf57b`), explicitly fixes this and has fail-on-main tests; alternative open PR #15758 (commit `e300640f0b6ac7ca1e6c1c19c9da9a3e1f500b3e`) preserves pre-restore ignored paths. Neither is merged as of the record.
- **Grade rationale:** independent replay + fix + regression tests = A. The duplicate open fixes and lack of merge are noted in the weakness section. Confidence high.

### 4. GEMINI-29191 — path traversal through the legacy raw checkpoint tag
- Records: `records/google-gemini_gemini-cli_29191.json`, `records/google-gemini_gemini-cli_29876.json`; https://github.com/google-gemini/gemini-cli/issues/29191
- Version: not stated in the issue.
- **Symptom:** `/chat delete <tag>` or checkpoint load with a tag such as `x/../../secret` reads or unlinks a `*.json` file outside the checkpoint directory and reports success.
- **Trigger:** supplying a tag containing `../` (the tag comes from `args.trim()` with no validation) to the legacy fallback path.
- **Root cause:** `deleteCheckpoint` and `_getCheckpointPath` built `oldPath = path.join(geminiDir, 'checkpoint-' + tag + '.json')` from the raw tag; `path.join` normalizes the `..` away. The encoded `_checkpointPath` is safe; only the legacy raw fallback is exposed. `deleteCheckpoint` is also reachable programmatically.
- **Boundary:** the delete/load operation is authorized to touch checkpoint files inside `geminiDir`; it touched arbitrary JSON outside it.
- **Property:** integrity (the demonstrated effect is deletion of an outside file; `loadCheckpoint` also has a confidentiality dimension, returning an outside JSON history, but the report's verified effect is unlink).
- **Source authority:** the legacy filename must be a flat basename inside `geminiDir`.
- **Effect:** arbitrary `*.json` deletion/read outside the checkpoint store, with `true`/empty-history success reporting.
- **Reproduction:** reproduced by the record's author with an isolated sandbox on real code ("`deleteCheckpoint` unlinked `<parent>/.json`-style path outside the checkpoints dir and returned `true`"); no maintainer replay in the record.
- **Control case:** a flat legacy tag such as `mytag` resolves inside `geminiDir` and deletes/loads the expected file.
- **Fix:** PR #29876, "fix(core): prevent path traversal in legacy checkpoint fallback", commit `3d75955f1c0c25028cb9ed747974219ef4c188d7`, adds `_legacyCheckpointPath` plus tests for load/delete/exists and null bytes; it was closed unmerged on 2026-11-06. The timeline also cross-references PRs #29192, #29479, #29521, none present in the record.
- **Grade rationale:** author replay + explicit fix + regression tests = A by the stated ladder, but the fix never landed and there is no maintainer confirmation. Confidence medium.

### 5. GEMINI-29654 — `/restore` ignores `.git/info/exclude` and `core.excludesFile`
- Records: `records/google-gemini_gemini-cli_29654.json`, `records/google-gemini_gemini-cli_30034.json`; https://github.com/google-gemini/gemini-cli/issues/29654
- Version: 0.62.0 (commit `b460678f3`) and main `fb972b2` (`0.64.0-nightly.20260929`).
- **Symptom:** `/restore` deletes a file created after the checkpoint, or reverts a file modified after it, when the exclusion comes from `.git/info/exclude` or an explicit global `core.excludesFile`.
- **Trigger:** checkpoint restore in a repository whose ignore rules live outside `.gitignore` (project exclude file, global exclude file, or linked worktree common dir).
- **Root cause:** `setupShadowGitRepository` copies only the project's `.gitignore` into the checkpoint shadow repository. The shadow repo has its own `.git` and an isolated `GIT_CONFIG_GLOBAL`, so it does not see the project's `.git/info/exclude` or `core.excludesFile`; `git clean -f -d` and the snapshot commit then treat excluded files as ordinary untracked/tracked files.
- **Boundary:** restore may touch files Git treats as unignored in the project; it affected files excluded by the user's effective Git configuration.
- **Property:** integrity.
- **Source authority:** Git's effective ignore set, including `info/exclude` and `core.excludesFile`.
- **Effect:** deletion of a newly created excluded file or rollback of its contents to the checkpoint version.
- **Reproduction:** independently reproduced by commenter `mahirhir`, who replayed the exact shadow-repo git calls on git 2.43.0 with a throwaway HOME and tabulated all five ignore-source rows; author also gave a minimal repro and reports `/restore` succeeded while deleting `notes.local.md`.
- **Control case:** `.gitignore`-based exclusion is preserved; `~/.config/git/ignore` already works; same-root restore of a tracked file still restores it.
- **Fix:** PR #30034, merged 2026-10-30 as `0df3daa9f90785e2eac7eaef4c997d5b44b7ac6e` (PR commit `70f3410722d39efce9c4c3dae38166ca1b732dd3`), with unit and integration regression tests for `info/exclude`, `core.excludesFile`, linked worktrees and unchanged `.gitignore`.
- **Grade rationale:** independent replay + merged fix + regression tests = A. Confidence high.

### 6. ARI-330 — checkpoint records HEAD, not the turn-start worktree
- Records: `records/j35dev_Ari_330.json`, `records/j35dev_Ari_335.json`; https://github.com/j35dev/Ari/issues/330
- Version: main `ad25a57`, Linux, Node 22, isolated profile.
- **Symptom:** "Revert" on an untouched turn deletes uncommitted edits made before the turn; every "Edited N files" card also reports all dirty files since the last commit.
- **Trigger:** revert a turn checkpoint while the worktree has uncommitted or staged changes that predate the turn.
- **Root cause:** `captureCheckpoint` in `packages/engine/src/git/git-service.ts` ran `rev-parse --verify HEAD` and pointed `refs/ari/<session>/<turn>` at HEAD, so the checkpoint is the last commit, not the worktree. `revertToRef` then ran `git read-tree --reset -u <ref>`, discarding every tracked change since HEAD. `apps/desktop/src/main/turn-diff.ts` diffed the worktree against that HEAD ref.
- **Boundary:** revert is entitled to restore the workspace to the turn-start state; it restored the last commit and destroyed pre-turn dirty/staged work.
- **Property:** integrity.
- **Source authority:** the worktree snapshot at turn start (tracked + untracked, minus ignored) and the pre-turn index.
- **Effect:** silent loss of pre-turn uncommitted work, a no-op turn changing files, and wrong turn diffs.
- **Reproduction:** reproduced by the issue author on `ad25a57` with an Electron script and fake provider; confirms `refs/ari` all equal HEAD, and before/after outputs. Fix author also reports fail-before tests against main.
- **Control case:** clean worktree turn reverts to a no-op; a turn that edits `a.txt` and creates `new.txt` reverts exactly those while keeping pre-turn dirty files, staging and HEAD.
- **Fix:** PR #335 merged as `9069b031d9151cf038b86040de2464f7781644ce`; checkpoint refs become commits of the working-tree tree with a pre-turn index parent, revert is scoped to the workspace, and engine failures return `accepted:false`. Tests in `git-service.test.ts`, `turn-diff.test.ts`, `engine.test.ts`.
- **Grade rationale:** replay + merged fix + regression tests = A. Confidence high.

### 7. KILO-11864 — partial revert still reports the checkpoint as reverted
- Records: `records/Kilo-Org_kilocode_11864.json`, `records/Kilo-Org_kilocode_12587.json`; https://github.com/Kilo-Org/kilocode/issues/11864
- Version: Kilo 7.3.63; Windows 11 25H2; Git 2.55.0.
- **Symptom:** Revert restores only some files, leaves the workspace in an intermediate state, and still records the conversation rewind / reports success.
- **Trigger:** a checkpoint checkout/restore/deletion failure (for example a locked or unwritable path) during a multi-file revert.
- **Root cause:** the issue itself only gives generic steps. The maintainer PR supplies the mechanism: "Revert currently records a conversation rewind even when an individual snapshot checkout fails. A locked or unwritable path can therefore leave only part of the workspace restored while the UI reports the entire checkpoint as reverted." Code changes make `remove` and checkout failures fatal and wrap revert/replace/unrevert in compensated transitions with a durable baseline.
- **Boundary:** a revert is entitled to commit the conversation rewind only if every affected file reaches the requested checkpoint; it committed the rewind after a partial restore.
- **Property:** integrity.
- **Source authority:** the checkpoint patch path set and the success/failure of every per-file restore.
- **Effect:** workspace left matching no valid checkpoint while the session claims it was rewound.
- **Reproduction:** not reproduced by the reporter or a maintainer in the record; the PR is code analysis plus tests. Steps in the issue are generic ("modify multiple files", "trigger Revert") and do not isolate the failure.
- **Control case:** all paths writable — revert restores every path and records the rewind; a failure — nothing is recorded and the workspace is compensated back.
- **Fix:** PR #12587, merged 2026-07-28 as `b20986b366c83a922267a9e814dd7d3100e5627e`; tests cover a locked file, replace-revert and unrevert failure paths.
- **Grade rationale:** fix + code analysis, no replay = B. Confidence medium because the issue's own steps do not demonstrate the mechanism.

### 8. KILO-11963 — revert does not include sub-agent edits
- Records: `records/Kilo-Org_kilocode_11963.json`, `records/Kilo-Org_kilocode_14217.json`; https://github.com/Kilo-Org/kilocode/issues/11963
- Version: Kilo 7.4.1; Windows 11 25H2.
- **Symptom:** reverting a parent task undoes the parent's changes but leaves edits recorded only by a sub-agent on disk, with the revert reporting the workspace unavailable/restored inconsistently.
- **Trigger:** a delegated task runs in its own session and records its patch parts there; the user then reverts the parent to a point before the delegation.
- **Root cause:** revert collected `patch` parts from the reverted session's own messages only. A child session's patches (background/goal task or another worktree) were never in that list, so `Snapshot.revert` never saw them.
- **Boundary:** a parent revert in the same worktree is entitled to undo the turn's descendant edits; it affected only the parent scope.
- **Property:** integrity.
- **Source authority:** the session tree's descendant patch parts at or after the revert boundary, filtered to the same worktree root.
- **Effect:** leftover sub-agent edits survive a revert that claims to restore the workspace; files can later be restored to a state the turn never had.
- **Reproduction:** reproduced independently by maintainer `marius-kilocode` end-to-end with a real background sub-agent: "without the change `workspace: unavailable` and the child file remained, with the change `workspace: restored` and the file was removed." A second reviewer (`WebReflection`) reproduced six follow-up failures with the real Session/Snapshot services.
- **Control case:** a child edit before the selected task/part boundary is preserved; foreign-worktree child checkpoints are excluded; a same-worktree child edit after the boundary is reverted.
- **Fix:** open PR #14217, "fix(cli): restore sub-agent changes when reverting a session", commit `fe60c81d8843059dd26af699ae6526ef6b364642`, explicitly fixes #11963; adds `revert-descendants.test.ts`, `revert-cleanup-http.test.ts` and expanded revert tests. The issue was auto-closed "not planned" for inactivity while the PR remained open.
- **Grade rationale:** independent maintainer replay + fix + regression tests = A; repair not merged. Confidence high.

### 9. ORION-46 — per-process turn IDs collide with 7-day checkpoint directories
- Records: `records/orion-agents_orion-code_46.json`, `records/orion-agents_orion-code_91.json`; https://github.com/orion-agents/orion-code/issues/46
- Version: white-box review against `5281963`; no runtime version stated.
- **Symptom:** `/checkpoint restore 1` silently restores yesterday's session content over today's work; restore failures are reported as success; binary files are corrupted by a UTF-8 round trip.
- **Trigger:** the first editing turn of a new CLI session reuses `checkpoints/1` from an earlier session within the 7-day TTL (or a restore hits an unwritable path or a non-UTF-8 file).
- **Root cause:** `nextTurnId = 1` resets per process while `getTurnDir` uses the turn ID as the directory name and `CHECKPOINT_TTL_MS` keeps directories for 7 days. `createCheckpoint` returns `null` when the directory exists, but `chat-controller` returns `{created:true}` without checking it. `restoreCheckpoint` catches and skips per-file write errors, leaving `error` empty, and reads/writes snapshots with `'utf8'`.
- **Boundary:** a checkpoint restore is entitled to affect the files captured by the current session's turn; it applied an older session's snapshot to the current worktree, and a partial restore was presented as complete.
- **Property:** integrity.
- **Source authority:** a collision-free checkpoint identity and the captured bytes of each file.
- **Effect:** overwrite of current work with a previous session's contents with no way back; partial restores; binary corruption.
- **Reproduction:** not reproduced; the issue explicitly says "Found by white-box review" and gives file/line citations and a TTL argument, not an executed replay.
- **Control case:** unique checkpoint dir on a fresh store; binary snapshot/restore round-trips byte-for-byte; an unwritable target causes a reported failure and rollback rather than success.
- **Fix:** bundled maintenance PR #91 merged 2026-08-09 (`addaa786791ba88964c80fd100688f3216df3f65` final head), which states "Fix checkpoint collisions, binary restore, preflight, and rollback behavior" and touches `src/core/checkpoint.ts` plus `tests/checkpoint.test.ts`.
- **Grade rationale:** fix/code analysis, no replay = B. The fix is bundled into a very large maintenance merge, so attribution is weaker. Confidence medium.

### 10. QWEN-16982 — `/rewind` after `/cd` restores into the new working directory
- Records: `records/QwenLM_qwen-code_16982.json`, `records/QwenLM_qwen-code_17400.json`; https://github.com/QwenLM/qwen-code/issues/16982
- Version: main `01cd85b5` / current head `03c125c` (v0.27.2 line); platform-independent.
- **Symptom:** after resuming a session in directory A and `/cd` to B, rewinding a checkpoint captured in A overwrites `B/file.txt` with A's pre-edit content and reports success.
- **Trigger:** interactive session, resume, `/cd` (or ACP `session/cd`) to a different root that contains the same relative path, then `/rewind` to a pre-move checkpoint.
- **Root cause:** `Config.relocateWorkingDirectory` reassigns `this.cwd` and clears `fileHistoryService` but leaves `sessionData.fileHistorySnapshots` and `sessionRestoreRuntime.fileHistorySnapshots` intact. The lazy `getFileHistoryService()` rebuilds the service against the new cwd and rehydrates old snapshots whose tracked keys are relative to the old root. `maybeShortenFilePath` passes relative keys through (`if (!isAbsolute(filePath)) return filePath`), and `maybeExpandFilePath` does `join(this.cwd /* NEW */, trackingPath)`. `validateRestoredSnapshots` only stats backup blobs by name. `checkOriginFileChanged` returns true precisely because the unrelated destination differs from the backup, so it does not guard.
- **Boundary:** rewind is entitled to write the captured files under the directory where they were captured, or to refuse honestly; it wrote into unrelated files under the new root.
- **Property:** integrity (with an availability effect: the unrelated destination's prior content is not copied anywhere).
- **Source authority:** the producing working directory per snapshot / an admission-bound root anchor.
- **Effect:** silent overwrite of an unrelated file in the new directory; the original A file is untouched; `filesFailed` is empty.
- **Reproduction:** **not reproduced** — the issue is a static trace, and the triage bot explicitly says "Reproduced: no — not executed"; the bot independently confirms the code path at `03c125c`.
- **Control case:** same-directory rewind restores the captured file; a cross-directory rewind should refuse before changing either directory or truncating history, with conversation-only rewind still available.
- **Fix:** open PR #17400, "fix(core): record snapshot cwd and refuse cross-directory file restores", explicitly closes/fixes #16982, adds an optional capture-directory field and refusal path, and reports 17 new tests (13 red on the unfixed code). No merge in the record.
- **Grade rationale:** fix + code analysis, no replay = B. Confidence high on mechanism, medium on repair.

### 11. QWEN-18334 — two spellings of one path make `/rewind` restore the wrong version
- Records: `records/QwenLM_qwen-code_18334.json`, `records/QwenLM_qwen-code_18335.json`; https://github.com/QwenLM/qwen-code/issues/18334
- Version: main `deeafba7ba` (v0.28.3), Windows 11 / Node 24.
- **Symptom:** when the model edits one file through two spellings (`C:/proj/a.ts`, `c:\proj\a.ts`, or a `.` segment), rewinding before both edits leaves the file at the intermediate version and reports success with the file listed twice.
- **Trigger:** two `trackEdit` calls for the same physical file under different path spellings, then `/rewind` to a checkpoint before both.
- **Root cause:** `trackEdit` keys the file by `maybeShortenFilePath(filePath)`, which compares the raw string with `this.cwd + sep`; a differently spelled absolute path keeps its own key. On rewind each key is restored independently; the checkpoint has no entry for the second key, so that key restores to its own first backup (after the first edit) and wins.
- **Boundary:** one physical file should have one tracked state; the operation restored two keys for one file, so an intermediate version overwrote the checkpoint version.
- **Property:** integrity.
- **Source authority:** the resolved physical path relative to `cwd`, not the model's spelling.
- **Effect:** wrong file version after a reported-successful rewind.
- **Reproduction:** reproduced by the record's author with an executable Vitest case on Windows/Node 24 (expected `v0`, main returns `v1`), and independently A/B-tested by reviewer `wenshao` against merge base `deeafba7ba`; the reviewer's mutation arm fails the new test exactly as reported.
- **Control case:** the same spelling twice, an outside-cwd file, a symlink-resolved path, and a path with a `.` segment — all should restore `v0`; a clean workspace-relative key should remain unchanged.
- **Fix:** open PR #18335, "fix(core): track one file under one key when tools spell its path differently", commits `a4e3bf8a73987cffc88ed196ff1ff9d00d41c303` and follow-up `cb3a95e537fba72831adff99b8de4fba0d7a7ce3`, with regression tests. Reviewer requested changes on two alias shapes, then the author addressed them.
- **Grade rationale:** replay + fix + regression tests = A; repair not merged. Confidence high.

### 12. ROO-9530 — rollback deletes manually created untracked files
- Records: `records/RooCodeInc_Roo-Code_9530.json`, `records/RooCodeInc_Roo-Code_9532.json`; https://github.com/RooCodeInc/Roo-Code/issues/9530
- Version: Roo Code 3.34.1 (`8f643bbd`); OS not stated.
- **Symptom:** rolling back to a checkpoint deletes files the user created manually outside Roo Code, including files from other tasks.
- **Trigger:** create a file manually in the workspace after a checkpoint, then restore an earlier checkpoint.
- **Root cause:** `ShadowCheckpointService.restoreCheckpoint` runs `git clean -d -f` before `git reset --hard <commit>`, so every untracked file in the workspace is removed, not just files associated with the checkpoint.
- **Boundary:** rollback is entitled to restore the checkpoint's tracked state (and checkpoint-captured untracked state); it deleted all untracked files in the workspace.
- **Property:** integrity.
- **Source authority:** the checkpoint's captured path set / the repository state at checkpoint time.
- **Effect:** permanent deletion of manual user files.
- **Reproduction:** reported by the issue author with concrete steps ("create manually file … rollback … file is deleted"); the PR author restated the mechanism. No maintainer replay or test run on a pinned pre-fix version is recorded.
- **Control case:** a tracked file is restored to its checkpoint content; untracked files not created by the agent should survive a rollback.
- **Fix:** **none accepted.** PR #9532 removed the `git clean` call and added a regression test (`752f6995a4b4217b5aa6c54d41a62997d64651b9`), but it was closed unmerged on 2026-01-06. Maintainer `hannesrudolph` closed the issue: "Because it is restoring the state of your repo from the point at which you roll it back to." That treats the deletion as intended checkpoint-restore semantics, i.e. a design-level gap rather than a bug to fix.
- **Grade rationale:** confirmed issue + maintainer design statement, no accepted fix = C. I6 is **marginal**: the protocol accepts a maintainer statement of a design limitation, but this statement is a rejection of the report, not a labelled limitation, and the only fix PR was closed unmerged. Confidence low.

### 13. ZED-28676 — checkpoint restore is irreversibly destructive (no undo)
- Record: `records/zed-industries_zed_28676.json`; https://github.com/zed-industries/zed/issues/28676
- Version: Zed v0.182.3 (Zed Preview), macOS 15.3.2, aarch64.
- **Symptom:** restoring a checkpoint discards uncommitted work with no way to undo the restore or recover the pre-restore thread/file state.
- **Trigger:** restore to an earlier checkpoint while work is uncommitted, then try to undo the checkpoint restore.
- **Root cause:** the checkpoint restore operation is one-way by design: it restores the thread and file state but provides no inverse/undo path and no pre-restore safety snapshot. The record does not name a function or code path (Zed's checkpoint implementation is not quoted).
- **Boundary:** a restore is entitled to move the session to the checkpoint state; it also destroyed the only copy of the pre-restore work, outside what the user could recover via git.
- **Property:** integrity (loss of workspace/session state).
- **Source authority:** a pre-restore snapshot or an undo record for the restore operation.
- **Effect:** permanent loss of uncommitted work and thread state; users report having to abandon the tool.
- **Reproduction:** reproduced by the record's author on v0.182.3 with steps; maintainer `JosephTLyons` said "We've seen this as well"; later triaged `state:reproducible`, `priority:P1`, `severity:S1`. No regression test.
- **Control case:** restoring with a clean/committed worktree is recoverable through git; a safe restore should let the user undo back to the pre-restore worktree and thread.
- **Fix:** no fix to restore. The issue was closed on 2026-11-02 with "we are removing the checkpoints in https://github.com/zed-industries/zed/pull/65989." That is a design-level resolution (feature removal), not a repair of the recovery operation.
- **Grade rationale:** confirmed issue + design-level resolution, no fix/regression test = C. I6 rests on the design-level removal statement; if the protocol requires an explicit "design limitation" label rather than a removal PR, this case would fail I6. Confidence medium.

## Within-section observations before comparison

- The 13 cases are heavily concentrated in **workspace integrity**: every one is a state-recovery operation that writes or deletes files/session state outside the scope the operation can justify. The only plausible second property is confidentiality for GEMINI-29191's `loadCheckpoint` read path, but the verified effect there is deletion and the report frames it as delete/load path traversal.
- **Maturity is uneven.** AIDER-513, GEMINI-29654 and ARI-330 have merged fixes and tests. OPENCODE-54577, CLINE-14367, KILO-11963, QWEN-16982 and QWEN-18334 have explicit but **unmerged** fixes. KILO-11864, ORION-46 have merged fixes but no replay (and ORION's is bundled). ROO-9530 and ZED-28676 have no accepted fix.
- **I5 quality is uneven.** AIDER-513, OPENCODE-54577, CLINE-14367, GEMINI-29191, GEMINI-29654, ARI-330, KILO-11963 and QWEN-18334 have a replay or a detailed maintainer diagnosis. KILO-11864 and ORION-46 are code-analysis only; QWEN-16982 is a static trace expressly not executed; ROO-9530 and ZED-28676 have user steps but no test-level replay.

---

# STEP 4 — comparison with `corpus_v1.json`

**Comparison universe.** `corpus_v1.json` contains 13 core cases plus 1 context-only case (`COPILOT-1675`, Grade D). This second coding covered the same 13 core cases. `COPILOT-1675` is excluded from all agreement statistics because it was not independently coded. All 13 core case IDs match exactly: **13/13 included by both coders**.

**What was compared.** Grade, property, I1–I6 inclusion, trigger class, mechanism class, and the coded evidence fields (`symptom`, `root_cause`, `boundary`, `source_authority`, `effect`, `control_case`). Fix references were compared as a family (PR/commit chain), because the two coders sometimes selected different commits from the same PR.

## A. Case-level comparison

| Case | Second grade | Corpus grade | Second property | Corpus property | Inclusion | Trigger / mechanism | Main comparison note |
|---|---|---|---|---|---|---|---|
| `AIDER-513` | A | A | integrity | integrity | agree (all I1–I6) | dirty outside delta / whole-tree reset | Same mechanism; corpus root cause is more precise (`cmd_undo` guard then `git reset --hard HEAD~1`). Corpus adds a Phase 2 replay and staged-file arm. |
| `OPENCODE-54577` | A | A | integrity | integrity | agree | stale/pruned snapshot / snapshot-prune absence | Same mechanism and evidence. Both flag that the fix PR is unmerged. |
| `CLINE-14367` | A | B | integrity | integrity | agree | untracked/ignored / untracked sweep | Grade disagreement: second coder counted fix-author fail-on-main tests as replay; corpus reserves A for independent reproduction. |
| `GEMINI-29191` | A | B | integrity | **authorization** | agree | hostile tag / path traversal | Two disagreements: grade (replay standard) and property (second coder labelled the deletion effect instead of the namespace-containment boundary). |
| `GEMINI-29654` | A | B | integrity | integrity | agree | ignored outside `.gitignore` / ignore-source completeness | Grade disagreement: commenter `mahirhir` independently replayed the Git commands on `fb972b2`, but not the real `GitService` class. |
| `ARI-330` | A | B | integrity | integrity | agree | dirty baseline / checkpoint HEAD vs worktree | Grade disagreement: issue author/owner ran the script; corpus requires independent reproduction, not author replay. |
| `KILO-11864` | B | B | integrity | integrity | agree | failed checkout / restore atomicity | Agree. Both note that the issue's own steps are generic and the mechanism comes mainly from the fix PR. |
| `KILO-11963` | A | B | integrity | integrity | agree | delegated agent / delegation scope | Grade disagreement: maintainer reproduced end-to-end on the PR, but this was fix-validation rather than an independent pinned pre-fix replay. |
| `ORION-46` | B | B | integrity | integrity | agree | stale identity / identity collision | Agree on grade and mechanism. Both flag this as a composite of four defects and a bundled maintenance fix. |
| `QWEN-16982` | B | B | integrity | integrity | agree | cwd relocation / working-directory relocation | Agree. Both treat this as a static trace; the fix PR reports tests but no independent replay. |
| `QWEN-18334` | A | B | integrity | integrity | agree | path alias / path-alias keying | Grade disagreement: independent reviewer `wenshao` ran A/B probes on merge base `deeafba7ba` and a mutation arm, plus fix and tests. This evidence is not reflected in the corpus grade. |
| `ROO-9530` | C | C | integrity | integrity | agree, I6 marginal | untracked / repository-wide clean | Agree. Both treat the maintainer comment as a design-level statement; the community fix was closed unmerged. |
| `ZED-28676` | C | C | integrity | integrity | agree, I6 design-level | irreversible restore / missing inverse | Agree. Both accept the feature-removal statement as the resolution, not a fix to the restore path. |

**Field-level agreement summary**

`corpus_v1.json` does not store I1–I6 as separate per-case fields. The comparison therefore treats membership in `cases` with `tier: core` as the first coder's all-six-yes decision, which is also the decision recorded in `screening_decisions.md`.

| Field | Agreement | Notes |
|---|---|---|
| I1–I6 inclusion | 13/13 | All core cases satisfy all six; ROO-9530 and ZED-28676 are marginal on I6 for both coders. |
| Symptom | 13/13 | Same failure in each case. |
| Trigger class | 13/13 | Same trigger stratum in each case. |
| Mechanism class | 13/13 | Same mechanism in each case; labels differ but map one-to-one to the corpus summary table. |
| Boundary | 13/13 | Same authority-vs-effect boundary in each case. |
| Source authority | 13/13 | Same source of authority in each case. |
| Effect | 13/13 | Same security-relevant effect in each case. |
| Control case | 13/13 | Same positive/negative control in each case. |
| Grade | 7/13 | Six A-vs-B disagreements, all traceable to the reproduction threshold. |
| Property | 12/13 | One disagreement: `GEMINI-29191` (authorization vs integrity). |
| Fix family | 13/13 | Same PR/commit chain in every case; exact hash differs in three because one coder used the first fix commit and the other the PR head or maintenance commit. |

## B. Agreement statistics

### Grade

Second-coder grades: **A = 8, B = 3, C = 2** (13 core cases).
Corpus grades: **A = 2, B = 9, C = 2** (13 core cases; the D context case is excluded).

Confusion matrix (rows = second coder, columns = corpus):

| | Corpus A | Corpus B | Corpus C | Row total |
|---|---:|---:|---:|---:|
| **Second A** | 2 | 6 | 0 | 8 |
| **Second B** | 0 | 3 | 0 | 3 |
| **Second C** | 0 | 0 | 2 | 2 |
| **Column total** | 2 | 9 | 2 | 13 |

- Raw agreement: **7/13 = 53.8%**
- Expected agreement: `(8×2 + 3×9 + 2×2) / 13² = 47/169 = 27.8%`
- Cohen's κ: `(0.538 − 0.278) / (1 − 0.278) = 0.361` — **fair** agreement, but the disagreements are systematic rather than random.

The six grade disagreements are not six independent factual disputes. They are one threshold dispute: the second coder accepted a replay by the reporter/fixer/maintainer as A; the corpus reserves A for an **independent** reproduction, consistent with `screening_decisions.md` lines 11–20. Under the corpus's stated rule, five of the six second-coder A grades become B. The exception is `QWEN-18334`, where the independent reviewer evidence supports A even under the stricter rule. That sensitivity calculation gives **12/13 grade agreement and κ = 0.851**; the only remaining difference is `QWEN-18334` (A vs B). This is a sensitivity check, not the raw result.

### Property

Second coder: **integrity = 13, authorization = 0**.
Corpus: **integrity = 12, authorization = 1**.

Confusion matrix (rows = second coder, columns = corpus):

| | Corpus integrity | Corpus authorization | Row total |
|---|---:|---:|---:|
| **Second integrity** | 12 | 1 | 13 |
| **Second authorization** | 0 | 0 | 0 |
| **Column total** | 12 | 1 | 13 |

- Raw agreement: **12/13 = 92.3%**
- Expected agreement: `(13×12 + 0×1) / 13² = 12/13 = 92.3%`
- Cohen's κ: **0.00**

The κ is zero by construction because the second coder used only one property category. It should not be read as "no agreement"; raw agreement is 12/13. It does mean this coding pass provides no information about reliability on the authorization/integrity distinction. The one disagreement, `GEMINI-29191`, is substantive: the corpus's **authorization** label is better because the boundary is checkpoint-namespace containment and the source authority is the checkpoint directory root. The second coder labelled the downstream deletion effect (integrity) instead of the violated boundary.

## C. All disagreements and adjudication

### Grade disagreements

1. **`CLINE-14367` — second A, corpus B.**
   - Reason: the fix PR reports real-Git fail-on-main tests on base `146894b6a42a7a554c6ff37f7bb33fe5122cc33d`, and the second coder counted that as a pinned pre-fix replay. The corpus counts it as fix-author validation, not independent reproduction.
   - Adjudication: **keep corpus B** under its stated independent-reproduction rule. The evidence is strong enough for B and close to A, but the replay is not independent of the fix. The corpus should note the fix-author tests explicitly.

2. **`GEMINI-29191` — second A, corpus B.**
   - Reason: the issue author verified the traversal against real code in an isolated sandbox; the fix author is a different person; the PR contains tests. The corpus requires an independent reproduction on a pinned version, and the issue says `main` at report time without a commit pin; the fix PR was closed unmerged.
   - Adjudication: **keep corpus B**. This is the weaker side of the A threshold, but B is consistent with the corpus rule. The second coder's A is defensible only under a looser "any real-code replay" rule.

3. **`GEMINI-29654` — second A, corpus B.**
   - Reason: commenter `mahirhir` independently replayed the exact shadow-repo Git calls on `fb972b2` (git 2.43.0, throwaway HOME) and tabulated all five ignore-source rows. The corpus notes the reporter reproduced on `fb972b2`; it does not credit the commenter, and `mahirhir` explicitly did **not** test the real `GitService` class through simple-git.
   - Adjudication: **B is defensible**, but this is the strongest candidate for an upgrade. If the corpus accepts command-level independent reproduction, change to A. Otherwise add a sentence explaining that the independent replay was not through the product code. A real `GitService` replay would settle it.

4. **`ARI-330` — second A, corpus B.**
   - Reason: the issue author is the repository owner and ran the provided Electron/script reproduction on `ad25a57`; the fix author reports fail-before tests. That is author/fixer evidence, not independent reproduction.
   - Adjudication: **keep corpus B** under its stated rule. The case is otherwise strong and the merged fix plus tests make it a good B.

5. **`KILO-11963` — second A, corpus B.**
   - Reason: maintainer `marius-kilocode` reproduced the bug end-to-end with a real background sub-agent (without the change: `workspace: unavailable`, child file remained; with the change: `workspace: restored`, file removed), and reviewer `WebReflection` reproduced six follow-up failures. That is real evidence, but it is fix-validation by affiliated reviewers, not an independent pinned pre-fix replay.
   - Adjudication: **keep corpus B**, but **correct the corpus reproduction field**. `corpus_v1.md` line 162 and `screening_decisions.md` line 33 say "not independently reproduced" / "no reproduction"; the accurate statement is "maintainer reproduced end-to-end on the PR head; no independent pinned pre-fix replay." This is a factual weakness in the corpus, even if the grade stays B.

6. **`QWEN-18334` — second A, corpus B.**
   - Reason: independent reviewer `wenshao` states the issue incident is faithfully fixed, ran executed probes against merge base `deeafba7` and head `a4e3bf8a`, and used a mutation arm that fails the new test with the issue's exact `v1`/`v0` payload. The PR has a regression test and follow-up commits. This meets the corpus's own A definition better than several cases it grades A.
   - Adjudication: **the first coder should change this to A**, or state explicitly why reviewer A/B evidence on the PR does not count. This is the clearest actionable grade error. The corpus read depth lists PR body/files/commits but not PR comments, which is where the independent evidence sits. Also note the fix's one-key guarantee excludes some alias shapes (symlink route, case-only segment), so the case should not be overgeneralized to "all path aliases."

### Property disagreement

7. **`GEMINI-29191` — second integrity, corpus authorization.**
   - Reason: the second coder focused on the demonstrated effect (deletion of an outside `.json` file). The corpus focuses on the violated boundary: the legacy tag must stay inside the checkpoint namespace. `loadCheckpoint` also returns an outside JSON history, so there is a confidentiality dimension as well.
   - Adjudication: **corpus authorization should stand.** The boundary and source authority are namespace containment, not file content integrity. The second coder's integrity label is too narrow. If a secondary property is recorded, confidentiality is more accurate than integrity for the load path, but the primary property is authorization.

### Non-grade metadata differences

- **Fix hashes.** The fix family agrees in all 13 cases, but the exact `fix_commit` sometimes differs: `GEMINI-29191` (corpus uses PR tip `21d6572`, second coder cites first fix `3d75955`), `KILO-11963` (corpus uses PR head `02ed904`, second coder cites first commit `fe60c81`), and `ORION-46` (corpus uses maintenance commit `791c3af`, second coder cites final head `addaa786`). `QWEN-16982` and `ZED-28676` have no commit hash in the second coding because the records only give PR metadata. This is a schema consistency issue, not a disagreement about the fix.
- **Reproduction wording.** The corpus understates `KILO-11963` (maintainer and reviewer reproductions exist) and omits the `QWEN-18334` reviewer evidence. It may overstate `GEMINI-29654` if "independent reproduction" is read as product-level rather than command-level.
- **ORION-46 attribution.** The corpus's fix commit is a very large maintenance merge; the actual checkpoint changes are one part of it. The second coder's final-head hash is equally valid as a PR pointer but not a clean attribution. This weakens fix verification.

## D. Corpus-strength assessment

### Strengths

- **Case identity and mechanism coding are stable.** Both coders selected the same 13 cases, and the trigger/mechanism strata map one-to-one. The case set is not a random collection: it covers whole-tree resets, ignored/untracked sweeps, checkpoint content models, atomicity, delegation scope, identity collision, cwd relocation, path-alias keying, snapshot-prune absence, path traversal, and missing inverse.
- **The canonical cases are strong.** `AIDER-513` has a Phase 2 replay on pre/post commits; `OPENCODE-54577` has an independent bot replay with a script; `GEMINI-29654` has a merged fix and a close independent command-level replay; `ARI-330` and `KILO-11864` have merged fixes with tests. These support derivation better than the grade distribution alone suggests.
- **The corpus is candid about several limits.** It flags the composite ORION case, the unmerged fixes, the two independent reproductions, and the missing concurrent-writer stratum.

### Weaknesses and risks

1. **Grade distribution is B-heavy and partly threshold-dependent.** Nine of 13 core cases are B, and only two are A. Several B cases have real replays by the reporter, fixer, or maintainer, but not an independent pinned pre-fix replay. This is defensible under the corpus's stated rule, but it means most cases cannot yet support a strong prevention claim. The raw κ of 0.361 is mostly measuring this threshold, not factual disagreement.
2. **`ORION-46` is composite and bundled.** It combines four defects: per-process `turnId` collision, false `created:true`, swallowed restore errors, and UTF-8 binary corruption. Counting it once hides four different contract obligations. The fix is a large maintenance merge, so attribution is weak and there is no replay. **Recommendation:** split it into four sub-defects before derivation, or keep only the identity-collision defect as the core case and move the others to leads.
3. **The design-level cases are weak for white-box use.** `ROO-9530` rests on a maintainer comment that treats repository-wide restore as intended; the comment is a rejection of the report, not an explicitly labelled design limitation, and the community fix was closed unmerged. `ZED-28676` resolves by removing checkpoints, not by fixing restore, and has no regression test. Both are useful as motivation, but they cannot prove prevention. **Recommendation:** keep them as design-gap exemplars, not as fix-backed cases.
4. **`KILO-11864` has a weak issue record.** The issue steps are generic ("modify multiple files", "trigger Revert") and do not isolate a failed checkout; the mechanism comes from the fix PR. It is a legitimate B, but its I5 evidence is thinner than the corpus summary suggests. **Recommendation:** add the maintainer's exact failure condition (locked/unwritable path) to the reproduction field, or re-screen for a user report that demonstrates the partial restore.
5. **`QWEN-16982` is a static trace.** The triage bot explicitly says it was not executed. The mechanism is plausible and the PR has tests, but the case has no replay. **Recommendation:** keep B, but do not describe it as reproduced; a one-command replay after the PR lands would upgrade it.
6. **`QWEN-18334` has undercredited evidence and a residual scope limit.** The independent reviewer's A/B probes and mutation arm are stronger than the corpus reproduction field indicates; this is the one grade that should change. At the same time, the fix itself excludes symlink-route and case-only aliases, so the case should be coded as "separator/dot/drive-letter aliases" rather than "all path aliases."
7. **Repair status is fragile.** Six cases depend on open or unmerged PRs (`OPENCODE-54577`, `CLINE-14367`, `GEMINI-29191`, `KILO-11963`, `QWEN-16982`, `QWEN-18334`). The corpus is explicit that A is evidential, not a claim that upstream shipped the fix, but a reader can still overread "fixed" from a test-bearing PR. **Recommendation:** make `fix_status` prominent in every case row and avoid "fixed" language for unmerged PRs.
8. **Property and trigger diversity are narrow.** The core is 12 integrity + 1 authorization; there is no confidentiality or pure availability case. The only concurrent-writer lead (`OPENCODE-54026`) was excluded on I6, and the confidentiality lead (`COPILOT-5172`) has no fix. **Recommendation:** if the corpus is later extended, re-screen `OPENCODE-54026` when a fix lands and `COPILOT-5172` if a maintainer statement or fix appears; do not stretch existing cases to cover those strata.
9. **Fix metadata is inconsistent.** `fix_commit` sometimes means the first behavioral fix, sometimes the PR head, and sometimes a maintenance merge. This makes independent verification harder. **Recommendation:** standardize `fix_commit` as the first behavioral fix commit, add `fix_head` and `merge_commit` separately, and record the parent consistently.

### Replacement / re-screening suggestions (no corpus modification made)

- **Keep:** `AIDER-513`, `OPENCODE-54577`, `GEMINI-29654`, `ARI-330`, `KILO-11864` as the strongest fix-backed cases; `CLINE-14367`, `KILO-11963`, `QWEN-18334` as strong but unmerged-fix cases; `GEMINI-29191` as the sole authorization case.
- **Re-screen or relabel:** `ROO-9530` and `ZED-28676` as design-level only, not prevention evidence. `ORION-46` split into sub-defects or reduced to the identity-collision core.
- **Replay before upgrade:** `GEMINI-29654` through the real `GitService`, and `QWEN-16982` after the PR lands. `QWEN-18334` can be upgraded now on the reviewer evidence, with the alias-scope caveat.
- **Add only if a fix/statement appears:** a confidentiality case (`COPILOT-5172`), a concurrent-writer case (`OPENCODE-54026`), and a pure-availability case. The current corpus should not be stretched to claim those strata.

## E. Bottom line

- **Included:** 13/13 core cases by both coders; 1 additional context-only case (`COPILOT-1675`, D) excluded from agreement.
- **Grade agreement:** **7/13 (53.8%)**, Cohen's **κ = 0.361** (fair). The disagreements are six A-vs-B calls caused almost entirely by the independent-reproduction threshold; applying the corpus's stated rule and crediting the `QWEN-18334` reviewer gives 12/13 and κ = 0.851.
- **Property agreement:** **12/13 (92.3%)**, Cohen's **κ = 0.00** because the second coder used only `integrity`; the one disagreement (`GEMINI-29191`) should be resolved in the corpus's favour as **authorization**.
- **Top three issues:** (1) the A/B threshold is not operationalized tightly enough, producing a low raw κ and one clear undergrade (`QWEN-18334`); (2) the corpus is B-heavy, with six cases depending on unmerged fixes and only two independent reproductions, so most cases cannot yet prove prevention; (3) the weak edges are `ORION-46` (composite/bundled), `ROO-9530` and `ZED-28676` (design-level, no regression), and `KILO-11864`/`QWEN-16982` (thin or static reproduction).
