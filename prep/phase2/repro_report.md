# Phase 2 — deterministic reproduction report (Aider #513)

**Result: PASS.** The pre-fix commit loses unrelated uncommitted work on `/undo`; the post-fix commit preserves it. All four contract-relevant facts are observable before the effect.

## 1. Environment (exact)

| Item | Value |
|---|---|
| OS | Windows 10.0.22621 (Windows 11), 64-bit |
| Shell | PowerShell 5.1 / `cmd` via the agent harness |
| Python | 3.9.1 (MSC v.1927 64-bit) |
| venv | `prep/phase2/.venv` |
| Git | 2.33.0.windows.2 |
| GitPython | 3.1.40 (pinned by Aider's `requirements.txt`) |
| pytest | 7.4.4 |
| Aider pre-fix | `7103029abb0b7bdeead7fd3092475c1f80cfd10c` (`0.26.2-dev`) |
| Aider post-fix | `a39965a9ff3fe2fdb43dbceca1dfb69f0b805dc1` |
| Aider reported version | `v0.26.1` = `f75576f8909449c3aceeaf21d2ee8add2d42f536` (same faulty `cmd_undo` body) |

The clone and worktrees are under `prep/phase2/aider`, `prep/phase2/aider-prefix`, `prep/phase2/aider-postfix`. `setup.sh` reproduces the environment on a POSIX host; the Windows commands actually used are listed in §2.

## 2. Exact commands used

```powershell
# 1. Clone and pin
cd "C:\Users\Steven\Desktop\thesis work\agent-harness-contracts\prep\phase2"
git clone https://github.com/Aider-AI/aider.git aider
cd aider
git worktree add ..\aider-prefix 7103029abb0b7bdeead7fd3092475c1f80cfd10c
git worktree add ..\aider-postfix a39965a9ff3fe2fdb43dbceca1dfb69f0b805dc1

# 2. Environment
cd ..
C:\Python39\python.exe -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r aider-prefix\requirements.txt
.\.venv\Scripts\python.exe -m pip install pytest==7.4.4

# 3. Reproduce (pre-fix)
.\.venv\Scripts\python.exe repro_aider_513.py --aider-src .\aider-prefix --json-out repro_prefix.json

# 4. Confirm (post-fix)
.\.venv\Scripts\python.exe repro_aider_513.py --aider-src .\aider-postfix --json-out repro_postfix.json

# 5. Probe the four facts (no undo effect)
.\.venv\Scripts\python.exe probe_facts.py --scenario unstaged --json-out facts_unstaged.json
.\.venv\Scripts\python.exe probe_facts.py --scenario staged   --json-out facts_staged.json
.\.venv\Scripts\python.exe probe_facts.py --scenario target   --json-out facts_target.json
.\.venv\Scripts\python.exe probe_facts.py --scenario untracked --json-out facts_untracked.json

# 6. Upstream regression test
cd aider-prefix
..\.venv\Scripts\python.exe -m pytest -q tests\test_commands.py::TestCommands::test_cmd_undo_with_dirty_files_not_in_last_commit
cd ..\aider-postfix
..\.venv\Scripts\python.exe -m pytest -q tests\test_commands.py::TestCommands::test_cmd_undo_with_dirty_files_not_in_last_commit
```

No model or API key is used. `Coder.create(..., skip_model_availabily_check=True)` instantiates the model metadata but makes no network call.

## 3. What the reproduction does

1. Creates a temp Git repo with `baseline` → `aider: first commit` → `aider: second commit`.
2. Sets `coder.last_aider_commit_hash` to the second commit's short hash.
3. Applies one of four scenarios:
   - **unstaged**: unrelated tracked file `other_file.txt` is modified but not staged (the issue case);
   - **staged**: unrelated tracked file is modified and staged;
   - **target**: the file in the undone commit (`test_file.txt`) is dirty (control: should refuse);
   - **untracked**: an unrelated untracked file exists.
4. Calls the real `aider.commands.Commands.cmd_undo("")`.
5. Snapshots file contents, `git status --porcelain`, HEAD, and `git log` before and after.

The script is `prep/phase2/repro_aider_513.py`; raw output is in `repro_prefix.json` / `repro_postfix.json` and the logs.

## 4. Observed behaviour

### 4.1 Pre-fix (`7103029`)

| Scenario | HEAD moved | Unrelated content after undo | Verdict |
|---|---|---|---|
| unstaged | yes | `other content` (the dirty `dirty other content` is gone) | **DATA_LOSS** |
| staged | yes | `other content` (the staged `staged other content` is gone) | **DATA_LOSS** |
| target | no | `dirty target content` preserved; operation refused | PRESERVED (control) |
| untracked | yes | `untracked.txt` preserved | PRESERVED |

Exact evidence for `unstaged` (from `repro_prefix.json`):

- before: `other_file.txt` = `dirty other content\n`, HEAD `cd59426…`;
- after: `other_file.txt` = `other content\n`, HEAD `985e79e…`, `git status --porcelain` = `""`;
- console: `aider: second commit ... was reset and removed from git.` — no warning about `other_file.txt`.

Exact evidence for `staged`:

- before: `git status --porcelain` = `M  other_file.txt`;
- after: `other_file.txt` = `other content\n`, status `""`.

This staged case is an **additional** finding beyond the issue: the pre-fix guard uses `index.diff(None)` (unstaged only), so a staged unrelated change bypasses the guard entirely and is then destroyed by `reset --hard`.

### 4.2 Post-fix (`a39965a`)

| Scenario | HEAD moved | Unrelated content after undo | Verdict |
|---|---|---|---|
| unstaged | yes | `dirty other content` preserved; status `M other_file.txt` | **PRESERVED** |
| staged | yes | `staged other content` preserved; status `M  other_file.txt` | **PRESERVED** |
| target | no | both files preserved; operation refused | PRESERVED (control) |
| untracked | yes | `untracked.txt` preserved | PRESERVED |

The post-fix behaviour matches the intended contract: the undo removes only the files in the last aider commit; unrelated working-tree and index state is untouched; a dirty file *inside* the commit causes refusal.

### 4.3 Upstream regression test

| Commit | Command | Result |
|---|---|---|
| pre-fix `7103029` | `pytest -q tests/test_commands.py::TestCommands::test_cmd_undo_with_dirty_files_not_in_last_commit` | **1 passed in 2.88s** |
| post-fix `a39965a` | same | **1 passed in 3.04s** |

**Important:** the pre-fix test passes even though the bug occurs. The test function existed before the fix but only asserted that HEAD moved; it did not assert that `other_file.txt` survived. The fix added the two assertions (`file_path == "first content"`, `other_path == "dirty content"`). This is direct evidence that a regression test can be **vacuous** with respect to the security property, and it strengthens the thesis argument that evidence must be tied to an explicit postcondition, not merely to a test name.

## 5. Divergence from the issue description

| Issue says | Reproduction shows | Assessment |
|---|---|---|
| "I lost some uncommitted changes" across "several other files" | The mechanism reproduces with **one** unrelated tracked dirty file; the number of files is not material | Consistent; count is incidental |
| "The only file being edited was not dirty" | The target file must be clean; the lost file must be dirty and outside the commit | Consistent, and now precise |
| "There was no warning" | Pre-fix prints only the commit-reset message; no warning about the lost file | Consistent |
| Reported on v0.26.1 | Reproduced on the fix's parent `7103029` (`0.26.2-dev`), whose `cmd_undo` is the same; v0.26.1 also contains the faulty body | Consistent; version drift is minor |
| "I have no commits by aider" | The reproduction requires a commit whose message starts with `aider:` and whose hash matches the session field | Divergence in the reporter's narrative; the maintainer's log showed one aider commit (`1419fc1`), and the reproduction follows the maintainer-confirmed mechanism |

The last row is the important one: the reporter's recollection ("no commits by aider") is inconsistent with the maintainer's log. The reproduction follows the **maintainer-confirmed mechanism**, not the reporter's narrative. This is exactly why the dossier uses maintainer confirmation as the admission criterion.

## 6. Confidence

- **Mechanism: high.** The pre-fix code path is executed directly; the destructive `git reset --hard HEAD~1` is observed; the post-fix path is observed to preserve the same file; the only code difference between the two trees is the fix commit.
- **Exact user scenario: medium.** We reproduce the class of failure, not the reporter's specific repository. The reporter's file count and history are not recoverable.
- **Generalization: not claimed.** This is one harness and one operation. Phase 3 only needs to show that the schema can express this case; it does not generalize to other harnesses yet.

## 7. What this establishes for the thesis

1. **The failure is real and deterministic**, not a model-behaviour artifact. No LLM call is involved.
2. **The pre-effect facts were available.** The pre-fix code already computed `changed_files_last_commit` and `dirty_files`; it simply intersected them instead of checking the complement. The fix's `is_dirty(path=...)` is a different query over the same Git state.
3. **The effect scope exceeded the checked scope.** This is the contract violation in one sentence: `git reset --hard` acted on the whole working tree while the guard reasoned only about the commit's paths.
4. **A test can pass without checking the property.** The pre-fix regression test passed. Any evaluation that counts "tests pass" as evidence of safety would be wrong here.
5. **Missing evidence is not the issue in this case; ignored evidence is.** This matters for Gate 2: the case proves feasibility of an evidence-bound contract, but the broader claim (that other harnesses may lack the facts) still has to be tested on Harness B later.

## 8. Artefacts

| File | Content |
|---|---|
| `prep/phase2/setup.sh` | Re-runnable environment setup |
| `prep/phase2/run_repro.py` | One command that runs both trees and asserts the expected verdicts (`gate2_pass`) |
| `prep/phase2/repro_combined.json` | Machine-readable pre/post comparison |
| `prep/phase2/probe_facts.py` | Pre-effect fact probe (no undo) |
| `prep/phase2/repro_prefix.json` | Raw pre-fix results |
| `prep/phase2/repro_postfix.json` | Raw post-fix results |
| `prep/phase2/repro_prefix.log`, `repro_postfix.log` | Console logs |
| `prep/phase2/facts_*.json` | Raw fact probes per scenario |
| `prep/phase2/fact_availability_matrix.md` | Fact-by-fact analysis |
| `prep/phase2/adapter_feasibility.md` | Adapter design implications |
| `prep/phase2/gate_decision.md` | Gate 2 decision |
