# Reproducing the Grade-A replays: Aider and OpenCode

**Audience:** team members re-running the corpus replays on their own machine.
**Scope:** the 20 strict Grade A cases in `prep/phase5/grade_a_expansion2.*` — 10 Aider, 10 OpenCode. Each case has a recorded pre-fix tree, a fix branch, a regression test, and an expected base-FAIL / fix-PASS result.
**Merged-only batch (2026-12-09):** 20 further strict-A cases, whose fixes are all ancestors of the default branch, are in `prep/phase5/grade_a_expansion3.*`. They follow the same protocol and are not run by the scripts in this guide; their log is `prep/phase5/grade_a_expansion3_replay.md` and their report is `prep/phase5/replay_report_official.html`.
**Outcome being reproduced:** for every case, the upstream regression test fails on the recorded pre-fix tree and passes on the fix branch, with no model call and no network access during a test run.

Two earlier strict-A cases (`AIDER-513`, `OPENCODE-54577`) are replayed by the Phase 2 and Phase 4 artifacts, not by this guide; pointers are in §8.

---

## 0. TL;DR

Fast path: `.\replay.ps1` on Windows, or `./replay.sh` on macOS, Linux and WSL (§5). Both run all 20 cases end to end. The manual setup below shows what the scripts automate and is the reference if you want to run a case by hand.

```powershell
# 1. Work outside the thesis repo so clones are never committed
mkdir C:\replay

# Aider: one clone, one venv, nine PR branches
cd C:\replay
git clone --filter=blob:none https://github.com/Aider-AI/aider.git aider
cd aider
git checkout 5dc9490bb35f9729ef2c95d00a19ccd30c26339c
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -U pip
.\.venv\Scripts\python.exe -m pip install -e . pytest
foreach ($p in 5881,5892,5689,6048,5410,6017,5845,5085,5987) {
  git fetch origin "pull/$p/head:pr$p"
}

# OpenCode: one clone, 10 PR branches
cd C:\replay
git clone --filter=blob:none https://github.com/anomalyco/opencode.git opencode
cd opencode
bun --version        # must be 1.4.5; 1.3.14 cannot load psychoscript
foreach ($p in 62727,54163,56691,61551,62028,62504,66405,57581,55394,55403) {
  git fetch origin "pull/$p/head:pr$p"
}
```

Then follow §3 (Aider) or §4 (OpenCode). Each case is a four-step loop: check out the pre-fix tree, transplant the fix branch's test, run it (expect FAIL), check out the fix branch, run it again (expect PASS).

The snippets in §3 and §4 are PowerShell because the recorded replay ran on Windows. macOS/Linux equivalents are in §5.7, and `replay.sh` automates exactly the same steps.

The replay environment above is separate from the repo's own analysis environment. The collection and validation scripts (paper fetch, schema validation, corpus builders) need only the root `requirements.txt`:

```powershell
cd "C:\Users\<you>\Desktop\thesis work\agent-harness-contracts"
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

---

## 1. What "strict Grade A" means

A case is strict Grade A only when all of the following hold:

1. The defect is in the harness's recovery logic, not in a model answer.
2. The test is run against the real harness source at a **pinned pre-fix commit**.
3. The regression test is the one the fix adds or updates.
4. On the pre-fix tree the test **fails for the reported reason**.
5. On the fix branch the same test **passes**.

The selection pipeline before replay only makes a case *A-eligible* (reproduction-ready). Replay is what makes it strict Grade A. A base run that fails only because a new API symbol is absent is **not** a behavioural replay — that is why `OPENCODE-39736` was re-grounded on its core-side fix (see §4.4).

**No quota rule:** a weak case is dropped rather than relabelled. The 20 here are the cases that met the bar; weaker leads are listed with reasons in `grade_a_expansion2.md` §5.

---

## 2. How the cases were collected

The unit of analysis is a **recovery operation and its harness mechanism** (undo, revert, rollback, checkpoint restore, rewind, resume, discard), not "the model wrote bad code".

### 2.1 Screening criteria

Every candidate had to satisfy all six inclusion criteria from `prep/phase4/screening_protocol.md`:

| # | Criterion | Practical test |
|---|---|---|
| I1 | Harness with persistent state | workspace, session, checkpoint, or task state survives across turns |
| I2 | Public record | issue, PR, advisory, or release note with a stable URL |
| I3 | Harness-side root cause | recovery logic, state model, path attribution, or effect scope |
| I4 | Security-relevant consequence | integrity, availability, confidentiality, or authorization impact |
| I5 | Reproduction or confirmed mechanism | steps, test, maintainer diagnosis, or traced code path |
| I6 | Fix or explicit design gap | linked fix/PR/commit, or a maintainer statement of intended behaviour |

Exclusions included pure model errors, prompt-only fixes, duplicates, feature requests, ordinary git misuse by the user, and test-only fixes with no behavioural change.

### 2.2 Search and reading (expansion 2)

| Stage | Aider | OpenCode |
|---|---:|---:|
| Unique search records | 450 | 2,228 |
| Local shortlist already scored | — | 50 |
| Full records read | 90 | 67 (50 local + 17 linked) |
| Selected | 10 | 10 |

- **Aider.** GitHub REST search across recovery, history, undo, restore, checkpoint, git-state, and commit-boundary terms (`queries_aider_issues.json`, `search_aider_issues_items.json`). 90 records were fetched in full with bodies, comments, timelines, PR metadata, and changed files (`aider_records.json`, `dossier_keylines.txt`).
- **OpenCode.** The 50 pre-scored records in `remaining_index.jsonl` were the primary pool (`opencode_records.json`). The 2,228-record search slice (`search_opencode_issues_items.json`) supplied linked fix PRs and duplicates. 17 additional linked issues/PRs were fetched in full (`opencode_extra_records.json`, `opencode_extra2_records.json`).

### 2.3 Selection rule

Mechanism first (boundary, ownership, atomicity, staleness, scope), then evidence quality (fix on the faulty path, a dedicated regression, explicit base failures), then mechanism diversity. Preference went to focused test-bearing fixes over broad refactors or merged fixes without regression coverage.

Duplicate resolution was done before selection. The recorded rules are in `grade_a_expansion2.md` §4 — for example, `OPENCODE-61550` (fork copy) and `OPENCODE-62027` (undo resync) are separate mechanisms, while `OPENCODE-66824` is the same ID-ordering defect as `OPENCODE-61189` and is not counted twice.

### 2.4 Where the records live

| File | What it holds |
|---|---|
| `prep/phase5/grade_a_expansion2.json` | per-case metadata: issue URL, fix PR, fix commit, test files, control, grade, and the `replay` object with the pre-fix tree and expected results |
| `prep/phase5/grade_a_expansion2.md` | human-readable dossiers, duplicate resolution, rejected alternates |
| `prep/phase5/grade_a_expansion2_replay.md` | the replay log: environment, per-case commands, base/fix counts, per-case notes |
| `prep/phase5/apply_replay2.py` | the script that copied the verified per-case results into the JSON `replay` objects |
| `prep/phase4/screening_protocol.md` | the frozen I1–I6 / E1–E8 criteria |

A case record uses `grade` for the final grade and `replay.status` for whether it was replayed. Do not treat `grade: A` in an older artifact as replay evidence; check the `replay` object or the replay log.

---

## 3. Aider replay

### 3.1 Environment

| Item | Value used |
|---|---|
| OS | Windows 11 |
| Git | 2.33.0.windows.2 (any recent Git works) |
| Python | 3.14.10 in a clean venv; 3.13 or 3.12 is closer to upstream CI and avoids the stub in §3.2 |
| Aider base | `5dc9490bb35f9729ef2c95d00a19ccd30c26339c` (`aider 0.86.3.dev53+g5dc9490bb`) |
| Network | clone, `pip install`, and PR fetches only |

The clone is small (tens of MB with `--filter=blob:none`). Keep it outside the thesis repo.

### 3.2 Python 3.14 only: the tree-sitter stub

The pinned `tree-sitter-languages==1.10.2` has no wheel for Python 3.14, so `import aider.linter` fails for reasons unrelated to every selected case. Replay placed a two-function stub on `PYTHONPATH`. None of the ten selected tests exercises parsing.

```powershell
$stub = "C:\replay\stubs"
New-Item -ItemType Directory -Force $stub | Out-Null
@'
def get_parser(*args, **kwargs):
    return None


def get_language(*args, **kwargs):
    return None
'@ | Set-Content "$stub\tree_sitter_languages.py"

$env:PYTHONPATH = $stub
```

Set `PYTHONPATH` in every new shell that runs the Aider tests. If you use Python 3.12 or 3.13, install the real wheel and skip this step.

### 3.3 One-time setup

```powershell
cd C:\replay
git clone --filter=blob:none https://github.com/Aider-AI/aider.git aider
cd aider
git checkout 5dc9490bb35f9729ef2c95d00a19ccd30c26339c

py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -U pip
.\.venv\Scripts\python.exe -m pip install -e . pytest

foreach ($p in 5881,5892,5689,6048,5410,6017,5845,5085,5987) {
  git fetch origin "pull/$p/head:pr$p"
}
```

`pip install -e .` makes the checkout importable, so `git checkout` switches the code under test without reinstalling.

On macOS or Linux the same setup is `python3.12 -m venv .venv`, `.venv/bin/python -m pip install -U pip`, then `.venv/bin/python -m pip install -e . pytest`. Python 3.12/3.13 is the smoother path there because the `tree-sitter-languages` wheel exists and the §3.2 stub is unnecessary. Full POSIX commands are in §5.7.

### 3.4 Per-case loop

```powershell
# Example: AIDER-5874
git checkout -f 5dc9490bb35f9729ef2c95d00a19ccd30c26339c
git checkout pr5881 -- tests/basic/test_commands.py          # transplant the fix's test
.\.venv\Scripts\python.exe -m pytest tests/basic/test_commands.py::TestCommands::test_cmd_undo_returns_model_reply -q
# EXPECT: FAIL - cmd_undo returned None instead of prompts.undo_command_reply

git checkout -f pr5881
.\.venv\Scripts\python.exe -m pytest tests/basic/test_commands.py::TestCommands::test_cmd_undo_returns_model_reply -q
# EXPECT: PASS (1 passed)
```

`git checkout -f` on the base tree discards the transplanted file before the next case.

### 3.5 The ten Aider cases

`5dc9490bb3` is short for `5dc9490bb35f9729ef2c95d00a19ccd30c26339c`. Two cases use a different base:

- `AIDER-882` runs at `e7f29c2d` (the test commit; the two fix commits are absent). The test is already present, so there is nothing to transplant.
- `AIDER-5085` runs at `3ec8ec5a7d69` and needs the test transplant.

| Case | Pre-fix tree | Test to transplant | pytest selector | Fix ref | Expected base → fix |
|---|---|---|---|---|---|
| `AIDER-882` | `e7f29c2d` | none (present) | `tests/basic/test_commands.py::TestCommands::test_cmd_undo_with_newly_committed_file` | `5dc9490bb3` (HEAD has both fixes) | FAIL `pathspec 'new_file.txt' did not match` → 1 passed |
| `AIDER-5874` | `5dc9490bb3` | `pr5881` → `tests/basic/test_commands.py` | `…::TestCommands::test_cmd_undo_returns_model_reply` | `pr5881` (`02b8799e97`) | FAIL `None != 'I did git reset --hard …'` → 1 passed |
| `AIDER-5878` | `5dc9490bb3` | `pr5892` → `tests/basic/test_commands.py` | `tests/basic/test_commands.py -k "test_cmd_code_without_prompt_preserves_history or test_cmd_code_with_prompt_uses_model_edit_format"` | `pr5892` (`5307a3a0d7`) | FAIL 6 subtests → 2 passed, 9 subtests |
| `AIDER-5689` | `5dc9490bb3` | `pr5689` → `tests/basic/test_coder.py` | `…::TestCoder::test_summarization_failure_preserves_history` | `pr5689` (`98ea8baed0`) | FAIL `done_messages == []` → 1 passed |
| `AIDER-6048` | `5dc9490bb3` | `pr6048` → `tests/basic/test_utils.py` | `…::test_restore_chat_history_preserves_assistant_hash_lines` | `pr6048` (`df90ed9db6`) | FAIL lost `# Summary` / `# Keep this comment` → 1 passed |
| `AIDER-5410` | `5dc9490bb3` | `pr5410` → `tests/basic/test_utils.py` | `…::test_split_chat_history_keeps_trailing_tool` | `pr5410` (`f95bffe7a4`) | FAIL `[] != [{'role': 'tool', …}]` → 1 passed |
| `AIDER-6017` | `5dc9490bb3` | `pr6017` → `tests/basic/test_repo_detached_diff.py` | `tests/basic/test_repo_detached_diff.py` | `pr6017` (`9c554ac72b`) | 4 failed / 4 passed → 8 passed |
| `AIDER-5845` | `5dc9490bb3` | `pr5845` → `tests/basic/test_repo_dirty_paths.py` | `…::test_dirty_files_preserve_unicode_paths` | `pr5845` (`da9821cb78`) | FAIL quoted `"caf\303\251.py"` → 2 passed |
| `AIDER-5085` | `3ec8ec5a7d69` | `pr5085` → `tests/basic/test_sanity_check_repo.py` | `…::test_sanity_check_repo_with_corrupt_git_index` | `pr5085` (`a38747a7e7`) | FAIL `struct.error: unpack requires a buffer of 8 bytes` → 1 passed |
| `AIDER-5987` | `5dc9490bb3` | `pr5987` → `tests/basic/test_repo.py` | `…::TestRepo::test_commit_without_git_user_name` | `pr5987` (`4d5f67f20a`) | FAIL uncaught `GitCommandError` → 1 passed |

Aider totals: **10/10 base FAIL → fix PASS**.

Notes from the original runs (`grade_a_expansion2_replay.md` §1):

- `AIDER-5878`: pytest counts the parameterised subtests; six subtests fail on base and nine pass with the fix (whole/diff/udiff for empty and whitespace input, plus the with-prompt control).
- `AIDER-6017`: the four passing base cases are the attached-HEAD control; only the detached-HEAD cases fail.
- `AIDER-5845`: `test_dirty_files_empty_repo` passes on both trees and is the control.
- `AIDER-5085`: the test injects the `struct.error` through the real damaged-index path; on base it escapes `sanity_check_repo`.

---

## 4. OpenCode replay

### 4.1 Environment

| Item | Value used |
|---|---|
| OS | Windows 11 |
| Git | 2.33.0.windows.2 |
| Bun | **1.4.5** — 1.3.14 cannot load `psychoscript` (`RangeError: Out of memory`) |
| Fix branches | 11 PR heads fetched by number |
| Network | clone, `bun install`, and PR fetches only |

The clone plus `node_modules` is large. Budget several GB: the recorded OpenCode workspace across all dependency eras was about 4.1 GB (about 4.7 GB together with the Aider clone). Install only the eras you need (§4.2).

### 4.2 Dependencies are per lockfile era

The pre-fix trees span several lockfile eras, and an old tree can ask for packages a newer tree no longer has (for example `@opencode-ai/pty`). Install at the tree you are about to test; do not reuse one install blindly.

The recorded replay used installs at these trees:

| Install tree | Serves |
|---|---|
| `63c1a27af5` | `OPENCODE-56667` |
| `8c173a8f38` | `OPENCODE-37751`, `OPENCODE-44357`; also used by `OPENCODE-54150`'s tree `5cfe3b4271` |
| `eeeeaa0db3` | `OPENCODE-39736`'s tree `caf8d6a554` |
| `fe04656465` | `OPENCODE-61550` |
| `f6e0c2d` | an adjacent era installed during the replay; reuse it if a nearby tree reports missing modules |

If `bun test` reports a missing module, run `bun install` at that case's pre-fix tree.

Some older lockfiles fail to apply the photon-node patch under Bun 1.4.5. The replay removed that patch entry, installed, then restored the tree. Photon image handling is unrelated to every selected test.

Save this as `C:\replay\remove_patch.py`:

```python
import json, sys

p = sys.argv[1]
d = json.load(open(p, encoding="utf-8"))
removed = d.get("patchedDependencies", {}).pop("@silvia-odwyer/photon-node@0.3.4", None)
json.dump(d, open(p, "w", encoding="utf-8"), indent=2)
print("removed photon patch:", bool(removed))
```

Install one era:

```powershell
cd C:\replay\opencode
git checkout -f 8c173a8f38
python C:\replay\remove_patch.py package.json   # only if bun install fails on the photon patch
bun install
git checkout -f 8c173a8f38                      # restore package.json; node_modules stays
```

Warnings such as `patches/... no longer applies (@... is no longer installed)` are harmless.

### 4.3 One-time setup

```powershell
cd C:\replay
git clone --filter=blob:none https://github.com/anomalyco/opencode.git opencode
cd opencode
bun --version

foreach ($p in 62727,54163,56691,61551,62028,62504,66405,57581,55394,55403) {
  git fetch origin "pull/$p/head:pr$p"
}
```

On macOS/Linux, Bun installs to `~/.bun/bin`; add it to `PATH` if `bun --version` is not found. The Windows-only `56667` echo adaptation in §4.6 does not apply there; `replay.sh` applies it only when the host is Windows.

### 4.4 Per-case loop

Tests run from the owning package directory. Pass paths relative to that package.

```powershell
# Example: OPENCODE-56667
git checkout -f 63c1a27af5
git checkout pr56691 -- packages/core/test/session-revert.test.ts packages/core/test/session-shell.test.ts
cd packages/core
bun test test/session-revert.test.ts test/session-shell.test.ts
# EXPECT: 2 fail / 11 pass

cd ../..
git checkout -f pr56691
cd packages/core
bun test test/session-revert.test.ts test/session-shell.test.ts
# EXPECT: 13 pass / 0 fail
```

### 4.5 The ten OpenCode cases

Use the **replay pre-fix tree** in this table. For `54150`, `62027`, and `61189` the PR's recorded creation base is older than the replay tree; the fix commit's parent is the correct pre-fix tree because the PR branch was rebased onto a newer `dev`.

| Case | Pre-fix tree (replay) | Transplant from | Test files (repo-relative) | Package dir | Expected base → fix |
|---|---|---|---|---|---|
| `OPENCODE-39736` | `caf8d6a554` | `pr62727` | `packages/core/test/session-revert.test.ts`, `packages/core/test/session-prompt.test.ts` | `packages/core` | 4 fail / 55 pass (`Session.MessageNotFoundError`) → 59 pass |
| `OPENCODE-54150` | `5cfe3b4271` | `pr54163` | `packages/tui/test/session-undo.test.tsx` | `packages/tui` | 0 pass / 4 fail → 4 pass |
| `OPENCODE-56667` | `63c1a27af5` | `pr56691` | `packages/core/test/session-revert.test.ts`, `packages/core/test/session-shell.test.ts` | `packages/core` | 2 fail / 11 pass → 13 pass |
| `OPENCODE-61550` | `fe04656465` | `pr61551` | `packages/core/test/session-projector.test.ts`, `packages/core/test/session-runner.test.ts` | `packages/core` | 6 fail / 273 pass → 279 pass |
| `OPENCODE-62027` | `3698a9b43f` | `pr62028` | `packages/core/test/session-projector.test.ts`, `packages/core/test/session-runner.test.ts` | `packages/core` | 5 fail / 289 pass → 294 pass |
| `OPENCODE-62138` | `8bad789e11` | `pr62504` | `packages/core/test/plugin/goal.test.ts` | `packages/core` | 2 fail / 17 pass → 19 pass |
| `OPENCODE-63282` | `e0bf30832b` | `pr66405` | `packages/core/test/session-projector.test.ts` (`-t revert`) | `packages/core` | 2 fail / 4 pass → 6 pass |
| `OPENCODE-61189` | `70c69f06f9` | `pr57581` | `packages/client/test/solid-data.test.ts`, `packages/app/src/session/session-domain.test.ts`, `packages/app/src/session/timeline/controller-projection.test.ts`, `packages/tui/test/cli/tui/session-rows.test.ts` | `packages/client`, `packages/app`, `packages/tui` | client 4 fail / 32 pass; app 1 behavioural fail + load error; TUI load error → client 36, app 20, TUI 28, 0 fail |
| `OPENCODE-37751` | `8c173a8f38` | `pr55394` | `packages/core/test/session-owned.test.ts`, `packages/core/test/session-runner.test.ts` | `packages/core` | 7 fail / 251 pass → 258 pass |
| `OPENCODE-44357` | `8c173a8f38` | `pr55403` | `packages/client/test/solid-data.test.ts` | `packages/client` | 11 fail / 31 pass → 42 pass |

OpenCode totals: **10/10 base FAIL → fix PASS**.

`OPENCODE-61189` is a three-package case. Run it in this order:

```powershell
git checkout -f 70c69f06f9
git checkout pr57581 -- packages/client/test/solid-data.test.ts packages/app/src/session/session-domain.test.ts packages/app/src/session/timeline/controller-projection.test.ts packages/tui/test/cli/tui/session-rows.test.ts

cd packages/client; bun test test/solid-data.test.ts
cd ../app; bun test src/session/session-domain.test.ts src/session/timeline/controller-projection.test.ts
cd ../tui; bun test test/cli/tui/session-rows.test.ts
```

The app and TUI files import the fix's new `messagesBefore` export and therefore cannot load on base (`Export named 'messagesBefore' not found`). That is expected. The strict-A evidence for this case is the **behavioural** four-case failure in the client file; the app run also produces one behavioural failure before the load error. On the fix branch all three packages pass (36 / 20 / 28).

### 4.6 Per-case adaptations from the published replay

These are part of the recorded method. Apply them identically to both trees and note them in your run log.

- **`OPENCODE-56667` on Windows.** `echo accepted after undo` puts each word on its own line under `cmd.exe`, so the literal substring assertion cannot pass. Change both the command and the expected substring to `accepted-after-undo` in the transplanted test file on base and on the fix branch. The product assertion at `session-revert.test.ts:119` is untouched and still separates base from fix. On a POSIX shell this adaptation is not needed.
- **`OPENCODE-63282`.** The recorded replay ran the projector file with `bun test test/session-projector.test.ts -t revert` (six tests: two new failures plus four pre-existing revert tests). Running the whole file also works and shows the same two failures on base, but the counts are larger. Both drivers apply the `-t revert` filter to match the table.
- **`OPENCODE-39736`.** Use the core fix PR #62727, not the client-side PR #65831. The client test failed on base only because `data.session.undo` did not exist, which proves API absence rather than the reported boundary failure. The four core failures with `Session.MessageNotFoundError` are the behavioural evidence.
- **`OPENCODE-54150`.** The fixed TUI run prints `Refusing to release: lock is compromised (metadata missing)` during teardown. All four assertions pass; this is a teardown warning, not a failure.
- **`OPENCODE-62027`, `OPENCODE-61189`, `OPENCODE-54150`.** Use the fix parent from the table, not the PR-creation base recorded in the JSON `fix_parent` field. The PR branches were rebased onto a newer `dev`; the fix parent is the correct pre-fix tree.

## 5. Running all 20 with an automated driver

Two drivers implement the same case table and verdicts:

| Driver | Runs on |
|---|---|
| `replay.ps1` | Windows PowerShell 5.1 or PowerShell 7+ |
| `replay.sh` | macOS, Linux, WSL and Git Bash (bash 3.2+, the macOS default) |

Both automate everything in §3 and §4: clone, venv, PR refs, per-era installs, transplant, base run, fix run, logs, and report. Use them to reproduce the set; the manual steps above remain the reference for what each stage does.

### 5.1 Requirements

- Windows: PowerShell 5.1 or PowerShell 7+.
- macOS/Linux: `bash` 3.2+ (the macOS default) or `zsh` calling `bash replay.sh`; no PowerShell needed.
- Git on `PATH`.
- Python 3.10–3.14 (3.12/3.13 recommended; see §3.2). On macOS, `python3` comes from the Xcode Command Line Tools or python.org.
- Bun 1.4.5 or newer for OpenCode (`~/.bun/bin` must be on `PATH` on macOS/Linux).
- About 5 GB free (Aider venv plus OpenCode `node_modules` across eras).
- Network for the clones, PR fetches, `pip`, and `bun install`. The tests themselves are offline.

### 5.2 Commands

Windows:

```powershell
cd "C:\Users\<you>\Desktop\thesis work\agent-harness-contracts"

.\replay.ps1 -Plan                  # print the case/era plan, do nothing else
.\replay.ps1                        # all 20 cases into C:\replay
.\replay.ps1 -Harness Aider         # the 10 Aider cases
.\replay.ps1 -Harness OpenCode      # the 10 OpenCode cases
.\replay.ps1 -Case OPENCODE-63282   # one case; -CaseId is the parameter, -Case its alias
.\replay.ps1 -Case AIDER-882,AIDER-5874
.\replay.ps1 -Root D:\replay        # different work directory
```

macOS / Linux / WSL:

```bash
cd ~/thesis/agent-harness-contracts

bash replay.sh --plan                  # print the case/era plan, do nothing else
bash replay.sh                         # all 20 cases into ~/replay
bash replay.sh --harness Aider         # the 10 Aider cases
bash replay.sh --harness OpenCode      # the 10 OpenCode cases
bash replay.sh --case OPENCODE-63282   # one case (repeatable, comma lists ok)
bash replay.sh --case AIDER-882,AIDER-5874
bash replay.sh --root /tmp/replay      # different work directory
```

`chmod +x replay.sh` once if you prefer `./replay.sh`. Running it as `bash replay.sh` works even when the executable bit was not preserved (for example after copying the repo from Windows).

| PowerShell | POSIX | Meaning |
|---|---|---|
| `-Root` | `--root` | Work directory (default `C:\replay` or `$HOME/replay`). Clones, venv, logs, and reports live here; keep it outside the repo. |
| `-Harness` | `--harness` | `All` (default), `Aider`, or `OpenCode`. |
| `-Case` / `-CaseId` | `--case` / `--caseid` | One or more case ids. Unknown ids fail fast. |
| `-Plan` | `--plan` | Resolve and print the plan (case, base tree, fix ref, test files, install era), then exit. |
| `-Reinstall` | `--reinstall` | Force the Aider editable install and the OpenCode installs even if they look present. |
| `-SkipFetch` | `--skip-fetch` | Do not fetch PR refs; use the refs already in the clones. |
| `-SkipInstall` | `--skip-install` | Do not run `bun install`; assume the current `node_modules` fits the case. |

### 5.3 What a run does

1. Clones `Aider-AI/aider` and/or `anomalyco/opencode` into the work directory if absent.
2. Aider: creates or reuses `.venv` (`.venv/bin/python` on POSIX, `.venv/Scripts/python.exe` on Windows), writes the Python 3.14 tree-sitter stub, installs editable **at `5dc9490bb3`** (never at whatever commit the clone happens to be on; `AIDER-882`'s base has no `pyproject.toml`), and fetches the nine PR heads.
3. OpenCode: checks Bun ≥ 1.4.5, fetches the ten PR heads, and installs once per dependency era (§4.2). Both scripts set `HUSKY=0` so Bun's `prepare` script does not fail. If `bun install` fails on the photon patch, the script removes the patch entry, installs, and resets the tree.
4. Per case: resolve and `git reset --hard` the recorded pre-fix tree, remove a transplanted file that does not exist there, transplant the fix branch's test file, run it (expect FAIL), reset to the fix commit, run the same command again (expect PASS).
5. `OPENCODE-63282` runs with `-t revert`, matching the recorded six-test run (2 fail / 4 pass → 6 pass).
6. Writes per-case logs and a report; exits non-zero unless every selected case is `REPRODUCED`.

The clones are scratch checkouts. Both scripts reset them hard and expect no local work in them.

One platform difference is deliberate: `OPENCODE-56667`'s regression contains `echo accepted after undo`, and Windows shells split the words onto separate lines. Both drivers rewrite the token to `accepted-after-undo` on both trees **on Windows only**; on macOS/Linux the test file is left untouched and passes as written.

### 5.4 Outputs

| Path | Content |
|---|---|
| `replay-results.md` / `.json` | Full run: one row per case with base/fix SHAs and exit codes. |
| `replay-results-<scope>.md` | Filtered run: `replay-results-aider.md`, `replay-results-opencode.md`, `replay-results-opencode-63282.md`, `replay-results-cases-2.md`. |
| `logs/<CASE>.base.txt` / `logs/<CASE>.fix.txt` | Full test output, the tree SHA, and the command used. |
| `logs/install-<tree>.txt` | `bun install` output per era. |

A report row looks like:

```text
| AIDER-5874 | Aider | 5dc9490bb35f | 02b8799e9797 | 1 | 0 | REPRODUCED | base exit 1, fix exit 0 |
```

### 5.5 Verdicts

| Verdict | Meaning | Action |
|---|---|---|
| `REPRODUCED` | Base failed, fix passed, and for Aider the expected base error marker was present. | None; this is strict-A evidence. |
| `DIRECTION-ONLY` | Base failed and fix passed, but the expected Aider error marker was absent. | Inspect the base log; the failure may be environmental. |
| `FAIL` | Base passed, the fix failed, or an OpenCode package did not split base/fix as expected. | Inspect the per-case logs. |
| `SETUP-ERROR` | Missing module/package, collection error, or no tests ran. | Install at that tree (drop `-SkipInstall` / `--skip-install`) or fix the environment. |
| `ERROR` | Clone, fetch, install, or git operation failed. | Read the message; see §7. |

The invariant is the named failing test and the FAIL→PASS direction, not the exact counts (§6). Both scripts record the SHAs they actually tested, so a moved PR head is visible in the report.

### 5.6 Validation

`replay.ps1` was run end-to-end on 2026-12-08 on Windows 11 with Git 2.33, Python 3.14.10, and Bun 1.4.5: **20 / 20 `REPRODUCED`** (10 Aider, 10 OpenCode), with the recorded base/fix SHAs. Every OpenCode count matched the tables in §4.5.

`replay.sh` is the POSIX port of the same table, install eras, and verdict rules. It has been syntax-checked (`bash -n`) on bash 4.4 (Git Bash; it avoids features newer than bash 3.2), and its `--plan` output matches `replay.ps1 -Plan`. The Aider and OpenCode runners were exercised against small local Git repositories with stub test commands: the Aider path produced `REPRODUCED`, `DIRECTION-ONLY`, `FAIL` and `SETUP-ERROR` as expected, and the OpenCode path produced the per-package base/fix codes and passed `-t revert` through. A full two-case dry run with stand-in `git`/`python`/`bun` binaries also produced the scoped report, valid JSON, per-case logs, and the correct `OPENCODE-56667` handling on both branches (token rewritten when `uname` reports MINGW, untouched on Linux).

An end-to-end 20/20 run against the upstream clones on macOS or a native Linux host has **not** been recorded yet; the first one should be logged with the template in §6 and the platform noted.

The manual commands in §3 and §4 produce the same results and remain the way to inspect a single step.

### 5.7 POSIX commands without the script

If you want to see each step or run a single case by hand, these are the macOS/Linux equivalents of §3.3–§3.4 and §4.3–§4.4.

Aider:

```bash
mkdir -p ~/replay && cd ~/replay
git clone --filter=blob:none https://github.com/Aider-AI/aider.git aider
cd aider
git checkout 5dc9490bb35f9729ef2c95d00a19ccd30c26339c

python3 -m venv .venv
.venv/bin/python -m pip install -U pip
.venv/bin/python -m pip install -e . pytest

for p in 5881 5892 5689 6048 5410 6017 5845 5085 5987; do
  git fetch origin "pull/$p/head:pr$p"
done

# per case, example AIDER-5874
git checkout -f 5dc9490bb35f9729ef2c95d00a19ccd30c26339c
git checkout pr5881 -- tests/basic/test_commands.py
.venv/bin/python -m pytest tests/basic/test_commands.py::TestCommands::test_cmd_undo_returns_model_reply -q   # FAIL
git checkout -f pr5881
.venv/bin/python -m pytest tests/basic/test_commands.py::TestCommands::test_cmd_undo_returns_model_reply -q   # PASS
```

OpenCode:

```bash
cd ~/replay
git clone --filter=blob:none https://github.com/anomalyco/opencode.git opencode
cd opencode
bun --version   # must be 1.4.5 or newer

for p in 62727 54163 56691 61551 62028 62504 66405 57581 55394 55403; do
  git fetch origin "pull/$p/head:pr$p"
done

# per dependency era, only when a tree reports a missing module
git checkout -f 8c173a8f38
python3 ../remove_patch.py package.json    # only if bun install fails on the photon patch
bun install
git checkout -f 8c173a8f38                 # restore package.json; node_modules stays

# per case, example OPENCODE-56667 (no token change on POSIX)
git checkout -f 63c1a27af5
git checkout pr56691 -- packages/core/test/session-revert.test.ts packages/core/test/session-shell.test.ts
cd packages/core
bun test test/session-revert.test.ts test/session-shell.test.ts     # 2 fail / 11 pass
cd ../..
git checkout -f pr56691
cd packages/core
bun test test/session-revert.test.ts test/session-shell.test.ts     # 13 pass
```

If you run Aider on Python 3.14, add the §3.2 stub to `PYTHONPATH` (`export PYTHONPATH=~/replay/stubs`); on 3.12/3.13 the real wheel installs and no stub is needed.

### 5.8 Visual report

`prep/phase5/build_replay_report.py` renders a run into one self-contained English HTML page: no network, no external assets, no JavaScript, works offline and from a `file://` URL.

```bash
python prep/phase5/build_replay_report.py \
  --results ~/replay/replay-results.json \
  --logs    ~/replay/logs \
  --out     ~/replay/replay_report.html
```

The page is a reviewable document rather than a dashboard. It has seven sections: summary, setup, how the tests were run, a results table with the tested commits, one self-contained report per case, limits, and the source-file list. Each case report is written for someone who has used a coding assistant but does not work on one: what goes wrong, how to trigger it, what should happen, why it happens, how it was fixed, the test evidence, and what the fix leaves alone. The complete output from both runs is collapsed in a `<details>` block.

Inputs are the English case dossiers (`grade_a_expansion2.md`), the plain-language case text (`replay_report_cases_en.json`), the metadata and recorded outcomes (`grade_a_expansion2.json`), the replay notes (`grade_a_expansion2_replay.md`), and the run's own `replay-results.json`/`.md` plus `logs/`. Defaults point at the recorded Windows run (`C:\Users\Steven\replay2`), so pass explicit paths when the work root is elsewhere. Scoped reports (`replay-results-aider.json`, `replay-results-cases-2.json`, …) work too; the page then shows only the cases that run covered.

The checked-in `prep/phase5/replay_report.html` is the rendering of the 2026-12-08 Windows run: 20 / 20 `REPRODUCED`.

`--lang zh` renders the same page with Chinese UI text and a CJK font stack. The case prose comes from whatever `--plain` file you pass, so a Chinese report needs a translated one (`replay_report_cases_zh.json`, `replay_report_cases_zh3.json`). Without the flag the output is the English page, byte for byte:

```bash
python prep/phase5/build_replay_report.py \
  --results ~/replay/replay-results.json \
  --logs    ~/replay/logs \
  --plain   prep/phase5/replay_report_cases_zh.json \
  --lang zh \
  --out     ~/replay/replay_report_zh.html
```

---

## 6. Verifying a replay

A run counts only if all of these are true:

1. **Right tree.** `git rev-parse --short HEAD` matches the pre-fix tree in the table.
2. **Right test.** The failing test names match the ones in the table, not a collection/setup error.
3. **Right reason.** The base failure is the reported behaviour. A missing module, missing export, or syntax error is not a behavioural failure.
4. **Same test both sides.** The transplanted test file is byte-identical on base and fix (apart from the documented `56667` token change).
5. **Fix passes.** The fix branch passes the same selector, with no new failures elsewhere.

Record at minimum:

```text
case:
date:
OS:
git / python / bun:
pre-fix tree (git rev-parse --short HEAD):
fix ref (git rev-parse --short HEAD):
command:
base result (counts + first failing assertion):
fix result:
verdict:
deviations:
```

Small counts can differ by platform or by a rebased PR head. The invariant is the named failing test and the FAIL→PASS direction. If a count differs, check that you are on the recorded tree before treating it as a discrepancy.

PR heads move. `git fetch origin pull/<n>/head:pr<n>` resolves the current head; force-pushes can make it differ from the recorded fix commit. Record the SHA you actually tested. If it differs and the recorded commit is no longer fetchable, report the drift rather than substituting a different fix.

---

## 7. Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `RangeError: Out of memory` loading `psychoscript` | Bun 1.3.14 | `bun upgrade` to 1.4.5 |
| `bun install` fails applying `patches/@silvia-odwyer%2Fphoton-node@0.3.4.patch` | old lockfile under Bun 1.4.5 | run `remove_patch.py`, install, then restore the tree (§4.2) |
| `bun install` fails in Husky's `prepare` script (`copyfile ... .husky/_/h`) | Bun 1.4.5 does not unpack Husky's shell script on Windows | `$env:HUSKY='0'` before installing (both scripts set it) |
| `Cannot find module '@opencode-ai/...'` during a test | wrong dependency era | `bun install` at that case's pre-fix tree (or re-run without `-SkipInstall` / `--skip-install`) |
| `ModuleNotFoundError: tree_sitter_languages` on Python 3.14 | no wheel for 3.14 | set the stub on `PYTHONPATH` (§3.2) or use Python 3.12/3.13 |
| Unicode path assertion fails with `caf\303\251.py` on fix tree too | Git `core.quotePath` differs | check out the recorded tree; the test expects NUL-delimited output after the fix |
| `echo` assertion fails on fix tree | Windows splits words | apply the `56667` token change on both trees (`replay.sh` does it on Windows only) |
| `Export named 'messagesBefore' not found` on `61189` base | expected API-absence on app/TUI | use the client behavioural failures as the evidence; see §4.5 |
| `Refusing to release: lock is compromised` on `54150` fix run | teardown warning | ignore if all four assertions pass |
| `replay.sh: command not found` / `bad interpreter` | copied from Windows without the executable bit, or `env bash` path differs | run it as `bash replay.sh`, or `chmod +x replay.sh` |
| `python3: command not found` on macOS | no Python on `PATH` | install the Xcode Command Line Tools (`xcode-select --install`) or python.org Python 3.12/3.13 |
| `bun: command not found` after installing Bun | `~/.bun/bin` not on `PATH` | `export PATH="$HOME/.bun/bin:$PATH"` in your shell profile |
| `replay.sh` stops with `Bun ... is too old` | Bun older than 1.4.5 | `bun upgrade` |
| `mktemp: illegal option` or similar on an unusual host | non-POSIX userland | use macOS, Linux, WSL or Git Bash; the script targets those |

Long paths, antivirus, and Windows file locks can slow `bun install`; retry once before treating a missing module as a case failure.

---

## 8. Related strict-A cases

The corpus holds **42 strict-A Aider/OpenCode cases**. The BILF matrix covers the first 22: the 20 in this guide plus:

| Case | Where the replay is recorded |
|---|---|
| `AIDER-513` | `prep/phase2/repro_report.md`, `prep/phase1/aider_513_dossier.md` |
| `OPENCODE-54577` | `prep/phase5/reproduction_matrix.md` §1 (maintainer bot artifact) and `prep/phase4/corpus_v1.md` |

The merged-only batch adds the remaining 20 strict-A cases. It is not covered by `replay.ps1` or `replay.sh`; its commands, parent/fix trees and results are in `prep/phase5/grade_a_expansion3_replay.md`, and the English report is `prep/phase5/replay_report_official.html`.

The other harnesses (`CLINE-13550`, `QWEN-16926`, `QWEN-18334`) have their own replay recipes in `prep/phase5/reproduction_matrix.md` §2. They are outside this guide's scope.

Five further OpenCode cases are **A-eligible, not strict-A**: `OPENCODE-57553`, `OPENCODE-64030`, `OPENCODE-66311`, `OPENCODE-63884`, `OPENCODE-62022`.
Do not count them as Grade A or mix them into this replay set.

---

## 9. Machine-readable index

For scripting or cross-checking, each case in `prep/phase5/grade_a_expansion2.json` carries:

- `case_id`, `harness`, `repo`, `issue_url`
- `fix_pr`, `fix_state`, `fix_commit`, `fix_parent`
- `test_files`, `test_evidence`
- `grade`, `grade_basis`, `reproduction_status`
- `replay.status`, `replay.verdict`, `replay.environment`
- `replay.pre_fix_tree`, `replay.fix_tree`, `replay.test`
- `replay.base_result`, `replay.fixed_result`, `replay.notes`

The replay log `prep/phase5/grade_a_expansion2_replay.md` is the human-readable source of truth for the commands and counts in §3 and §4.
