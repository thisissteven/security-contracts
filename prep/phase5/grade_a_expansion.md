# Grade-A expansion: 20 additional state-recovery cases

**Date:** 2026-12-04
**Input corpus:** `prep/phase5/archive/remaining_index.jsonl` (734 unique issue/PR records across 14 repositories)
**Existing corpus excluded:** the 14 cases in `prep/phase4/screening_decisions.md`
**Machine-readable companion:** `prep/phase5/grade_a_expansion.json`

## 0. Bottom line

Twenty additional cases were selected. Each meets the frozen inclusion criteria I1–I6 and carries:

- a deterministic trigger or reproduction path;
- a fix commit or test-bearing fix PR on the faulty path;
- a regression test, or (in one merged case) maintainer-confirmed corrected behaviour with an existing suite.

They are **A-eligible (reproduction-ready)**, not yet strictly Grade A. The protocol reserves Grade A for an independent replay on a pinned pre-fix version. That replay was not executed for these 20 in this phase. The artifact therefore separates *eligibility* from *execution* and does not use "Grade A" as a synonym for "strong record".

| Status | Count |
|---|---:|
| Selected cases | 20 |
| Fix merged | 7 |
| Fix open | 11 |
| Fix closed unmerged, test-bearing | 2 |
| Dedicated/updated regression test | 19 |
| Independent replay executed by this project | 0 |

If strict protocol grading were applied today, all 20 would be **B** until replayed. They are the strongest 20 candidates in the existing corpus, and the replay queue is in §7.

## 1. Method

1. **Unified index.** The 23 saved search files were parsed into 734 unique records: 435 issues, 299 PRs, 14 repositories. Records were deduplicated by URL.
2. **Existing-corpus exclusion.** Eight of the 14 existing cases are present in this slice and were removed by URL (`OPENCODE-54577`, `GEMINI-29191`, `GEMINI-29654`, `QWEN-16982`, `QWEN-18334`, `ROO-9530`, `ZED-28676`, `COPILOT-1675`). The other six were never in this search slice. Remaining: 726.
3. **Mechanism scoring.** Title and body were scored for recovery operations and consequences. 63 records scored ≥12, 181 ≥8, 377 ≥5.
4. **Full-record reading.** The 69 highest-scoring records were read in full in `dossier.md`; 174 recovery-titled PRs were mined separately for fix evidence.
5. **Verification.** Timelines for 24 records, PR details for 20 fix PRs, metadata/file lists for 32 fix PRs, and fresh merge/base/head SHAs on 2026-12-04.
6. **Selection.** Mechanism first (boundary, ownership, atomicity, staleness, scope), then evidence quality, then harness and mechanism diversity. No case was admitted merely to reach 20; the shortlist had 51 leads.

### PRISMA-style counts

| Stage | Count |
|---|---:|
| Unique records after URL dedupe | 734 |
| Existing-corpus records excluded | 8 |
| Records remaining for screening | 726 |
| Score ≥12 / ≥8 / ≥5 | 63 / 181 / 377 |
| Full-text dossiers read | 69 |
| Recovery-titled PR candidates mined | 174 |
| Strong shortlist | 51 |
| Selected | 20 |

## 2. Selected cases

| # | Case | Harness | Recovery operation | Boundary / property | Fix | Repro readiness |
|---:|---|---|---|---|---|---|
| 1 | `GOOSE-10764` | Goose | resume after eviction | handoff budget vs full transcript; resumability | #11204 **merged** | issue steps + 12 tests |
| 2 | `GOOSE-13817` | Goose | truncate after compaction | truncate range vs summary/visibility; context integrity | #13818 open | real-session verification + new test |
| 3 | `GOOSE-13942` | Goose | CLI resume | saved extension set vs current config; authorization | #13958 **merged** | CLI steps + manual macOS |
| 4 | `GEMINI-29530` | Gemini CLI | rewind / abort | terminal role vs request invariant; availability | #29612 **merged** | rewind/abort steps + 6 test files |
| 5 | `GEMINI-30016` | Gemini CLI | cancel continuation | cancel point vs committed turns; integrity | #30017 closed | updated abort test |
| 6 | `GEMINI-30403` | Gemini CLI | checkpoint restore | filename derivation vs written key; recoverability | #30404 open | unit-level repro + test |
| 7 | `GEMINI-30495` | Gemini CLI | failed restore | history replacement vs project success; atomicity | #30496 open | minimal `performRestore` repro + 25 tests |
| 8 | `OPENCODE-57553` | OpenCode | compaction conflict | admission vs undo commit; atomicity | #57555 closed | real SQLite repro + 2 failing tests |
| 9 | `OPENCODE-64030` | OpenCode | revert | message boundary vs snapshot commit; correctness | #66198 open | reporter-verified + SQLite test |
| 10 | `OPENCODE-66311` | OpenCode | undo on Windows | raw bytes vs user index/autocrlf; byte integrity | #66312 open | Windows steps + 36 tests |
| 11 | `OPENCODE-63884` | OpenCode | parent revert | parent scope vs delegated subagents; completeness | #65370 open | source trace + 21 tests |
| 12 | `OPENCODE-62022` | OpenCode | import session | transcript vs staged undo; transfer integrity | #62023 open | real transfer repro + 80 HTTP tests |
| 13 | `QWEN-13113` | Qwen Code | load session | transcript index cap vs session size; availability | #16510 open | measured 332 MB session + 2 test files |
| 14 | `QWEN-15386` | Qwen Code | checkpoint restore | restore ownership vs cold continuation; ancestry | #15386 **merged** | real-disk pre-fix failure + 13 test files |
| 15 | `QWEN-8885` | Qwen Code | rewind | three index spaces vs automatic entries; alignment | #13737 **merged** | legacy-transcript plan + 11 test files |
| 16 | `ROO-11340` | Roo Code | checkpoint init | workspace containment vs `.git` files/symlinks | #11344 open | filesystem fixtures + 2 new tests |
| 17 | `KILO-15355` | Kilo Code | import | validation vs store transaction; atomicity | #15490 open | measured partial-session repro + 31 tests |
| 18 | `ORION-338` | Orion Code | compact failure / restart | queued turn vs checkpoint commit; durability | #340 **merged** | SIGKILL repro + followup tests |
| 19 | `ORION-276` | Orion Code | permanent delete | v2 Thread records vs deletion; erasure integrity | #278 **merged** | inline `repro.cjs` + 12 tests |
| 20 | `OPENHANDS-18898` | OpenHands | connection edit | connection revision vs route/caches/socket; isolation | #18894 open | React harness + 21 tests |

## 3. Case dossiers

### 1. `GOOSE-10764` — unbounded handoff replay makes long sessions permanently unresumable

- **Symptom:** After an ACP session is evicted and restored, every prompt fails with `Prompt is too long`.
- **Trigger:** A few hundred messages, provider-instance eviction, reopen, send any prompt.
- **Mechanism:** `build_handoff_context_memo` joins every agent-visible prior message into one string; no budget, no truncation. The memo is rebuilt for each new provider instance, so the failure repeats forever.
- **Boundary / property:** Restore-time handoff budget vs the full transcript; a recovery path must degrade gracefully, not hard-fail.
- **Fix / tests:** PR #11204 moved memo construction into `AcpProvider::stream`, added `acp/handoff.rs`, and added 12 unit tests for budget, newest-first selection, omission marker, image charging and tool-exchange protection.
- **Reproduction:** Issue gives deterministic eviction/resume steps and the provider error. No live replay was executed here.
- **Grade / duplicate:** A-eligible; merged fix + dedicated tests. Distinct from #13817 and #13942.

### 2. `GOOSE-13817` — truncate deletes a compaction summary and orphans the conversation

- **Symptom:** After edit-in-place on a turn that contains a compaction, the next model reply has no conversation context.
- **Trigger:** Auto-compaction or `/compact`, then edit a message from the compacted turn, then send a new message.
- **Mechanism:** `truncate_conversation` / `truncate_conversation_from_message` delete the range without restoring agent visibility to the messages the deleted summary had hidden.
- **Boundary / property:** Truncate range vs ownership of the summary and its visibility state; context integrity.
- **Fix / tests:** PR #13818 adds `crates/goose/tests/session_truncate.rs`, including a control that keeping the summary leaves compacted state unchanged; 153 session-layer tests pass.
- **Reproduction:** Issue reports row-level verification on a ~1500-message session. No live replay here.
- **Grade / duplicate:** A-eligible; open fix, new regression file. Distinct from the replay-budget and config cases.

### 3. `GOOSE-13942` — resume starts an extension disabled in the current config

- **Symptom:** `goose run --resume` starts a saved stdio MCP extension whose tools the user has since disabled.
- **Trigger:** Start with an enabled extension, end, disable it in `config.yaml`, resume.
- **Mechanism:** Resume restores the saved extension list without reconciling against the current disabled set.
- **Boundary / property:** Saved session state vs current configuration authority; an explicit disable must win. Authorization/least privilege.
- **Fix / tests:** PR #13958 merged 2026-12-02. Manual macOS checks cover `goose session --resume` and `goose run --resume`; 30 CLI session-builder tests and the saved-selection regression pass. No new dedicated test file was added.
- **Reproduction:** Three CLI steps in the issue. No live replay here.
- **Grade / duplicate:** A-eligible; merged fix, maintainer-confirmed behaviour, existing-suite + manual evidence. Distinct from the two Goose cases above.

### 4. `GEMINI-29530` — rewind/abort leaves history ending on a model turn

- **Symptom:** Next request after `/rewind` or an interrupted stream fails with HTTP 400 `Requests ending with a model turn are not supported`.
- **Trigger:** Rewind, or abort a tool stream, then dispatch before a non-empty user prompt is recorded.
- **Mechanism:** `makeApiCallAndProcessStream` sends contents terminating in `role: model`; the API requires a terminal user turn.
- **Boundary / property:** Durable history's terminal role vs the request-shape invariant; availability after recovery.
- **Fix / tests:** PR #29612 merged. Six test files cover `RewindViewer`, `useGeminiStream`, `rewindFileOps`, `client`, `geminiChat` and `historyHardening`.
- **Reproduction:** Issue gives the 400 payload and triggers. No live replay here.
- **Grade / duplicate:** A-eligible; merged fix with broad tests. Distinct from #30016 and #30495.

### 5. `GEMINI-30016` — cancel during tool-result continuation erases committed rounds

- **Symptom:** Cancelling while the model answers tool results erases the prompt and completed tool rounds, unlike cancelling during a tool call.
- **Trigger:** Multi-round tool loop; cancel during the model's continuation after tool results.
- **Mechanism:** Cancel rolls history back to a pre-prompt snapshot even though earlier rounds were committed.
- **Boundary / property:** Cancel point vs committed prior turns; integrity of completed work.
- **Fix / tests:** PR #30017 updates the multi-turn-abort test to assert committed turns survive and a follow-up adds an interrupted placeholder; the first-request abort test is unchanged.
- **Reproduction:** PR records the old behaviour failing the updated test. Fix PR is closed unmerged.
- **Grade / duplicate:** A-eligible; test-bearing closed fix. Distinct from #29530.

### 6. `GEMINI-30403` — `.json` in a filename mangles the checkpoint name

- **Symptom:** `/restore` fails with `File not found` for checkpoints of `package.json` / `tsconfig.json`.
- **Trigger:** Edit a `.json`-named file, then restore by the reported checkpoint name.
- **Mechanism:** `String.replace('.json', '')` removes the first `.json`, not the trailing extension; the written filename embeds the basename.
- **Boundary / property:** Filename derivation vs written key; recoverability.
- **Fix / tests:** PR #30404 changes to `/\.json$/` and adds `checkpointUtils.test.ts`.
- **Reproduction:** Issue gives a unit-level `processRestorableToolCalls` reproduction comparing the mapped name plus `.json` with the written key.
- **Grade / duplicate:** A-eligible; deterministic unit repro + regression test. Distinct from #30495.

### 7. `GEMINI-30495` — failed restore replaces history and can replay tools

- **Symptom:** A failed checkpoint restore still loads the checkpoint's older history and may replay its write tool.
- **Trigger:** Restore a checkpoint with a missing Git service or unreadable tree.
- **Mechanism:** `restore.ts` yields `load_history` before checking Git or awaiting `restoreProjectFromSnapshot`; `restoreCommand.ts` returns `type: 'tool'` unconditionally after showing the error.
- **Boundary / property:** History replacement vs project-restore success; atomicity and integrity.
- **Fix / tests:** PR #30496 gates both effects on restore success; baseline 4 core + 3 CLI failures, 25 focused tests pass with the fix.
- **Reproduction:** Issue gives a self-contained `performRestore` script with an unavailable checkpoint and a throwing Git service.
- **Grade / duplicate:** A-eligible; minimal unit repro + regression tests. Distinct from #30403.

### 8. `OPENCODE-57553` — rejected compaction truncates history and clears staged undo

- **Symptom:** `Session.compact` returns `CompactionConflictError` but messages after the undo boundary are deleted and `session.revert` disappears.
- **Trigger:** Messages A/B/C with undo staged at B; compact with ID A or B.
- **Mechanism:** `SessionRevert.commit` is published before `SessionInbox.admitCompaction` validates the ID; the projector deletes messages at/after the boundary and clears revert.
- **Boundary / property:** Admission/validation vs undo commit ordering; atomicity.
- **Fix / tests:** PR #57555 moves the undo commit into admission after ID validation; real Session/Bus/SQLite tests show 4 pass / 2 fail on the original implementation and 275 pass / 0 fail with the patch.
- **Reproduction:** Five-step fixture reproduction in the issue. No live replay here.
- **Grade / duplicate:** A-eligible; closed test-bearing fix. Distinct from #62022.

### 9. `OPENCODE-64030` — revert restores from the wrong message boundary / empty snapshot HEAD

- **Symptom:** Revert reports success but the edited file is unchanged; the snapshot repo never receives the commit.
- **Trigger:** Record a snapshot edit, then revert the corresponding assistant message.
- **Mechanism:** The restore plan resolves files from the wrong message boundary, so the plan is empty even though a target exists.
- **Boundary / property:** Message boundary vs snapshot commit ownership; correctness of file recovery.
- **Fix / tests:** PR #66198 adds a SQLite regression that fails only for the assistant boundary and passes both cases with the patch; the reporter verified the patch on macOS with a real provider.
- **Reproduction:** Rename + undo/clear sequence at both boundaries. Reporter-verified; no replay here.
- **Grade / duplicate:** A-eligible; reporter-verified fix + regression. Distinct from #63884.

### 10. `OPENCODE-66311` — undo writes LF over CRLF under `core.autocrlf`

- **Symptom:** On Windows, undo restores the right text but changes CRLF to LF; `git status` is dirty and `.bat`/`.cmd` can break.
- **Trigger:** `core.autocrlf=true`, committed CRLF file, agent edit, undo.
- **Mechanism:** `seedIndex` copies the user's index; it points at LF blobs while stat data matches CRLF files, so the store keeps the LF blob and restores it raw.
- **Boundary / property:** Store raw-byte model vs user index/autocrlf; byte integrity.
- **Fix / tests:** PR #66312 refuses to seed from an `autocrlf=true/input` repo, drops previously seeded indexes once via a marker; adds two snapshot tests; 36 Windows tests pass.
- **Reproduction:** Four Windows steps plus raw-byte/clean-status assertions. No live replay here.
- **Grade / duplicate:** A-eligible; deterministic Windows repro + tests.

### 11. `OPENCODE-63884` — parent revert misses background subagent edits

- **Symptom:** Reverting a parent prompt does not undo a file edit made by a background subagent; the same edit by the parent reverts correctly.
- **Trigger:** Background subagent appends a line, then revert the parent prompt in `/timeline`.
- **Mechanism:** `SessionRevert.plan` only reads `snapshot.files` on parent assistant messages; subagent writes land after the parent step window.
- **Boundary / property:** Parent revert scope vs delegated subagent steps and durable prompt IDs; completeness.
- **Fix / tests:** PR #65370 follows delegated prompts, adds `promptMessageID`, and adds 21 real Git/SQLite regressions (background edits, continued child, nested subagents, delayed legacy follow-ups). Competing PR #64359 is earlier, with 6 regressions.
- **Reproduction:** Issue gives file contents and parent/subagent steps; reporter did not reproduce live, but the PR's delayed-legacy test fails on base.
- **Grade / duplicate:** A-eligible; choose #65370 as canonical. Distinct from #64030.

### 12. `OPENCODE-62022` — importing a session drops its staged undo

- **Symptom:** After export/import, continuing the session resends previously undone messages.
- **Trigger:** Two requests, undo the second, export, import, continue.
- **Mechanism:** Import restores the transcript but not `info.revert.messageID`.
- **Boundary / property:** Export/import vs staged undo boundary; integrity of recovery state across transfer.
- **Fix / tests:** PR #62023 preserves the boundary. New Core regressions fail on base; 51 create/revert tests pass (500 with repetition); 80 HTTP import tests cover commit, clear, snapshot removal and missing boundaries.
- **Reproduction:** Four steps with real Session/SQLite/transfer services. No replay here.
- **Grade / duplicate:** A-eligible; open fix + strong tests. Distinct from KILO-15355 and #57553.

### 13. `QWEN-13113` — transcript over the 256 MiB cap becomes unopenable

- **Symptom:** `POST /session/:id/load` fails with `Transcript snapshot is too large to index`; no setting or in-product recovery.
- **Trigger:** Long-running session with many file-history snapshots/subagents; cumulative JSONL exceeds 268,435,456 bytes.
- **Mechanism:** `file_history_snapshot` rewrites the full file map each turn, growing quadratically; the reader enforces a hardcoded cap and refuses to index.
- **Boundary / property:** Index window vs unbounded cumulative records; availability.
- **Fix / tests:** PR #16510 reads a recent window and shows a history-gap notice; adds resume-history and transcript-reader tests.
- **Reproduction:** Issue measures a 332 MB session (1,566 snapshot records = 211 MB; 53,673 records total) and shows pruning to 23 MB restores access.
- **Grade / duplicate:** A-eligible; measured real-session repro + tests. Distinct from #15386 and #8885.

### 14. `QWEN-15386` — checkpoint restore loses ownership and cold-continuation ancestry

- **Symptom:** Restoring a tool branch keeps a discarded prompt index; a later ordinary rewind or cold load reconstructs the wrong context.
- **Trigger:** Real model Read/Edit checkpoint, retain backup A, restore and approve one replay, continue/cold-resume, then rewind.
- **Mechanism:** Loading checkpoint history clears prior-read authority; a new physical execution leaves the original logical call unpaired and stale owners/completions survive.
- **Boundary / property:** Restore ownership and journal ancestry vs cold continuation; integrity of permissions/ancestry.
- **Fix / tests:** PR #15386 merged; 28 files, 13 test files, 1,061 core tests and 734 CLI tests. Real-disk service reproduction failed before the prompt-index repair.
- **Reproduction:** Reviewer plan in the merged PR. No replay here.
- **Grade / duplicate:** A-eligible; merged fix with extensive tests. Distinct from #8885.

### 15. `QWEN-8885` — rewind indexes disagree when automatic user entries exist

- **Symptom:** Rewind truncates at an automatic entry, throws as unreachable, or re-roots transcript and file snapshot at a different turn.
- **Trigger:** Resumed history shaped user A -> automatic entry (cron/notification/stop/mid-turn input) -> user B; select the advertised target.
- **Mechanism:** Three index spaces count different things; after transcript replay Content loses the ChatRecord subtype needed to identify automatic entries.
- **Boundary / property:** API Content truncation vs recording-service boundaries vs file-snapshot enumeration; alignment.
- **Fix / tests:** PR #13737 merged; 24 files, 11 test files. Resolves legacy turns by source-record identity and refuses ambiguous ownership before mutation.
- **Reproduction:** Reviewer plan covers repeated prompts, hidden notifications, tool continuations and an image-only turn.
- **Grade / duplicate:** A-eligible; merged fix + 11 test files. Distinct from #15386.

### 16. `ROO-11340` — nested-repo detection misses `.git` files and follows symlinks out of the workspace

- **Symptom:** Checkpoints initialize for submodules/worktrees that should disable them, and can classify external repos reached by symlink as nested.
- **Trigger:** Workspace with a submodule/worktree `.git` pointer file, or a symlink to an external directory whose ancestors contain `.git`.
- **Mechanism:** `**/.git/HEAD` misses `.git` files; ripgrep `--follow` traverses symlinks; `includes`/`startsWith` path checks are brittle.
- **Boundary / property:** Workspace containment and nested-repo detection; authorization/scope.
- **Fix / tests:** PR #11344 replaces ripgrep with `fs.readdir`/`withFileTypes`, skips root `.git`, and adds two tests; 33 existing tests pass.
- **Reproduction:** Two filesystem fixtures in the issue and PR. No live replay here.
- **Grade / duplicate:** A-eligible; open fix + regression tests. `ORION-182` is a related but different harness; only one containment case was kept.

### 17. `KILO-15355` — failed import leaves a partial, continuable session

- **Symptom:** `kilo import` returns rc=1 but leaves a session row, messages and parts in the store.
- **Trigger:** 600-message document with one malformed part at index 3 or 500.
- **Mechanism:** The importer writes each row/message/part in one pass and commits each insert; a later validation error aborts without rollback.
- **Boundary / property:** Validation vs store transaction boundary; atomicity. The message row is written before its parts, leaving orphans.
- **Fix / tests:** PR #15490 makes import atomic; 31 tests across import-atomicity and import suites pass, repeated three times.
- **Reproduction:** Issue gives `python atomicity.py --fail-at -1/3/500` with exact counts (1/600/600 control; 1/4/3; 1/501/500).
- **Grade / duplicate:** A-eligible; measured repro + tests. Distinct from #62022.

### 18. `ORION-338` — compact failure discards a queued turn and leaves an unrecoverable interrupted state

- **Symptom:** A queued user message is dropped after a failed compact; the next turn starts from a different input.
- **Trigger:** Queue a message during an explicit compact, kill/restart before the checkpoint commit.
- **Mechanism:** Queued input is not persisted before acknowledgement; the compact-failure path emits `runtime_restarted_before_terminal_commit` without reconciling the queued turn to a durable ID.
- **Boundary / property:** Queued-turn durability vs compact checkpoint commit/restart; availability.
- **Fix / tests:** PR #340 merged; persists queued follow-ups, reconciles saved input to durable turn IDs, adds `followup-queue-recovery.test.ts`; 3,805 tests pass; installed TUI recovered after SIGKILL.
- **Reproduction:** Issue gives the event sequence and five steps; PR verifies SIGKILL recovery. No replay here.
- **Grade / duplicate:** A-eligible; merged fix + SIGKILL evidence. Distinct from #276.

### 19. `ORION-276` — permanent session deletion leaves v2 Thread and transcript records

- **Symptom:** `deleteSession()` returns true and the session disappears from listings, but cutover entry, event log, head, projection, import receipt and transcript pages remain on disk.
- **Trigger:** Permanently delete a session materialized into a v2 Thread.
- **Mechanism:** Deletion removes legacy metadata/catalog but not the v2 authoritative records or derived files.
- **Boundary / property:** Session deletion vs v2 Thread/transcript ownership; erasure completeness.
- **Fix / tests:** PR #278 merged; `legacy-thread-materializer.test.ts` plus 12 new regression tests; 373/373 suites, 4,505 tests pass.
- **Reproduction:** Issue gives a complete inline `repro.cjs` against production code and a pre-fix checkout `c356323`.
- **Grade / duplicate:** A-eligible; complete repro script + merged fix/tests. Distinct from #338.

### 20. `OPENHANDS-18898` — connection edit leaves the old runtime, credentials and socket active

- **Symptom:** Editing the active backend host or API key leaves the open conversation using the old runtime URL, session API key and WebSocket provider.
- **Trigger:** Open a conversation, then edit that backend's host/key without changing its saved ID.
- **Mechanism:** Route ownership and conversation query keys compare only backend ID/organization; `connectionRevision` is absent.
- **Boundary / property:** Connection revision vs route, caches and socket lifetime; isolation/authorization.
- **Fix / tests:** PR #18894 adds revision to query keys, treats the edit as a route ownership change, clears event state and leaves the route; 21 focused cases pass, 198 in the related domain.
- **Reproduction:** Issue gives five steps on `11eba891` and PR reports the regressions fail on main. No live replay here.
- **Grade / duplicate:** A-eligible; open fix + React regression tests.

## 4. Duplicate resolution

1. **`OPENCODE-63884` competing fixes.** PR #64359 (earlier, 6 regressions) and PR #65370 (scopes revert to delegated subagent steps, 21 tests) both address the issue. #65370 is the canonical fix reference; #64359 is recorded as a competing earlier fix, not a second case.
2. **`OPENCODE-64030` vs `OPENCODE-63884`.** #64030 is a message-boundary/snapshot-plan error; #63884 is a delegated-scope omission. Not duplicates.
3. **`OPENCODE-57553` vs `OPENCODE-62022`.** #57553 is admission ordering on compaction conflict; #62022 is undo loss across export/import. Not duplicates.
4. **`KILO-15355` vs `OPENCODE-62022`.** #15355 is transaction atomicity on malformed input; #62022 is undo-boundary preservation across a valid transfer. Not duplicates.
5. **`GEMINI-29530` vs `GEMINI-30016`.** #29530 is terminal-role normalization at the request boundary; #30016 is over-rollback of committed turns on cancel. Not duplicates.
6. **`GEMINI-30403` vs `GEMINI-30495`.** #30403 is checkpoint name derivation; #30495 is two-phase commit of history versus project restore. Not duplicates.
7. **`QWEN-8885` vs `QWEN-15386`.** #8885 is index-space alignment with automatic user entries; #15386 is restore ownership and cold continuation. Not duplicates.
8. **`ORION-338` vs `ORION-276`.** #338 is queued-turn durability across compact failure/restart; #276 is erasure completeness for v2 records. Not duplicates.
9. **Goose trio.** #10764 is replay budget at resume; #13817 is truncate/compaction visibility; #13942 is current-config authority over saved extensions. Not duplicates.
10. **Existing corpus.** No selected URL or mechanism duplicates `AIDER-513`, `OPENCODE-54577`, `CLINE-14367`, `GEMINI-29191`, `GEMINI-29654`, `CLINE-13550`, `KILO-11864`, `KILO-11963`, `QWEN-16926`, `QWEN-16982`, `QWEN-18334`, `ROO-9530`, `ZED-28676` or `COPILOT-1675`.

## 5. Strong alternates not selected

| Alternate | Why not selected |
|---|---|
| `GEMINI-29072` | Abort rollback over-truncation is strong, but the only linked PR (#29527) fixes a different issue (#29530); the issue was closed without a fix commit on the faulty path. |
| `ORION-282` | Verified model-switch compaction restore bug with an inline repro, but PR #327 explicitly defers #282 and does not change the v2 restore branch. |
| `ZED-65304` | Checkpoint-skipping PR partially addresses availability/performance for external agents/subagents; not a state-loss or integrity failure. |
| `ZED-5369` | Undo-rename filename residue is real, but linked PRs are warning/guard changes and evidence is thinner. |
| `CRUSH-3471` | NFS WAL locking fallback is persistence availability, not a recovery boundary/integrity failure; PR is closed and the issue is outside the local slice. |
| `ORION-182` | Symlink escape from pre-edit checkpoints is thematically close to `ROO-11340`; one containment case was kept. |
| `GEMINI-30417` | Restore path-traversal containment overlaps the existing `GEMINI-29191` path-containment stratum and `ROO-11340` workspace containment. |
| `QWEN-15674` / `QWEN-15441` | Daemon rewind replay eviction is strong and merged (#15441), but it is the ACP split of the `QWEN-8885` rewind-identity family; kept as a backup. |
| `OPENHANDS-20046` | Failed commit-history read shown as "No commits" is a strong integrity case; first backup behind the selected OpenHands stale-runtime case. |
| `GOOSE-12004` | Clean stale-timestamp case with a new test, but the fix PR is closed/stale and the mechanism is narrower than the three selected Goose cases. |
| `OPENCODE-64359` | Competing earlier fix for `OPENCODE-63884`; superseded by #65370. |

## 6. Reproduction status and grading honesty

- **What "A-eligible" means here:** I1–I6 hold; the record supplies a deterministic trigger or pre-fix reproduction, a fix commit/PR on the faulty path, and a regression test or maintainer-confirmed corrected behaviour.
- **What it does not mean:** It does not mean this project independently replayed the failure on a pinned pre-fix version. That is the protocol's final A condition.
- **Executed in this phase:** zero of the 20. No new reproduction log, patch or harness run is claimed.
- **Reporter/maintainer evidence:** most cases carry an explicit pre-fix reproduction or a fix-branch regression that fails on base. The two weakest are `GOOSE-13942` (merged fix, existing suite + manual macOS verification, no new dedicated test file) and `OPENCODE-63884` (reporter did not reproduce live; source trace plus fix-branch regressions).
- **Merge status:** 7 merged, 11 open, 2 closed unmerged but test-bearing. Merge status is recorded but was not used to lower the evidence grade, consistent with the corpus-v1 rule that unmerged fix PRs are graded on evidence.
- **No quota-driven inclusion:** the shortlist had 51 leads; weaker or fix-less leads were moved to §5 instead of being counted.

## 7. Next step: independent replay queue

Execute the 20 paths on the recorded fix parents, record `FAIL` before and `PASS` after, and then upgrade to strict Grade A or replace the case.

| Priority | Case | Cheapest replay |
|---:|---|---|
| 1 | `GEMINI-30403` | Unit-level `processRestorableToolCalls` check; no model or live session. |
| 2 | `GEMINI-30495` | Minimal `performRestore` script with a throwing Git service. |
| 3 | `OPENCODE-57553` | Existing Session/Bus/SQLite fixture; 2 expected failing cases. |
| 4 | `KILO-15355` | Scratch store + `atomicity.py --fail-at 3`. |
| 5 | `ORION-276` | Inline `repro.cjs` from the issue. |
| 6 | `ROO-11340` | Two local filesystem fixtures; no network. |
| 7 | `OPENCODE-66311` | Windows + `core.autocrlf=true`; raw-byte assertion. |
| 8 | `OPENCODE-62022` | Real Session/SQLite transfer pipeline. |
| 9 | `GEMINI-30016` | Updated multi-turn-abort test. |
| 10 | `QWEN-13113` | Generate an over-cap transcript, then load. |
| 11–20 | remaining | Use the issue/PR reproduction steps; several need a full harness build (Goose, Gemini CLI, Qwen, OpenCode, Orion, OpenHands). |

## 8. Limitations

1. **No independent replay.** All 20 remain A-eligible/B until §7 is executed.
2. **Uneven test evidence.** 19/20 have a dedicated or updated regression test; `GOOSE-13942` relies on an existing suite plus manual verification.
3. **One PR-only record.** `QWEN-15386` is a merged fix PR because the linked issue is outside the local slice; the PR carries the reviewer reproduction plan.
4. **Open PR heads move.** Merge/base/head SHAs were refreshed on 2026-12-04; later force-pushes can invalidate a head SHA. The base SHA and the test file list are the stable anchors.
5. **Search coverage.** 734 records from 23 saved searches, not a complete GitHub crawl. Records without recovery/harm terms in the title may be missed.
6. **Merge status is not correctness.** Two closed unmerged fixes (`GEMINI-30016`, `OPENCODE-57553`) are included on test evidence; a maintainer may later reject them.
7. **Harness diversity is bounded by the corpus.** The selected set adds Goose, Orion and OpenHands but has no new Crush or Zed case; those leads were weaker or fix-less.
