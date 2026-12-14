# Grade-A expansion 3: 10 Aider + 10 OpenCode cases with officially merged fixes

**Date:** 2026-12-09  
**Scope:** 20 additional strict Grade-A cases, ten per harness, whose fixes are all ancestors of the repository's default branch.  
**Excluded:** the 14 cases in `prep/phase4/screening_decisions.md`, the 20 cases in `grade_a_expansion.*`, and the 20 cases in `grade_a_expansion2.*`.  
**Machine-readable companion:** `grade_a_expansion3.json`

## 0. Bottom line

Twenty cases were selected, ten per harness. Every fix is **officially merged**: its commit is an ancestor of Aider's `main` or OpenCode's `dev`. Every case was replayed on Windows 11 and is strict Grade A: the regression test fails on the parent tree for the reported reason and passes on the fix tree.

| Status | Count |
|---|---:|
| Selected cases | 20 |
| Aider | 10 |
| OpenCode | 10 |
| Fix merged (commit ancestor of default branch) | 20 |
| Dedicated/updated regression test | 20 |
| Independent replay executed | 20/20 |
| Strict Grade A | 20 |
| Partial replay (not strict A) | 0 |

The first batch (`grade_a_expansion2.*`) remains strict Grade A, but most of its fixes are pull requests that were not merged into the default branch. This batch is the complement: a corpus in which the fix itself is part of the released history.

### Merge standard used here

A fix counts as official when `git merge-base --is-ancestor <fix> origin/<default>` succeeds. This is a stronger and more stable test than a pull request's merge state: it accepts direct pushes and squash merges, and it cannot be changed by editing a pull request after the fact. Verification was run on 2026-12-09 against Aider `main` at `5dc9490bb3` and OpenCode `dev` at `3bb9ae356f`.

## 1. Method

### Aider

1. Walk merged commits on `main` between February 2024 and June 2025 and keep those that touch the failure and recovery paths.
2. Prefer commits that add or update a regression test on the faulty path; discard commits whose test passes on the parent tree.
3. Read the source diff and the test diff, then replay the test on the parent tree and on the fix tree.

### OpenCode

1. Walk merged commits on `dev` between April and August 2026 and keep those that touch session recovery, compaction, cancellation, resume, or read recovery.
2. Where a fix also adds a new source module, restrict the replay to existing test files that the fix updates, so a missing module cannot be mistaken for the reported failure.
3. Replay each selected test on the parent tree and on the fix tree with Bun 1.4.5.

### Replay rule

The test from the fix is copied onto the parent tree. The same command is run on the parent and on the fix tree. A case counts as reproduced only when the parent run fails for the reported reason and the fix run passes. A base failure caused only by a missing module or a missing API is not accepted.

## 2. Selected cases

| # | Case | Harness | Problem | Boundary / property | Fix commit | Fix state |
|---:|---|---|---|---|---|---|
| 1 | `AIDER-a9fe4532c` | Aider | Files listed in .aiderignore are still added to the chat | Ignore policy versus explicit file selection; scope of an ignore rule. | `a9fe4532c7` | **merged** |
| 2 | `AIDER-c1e55614` | Aider | /undo refuses a commit because the Git author name changed | Commit provenance versus durable commit identity; ownership check. | `c1e55614f7` | **merged** |
| 3 | `AIDER-a57d9e55` | Aider | Aider crashes when it cannot create the Git home directory | Environment failure versus startup recovery; fail-safe behaviour. | `a57d9e55d6` | **merged** |
| 4 | `AIDER-1a5a6186` | Aider | Aider crashes when the git command is unavailable | Missing external tool versus startup diagnostics; availability. | `1a5a618608` | **merged** |
| 5 | `AIDER-e8e1bd55` | Aider | A new file in the same folder is parsed as an edit to its sibling | Create versus edit; file identity inside one folder. | `e8e1bd556f` | **merged** |
| 6 | `AIDER-c71a92ac` | Aider | A new file with empty original content is retried against another file | Empty original content versus failed replacement; create versus edit. | `c71a92ac84` | **merged** |
| 7 | `AIDER-5c92491b` | Aider | A Git path that is not valid UTF-8 crashes the startup sanity check | Persisted repository state versus startup diagnostics; text encoding. | `5c92491bc0` | **merged** |
| 8 | `AIDER-bc1272f0` | Aider | A file passed with --file is added even when Git ignores it | Explicit command-line selection versus ignore policy. | `bc1272f029` | **merged** |
| 9 | `AIDER-bfaad12c` | Aider | Diffs from a non-UTF-8 repository cannot be encoded for the model | Repository encoding versus model transport; text fidelity. | `bfaad12cac` | **merged** |
| 10 | `AIDER-66e9c383` | Aider | A fenced filename is matched to a truncated name instead of the known path | A name written in the model output versus the set of files in the chat; identity. | `66e9c3834a` | **merged** |
| 11 | `OPENCODE-c29392d085` | OpenCode | Interrupted shell output is dropped from the tool result | Cancellation versus durable tool result; integrity of partial output. | `c29392d085` | **merged** |
| 12 | `OPENCODE-ca28dd02ec` | OpenCode | Compaction summarises the recent tail instead of keeping it verbatim | Compaction boundary versus retained recent turns; integrity. | `ca28dd02ec` | **merged** |
| 13 | `OPENCODE-e76cf967e6` | OpenCode | A cancelled assistant message is never finalised | Cancellation versus durable message state; liveness. | `e76cf967e6` | **merged** |
| 14 | `OPENCODE-748fcb7ebd` | OpenCode | Cleanup-marked interrupted tools keep the run loop alive | Cancellation cleanup versus loop continuation; liveness. | `748fcb7ebd` | **merged** |
| 15 | `OPENCODE-5970c12d90` | OpenCode | Resuming an interactive run does not replay session history | Resume or reconnect versus visible transcript; fidelity. | `5970c12d90` | **merged** |
| 16 | `OPENCODE-42a3cf9645` | OpenCode | A new prompt is admitted on top of an uncommitted revert | Staged revert versus prompt admission; atomicity. | `42a3cf9645` | **merged** |
| 17 | `OPENCODE-a2dcf2dff0` | OpenCode | Recovered shell outcomes do not wake the owning session | Restart recovery versus session wake; liveness. | `a2dcf2dff0` | **merged** |
| 18 | `OPENCODE-d484f070d1` | OpenCode | Read fails on a file name that uses a non-breaking space | Written path versus filesystem identity; fail-safe resolution. | `d484f070d1` | **merged** |
| 19 | `OPENCODE-820c984d47` | OpenCode | A provider context-overflow error is not recovered by compaction | Provider failure versus recovery; integrity and atomicity. | `820c984d47` | **merged** |
| 20 | `OPENCODE-49593c1ec4` | OpenCode | Interrupted assistant steps are left unsettled | Stream interruption versus durable step state; integrity. | `49593c1ec4` | **merged** |

## 3. Case dossiers

### Aider

#### 1. `AIDER-a9fe4532c` — Files listed in .aiderignore are still added to the chat

- **Symptom:** Aider adds a file that matches `.aiderignore` when the file is named on the command line or added with `/add`.
- **Upstream:** [Issue #479](https://github.com/Aider-AI/aider/issues/479)
- **Trigger:** Create `.aiderignore` with `secret.txt`, then start `aider secret.txt`, or run `/add secret.txt` inside a session.
- **Mechanism:** The coder adds initial filenames to `abs_fnames` before it constructs `GitRepo`, so the ignore filter never sees them; `/add` also expands paths without consulting the filter.
- **Boundary / property:** Ignore policy versus explicit file selection; scope of an ignore rule. A file covered by `.aiderignore` must not enter the chat, whether it is passed at startup or added later.
- **Fix / tests:** Construct the repository first and pass the initial filenames through `filter_ignored_files`; make `/add` skip any path that the same filter rejects. The repository search also tolerates a missing path instead of raising. The fix adds `tests/test_coder.py::TestCoder::test_skip_aiderignored_files` and `tests/test_commands.py::TestCommands::test_cmd_add_aiderignored_file`. Both fail on the parent tree and pass on the fix tree.
- **Reproduction:** The regression test is copied onto the parent tree and run there, then run on the fix tree. Base fails for the reported reason; fix passes.
- **Control:** Ordinary files that do not match `.aiderignore` are still added; the filter only rejects matching paths.
- **Grade / duplicate:** Replayed on the parent tree (base FAIL) and the fix tree (fix PASS); the fix is an ancestor of `main`. Merge state: merged (ancestor of the default branch (git merge-base --is-ancestor)). Distinct from the second expansion's ignore and history cases: the defect is the ordering of repository construction versus file admission.

#### 2. `AIDER-c1e55614` — /undo refuses a commit because the Git author name changed

- **Symptom:** `/undo` reports that the last commit was not made by Aider even though its hash is the commit Aider recorded for the session.
- **Upstream:** [Issue #698](https://github.com/Aider-AI/aider/issues/698)
- **Trigger:** Set a Git author name that does not end in ` (aider)`, let Aider make a commit, then run `/undo`.
- **Mechanism:** `cmd_undo` requires both the recorded commit hash and an author name ending in ` (aider)`; the name suffix is not a durable record of authorship.
- **Boundary / property:** Commit provenance versus durable commit identity; ownership check. Undo must accept the exact commit Aider recorded for this chat, regardless of how Git renders the author name.
- **Fix / tests:** Drop the author-name test and decide ownership from `last_aider_commit_hash` alone. The fix updates `aider/tests/test_commands.py::TestCommands::test_cmd_undo_with_dirty_files_not_in_last_commit`. It fails on the parent tree with the refusal message and passes on the fix tree.
- **Reproduction:** The regression test is copied onto the parent tree and run there, then run on the fix tree. Base fails for the reported reason; fix passes.
- **Control:** A commit that this chat did not record is still refused; only the name-based part of the check is removed.
- **Grade / duplicate:** Replayed on the parent tree (base FAIL) and the fix tree (fix PASS); the fix is an ancestor of `main`. Merge state: merged (ancestor of the default branch (git merge-base --is-ancestor)). Distinct from `AIDER-882` (added-file undo) and the second expansion's undo cases: here the commit is undoable but the identity test rejects it.

#### 3. `AIDER-a57d9e55` — Aider crashes when it cannot create the Git home directory

- **Symptom:** Starting Aider with a new project name raises an uncaught `OSError` when the home or project directory cannot be created.
- **Upstream:** None: the fix landed as a direct commit with no linked issue or pull request.
- **Trigger:** Make the target directory unwritable, or mock `Path.mkdir` to raise `OSError: Permission denied`, then choose a new project name at startup.
- **Mechanism:** `setup_git_home` calls `mkdir` and `chdir` without handling `OSError` on either the existing-project path or the new-project path.
- **Boundary / property:** Environment failure versus startup recovery; fail-safe behaviour. A directory that cannot be created must produce a reported error and a controlled exit, not a traceback.
- **Fix / tests:** Wrap both directory-creation paths in `try/except OSError`, report `Error creating directory: ...`, and return `None` so startup can stop cleanly. The fix adds `tests/basic/test_main.py::TestMain::test_setup_git_home_directory_creation_error`. The mock raises `OSError: Permission denied`; the test fails on the parent tree and passes on the fix tree.
- **Reproduction:** The regression test is copied onto the parent tree and run there, then run on the fix tree. Base fails for the reported reason; fix passes.
- **Control:** A writable directory still becomes the working directory and is returned as before.
- **Grade / duplicate:** Replayed on the parent tree (base FAIL) and the fix tree (fix PASS); the fix is an ancestor of `main`. Merge state: merged (ancestor of the default branch (git merge-base --is-ancestor)). Distinct from `AIDER-1a5a6186` (missing `git` binary): this case is a filesystem permission failure while creating the home directory.

#### 4. `AIDER-1a5a6186` — Aider crashes when the git command is unavailable

- **Symptom:** When `git` is missing from `PATH`, `git.Repo.init` raises `GitCommandNotFound` and Aider exits with a traceback instead of reporting that it cannot create a repository.
- **Upstream:** [Issue #1261](https://github.com/Aider-AI/aider/issues/1261)
- **Trigger:** Remove `git` from `PATH` and start Aider in a directory that is not already a repository.
- **Mechanism:** `make_new_repo` catches only `gitdb.exc.ODBError`; `git.exc.GitCommandNotFound` is a different exception class and escapes.
- **Boundary / property:** Missing external tool versus startup diagnostics; availability. A missing `git` binary must be reported as a normal startup error, without an uncaught exception.
- **Fix / tests:** Catch `(gitdb.exc.ODBError, git.exc.GitCommandNotFound)` in `make_new_repo` and report `Unable to create git repo`. The fix adds `tests/basic/test_main.py::TestMain::test_main_exit_with_git_command_not_found`. It fails on the parent tree and passes on the fix tree.
- **Reproduction:** The regression test is copied onto the parent tree and run there, then run on the fix tree. Base fails for the reported reason; fix passes.
- **Control:** A repository that can be created still starts normally; only the missing-binary path changes.
- **Grade / duplicate:** Replayed on the parent tree (base FAIL) and the fix tree (fix PASS); the fix is an ancestor of `main`. Merge state: merged (ancestor of the default branch (git merge-base --is-ancestor)). Distinct from `AIDER-a57d9e55` (directory permission): this case is the absence of the Git executable.

#### 5. `AIDER-e8e1bd55` — A new file in the same folder is parsed as an edit to its sibling

- **Symptom:** A SEARCH/REPLACE block that creates a new file next to an existing file is applied to the existing file instead; the new file is never created.
- **Upstream:** [Issue #1222](https://github.com/Aider-AI/aider/issues/1222)
- **Trigger:** Put `path/to/a/file1.txt` in the chat and emit a new-file block for `path/to/a/file2.txt` whose SEARCH section is empty and followed by the divider.
- **Mechanism:** `find_original_update_blocks` always passes `valid_fnames` to `find_filename`, so the fuzzy matcher prefers the existing sibling over the new name.
- **Boundary / property:** Create versus edit; file identity inside one folder. A block with an empty SEARCH section is a file creation and must not be redirected to an existing file.
- **Fix / tests:** If the line after the SEARCH marker is the divider, call `find_filename` without `valid_fnames`, marking the block as a new file. The fix adds `tests/basic/test_editblock.py::TestUtils::test_new_file_created_in_same_folder`. It fails on the parent tree with the sibling file in the parsed block and passes on the fix tree.
- **Reproduction:** The regression test is copied onto the parent tree and run there, then run on the fix tree. Base fails for the reported reason; fix passes.
- **Control:** Ordinary edit blocks still resolve to the existing file named in the block.
- **Grade / duplicate:** Replayed on the parent tree (base FAIL) and the fix tree (fix PASS); the fix is an ancestor of `main`. Merge state: merged (ancestor of the default branch (git merge-base --is-ancestor)). Related to `AIDER-c71a92ac` but distinct: here the wrong sibling is chosen; there the new file is abandoned because its original content is empty.

#### 6. `AIDER-c71a92ac` — A new file with empty original content is retried against another file

- **Symptom:** A request to create a new file fails and the edit is retried against an unrelated file already in the chat.
- **Upstream:** [Issue #2258](https://github.com/Aider-AI/aider/issues/2258)
- **Trigger:** Keep another file in the chat and ask Aider to create a new file using an empty SEARCH section.
- **Mechanism:** `if not new_content:` treats an empty result as a failed replacement even when the block is a legitimate new file whose original content is empty.
- **Boundary / property:** Empty original content versus failed replacement; create versus edit. A new-file block must succeed when its original content is empty and another file happens to be in the chat.
- **Fix / tests:** Only enter the fallback loop when `original.strip()` is non-empty, so a new file with empty original content is written directly. The fix adds `tests/basic/test_editblock.py::TestUtils::test_create_new_file_with_other_file_in_chat`. It fails on the parent tree and passes on the fix tree.
- **Reproduction:** The regression test is copied onto the parent tree and run there, then run on the fix tree. Base fails for the reported reason; fix passes.
- **Control:** A genuine failed replacement still tries the other files in the chat.
- **Grade / duplicate:** Replayed on the parent tree (base FAIL) and the fix tree (fix PASS); the fix is an ancestor of `main`. Merge state: merged (ancestor of the default branch (git merge-base --is-ancestor)). Related to `AIDER-e8e1bd55` but distinct: the failure is the empty-original guard, not filename resolution.

#### 7. `AIDER-5c92491b` — A Git path that is not valid UTF-8 crashes the startup sanity check

- **Symptom:** A repository whose paths cannot be decoded raises `UnicodeDecodeError`; Aider prints the raw codec error instead of a clear repository message.
- **Upstream:** [Issue #1802](https://github.com/Aider-AI/aider/issues/1802)
- **Trigger:** Create a repository path containing a byte sequence that is not valid UTF-8, then run the repository sanity check.
- **Mechanism:** `sanity_check_repo` catches `ANY_GIT_ERROR` but not `UnicodeDecodeError`, which is raised while GitPython decodes paths.
- **Boundary / property:** Persisted repository state versus startup diagnostics; text encoding. An undecodable path must be reported with the expected filesystem encoding and must not surface as an internal traceback.
- **Fix / tests:** Catch `UnicodeDecodeError` separately and report the expected encoding plus the internal error. The fix adds `tests/basic/test_sanity_check_repo.py::test_sanity_check_repo_with_corrupt_index`. It expects the clear message, fails on the parent tree, and passes on the fix tree.
- **Reproduction:** The regression test is copied onto the parent tree and run there, then run on the fix tree. Base fails for the reported reason; fix passes.
- **Control:** A valid repository still passes the sanity check; other Git errors keep their existing handling.
- **Grade / duplicate:** Replayed on the parent tree (base FAIL) and the fix tree (fix PASS); the fix is an ancestor of `main`. Merge state: merged (ancestor of the default branch (git merge-base --is-ancestor)). Distinct from `AIDER-bfaad12c` (diff encoding): this case is the sanity check on repository paths, not diff transport.

#### 8. `AIDER-bc1272f0` — A file passed with --file is added even when Git ignores it

- **Symptom:** `aider --file not_in_git.txt` adds the file to the chat although `.gitignore` excludes it.
- **Upstream:** [Issue #4014](https://github.com/Aider-AI/aider/issues/4014)
- **Trigger:** Initialise a repository, add `not_in_git.txt` to `.gitignore`, and start Aider with `--file not_in_git.txt`.
- **Mechanism:** The gitignore branch prints a warning but does not skip the file, so the loop still adds it to `abs_fnames`.
- **Boundary / property:** Explicit command-line selection versus ignore policy. A file that Git ignores must not be admitted merely because it was named on the command line.
- **Fix / tests:** Add `continue` after the gitignore warning so the file is not added. The fix adds `tests/basic/test_main.py::TestMain::test_argv_file_respects_git`. It fails on the parent tree (`not_in_git.txt` is in `abs_fnames`) and passes on the fix tree.
- **Reproduction:** The regression test is copied onto the parent tree and run there, then run on the fix tree. Base fails for the reported reason; fix passes.
- **Control:** A tracked file still loads through `--file`, and `--no-gitignore` still opts out of the filter.
- **Grade / duplicate:** Replayed on the parent tree (base FAIL) and the fix tree (fix PASS); the fix is an ancestor of `main`. Merge state: merged (ancestor of the default branch (git merge-base --is-ancestor)). Distinct from `AIDER-a9fe4532c` (`.aiderignore` and ordering): this case is the missing `continue` in the Git-ignore branch.

#### 9. `AIDER-bfaad12c` — Diffs from a non-UTF-8 repository cannot be encoded for the model

- **Symptom:** `repo.get_diffs()` returns text containing surrogates; encoding it as UTF-8 raises `UnicodeEncodeError`.
- **Upstream:** [PR #4150](https://github.com/Aider-AI/aider/pull/4150)
- **Trigger:** Create a repository with a file name or contents in a single-byte encoding such as latin-1, then request diffs.
- **Mechanism:** `git diff` is decoded by GitPython with the default text decoding rather than the repository's `io.encoding`, which leaves surrogate escapes in the string.
- **Boundary / property:** Repository encoding versus model transport; text fidelity. Every diff Aider sends to the model must be encodable as UTF-8, whatever encoding the repository uses.
- **Fix / tests:** Request bytes with `stdout_as_string=False` and decode with `self.io.encoding, "replace"` in all three diff paths. The fix adds `tests/basic/test_repo.py::TestRepo::test_diffs_with_single_byte_encoding`. The parent tree raises `UnicodeEncodeError`; the fix tree passes.
- **Reproduction:** The regression test is copied onto the parent tree and run there, then run on the fix tree. Base fails for the reported reason; fix passes.
- **Control:** UTF-8 repositories produce the same diffs as before; only the decode step changes.
- **Grade / duplicate:** Replayed on the parent tree (base FAIL) and the fix tree (fix PASS); the fix is an ancestor of `main`. Merge state: merged (ancestor of the default branch (git merge-base --is-ancestor)). Distinct from `AIDER-5c92491b` (path decoding during sanity check): this case is diff contents on the model path.

#### 10. `AIDER-66e9c383` — A fenced filename is matched to a truncated name instead of the known path

- **Symptom:** `find_filename` returns `file3.py` when the only known file is `dir/file3.py`, so the edit block targets a path that does not exist.
- **Upstream:** [Issue #1159](https://github.com/Aider-AI/aider/issues/1159)
- **Trigger:** Pass a fence containing `file3.py` while `valid_fnames` contains `dir/file3.py`.
- **Mechanism:** The function returns a single candidate immediately, before exact and fuzzy matching, and its fuzzy cutoff is low enough to accept a partial name.
- **Boundary / property:** A name written in the model output versus the set of files in the chat; identity. When a known file matches the written name, `find_filename` must return that known path.
- **Fix / tests:** Remove the single-candidate fast path, raise the fuzzy cutoff to 0.8, and only fall back to the first candidate after matching. The fix updates `tests/basic/test_editblock.py::TestUtils::test_find_filename`. The parent tree returns `file3.py`; the fix tree returns `dir/file3.py`.
- **Reproduction:** The regression test is copied onto the parent tree and run there, then run on the fix tree. Base fails for the reported reason; fix passes.
- **Control:** Exact names and unambiguous fuzzy matches still resolve; an unknown name does not invent a path.
- **Grade / duplicate:** Replayed on the parent tree (base FAIL) and the fix tree (fix PASS); the fix is an ancestor of `main`. Merge state: merged (ancestor of the default branch (git merge-base --is-ancestor)). Related to `AIDER-e8e1bd55` and `AIDER-c71a92ac` but distinct: here the name itself is resolved to the wrong known file.

### OpenCode

#### 11. `OPENCODE-c29392d085` — Interrupted shell output is dropped from the tool result

- **Symptom:** When a bash tool is aborted, the model receives only `Tool execution aborted`; the output produced before the abort is lost.
- **Upstream:** [PR #21598](https://github.com/anomalyco/opencode/pull/21598)
- **Trigger:** Start a long-running shell command, cancel the turn while it runs, and inspect the tool part that `toModelMessages` sends back.
- **Mechanism:** Cleanup marks every unfinished tool as an error with no output, and `toModelMessages` maps every error part to `output-error`.
- **Boundary / property:** Cancellation versus durable tool result; integrity of partial output. Output produced before an abort must remain available to the model, while the turn still reports that it was interrupted.
- **Fix / tests:** Mark interrupted tools in metadata, keep `metadata.output`, and emit `output-available` when the interrupted output is a string. The fix adds `session.message-v2.toModelMessage > forwards partial bash output for aborted tool calls` and updates the processor cleanup test. Both fail on the parent tree and pass on the fix tree.
- **Reproduction:** The regression test is copied onto the parent tree and run there, then run on the fix tree. Base fails for the reported reason; fix passes.
- **Control:** An interrupted tool with no captured output still reports an error rather than a fabricated result.
- **Grade / duplicate:** Replayed on the parent tree (base FAIL) and the fix tree (fix PASS); the fix is an ancestor of `dev`. Merge state: merged (ancestor of the default branch (git merge-base --is-ancestor)). Distinct from the second expansion's interrupt cases: here the property is preservation of partial output, not message finalization.

#### 12. `OPENCODE-ca28dd02ec` — Compaction summarises the recent tail instead of keeping it verbatim

- **Symptom:** After compaction, the most recent turns are missing or paraphrased; repeated compactions lose more of the tail.
- **Upstream:** [PR #27145](https://github.com/anomalyco/opencode/pull/27145)
- **Trigger:** Run compaction with `tail_turns` and `preserve_recent_tokens`, then inspect the messages kept after the summary and the input given to the summariser.
- **Mechanism:** The tail was serialised into the summary prompt rather than retained, and `filterCompacted` had no stable message ID at which to cut.
- **Boundary / property:** Compaction boundary versus retained recent turns; integrity. The configured recent turns must survive compaction verbatim and must not be folded into the summary.
- **Fix / tests:** Record a `tail_start_id` message ID, keep the tail verbatim, filter from that ID, and stop serialising the tail into the summary prompt. The fix adds or updates nine tests across `session/compaction.test.ts` and `session/messages-pagination.test.ts`, including `persists tail_start_id for retained recent turns` and `MessageV2.filterCompacted > retains original tail...`. All fail on the parent tree and pass on the fix tree.
- **Reproduction:** The regression test is copied onto the parent tree and run there, then run on the fix tree. Base fails for the reported reason; fix passes.
- **Control:** With `tail_turns` set to zero, no tail is retained; the head is still summarised as before.
- **Grade / duplicate:** Replayed on the parent tree (base FAIL) and the fix tree (fix PASS); the fix is an ancestor of `dev`. Merge state: merged (ancestor of the default branch (git merge-base --is-ancestor)). Distinct from the second expansion's compaction cases: this case is the tail boundary and its durable ID.

#### 13. `OPENCODE-e76cf967e6` — A cancelled assistant message is never finalised

- **Symptom:** If cancellation arrives while the processor is being created, the assistant message keeps no completion time and no error, so later readers see an unfinished turn.
- **Upstream:** [PR #27254](https://github.com/anomalyco/opencode/pull/27254)
- **Trigger:** Cancel a prompt while `SessionProcessor.create` is blocked.
- **Mechanism:** Finalization is attached to the processing effect but not to `processor.create`, so an interrupt during creation bypasses it.
- **Boundary / property:** Cancellation versus durable message state; liveness. Every assistant message that was started must be completed or marked failed before the turn ends.
- **Fix / tests:** Wrap `processor.create` and the turn effect with `Effect.onInterrupt(finalizeInterruptedAssistant)`, which sets an abort error and a completion time. The fix adds `finalizes assistant when cancelled before processor creation completes` to `session/prompt.test.ts`. It fails on the parent tree (`toBeNumber` on the missing completion time) and passes on the fix tree.
- **Reproduction:** The regression test is copied onto the parent tree and run there, then run on the fix tree. Base fails for the reported reason; fix passes.
- **Control:** A normal turn still completes once and records its own completion time.
- **Grade / duplicate:** Replayed on the parent tree (base FAIL) and the fix tree (fix PASS); the fix is an ancestor of `dev`. Merge state: merged (ancestor of the default branch (git merge-base --is-ancestor)). Related to `OPENCODE-49593c1ec4` (settling streamed steps) and `OPENCODE-748fcb7ebd` (orphaned tools), but distinct: this case is the pre-creation cancellation window.

#### 14. `OPENCODE-748fcb7ebd` — Cleanup-marked interrupted tools keep the run loop alive

- **Symptom:** After an abort, the session issues another model request even though the last assistant message contains only tools that cleanup already marked as interrupted.
- **Upstream:** [PR #26178](https://github.com/anomalyco/opencode/pull/26178)
- **Trigger:** Interrupt a tool call and let the run loop evaluate whether the last assistant message has pending tool calls.
- **Mechanism:** `hasToolCalls` counts every non-provider tool part, including error parts that cleanup marked with `metadata.interrupted`.
- **Boundary / property:** Cancellation cleanup versus loop continuation; liveness. An interrupted orphan tool must not be treated as work that still needs a model response.
- **Fix / tests:** Exclude parts whose state is `error` and whose metadata marks them interrupted; log the orphan on exit. The fix adds `loop exits without an LLM request for interrupted orphan tool calls` to `session/prompt.test.ts`. It fails on the parent tree and passes on the fix tree.
- **Reproduction:** The regression test is copied onto the parent tree and run there, then run on the fix tree. Base fails for the reported reason; fix passes.
- **Control:** A genuinely pending tool still keeps the loop running so its result can be sent back.
- **Grade / duplicate:** Replayed on the parent tree (base FAIL) and the fix tree (fix PASS); the fix is an ancestor of `dev`. Merge state: merged (ancestor of the default branch (git merge-base --is-ancestor)). Related to `OPENCODE-c29392d085` and `OPENCODE-e76cf967e6`, but distinct: this case is the loop predicate, not output preservation or finalization.

#### 15. `OPENCODE-5970c12d90` — Resuming an interactive run does not replay session history

- **Symptom:** When a CLI run reconnects to an existing session, the scrollback starts empty; earlier messages and events buffered during bootstrap never appear.
- **Upstream:** [PR #26880](https://github.com/anomalyco/opencode/pull/26880)
- **Trigger:** Start an interactive run against a session that already has history, or reconnect while events are arriving before the tab is known.
- **Mechanism:** Bootstrap fetched only a small subagent window and did not replay persisted messages or buffer live events until the tab was known.
- **Boundary / property:** Resume or reconnect versus visible transcript; fidelity. A resumed session must show the persisted history and must apply every event that arrived during bootstrap exactly once.
- **Fix / tests:** Add `session-replay.ts` to fetch and reduce persisted history, buffer live events during bootstrap, and apply them once the tab is known; the replay limit is configurable. The fix adds eight `run stream transport` cases, including `replays persisted main-session history during bootstrap when enabled` and `replays child events buffered during bootstrap once the tab is known`. All fail on the parent tree and pass on the fix tree.
- **Reproduction:** The regression test is copied onto the parent tree and run there, then run on the fix tree. Base fails for the reported reason; fix passes.
- **Control:** A fresh session with no history still starts empty; replay is limited to the configured number of messages.
- **Grade / duplicate:** Replayed on the parent tree (base FAIL) and the fix tree (fix PASS); the fix is an ancestor of `dev`. The new module test was excluded from the replay. Merge state: merged (ancestor of the default branch (git merge-base --is-ancestor)). Distinct from the second expansion's resume and fork cases: this case is CLI transcript replay after reconnect.

#### 16. `OPENCODE-42a3cf9645` — A new prompt is admitted on top of an uncommitted revert

- **Symptom:** After a revert is staged, sending a new prompt starts from the old post-boundary history instead of the reverted boundary.
- **Upstream:** [PR #34338](https://github.com/anomalyco/opencode/pull/34338)
- **Trigger:** Stage a revert, then call `SessionV2.prompt` without committing the revert.
- **Mechanism:** `prompt` fetches the session but ignores `session.revert`, so the staged boundary is not applied before the prompt is resolved.
- **Boundary / property:** Staged revert versus prompt admission; atomicity. A staged revert must be committed before new input is admitted, or the prompt must be refused.
- **Fix / tests:** If `session.revert` is present, call `SessionRevert.commit(session)` before resolving the prompt. The fix adds `SessionV2.prompt > commits a staged revert before admitting a new prompt`. It fails on the parent tree and passes on the fix tree.
- **Reproduction:** The regression test is copied onto the parent tree and run there, then run on the fix tree. Base fails for the reported reason; fix passes.
- **Control:** A prompt with no staged revert still resolves against the current session.
- **Grade / duplicate:** Replayed on the parent tree (base FAIL) and the fix tree (fix PASS); the fix is an ancestor of `dev`. Merge state: merged (ancestor of the default branch (git merge-base --is-ancestor)). Distinct from the second expansion's staged-revert cases: this case is the commit-before-admission rule in the v2 core.

#### 17. `OPENCODE-a2dcf2dff0` — Recovered shell outcomes do not wake the owning session

- **Symptom:** After a restart, a completed or failed background shell is recorded but the session stays idle, so the model never sees the result.
- **Upstream:** [PR #45781](https://github.com/anomalyco/opencode/pull/45781)
- **Trigger:** Persist a shell outcome before its completion notification, restart, and run the suspended-session recovery.
- **Mechanism:** `recoverShell` always passed `resume: false`, and child claims were released before the suspended set was computed.
- **Boundary / property:** Restart recovery versus session wake; liveness. A recovered shell outcome must wake the owning session exactly once, and must not bypass a claimed owner's restart budget.
- **Fix / tests:** Include child sessions in the suspended set, release claims after that set is built, admit shell outcomes before subagents, and pass `resume: false` only when the session is suspended. The fix adds three cases to `packages/core/test/session-execution.test.ts`, including `wakes the owner for a silent shell failure persisted before its completion notification`. They fail on the parent tree and pass on the fix tree.
- **Reproduction:** The regression test is copied onto the parent tree and run there, then run on the fix tree. Base fails for the reported reason; fix passes.
- **Control:** A session that is still active is not resumed twice; a claimed owner keeps its restart budget.
- **Grade / duplicate:** Replayed on the parent tree (base FAIL) and the fix tree (fix PASS); the fix is an ancestor of `dev`. Merge state: merged (ancestor of the default branch (git merge-base --is-ancestor)). Distinct from the second expansion's wake/resume case: here the object is a recovered shell outcome and the ordering of claim release.

#### 18. `OPENCODE-d484f070d1` — Read fails on a file name that uses a non-breaking space

- **Symptom:** Reading `foo bar.txt` fails when the real name contains a non-breaking space; the tool reports the file as missing.
- **Upstream:** [PR #45807](https://github.com/anomalyco/opencode/pull/45807)
- **Trigger:** Create a file whose name differs from the requested name only by U+00A0 versus a normal space, then call `read`.
- **Mechanism:** The read tool resolves the literal path and only handles `NotFound` by reporting a missing file.
- **Boundary / property:** Written path versus filesystem identity; fail-safe resolution. A unique sibling that differs only in non-breaking spaces may be recovered; an ambiguous match or a directory must not be.
- **Fix / tests:** On `NotFound`, try an alternate path with non-breaking spaces normalised, resolve and authorise it, and return the actual path; reject ambiguous and directory matches. The fix adds `recovers a unique file whose non-breaking spaces differ`, `does not recover ambiguous files`, and `does not recover a directory` to `packages/core/test/tool-read.test.ts`. The first fails on the parent tree; all three pass on the fix tree.
- **Reproduction:** The regression test is copied onto the parent tree and run there, then run on the fix tree. Base fails for the reported reason; fix passes.
- **Control:** Ambiguous matches and directories are still reported as missing; no arbitrary file is opened.
- **Grade / duplicate:** Replayed on the parent tree (base FAIL) and the fix tree (fix PASS); the fix is an ancestor of `dev`. Merge state: merged (ancestor of the default branch (git merge-base --is-ancestor)). Distinct from all earlier read and path cases: this case is Unicode normalisation in the read tool.

#### 19. `OPENCODE-820c984d47` — A provider context-overflow error is not recovered by compaction

- **Symptom:** When the provider rejects a request because the context is too long, the turn fails instead of compacting once and retrying.
- **Upstream:** [PR #31005](https://github.com/anomalyco/opencode/pull/31005)
- **Trigger:** Configure a small context window and run a prompt that exceeds it so the provider returns a context-overflow error.
- **Mechanism:** The v2 runner had no overflow classification and no `compactAfterOverflow` path; provider errors were surfaced as ordinary failures.
- **Boundary / property:** Provider failure versus recovery; integrity and atomicity. A context overflow may trigger one compaction and one retry; a second overflow must be reported, and a failed summary must preserve the original error.
- **Fix / tests:** Add provider-error classification, `compactAfterOverflow`, and a turn transition that rebuilds once after compaction; publish the original overflow when recovery fails. The fix adds five `SessionRunnerLLM` cases, including `forces one compaction and retries after provider context overflow` and `persists a second context overflow after one recovery`. The parent tree fails five tests plus one error; the fix tree passes 90 tests.
- **Reproduction:** The regression test is copied onto the parent tree and run there, then run on the fix tree. Base fails for the reported reason; fix passes.
- **Control:** Non-overflow provider errors are still reported without compaction; an interrupted recovery does not publish a summary.
- **Grade / duplicate:** Replayed on the parent tree (base FAIL) and the fix tree (fix PASS); the fix is an ancestor of `dev`. Merge state: merged (ancestor of the default branch (git merge-base --is-ancestor)). Distinct from the second expansion's overflow and compaction cases: this case is provider-error classification and one-shot recovery.

#### 20. `OPENCODE-49593c1ec4` — Interrupted assistant steps are left unsettled

- **Symptom:** When the provider stream is interrupted during partial text, reasoning, or tool input, the step is not closed, so dangling parts remain and no failure event is published.
- **Upstream:** [PR #33266](https://github.com/anomalyco/opencode/pull/33266)
- **Trigger:** Abort the provider stream while a partial text, reasoning, or tool-input delta is in flight.
- **Mechanism:** `llm.ts` published `Step.Failed` directly without closing the active assistant, and the event publisher did not track an active assistant.
- **Boundary / property:** Stream interruption versus durable step state; integrity. An interrupted step must be closed exactly once, with the partial content settled and a failure event recorded.
- **Fix / tests:** Add `failAssistant` to flush and publish `Step.Failed` once, track `assistantActive`, call it on provider error and interruption, and omit empty assistant turns when rebuilding messages. The fix adds three interruption cases and `toLLMMessages > omits empty assistant turns`. The parent tree fails four tests; the fix tree passes 94 tests across the two files.
- **Reproduction:** The regression test is copied onto the parent tree and run there, then run on the fix tree. Base fails for the reported reason; fix passes.
- **Control:** A completed step is closed once and does not receive a second failure event.
- **Grade / duplicate:** Replayed on the parent tree (base FAIL) and the fix tree (fix PASS); the fix is an ancestor of `dev`. Merge state: merged (ancestor of the default branch (git merge-base --is-ancestor)). Related to `OPENCODE-e76cf967e6`, but distinct: this case settles steps already in the stream, not the pre-creation cancellation window.

## 4. Duplicate resolution

The three Aider edit-block cases share a code area but fail for different reasons: `AIDER-e8e1bd55` resolves a new file to an existing sibling, `AIDER-c71a92ac` abandons a new file because its original content is empty, and `AIDER-66e9c383` resolves a written name to a truncated known path. The two Aider ignore cases differ in the same way: `AIDER-a9fe4532c` is an ordering defect in file admission, while `AIDER-bc1272f0` is a missing `continue` in the Git-ignore branch.

The OpenCode interrupt cases form a family but are independent: `OPENCODE-c29392d085` preserves partial output, `OPENCODE-e76cf967e6` finalises a message cancelled before processor creation, `OPENCODE-748fcb7ebd` stops the run loop on an orphaned interrupted tool, and `OPENCODE-49593c1ec4` settles steps interrupted inside the stream. Each fix commit is separate and each test fails for its own reason.

No case in this batch repeats a URL, fix commit, or test from the earlier corpora.

## 5. Candidates rejected during screening

| Candidate | Reason |
|---|---|
| Aider `6d5827643` | 2023 tree needs `openai.api_base` and cannot run under the modern virtual environment. |
| Aider `09809853`, `783cdb77`, `8769f316` | No behavioural change on the base tree; test-only or API-mismatch failures. |
| Aider `ba9fdaa7` | The fix-tree test fails on Windows because `cmd_drop` does not remove the file. |
| Aider `65d224fb` | The parent tree already passes the test. |
| Aider `c4b9f14b` | Reproduced, but it is a second square-bracket case and was kept as an alternate rather than a second slot. |
| OpenCode `6359d00fb4` | The test depends on timing and did not reproduce reliably under Bun on Windows. |
| OpenCode `48db7cf07a` | The fix tree still fails 38 tests at the same tree; not a clean base/fix pair. |
| OpenCode `3199383eef` | Base and fix runs fail the same two tests; the behaviour is not isolated. |
| OpenCode `ee708040f6` | The test imports a module added by the fix; not a behavioural replay. |
| OpenCode `c7dee9c609` | Requires an MCP SDK patch and lockfile changes; setup, not the bug. |

## 6. Limits

- **One run per case.** Each case was run once on Windows 11. Every case failed on the parent and passed on the fix; a flaky bug would need repeated runs to detect.
- **Aider runtime.** Aider ran on Python 3.14.10 in a virtual environment; the pinned `tree-sitter-languages` package has no build for 3.14, so a small local stand-in supplied its two functions. None of the selected tests use that parser.
- **OpenCode runtime.** OpenCode ran on Bun 1.4.5. For older commits, the `@silvia-odwyer/photon-node` patch was removed so dependencies would install; it is unrelated to every test and the tree was restored before testing.
- **Test selection.** Only the named regression tests were run. A pass shows that the fix closes the reported failure; it does not prove the rest of either project is healthy.
- **Merge state.** Merge ancestry was checked on 2026-12-09. A later force-push or history rewrite upstream would change the default-branch tip, so the fix commits and parent commits are recorded here as the stable anchors.

## 7. Sources

- `grade_a_expansion3.json` — links, commits, tests, replay records.
- `grade_a_expansion3_replay.md` — per-case commands and logs.
- `replay_report_cases_en3.json` — plain-language text for the report.
