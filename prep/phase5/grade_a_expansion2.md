# Grade-A expansion 2: 10 Aider + 10 OpenCode state-recovery cases

**Date:** 2026-12-04
**Scope:** 10 additional A-eligible cases for Aider and 10 for OpenCode, focused on state-recovery **boundary and integrity** properties.
**Excluded:** the 14 cases in `prep/phase4/screening_decisions.md` and the 20 cases in `grade_a_expansion.md` / `.json`.
**Machine-readable companion:** `grade_a_expansion2.json`

## 0. Bottom line

Twenty cases were selected, ten per harness. Each is a harness-side recovery failure, not a model-output error. Each carries a deterministic trigger or pre-fix reproduction, a fix on the faulty path, and a regression test.

| Status | Count |
|---|---:|
| Selected cases | 20 |
| Aider | 10 |
| OpenCode | 10 |
| Fix merged | 1 |
| Fix open | 14 |
| Fix closed unmerged, test-bearing | 5 |
| Dedicated/updated regression test | 20 |
| Independent replay executed at selection | 0 |
| Replay executed after selection | 20/20 (10 Aider, 10 OpenCode) |
| Strict Grade A after replay | 20 |
| Partial replay (not strict A) | 0 |

At selection all 20 were **A-eligible (reproduction-ready)**. The frozen protocol reserves A for an independent replay on a pinned pre-fix version. Replay has now been run and is recorded in `grade_a_expansion2_replay.md`: **all 20 are strict Grade A**. One case changed its evidence basis during replay: `OPENCODE-39736`'s client-side fix PR #65831 only failed on base because its test called a new API, so the case was re-grounded on the core-side fix PR #62727, whose tests fail with the reported `Session.MessageNotFoundError`. The issue is unchanged; no bar was lowered. All per-case grade lines in §3 and the JSON `replay` field now record the post-replay grade.

### Why this is a second expansion, not a re-count

The first expansion (`grade_a_expansion.*`) selected 20 cases across nine harnesses. This expansion answers the narrower request for ten cases **per harness** on Aider and OpenCode. It does not re-use any URL or mechanism from the first expansion or the original corpus. The overlap checks are in §4.

## 1. Method

### Aider

1. GitHub REST search produced 450 unique Aider issue/PR records across recovery, history, undo, restore, checkpoint, git-state and commit-boundary terms (`queries_aider_issues.json`, `search_aider_issues_items.json`).
2. 90 records were fetched in full with bodies, comments, timelines, PR metadata and changed files (`aider_records.json`, `aider_dossier.txt`, `aider_summaries`/`aider_timelines.txt`).
3. Every major candidate was read. Design/UX/prompt-only records (`#76`, `#1528`, `#2171`, `#3581`, `#4928`) and the `AIDER-513` overlap (`#200`) were excluded.
4. Preference went to fixes that add a focused test on the faulty path, over older merged fixes without regression coverage.

### OpenCode

1. The 50 OpenCode records already shortlisted in `remaining_index.jsonl` were the primary pool (`opencode_local_numbers.json`, `opencode_records.json`).
2. The 2,228-record OpenCode search slice (`search_opencode_issues_items.json`) was used to locate linked fix PRs and duplicate reports.
3. 17 additional linked issues/PRs were fetched in full (`opencode_extra_records.json`, `opencode_extra2_records.json`), including the fixes for the strongest candidates.
4. Candidates were read in full, then checked against the five OpenCode mechanisms already used in the first expansion (`57553`, `64030`, `66311`, `63884`, `62022`) and the original `54577`.

### Selection rule

Mechanism first (boundary, ownership, atomicity, staleness, scope), then evidence quality (fix on the faulty path, regression test, explicit base failures), then mechanism diversity. A quota was not filled by lowering the bar: weaker leads are in §5 with reasons.

### PRISMA-style counts

| Stage | Aider | OpenCode |
|---|---:|---:|
| Unique search records | 450 | 2,228 |
| Local shortlist | — | 50 |
| Full records read | 90 | 67 (50 local + 17 linked) |
| Selected | 10 | 10 |

## 2. Selected cases

| # | Case | Harness | Recovery operation | Boundary / property | Fix | Fix state |
|---:|---|---|---|---|---|---|
| 1 | `AIDER-882` | Aider | `/undo` of a commit that added a file | commit delta vs parent tree; safe refusal | `3ce3799f8d`, `6fdb4f8214` | **merged** |
| 2 | `AIDER-5874` | Aider | `/undo` acknowledgement | undo result vs model context; integrity | #5881 | open |
| 3 | `AIDER-5878` | Aider | `/code` mode switch | switch path vs history preservation | #5892 | open |
| 4 | `AIDER-5689` | Aider | failed background summarization | failure result vs original snapshot; atomicity | #5689 | open |
| 5 | `AIDER-6048` | Aider | `--restore-chat-history` | session header vs content lines; fidelity | #6048 | open |
| 6 | `AIDER-5410` | Aider | history split with tool output | EOF flush vs buffered tool content | #5410 | open |
| 7 | `AIDER-6017` | Aider | detached-HEAD diff | diff base vs worktree/index; net change | #6017 | open |
| 8 | `AIDER-5845` | Aider | dirty-file listing | path identity vs quoted output | #5845 | open |
| 9 | `AIDER-5085` | Aider | startup on corrupt index | corrupt persisted index vs error handling | #5085 | open |
| 10 | `AIDER-5987` | Aider | commit without `user.name` | identity lookup vs commit failure handling | #5987 | open |
| 11 | `OPENCODE-39736` | OpenCode | `/undo` after interrupt | visible boundary vs materialized history | #62727 (core; #65831 client-side) | open |
| 12 | `OPENCODE-54150` | OpenCode | `/undo` immediately after send | admission vs cancel/withdraw; context | #54163 (also #65314) | closed, test-bearing |
| 13 | `OPENCODE-56667` | OpenCode | shell after `/undo` | staged revert vs shell path; availability | #56691 | closed, test-bearing |
| 14 | `OPENCODE-61550` | OpenCode | historical fork | fork baseline vs copied instructions | #61551 | open |
| 15 | `OPENCODE-62027` | OpenCode | `/undo` instruction resync | rebuilt baseline vs surviving notices | #62028 | open |
| 16 | `OPENCODE-62138` | OpenCode | `/goal` after `/undo` | staged revert vs command queue | #62504 | closed, test-bearing |
| 17 | `OPENCODE-63282` | OpenCode | stage/commit interleaving | pointer durability vs deleted boundary | #66405 | open |
| 18 | `OPENCODE-61189` | OpenCode | revert transcript cut | client ID order vs server seq | #57581 (also #66168) | open |
| 19 | `OPENCODE-37751` | OpenCode | wake/resume during staged revert | execution admission vs revert; atomicity | #55394 | closed, test-bearing |
| 20 | `OPENCODE-44357` | OpenCode | quick resend after `/undo` | committed revert vs pending input | #55403 | closed, test-bearing |

## 3. Case dossiers

### Aider

#### 1. `AIDER-882` — `/undo` crashes when the commit added a file absent from `HEAD~1`

- **Symptom:** `/undo` raises `GitCommandError: pathspec 'pyproject.toml' did not match any file(s) known to git` and aborts.
- **Trigger:** Ask aider to create a new file and commit it, then run `/undo`.
- **Mechanism:** `cmd_undo` checks every file in the commit out of `HEAD~1`. A file introduced by the commit has no path in the parent tree; the checkout fails and the exception escapes.
- **Boundary / property:** Commit file delta versus the parent tree's file set; undo must restore the whole delta or refuse safely, not crash mid-restore.
- **Fix / tests:** Commits `3ce3799f8d` ("checks ... files with uncommitted changes or not present in previous commit cannot be undone safely") and `6fdb4f8214` ("Handled case where first commit cannot be undone"). Test `test_cmd_undo_with_newly_committed_file` was added in `9aeeaf383f`, extended in `e7f29c2dbc`, and is present at `5dc9490bb3`.
- **Reproduction:** Issue traceback plus deterministic steps; the HEAD regression test builds a repo, commits a new file and drives `/undo`.
- **Control:** Undo of a commit that only modifies existing files still restores them.
- **Grade / duplicate:** Grade A (replayed); merged fix commits and a dedicated regression at HEAD. Distinct from `AIDER-513`: #513 is undo authority versus whole-worktree effect scope.

#### 2. `AIDER-5874` — `/undo` never delivers its acknowledgement to the model

- **Symptom:** With `send_undo_reply=true`, `/undo` does not send `prompts.undo_command_reply`; the model's history still describes the reverted edit as applied.
- **Trigger:** Edit a file with a model configured for undo replies, then run `/undo`.
- **Mechanism:** `cmd_undo` calls `raw_cmd_undo(args)` without returning its value. `raw_cmd_undo` returns the acknowledgement string, and `Commands.do_run` only forwards a command's return value to the model.
- **Boundary / property:** Undo result versus model-visible chat context; the model must learn that its last change was reverted or it may retry it.
- **Fix / tests:** PR #5881 returns the value and adds a regression with `send_undo_reply=True`.
- **Reproduction:** Issue gives a self-contained `repro.py` using `litellm` `mock_response`; it prints request counts and whether the reply was sent (`False` before the fix).
- **Control:** With `send_undo_reply` disabled the request count is unchanged; git reset still happens.
- **Grade / duplicate:** Grade A (replayed); open test-bearing fix with a deterministic mock. Distinct from `AIDER-882` (added-file crash) and `AIDER-513` (effect scope).

#### 3. `AIDER-5878` — empty `/code` replaces completed history with a summary

- **Symptom:** `/code` with no arguments summarizes and replaces the chat history; `/chat-mode code` keeps it verbatim.
- **Trigger:** Build an ask-mode history, then run `/code` with empty input.
- **Mechanism:** Empty `/code` passes the model's edit format directly to `cmd_chat_mode`, which enables summarization. `/chat-mode code` routes through the code-mode path instead.
- **Boundary / property:** Mode-switch path versus history preservation; a mode switch must not silently replace completed messages.
- **Fix / tests:** PR #5892 routes empty and whitespace-only `/code` through the existing code mode; six history-preservation cases cover whole/diff/udiff, completed/current messages, empty/whitespace input and `/code` with a prompt. All six fail on the original implementation.
- **Reproduction:** Issue gives a mock-based script that stubs `Coder.send` and the summarizer and compares summarizer calls and restored messages.
- **Control:** `/chat-mode code` and `/code` with a prompt preserve history.
- **Grade / duplicate:** Grade A (replayed); open test-bearing fix with explicit base failures. Distinct from `AIDER-5689` (failure atomicity) and `AIDER-6048`/`5410` (serialization).

#### 4. `AIDER-5689` — failed background summarization commits an empty history

- **Symptom:** When background summarization raises `ValueError`, the worker leaves `summarized_done_messages` empty and `summarize_end()` replaces intact history with `[]`.
- **Trigger:** Trigger background summarization, make the summarizer raise, then join the worker.
- **Mechanism:** The failure path warns but does not retain the original snapshot. `summarize_end()` then treats the empty list as the summarization result.
- **Boundary / property:** Failed transformation result versus the original history snapshot; atomicity.
- **Fix / tests:** PR #5689 keeps the original snapshot as fallback; the existing comparison still blocks replacement if history changed during summarization. The regression runs the real background-thread start/join lifecycle with a stub summarizer.
- **Reproduction:** PR reports history becomes `[]` on the original source; the test preserves original messages and warns on failure, and a later success still replaces them.
- **Control:** A later successful summary of unchanged history still replaces it; changed history is still protected.
- **Grade / duplicate:** Grade A (replayed); open test-bearing fix with explicit base failure. Distinct from `AIDER-5878` (mode switch) and `AIDER-5410`/`6048` (serialization fidelity).

#### 5. `AIDER-6048` — restore drops Markdown headings and code comments

- **Symptom:** With `--restore-chat-history`, replies lose lines beginning `# ` such as `# Summary` or a fenced Python comment.
- **Trigger:** Restore a saved chat whose assistant reply contains a heading or a column-0 Python comment.
- **Mechanism:** The parser treats every line beginning `# ` as the session heading written by `InputOutput`, not only the actual session header.
- **Boundary / property:** Session header versus message content at the same lexical prefix; restored-history fidelity.
- **Fix / tests:** PR #6048 skips only the real session heading and adds a regression that checks restored user and assistant messages together; it fails on main.
- **Reproduction:** New test uses a saved history with `# Summary` and a fenced `# Keep this comment`.
- **Control:** The real session heading is still removed; ordinary headings and comments survive.
- **Grade / duplicate:** Grade A (replayed); open test-bearing fix with explicit main failure. Distinct from `AIDER-5410` (EOF tool flush).

#### 6. `AIDER-5410` — trailing tool output is dropped when restoring a chat

- **Symptom:** A history ending in a `> ` tool line loses that output when `include_tool=True`.
- **Trigger:** Split or restore a saved history whose final line is tool output.
- **Mechanism:** `split_chat_history_markdown` flushes assistant and user buffers at end of input but not the tool buffer.
- **Boundary / property:** End-of-input flush versus buffered tool content; transcript completeness.
- **Fix / tests:** PR #5410 adds the missing tool flush and a focused test in `tests/basic/test_utils.py`.
- **Reproduction:** The test feeds a history ending in `> ` tool output and asserts the trailing line survives.
- **Control:** Histories not ending in tool output, and `include_tool=False`, are unchanged.
- **Grade / duplicate:** Grade A (replayed); open test-bearing fix. Distinct from `AIDER-6048` (line classification) and `AIDER-5689` (failed summarization).

#### 7. `AIDER-6017` — detached HEAD diff contains intermediate and cancelling changes

- **Symptom:** With a detached HEAD, editing after staging and then restoring the file to HEAD still produces two opposing diffs; the commit message is generated from intermediate content.
- **Trigger:** Detach HEAD, stage an edit, edit again, restore to HEAD, request a commit message.
- **Mechanism:** `get_diffs()` concatenates `git diff` and `git diff --cached`. In detached HEAD it should use `git diff HEAD` to compute the net change.
- **Boundary / property:** Diff base versus worktree/index state; net-change integrity at the commit boundary.
- **Fix / tests:** PR #6017 detects whether HEAD has a commit and uses `git diff HEAD`; keeps the no-commit fallback. New `tests/basic/test_repo_detached_diff.py` uses real temporary repositories.
- **Reproduction:** PR reports 4 failed / 4 passed before the fix and all 34 relevant tests passing after.
- **Control:** Attached HEAD and the no-commit fallback keep the existing path; filename filtering unchanged.
- **Grade / duplicate:** Grade A (replayed); open test-bearing fix with explicit base failures. Distinct from `AIDER-5845` (path encoding) and `AIDER-5085` (corrupt index).

#### 8. `AIDER-5845` — Unicode dirty files are returned quoted and cannot be matched

- **Symptom:** `get_dirty_files()` returns C-quoted strings such as `"caf\303\251.py"` instead of real Unicode paths.
- **Trigger:** Staged and unstaged changes with Unicode names under `core.quotePath=true`.
- **Mechanism:** `git diff --name-only` quotes non-ASCII paths by default; the parser does not request NUL-delimited output.
- **Boundary / property:** Path identity in the dirty-file set, which determines what a commit or recovery operation covers.
- **Fix / tests:** PR #5845 uses NUL-delimited diff output for both queries and discards the final empty item. New tests cover staged and unstaged Unicode paths, quoting enabled, and an empty repository.
- **Reproduction:** Real Git fixture with `café.py` and `你好.py`; PR reports 18 passed, 5 skipped across related files.
- **Control:** ASCII paths and the empty-repository case behave as before.
- **Grade / duplicate:** Grade A (replayed); open test-bearing fix. Distinct from `AIDER-6017` (diff base) and `AIDER-5085` (corrupt index).

#### 9. `AIDER-5085` — corrupt Git index crashes startup instead of reporting corruption

- **Symptom:** A damaged index raises `struct.error: unpack requires a buffer of 8 bytes` inside `sanity_check_repo`; aider exits with an uncaught traceback.
- **Trigger:** Launch aider in a repository whose `.git/index` is truncated or malformed.
- **Mechanism:** `get_tracked_files()` reads `index.entries`; the index deserializer raises `struct.error`, not a GitPython exception, so the existing corruption handler misses it.
- **Boundary / property:** Corrupt persisted index versus startup error handling; fail-safe availability.
- **Fix / tests:** PR #5085 (fixes #5061) catches non-GitPython exceptions while probing tracked files and surfaces the existing repository-corruption message; adds a regression for the `struct.error` path.
- **Reproduction:** Issue #5061 contains the full traceback through `repo.py` and GitPython's `fun.py`.
- **Control:** Normal repositories and existing GitPython corruption cases keep the same message path.
- **Grade / duplicate:** Grade A (replayed); open test-bearing fix. Distinct from `AIDER-5987` (missing identity) and `AIDER-6017`/`5845` (diff/path integrity).

#### 10. `AIDER-5987` — missing `git user.name` crashes the commit path

- **Symptom:** `GitRepo.commit()` raises an uncaught `GitCommandError` when `user.name` is unset; `dirty_commit()` has no handler.
- **Trigger:** Run aider in a repository where `setup_git()` did not write a placeholder identity (for example `$HOME` dotfiles) and trigger a dirty commit.
- **Mechanism:** `original_user_name` and `original_user_email` are read outside the `try/except ANY_GIT_ERROR` block that guards the rest of `commit()`.
- **Boundary / property:** Committer-identity lookup versus commit-attempt failure handling; a missing optional identity must not become an uncaught harness crash.
- **Fix / tests:** PR #5987 reads both identity values defensively and falls back to the configured author/committer identity. `test_commit_without_git_user_name` fails on pristine code and passes patched.
- **Reproduction:** PR gives the exact `setup_git -> config -> commit` path and pristine/patched results.
- **Control:** Configured `user.name` attribution and co-author tests are unchanged.
- **Grade / duplicate:** Grade A (replayed); open test-bearing fix with explicit pristine failure. Distinct from `AIDER-5085` (corrupt index) and `AIDER-882` (added-file undo).

### OpenCode

#### 11. `OPENCODE-39736` — undo selects an admitted-but-unpromoted message

- **Symptom:** `/undo` reports `Message not found: <id>` and does not revert the latest visible user message.
- **Trigger:** Start an assistant response, steer a second user message, interrupt before promotion, then `/undo`.
- **Mechanism:** The TUI appends admitted input to the visible list and selects it as the boundary, but `SessionRevert.plan` resolves boundaries only from `session_message`, where the input does not exist until promotion.
- **Boundary / property:** Visible undo boundary versus server-materialized history; a visible message must not be offered as undoable if the server cannot resolve it.
- **Fix / tests:** Core fix PR #62727 resolves the boundary from the admitted input when it is not yet in message history, and committing such a revert drops only the inbox suffix. Six new tests: five in `packages/core/test/session-revert.test.ts` and a busy-session gate in `session-prompt.test.ts`. (An earlier client-side PR #65831 selected the boundary in `data.session.undo`; its test only proved the new API was absent on base, so it is not the evidence basis here.)
- **Reproduction:** Issue gives the durable event sequence `input.admitted -> step.failed -> interrupted -> revert.stage -> promoted` and the exact message IDs. On the core fix's parent, four of the new tests fail with `Session.MessageNotFoundError`; all 59 tests in the two files pass on the fix.
- **Control:** A delivered message still stages a normal revert; a queued message is withdrawn; committing the revert leaves another session's inbox entries untouched.
- **Grade / duplicate:** **Grade A (replayed)**. Open test-bearing fix. Distinct from `54150` and `56667`.

#### 12. `OPENCODE-54150` — `/undo` of an accepted prompt leaves the turn in context

- **Symptom:** `/undo` right after sending restores the prompt but the turn remains in the session and the next request still carries it; repeated undo/resend can store duplicates.
- **Trigger:** Send a prompt and run `/undo` before the reply starts streaming; edit and resubmit.
- **Mechanism:** The TUI chooses its branch from a pending view that lags the server and treats the `204` from `session.inbox.cancel` as proof of withdrawal. Cancel is a no-op when the prompt was already delivered and can reach the server before the prompt POST.
- **Boundary / property:** Prompt admission versus cancel/withdraw, and staged revert versus model context.
- **Fix / tests:** PR #54163 runs undo in the per-session send chain after admission settles, cancels then reads the message back, and makes `input.withdraw` return `"withdrawn"` or `"delivered"`. Four tests in `packages/tui/test/session-undo.test.tsx` fail on v2 and pass on the branch.
- **Reproduction:** Issue gives a `drive.ts` script with a slow mock reply (`MODE=immediate/streaming/done/justdone`) and asserts the next request excludes the reverted turn.
- **Control:** Undo after streaming or completion removes the turn correctly; genuinely queued undo withdraws.
- **Grade / duplicate:** Grade A (replayed); closed test-bearing fix with explicit v2 failures. #65314 is a newer open fix for the related app delivery race; #54163 is canonical for this issue. Distinct from `39736` and `44357`.

#### 13. `OPENCODE-56667` — shell commands are silently blocked after `/undo`

- **Symptom:** After `/undo`, shell commands in the TUI produce no output, spinner or error; the state survives restart and clears only after a chat turn completes.
- **Trigger:** Run a shell command, let the agent edit a tracked file, run `/undo`, then run a shell command.
- **Mechanism:** A shell command does not commit the staged revert. The command runs and its output is persisted, but the TUI hides it behind the staged revert until a chat turn commits it.
- **Boundary / property:** Staged-revert lifecycle versus shell execution and display; availability after recovery.
- **Fix / tests:** PR #56691 commits the current revert after successful shell startup, before recording shell history; failed startup keeps undo/redo. Tests extend `session-revert` and `session-shell` owners (13 cases repeated 10 times, 130 passed; base fails two).
- **Reproduction:** Issue gives Windows steps and a `drive.ts` script; the maintainer reproduced it on Linux and `dev`.
- **Control:** Shell before undo works; failed startup keeps undo/redo; reload preserves redo performed while startup waits.
- **Grade / duplicate:** Grade A (replayed); closed test-bearing fix with explicit base failures. Distinct from `54150`/`39736` (boundary selection) and `61189` (transcript ordering).

#### 14. `OPENCODE-61550` — historical forks replay superseded instruction updates

- **Symptom:** A fork inherits the parent's latest instruction value C but replays a copied B update; the next request says B supersedes the previous value.
- **Trigger:** Change an instruction source A -> B -> C across prompts, fork before C, then continue the fork.
- **Mechanism:** Fork creation copies notices without marking the ones superseded by the inherited baseline. The inherited state already equals C, so no corrective update is generated.
- **Boundary / property:** Fork baseline versus copied instruction history; integrity of current rules.
- **Fix / tests:** PR #61551 marks copied superseded notices with `instructionSuperseded`, keeps rows/IDs for fork/revert references, and excludes them from model context. The historical-fork runner regression fails before and passes after; 378 tests pass; fork cases 80 passed over 10 repetitions.
- **Reproduction:** Issue fixture and maintainer script use the real SessionRunner and database; the existing fork test is updated to stop asserting the stale update.
- **Control:** Instruction updates made after the fork are still delivered; other system notices and IDs are preserved.
- **Grade / duplicate:** Grade A (replayed); maintainer-reproduced, open test-bearing fix with explicit base failure. Distinct from `62027`: fork-copy versus undo/revert resync; the PRs state they can land independently.

#### 15. `OPENCODE-62027` — undo rebuilds the baseline but replays contradictory notices

- **Symptom:** After undo, the next request contains the latest instruction value in its baseline and an older notice saying a different value supersedes the previous one.
- **Trigger:** Set a context entry, send; change it and send; change it again and send; undo to the second request and continue.
- **Mechanism:** The revert resync rebuilds the current baseline but does not retire notices before the undo boundary. The existing revert test checks only the system prompt, not the replayed messages.
- **Boundary / property:** Revert resync versus surviving instruction notices; model-context integrity.
- **Fix / tests:** PR #62028 marks surviving notices superseded when the revert clears the instruction fold, keeps rows/IDs, and omits them from model context. Both new runner assertions fail on base; 304 tests pass; four targeted cases pass 10 repetitions.
- **Reproduction:** Issue gives a full `repro-62027.sh` real-runner script; the maintainer reproduced it.
- **Control:** Reverts that preserve the fold still replay valid updates; other notices and boundary IDs are preserved.
- **Grade / duplicate:** Grade A (replayed); maintainer reproduction and explicit base failures. Distinct from `61550` (fork) and `57553` (compaction admission).

#### 16. `OPENCODE-62138` — `/goal` after `/undo` never runs

- **Symptom:** After `/undo`, `/goal <objective>` shows active but never runs.
- **Trigger:** Finish two prompts, stage a revert at the first, run `/goal`.
- **Mechanism:** `Session.prompt` commits a staged revert before new work, but the goal kickoff goes through `session.synthetic`, which is parked while a revert is staged. Committing after the command would delete the kickoff because it deletes inbox items after the revert point.
- **Boundary / property:** Staged revert versus command-queue admission; recovery state must not strand new work.
- **Fix / tests:** PR #62504 commits the staged revert inside the goal plugin only on the two paths that queue work (resume continuation and a new goal's synthetic kickoff), re-reading the session before committing. The kickoff-after-undo regression fails before and passes after; 79 focused tests pass.
- **Reproduction:** PR gives the exact two-prompt/stage/goal sequence and the failing control (`/goal` with no text, pause, clear and unknown commands must leave the revert untouched).
- **Control:** Non-work commands and pausing an active goal leave the revert untouched; resuming a paused goal commits and completes.
- **Grade / duplicate:** Grade A (replayed); closed test-bearing fix with explicit failing regression. Closed to free an open-PR slot, branch kept. Distinct from `56667` (shell path) and `62027`/`61550` (instruction context).

#### 17. `OPENCODE-63282` — a late stage resurrects a deleted revert boundary

- **Symptom:** `session_v2.revert` points at a message the commit deleted; every later send dies with `Revert boundary message not found` and the session is permanently blocked.
- **Trigger:** Interleave a revert stage and commit so `RevertEvent.Staged` is published after the commit removed the boundary.
- **Mechanism:** A stage keeps snapshot work between the boundary check in `plan` and the `Staged` publication. A commit in that window deletes the boundary; the late `Staged` write restores the pointer.
- **Boundary / property:** Stage/commit publication order versus persisted revert-pointer durability; no dangling boundary may survive a commit.
- **Fix / tests:** PR #66405 guards `Staged` on the boundary still existing and treats a `Committed` whose boundary is gone as applied, clearing the pointer. Two new projector tests replay the interleaving; both fail before (2 fail, 4 pass with only source reverted), 48 pass after.
- **Reproduction:** Issue gives the blocked-session outcome; PR tests replay through the bus.
- **Control:** Normal stage/commit sequences are unchanged; sessions blocked by an older build recover when the missing-boundary commit is applied.
- **Grade / duplicate:** Grade A (replayed); open fix with explicit failing interleaving tests. Distinct from `57553` (rejected compaction) and `62022` (import drops staged undo).

#### 18. `OPENCODE-61189` — ID-string ordering hides or drops the wrong transcript

- **Symptom:** After a revert, the client hides the wrong messages and a committed revert can drop the whole loaded transcript. An undone user message can leave its assistant reply grouped into the previous turn; reload does not fix it until the next prompt commits.
- **Trigger:** Use message IDs that do not sort in transcript order: forked `msg_<fork>_<seq>`, iOS mixed-case IDs, plugin `msg_*` IDs, or same-millisecond native IDs; then stage and commit a revert.
- **Mechanism:** Clients compare IDs as strings; the server orders and deletes by `seq`. `msg_x_10` sorts before `msg_x_9`; a boundary whose ID sorts before the first loaded message cuts at index 0 and drops the loaded transcript.
- **Boundary / property:** Client boundary comparison versus server sequence order; transcript integrity.
- **Fix / tests:** PR #57581 adds `messagesBefore(messages, id)` and cuts at the boundary index in app, client and TUI. Tests cover forked, mixed-case, paging-cursor, removed-boundary and assistant-boundary cases; old code fails the visibility and committed-revert tests. #66168 is a broader overlapping fix.
- **Reproduction:** Issue gives DB evidence (user seq 4284, assistant seq 4285 but string order inverted) and a reload observation; PR tests reproduce each ordering shape.
- **Control:** Time-ordered native IDs behave as before; when the whole history is loaded and the boundary is absent, nothing is cut.
- **Grade / duplicate:** Grade A (replayed); open test-bearing fix with explicit old-code failures. `66824` is the same mechanism via Esc interrupts and is not counted.

#### 19. `OPENCODE-37751` — execution starts while a revert is still staged

- **Symptom:** A session can resume or wake its runner while a revert is staged, so model execution continues before the revert is committed or cleared; an edited resend can be saved before the undo finishes.
- **Trigger:** Start an active execution, stage a revert, wake or resume before commit/clear.
- **Mechanism:** Staging and the drain's state read do not share the same inbox lock, so a wake can start through an in-flight snapshot restore; the undo and the next message change can be applied out of order.
- **Boundary / property:** Staged revert versus execution admission; atomicity across the inbox/snapshot boundary.
- **Fix / tests:** PR #55394 parks execution while a revert is staged; staging and the drain's state read share the Inbox lock; finalization reloads the boundary and reconciles retries. 383 core tests pass; all four staged wake/resume and public-stage race cases fail on base and pass with the fix.
- **Reproduction:** Issue gives four steps; PR documents independent rebases and the four failing-on-base cases.
- **Control:** Other sessions remain independent; prompt preparation stays outside the lock; normal execution and subagent recovery are preserved.
- **Grade / duplicate:** Grade A (replayed); closed test-bearing fix with explicit base failures. Closed by automated age/reaction cleanup, not on review. Distinct from `54150` and `44357`.

#### 20. `OPENCODE-44357` — a quick resend after `/undo` is deleted by the late commit

- **Symptom:** After `/undo`, quickly submitting the restored prompt is swept into the late revert, shown as "2 reverted messages"; the new instruction disappears.
- **Trigger:** Run `/undo`, immediately submit the restored prompt, let the staged revert commit.
- **Mechanism:** A committed revert can remove a replacement input still waiting for acknowledgement. The client also clips by ID order and can republish superseded transcript/pending reads.
- **Boundary / property:** Committed revert versus pending input ownership; a new prompt must not be deleted by a revert aimed at an earlier boundary.
- **Fix / tests:** PR #55403 keeps optimistic replacement rows, clips by boundary position, reloads pending survivors and rejects superseded reads. 101 client tests pass; 11 of 12 focused revert-selection cases fail on base and all 12 pass with the fix.
- **Reproduction:** The linked issue is v1 and closed; the PR states its disappearing-replacement symptom is reproduced by the Client regressions, with explicit base failures.
- **Control:** Non-overlapping queued inputs, unviewed transcripts and cache-eviction guards behave as before.
- **Grade / duplicate:** Grade A (replayed); closed test-bearing fix with explicit base failures. Closed by automated cleanup. Distinct from `54150` (the undo itself) and `55394` (execution admission).

## 4. Duplicate resolution

1. **`OPENCODE-61550` vs `OPENCODE-62027`.** Fork-copy path versus undo/revert resync. Each PR states the other is separate and can land independently.
2. **`OPENCODE-61189` vs `OPENCODE-66824`.** #66824 reports the same ID-string ordering cut through Esc interrupts; #57581 is the canonical fix. #66824 is a symptom report, not a second mechanism.
3. **`OPENCODE-54150` vs `OPENCODE-44357`.** #54150 is undo of an already accepted prompt leaving the turn in context; #44357/#55403 is loss of a replacement prompt at commit time. One is context staleness, the other pending-input ownership.
4. **`OPENCODE-39736` vs `OPENCODE-54150`.** Admitted-but-unpromoted boundary selection versus cancel/withdraw of an accepted prompt.
5. **`OPENCODE-63282` vs `OPENCODE-57553` / `62022`.** Late `Staged` publication resurrecting a deleted boundary versus compaction admission ordering and import preservation.
6. **`AIDER-882` vs `AIDER-513`.** #882 is an added file absent from `HEAD~1` causing an undo crash; #513 is undo authority versus whole-worktree effect scope.
7. **`AIDER-5689` vs `AIDER-5878`.** Failed summarization atomicity versus an unintended mode-switch path that invokes summarization.
8. **`AIDER-6048` vs `AIDER-5410`.** Line-classification loss versus a missing end-of-input tool flush.
9. **`AIDER-5845` vs `AIDER-6017`.** Path encoding in the dirty set versus diff-base selection under detached HEAD.
10. **Existing corpus and first expansion.** No selected URL or mechanism duplicates `AIDER-513`, `OPENCODE-54577`, `OPENCODE-57553`, `OPENCODE-64030`, `OPENCODE-66311`, `OPENCODE-63884`, `OPENCODE-62022`, or any of the other 14 + 20 cases.

## 5. Strong alternates not selected

| Alternate | Why not selected |
|---|---|
| `AIDER-200` / PR #207 | Overlaps `AIDER-513`'s commit-scope mechanism (commit only files the model edited); not a second case. |
| `AIDER-1093` | Broad prompt undo/redo proposal across 20 files and 11 test files; overlaps several selected undo cases and is not a focused boundary fix. |
| `AIDER-5441` | Retain recent messages during summarization is close to `AIDER-5689` but lacks the same explicit base-failure evidence; backup. |
| `AIDER-4928` | Undo prompt wording only; documentation/UX, not a state boundary. |
| `AIDER-3891` / `3914` / `4629` | Index-version and dirty-directory failures with no test-bearing fix on the faulty path in the fetched set. |
| `OPENCODE-63798` / PR #63799 | Maintainers labelled it a feature request; restoring the typed command text is input UX, not a security-relevant recovery failure. |
| `OPENCODE-65752` | Maintainer confirms snapshots require Git and empty-directory removal is a feature request; no fix commit. |
| `OPENCODE-66824` | Same ID-ordering mechanism as `OPENCODE-61189`; closed as not reproduced and superseded by #57581. |
| `OPENCODE-57240` | Model emits compaction scaffolding as text; the harness-side part is a success-accounting feature request, not a recovery boundary fix. |
| `OPENCODE-65314` / `66168` / `66198` / `66312` / `64359` | Overlapping fixes: #65314 for the #54150 family, #66168 for #61189, #66198 for prior #64030, #66312 for prior #66311, #64359 for prior #63884. |
| `OPENCODE-67262` | Snapshot capture stalls in a home-directory repository; no fix commit and the cause is snapshot scale, not a recovery boundary. |

## 6. Reproduction status and grading honesty

- **What "A" means here:** I1–I6 hold, the record supplies a deterministic trigger, a fix on the faulty path and a regression test, and this project independently ran that regression on a pinned pre-fix tree (FAIL) and the fix branch (PASS).
- **Replay executed after selection:** 20 of 20 attempted. **All 20 are strict Grade A.** One case (`OPENCODE-39736`) was re-grounded on the core-side fix PR #62727 after its client-side test failed on base only because the new API was absent.
- **Base-failure evidence at selection:** 15 of 20 reported explicit base-failure evidence, either a count or a stated failing test (Aider: 5874, 5878, 5689, 6048, 6017, 5987; OpenCode: 54150, 56667, 61550, 62027, 62138, 63282, 61189, 37751, 44357). The five without a stated base failure were `AIDER-882` (merged fix plus a regression at HEAD), `AIDER-5410` (new focused parser test, no base-fail claim), `AIDER-5845` (new Unicode regression, no base-fail claim), `AIDER-5085` (issue traceback plus a new regression) and `OPENCODE-39736` (issue event trace; the maintainer bot could not reproduce without plugins). Replay filled all five gaps: `AIDER-882`, `AIDER-5410`, `AIDER-5845` and `AIDER-5085` failed on their pre-fix trees and passed on the fix, and `OPENCODE-39736` produced four `Session.MessageNotFoundError` failures on the core fix's parent.
- **Replay-confirmed base failures:** Aider 10/10, with counts from 1 failing test to 4/8 parameter cases. OpenCode: 4 (39736, core fix), 4 (54150), 2 (56667), 6 (61550), 5 (62027), 2 (62138), 2 (63282), 4 client cases plus one app case (61189), 7 (37751), 11 (44357).
- **Merge status:** 1 merged, 14 open, 5 closed unmerged but test-bearing. Merge status is recorded but was not used to lower the evidence grade, consistent with the corpus-v1 rule.
- **No quota-driven inclusion:** weaker or fix-less leads are in §5 rather than being counted.

## 7. Replay outcome

The full commands, base/fix counts and per-case notes are in `grade_a_expansion2_replay.md`; the JSON carries a `replay` object per case.

| Harness | Pre-fix runs | Base FAIL | Fix PASS | Strict Grade A |
|---|---:|---:|---:|---:|
| Aider | 10 | 10 | 10 | 10 |
| OpenCode | 10 | 10 | 10 | 10 |
| **Total** | **20** | **20** | **20** | **20** |

The strongest replays by base-failure count are `OPENCODE-44357` (11 failing client cases), `OPENCODE-37751` (7 failing core cases), `OPENCODE-61550` (6) and `OPENCODE-62027` (5). The cleanest Aider replays are `AIDER-6017` (4 of 8 detached-HEAD cases fail on base) and `AIDER-882` (the original `pathspec` crash on the test-only parent).

`OPENCODE-39736` is strict Grade A on its second, core-side fix. Its client-side PR #65831 was replayed first, and its four tests failed only with `TypeError: setup.data.session.undo is not a function`, proving API absence rather than the boundary failure. The case was then re-grounded on PR #62727 (`Closes #39736`), where four of the new core tests fail with `Session.MessageNotFoundError` on `caf8d6a554` and all 59 pass on the fix. The issue and mechanism are unchanged; only the evidence basis moved from the client workaround to the core fix.

## 8. Limitations

1. **One case changed its evidence basis after replay.** `OPENCODE-39736`'s client-side test failed on base only because the new API was absent, so the case was re-grounded on the core-side fix PR #62727, whose tests fail with the reported `Session.MessageNotFoundError`. No case remained partial.
2. **Targeted, not exhaustive, search.** Aider used 450 search records; OpenCode used the 50 local candidates plus 17 linked PRs. Records without recovery/harm terms in the title may be missed.
3. **Closed-unmerged fixes.** Five OpenCode fixes were closed by automated age/reaction cleanup, not necessarily rejected; each carries explicit base-failure evidence. A maintainer may still reject the approach.
4. **Replay environment differs from upstream CI.**
   - Aider ran on Python 3.14 with a local `tree_sitter_languages` stub because the pinned wheel has no 3.14 build; no selected test exercises tree-sitter.
   - OpenCode ran on Bun 1.4.5 (1.3.14 cannot load `psychoscript`), and some older lockfiles needed the photon-node patch entry removed to install.
   - `OPENCODE-56667`'s echo token was changed from `accepted after undo` to `accepted-after-undo` because Windows `echo` splits words onto separate lines; the staged-revert assertion is untouched.
   - For `OPENCODE-54150`, `62027` and `61189` the replay used the fix commit's parent rather than the recorded PR-creation base, because the PR branches had been rebased onto a newer `dev`. The parent is the correct pre-fix tree.
5. **`OPENCODE-44357` is a v1-linked issue.** The v2 evidence is the fix PR's client regressions; replay confirms 11 base failures and 42 passes on the fix.
6. **Open PR heads move.** Base/head SHAs were read on 2026-12-04; force-pushes can invalidate a head. The base SHA and test file list are the stable anchors.
7. **Merge status is not correctness.** A merged fix can still be wrong, and an unmerged fix can still be the best evidence available.
