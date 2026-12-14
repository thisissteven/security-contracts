# Grade-A expansion 2: local replay log

**Started:** 2026-12-04
**Completed:** 2026-12-04
**Companion to:** `grade_a_expansion2.md` / `grade_a_expansion2.json`
**Purpose:** test the 20 A-eligible cases against their pre-fix trees, grade the reproducible ones as strict Grade A, and record any case that does not meet the bar.
**Outcome:** all 20 strict Grade A. `OPENCODE-39736` was re-grounded on the core-side fix PR #62727 after its client-side test failed on base only on API absence.

## 0. Method

For each case:

1. Clone the upstream repository and check out the **recorded fix parent** (or the test-only parent when the fix and test are separate commits).
2. Copy the *test file from the fix branch* onto the pre-fix tree, so the regression itself is controlled and only product code differs.
3. Run only the new/updated regression test; record the result as **base**.
4. Check out the fix branch head and run the same test; record the result as **fixed**.
5. A case is replayed only if base fails for the stated reason and the fixed tree passes. A test that passes on both trees, or fails for an unrelated setup reason, is not counted.

No model API calls and no network calls are made by any replayed test. Fixtures are temporary Git repositories, in-memory stores, or mocked model replies.

### Environment

| Item | Value |
|---|---|
| OS | Windows 11 |
| Git | 2.33.0.windows.2 |
| Python (Aider) | 3.14.10 in a clean venv (`aider 0.86.3.dev53+g5dc9490bb`) |
| Bun (OpenCode) | 1.4.5 (1.3.14 cannot load `psychoscript`) |
| Aider base | `5dc9490bb35f9729ef2c95d00a19ccd30c26339c` |
| Replay workspace | `C:\Users\Steven\replay2` |
| Aider clone | `C:\Users\Steven\replay2\aider` |
| OpenCode clone | `C:\Users\Steven\replay2\opencode` |

The replay workspace was created under `%TEMP%\opencode\replay2` and moved out of `%TEMP%` on 2026-12-08 so Windows storage cleanup cannot delete it. Paths in this log use the moved location; the clones, their branches and HEADs are unchanged by the move.

### Aider environment caveat

Aider at the recorded base requires Python `>=3.10,<3.15`. The machine's default Python 3.9.1 cannot install it, so replay used Python 3.14.10. The pinned `tree-sitter-languages==1.10.2` has no wheel for 3.14, so import of `aider.linter` fails for reasons unrelated to every selected case. For replay only, a local `tree_sitter_languages.py` stub exposing `get_parser()` and `get_language()` (both returning `None`) was placed on `PYTHONPATH`. All selected tests exercise command, parser, repo, or coder logic; none exercises tree-sitter parsing. This stub is a replay aid, not a product change, and is called out as a threat to validity below.

## 1. Aider results

All ten Aider cases reproduce. Each row used the test file from the fix branch on the pre-fix tree, then the same test on the fix branch.

| # | Case | Pre-fix tree | Regression test | Base result | Fix tree | Fixed result | Verdict |
|---:|---|---|---|---|---|---|---|
| 1 | `AIDER-882` | `e7f29c2d` (test commit; fix commits `3ce3799f8d`, `6fdb4f8214` absent) | `tests/basic/test_commands.py::TestCommands::test_cmd_undo_with_newly_committed_file` | **FAIL** — `GitCommandError: git checkout HEAD~1 new_file.txt` → `pathspec 'new_file.txt' did not match any file(s)` | `5dc9490bb3` (HEAD, fixes present) | **PASS** | Replayed |
| 2 | `AIDER-5874` | `5dc9490bb3` + test from `pr5881` | `tests/basic/test_commands.py::TestCommands::test_cmd_undo_returns_model_reply` | **FAIL** — `AssertionError: None != 'I did git reset --hard HEAD~1 ...'` | `pr5881` (`02b8799e97`) | **PASS** | Replayed |
| 3 | `AIDER-5878` | `5dc9490bb3` + test from `pr5892` | `test_cmd_code_without_prompt_preserves_history` (3 formats × empty/whitespace) | **FAIL** — 6 subtests; history replaced by `[{'content': 'Summary'}]` | `pr5892` (`5307a3a0d7`) | **PASS** — 2 tests, 9 subtests | Replayed |
| 4 | `AIDER-5689` | `5dc9490bb3` + test from `pr5689` | `tests/basic/test_coder.py::TestCoder::test_summarization_failure_preserves_history` | **FAIL** — `done_messages == []` | `pr5689` (`98ea8baed0`) | **PASS** | Replayed |
| 5 | `AIDER-6048` | `5dc9490bb3` + test from `pr6048` | `tests/basic/test_utils.py::test_restore_chat_history_preserves_assistant_hash_lines` | **FAIL** — restored assistant content loses `# Summary` and `# Keep this comment` | `pr6048` (`df90ed9db6`) | **PASS** | Replayed |
| 6 | `AIDER-5410` | `5dc9490bb3` + test from `pr5410` | `tests/basic/test_utils.py::test_split_chat_history_keeps_trailing_tool` | **FAIL** — `[] != [{'role': 'tool', ...}]` | `pr5410` (`f95bffe7a4`) | **PASS** | Replayed |
| 7 | `AIDER-6017` | `5dc9490bb3` + test from `pr6017` | `tests/basic/test_repo_detached_diff.py` (8 params) | **FAIL** — 4 failed / 4 passed; detached-HEAD diff still contains intermediate content | `pr6017` (`9c554ac72b`) | **PASS** — 8 passed | Replayed |
| 8 | `AIDER-5845` | `5dc9490bb3` + test from `pr5845` | `tests/basic/test_repo_dirty_paths.py::test_dirty_files_preserve_unicode_paths` | **FAIL** — returned `'"caf\\303\\251.py"'`, `'"\\344\\275\\240\\345\\245\\275.py"'` instead of real paths | `pr5845` (`da9821cb78`) | **PASS** — 2 passed | Replayed |
| 9 | `AIDER-5085` | `3ec8ec5a7d69` + test from `pr5085` | `tests/basic/test_sanity_check_repo.py::test_sanity_check_repo_with_corrupt_git_index` | **FAIL** — `struct.error: unpack requires a buffer of 8 bytes` escapes `sanity_check_repo` | `pr5085` (`a38747a7e7`) | **PASS** | Replayed |
| 10 | `AIDER-5987` | `5dc9490bb3` + test from `pr5987` | `tests/basic/test_repo.py::TestRepo::test_commit_without_git_user_name` | **FAIL** — uncaught `GitCommandError: git config --get user.name` | `pr5987` (`4d5f67f20a`) | **PASS** | Replayed |

**Aider subtotal: 10/10 base FAIL → fix PASS.** No case needed to be replaced.

### Notes on individual Aider runs

- `AIDER-882`: the regression is at HEAD but the two fix commits are not ancestors of its test commit. Running the HEAD test on `e7f29c2d` (parent of `3ce3799f8d`) gives the original crash; running it on `5dc9490bb3` passes. This is a clean pre/post pair.
- `AIDER-5878`: pytest counts the parameterised subtests; six subtests fail on base and nine subtests pass with the fix (whole/diff/udiff for empty and whitespace input, plus the with-prompt control).
- `AIDER-6017`: the half that passes on base is the attached-HEAD control; only the detached-HEAD cases fail. This matches the PR's reported 4 failed / 4 passed.
- `AIDER-5845`: the second test (`test_dirty_files_empty_repo`) passes on both trees and is the control.
- `AIDER-5085`: the test injects the `struct.error` from the real damaged-index path; on base it escapes through `sanity_check_repo`. The fix catches it and surfaces the repository-corruption report.

### Threats to Aider replay validity

1. **Python 3.14 + tree-sitter stub.** The upstream test environment uses Python 3.10–3.13 with the real `tree-sitter-languages` wheel. Replay used 3.14 and a stub. All ten tests avoid tree-sitter functionality, but this is not byte-identical to upstream CI.
2. **Test transplant.** For nine cases the fix branch's test file was copied onto the pre-fix tree. This is deliberate: it isolates product-code behaviour. A fix that changes only tests would not be distinguishable, but every selected fix changes product code as well.
3. **Head drift.** Aider PR heads were read on 2026-12-04; the fetched refs matched the recorded head SHAs at replay time.

## 2. OpenCode results

OpenCode replay could not use one dependency install for every case: the recorded pre-fix trees span several lockfile eras, and an old tree asks for packages that a newer tree no longer has (for example `@opencode-ai/pty`). Each era was therefore installed at its own pre-fix tree. Two environment issues were handled explicitly:

- **Bun 1.3.14 cannot load `psychoscript`** (a `BigInt` shift used by the repo's tooling dies with `RangeError: Out of memory`). Replay upgraded to Bun **1.4.5**, the nearest stable to the repo's pinned `bun@1.4.4`.
- **Some older lockfiles fail to apply `patches/@silvia-odwyer%2Fphoton-node@0.3.4.patch`** under Bun 1.4.5. For those trees the photon patch entry was removed from `package.json` before install (replay-only; photon image handling is unrelated to every selected test), and the checked-out tree was restored before running tests.

| # | Case | Pre-fix tree | Regression test | Base result | Fix tree | Fixed result | Verdict |
|---:|---|---|---|---|---|---|---|
| 11 | `OPENCODE-39736` | `caf8d6a554` (fix parent) | `packages/core/test/session-revert.test.ts`, `session-prompt.test.ts` | **FAIL** — 4 fail / 55 pass, all `Session.MessageNotFoundError` (busy-session gate plus three admitted-boundary cases) | `pr62727` (`d96c28465b`) | **PASS** — 59 pass / 0 fail | Replayed |
| 12 | `OPENCODE-54150` | `5cfe3b4271` (fix parent; recorded PR base `7b3d4ce3a7db`) | `packages/tui/test/session-undo.test.tsx` | **FAIL** — 0 pass / 4 fail (admission race, delivered-before-client, rejected admission, queued undo) | `pr54163` (`29bdd1f558c7`) | **PASS** — 4 pass / 0 fail | Replayed |
| 13 | `OPENCODE-56667` | `63c1a27af5` | `packages/core/test/session-revert.test.ts`, `session-shell.test.ts` | **FAIL** — 2 fail / 11 pass; staged revert still present after shell at `session-revert.test.ts:119`; shell-output regression also fails | `pr56691` (`829405fac24e`) | **PASS** — 13 pass / 0 fail | Replayed |
| 14 | `OPENCODE-61550` | `fe04656465` | `packages/core/test/session-projector.test.ts`, `session-runner.test.ts` | **FAIL** — 6 fail / 273 pass, including the historical-fork projector test and five runner fork/instruction cases | `pr61551` (`192ba5d83cd9`) | **PASS** — 279 pass / 0 fail | Replayed |
| 15 | `OPENCODE-62027` | `3698a9b43f` (fix parent; recorded PR base `1c3decd37026`) | `packages/core/test/session-projector.test.ts`, `session-runner.test.ts` | **FAIL** — 5 fail / 289 pass: revert resync leaves superseded notices and API context stale | `pr62028` (`b42e774ad970`) | **PASS** — 294 pass / 0 fail | Replayed |
| 16 | `OPENCODE-62138` | `8bad789e11` | `packages/core/test/plugin/goal.test.ts` | **FAIL** — 2 fail / 17 pass: goal after staged undo, and resume past staged revert | `pr62504` (`a9693b0b1d5b`) | **PASS** — 19 pass / 0 fail | Replayed |
| 17 | `OPENCODE-63282` | `e0bf30832b` | `packages/core/test/session-projector.test.ts` | **FAIL** — 2 fail / 4 pass; late `Staged` leaves a dangling boundary, commit then dies with `Revert boundary message not found` | `pr66405` (`ea97dd3f609b`) | **PASS** — 6 pass / 0 fail | Replayed |
| 18 | `OPENCODE-61189` | `70c69f06f9` (fix parent; recorded PR base `450e7b92412c`) | `session-domain`, `controller-projection`, `solid-data`, `session-rows` | **FAIL** — client `solid-data`: 4 fail / 32 pass (forked IDs, mixed-case IDs, first-loaded-message, unloaded older page); app: 1 behavioural fail plus a load error because base has no `messagesBefore`; TUI: same missing export | `pr57581` (`c33a824a5dd5`) | **PASS** — client 36, app 20, TUI 28; 0 fail | Replayed |
| 19 | `OPENCODE-37751` | `8c173a8f38` | `packages/core/test/session-owned.test.ts`, `session-runner.test.ts` | **FAIL** — 7 fail / 251 pass (four staged wake/resume and public-stage races, plus snapshot capture, replacement-prepared and queued-restage cases) | `pr55394` (`e29dc6a0ff75`) | **PASS** — 258 pass / 0 fail | Replayed |
| 20 | `OPENCODE-44357` | `8c173a8f38` | `packages/client/test/solid-data.test.ts` | **FAIL** — 11 fail / 31 pass (ID-order revert selection, stale pending rows, surviving input, superseded reads and cursors) | `pr55403` (`da4198cd2efb`) | **PASS** — 42 pass / 0 fail | Replayed |

### Notes on individual OpenCode runs

- **`OPENCODE-63282`.** On `e0bf30832b` the two new projector tests fail exactly as reported: the first shows `Revert boundary message not found: msg_boundary` escaping from `projector.ts:1160`, the second dies on the same missing-boundary path. The four pre-existing revert tests pass on base; all six pass on `pr66405`.
- **`OPENCODE-56667`.** On `63c1a27af5` the new rename test fails at `expect(session.get(...).revert).toBeUndefined()` after a shell command, i.e. the staged revert is still there, and the shell-output test fails separately. On `pr56691` all 13 tests pass. The test uses `echo accepted after undo`; on Windows the shell splits the words onto separate lines, so the literal substring assertion cannot pass even on the fixed tree. Replay changed only the echoed token to `accepted-after-undo` (command and expected substring, both trees) so the assertion tests message propagation rather than Windows `echo` tokenisation. The product assertion at line 119 is untouched and still separates base from fix.
- **`OPENCODE-61550`.** On `fe04656465` six tests fail: the projector case "forks retain instruction notices as history but supersede them when they inherit a baseline", and five runner cases covering native-context restore, fork seeding, return-to-initial-value, fork-before-checkpoint and compaction epochs. All six pass on `pr61551`, where the same two files give 279 passing tests. This is a stronger base signal than the PR's own single-regression claim, because it shows the whole historical-fork family failing without the fix.
- **`OPENCODE-62027`.** On `3698a9b43f` five tests fail: "supersedes only the reverted session's instruction notices and retains their IDs", "resyncs the instruction state when a committed revert removes an update", "keeps current API context after reverting an instruction update", "retires surviving notices after instructions return to their initial value" and "retires surviving notices when reverting past a native checkpoint". All pass on `pr62028` (294 pass).
- **`OPENCODE-62138`.** On `8bad789e11` the two new goal cases fail: "runs a goal commanded after an undo staged a revert" and "resumes a paused goal past a staged revert". Both pass on `pr62504` (19 pass). The other 17 goal tests, including the no-work controls, pass on both trees.
- **`OPENCODE-61189`.** The primary behavioural evidence is the client file: four `solid-data` cases fail on `70c69f06f9` (forked IDs, mixed-case IDs, first-loaded-message boundary, unloaded older page) and all 36 pass on `pr57581`. The app and TUI test files also import the fix's new `messagesBefore` export, so on base they fail to load with `Export named 'messagesBefore' not found`; the app run still produces one independent behavioural failure, "hides the revert boundary by list position for forked and mixed-case IDs", before the load error. This is recorded as a mixed base signal: behavioural for client and app, API-absence for the app module load and the TUI file.
- **`OPENCODE-37751`.** On `8c173a8f38` seven tests fail: the four staged wake/resume and public-stage races named by the PR ("parks real wake while staged and drains after clear", "parks real wake racing the public stage capture", "parks real resume while staged and drains after clear", "parks real resume racing the public stage capture"), plus "captures snapshots when staging and restores them when clearing", "a replacement prepared during real staging commits the staged boundary" and "a queued restage keeps the original restore snapshot". All 258 pass on `pr55394`.
- **`OPENCODE-44357`.** On `8c173a8f38` eleven `solid-data` cases fail, covering ID-order revert selection, stale pending rows, surviving input, superseded transcript reads, and deleted or stale cursors. The passing case on base is the parameter variant that does not depend on the changed ordering. All 42 pass on `pr55403`, matching the PR's "11 of 12 focused cases fail on base" claim once the parameter variants are counted.
- **`OPENCODE-54150`.** On `5cfe3b4271` all four TUI cases fail: "undo waits for the admission of the prompt it withdraws", "undo reverts a prompt the server delivered before the client saw it", "undo of a prompt the server rejected leaves running work alone" and "queued undo leaves an already delivered prompt alone". All four pass on `pr54163`. The fixed run prints `Refusing to release: lock is compromised (metadata missing)` during teardown, but the assertions pass; it is recorded as a teardown warning, not a test failure.
- **`OPENCODE-39736`.** The issue's original client-side fix (PR #65831) was replayed first: the new `solid-undo` tests failed on base only with `TypeError: setup.data.session.undo is not a function`. That proves the new API is absent, but it does not exercise the boundary failure. The case was therefore re-grounded on the matching core-side fix, PR #62727 (`Closes #39736`). On `caf8d6a554` four of the new core tests fail with `Session.MessageNotFoundError`: the busy-session gate in `session-prompt.test.ts` ("rejects staging a revert while the session is executing") and three admitted-boundary cases in `session-revert.test.ts` ("stages an admitted-but-unpromoted user message with no file restore", "commits a staged revert on an unpromoted boundary and drops only the inbox suffix", "does not touch another session's inbox entries when committing"). On `pr62727` all 59 tests in the two files pass. This is the reported user-visible failure, so the case is strict Grade A.

The `5cfe3b4` (54150) tree ran against the dependency install made at `8c173a8f38`; the `caf8d6a5` (39736) tree ran against the install made at `eeeeaa0db3`. Both eras were close enough that neither needed its own install.




## 3. Verdict summary

| Harness | Replayed | Base FAIL | Fix PASS | Replaced | Strict Grade A |
|---|---:|---:|---:|---:|---:|
| Aider | 10/10 | 10 | 10 | 0 | 10 |
| OpenCode | 10/10 | 10 | 10 | 0 | 10 |
| **Total** | **20/20** | **20** | **20** | **0** | **20** |

All twenty are strict Grade A: the failure is behavioural on the pre-fix tree and the same regression passes on the fix branch. `OPENCODE-39736` needed one evidence change rather than a replacement. Its client-side test failed on base only because it called the new `data.session.undo` API, so the case was re-grounded on the core-side fix PR #62727, where four new tests fail with the reported `Session.MessageNotFoundError`. The issue, trigger and mechanism are unchanged. No bar was lowered: every base failure is the failure named in the dossier.

## 4. Commands used (Aider)

```powershell
# one-time
git clone --filter=blob:none --no-checkout https://github.com/Aider-AI/aider.git
git checkout 5dc9490bb35f9729ef2c95d00a19ccd30c26339c
py -3.14 -m venv .venv
.venv\Scripts\python.exe -m pip install -e . pytest
git fetch origin pull/<PR>/head:pr<PR>

# per case (example: AIDER-5874)
git checkout -f 5dc9490bb35f9729ef2c95d00a19ccd30c26339c
git checkout pr5881 -- tests/basic/test_commands.py
.venv\Scripts\python.exe -m pytest tests/basic/test_commands.py -k test_cmd_undo_returns_model_reply -q   # FAIL
git checkout -f pr5881
.venv\Scripts\python.exe -m pytest tests/basic/test_commands.py -k test_cmd_undo_returns_model_reply -q   # PASS
```

## 5. Commands used (OpenCode)

```powershell
# one-time
git clone --filter=blob:none --no-checkout https://github.com/anomalyco/opencode.git
bun upgrade                                  # 1.3.14 -> 1.4.5; 1.3.14 cannot load psychoscript
foreach ($p in 65831,62727,54163,56691,61551,62028,62504,66405,57581,55394,55403) {
  git fetch origin "pull/$p/head:pr$p"
}

# per dependency era (only when a tree reports a missing module)
git checkout -f <pre-fix-tree>
py -3.14 ..\remove_patch.py package.json      # drops the photon-node patch that Bun 1.4.5 cannot apply
bun install

# per case: pre-fix tree with the fix branch's test files transplanted
git checkout -f <pre-fix-tree>
git checkout pr<N> -- <test files>
cd packages/<core|client|app|tui>
bun test <test files>                        # base
cd ..\..
git checkout -f pr<N>
cd packages/<core|client|app|tui>
bun test <test files>                        # fixed
```

Special adaptation, recorded in §2:

- `OPENCODE-56667`: the echoed token was changed to `accepted-after-undo` on both trees because Windows `echo` puts each word on its own line; the staged-revert assertion is untouched. On macOS/Linux the original literal works unchanged, and `replay.sh` applies the rewrite only on Windows.

These commands are the PowerShell originals from the recorded Windows run. macOS/Linux equivalents are in `REPLAY_GUIDE.md` §5.7, and `replay.sh` at the repo root automates the same sequence on POSIX hosts.

Evidence-basis change, recorded in §2:

- `OPENCODE-39736`: the client-side fix PR #65831 was replaced by the core-side fix PR #62727 for the same issue, because the client test failed on base only on API absence. No test adaptation was needed for the core tests.

