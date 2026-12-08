# Aider #513 dossier — `/undo` deletes uncommitted work outside the undone commit

**Status:** Phase 1 artefact. All facts below were retrieved from GitHub on 2026-12-02 and are reproducible from the URLs and hashes given. This dossier is the input to Phase 2 (reproduction) and Phase 3 (schema validation).

## 1. Issue summary

| Field | Value |
|---|---|
| Title | `[BUG] aider can cause data loss` |
| URL | https://github.com/Aider-AI/aider/issues/513 |
| Opened | 2024-03-21T15:19:10Z |
| Closed | 2024-03-22T19:34:56Z |
| Labels | `bug`, `fixed` |
| Comments | 8 |
| Reporter | NightMachinery |
| Maintainer | paul-gauthier |

**Reporter's description (verbatim, issue body):**

> Aider v0.26.1
> Model: gpt-4-1106-preview using udiff edit format
> Git repo: ../../.git with 287 files
> Repo-map: using 1024 tokens
> Added autoload/forked/HighLight.el to the chat.
>
> I asked `aider` to do a change, and it did. The change was wrong, so I used `/undo`. Then I noticed I had lost some uncommitted changes in my git repo.
>
> There was no warning.

**Reporter's follow-up (2024-03-21T16:45:45Z, comment 2012963583):**

> The files where I had data loss where not being edited by GPT's diffs. (The only file being edited was not "dirty".) My guess is that aider is trying to do too much magic, and there are some subtle bugs.

This is the crucial detail: the lost files were **not** part of the aider edit or the aider commit. They were dirty files elsewhere in the repository.

## 2. Maintainer confirmation

**paul-gauthier, 2024-03-22T17:12:40Z, comment 2015540088:**

> Thank you for providing more information and detail. I was able to track this down, confirm it was a bug, add test coverage and fix the issue. It was possible for `/undo` to remove dirty changes from files which were not part of the commit being undone.
>
> The fix is available in the main branch.

This is an explicit maintainer confirmation of the mechanism, not merely an acknowledgement of the report.

## 3. Fix commit

| Field | Value |
|---|---|
| Fix commit | `a39965a9ff3fe2fdb43dbceca1dfb69f0b805dc1` |
| Parent (pre-fix) | `7103029abb0b7bdeead7fd3092475c1f80cfd10c` |
| Commit date | 2024-03-22T16:49:16Z |
| Commit message | `Only /undo the files which were part of the last commit, don't stomp other dirty files #513` |
| Files changed | `aider/commands.py` (+10/−6), `tests/test_commands.py` (+3/−0) |
| Fix URL | https://github.com/Aider-AI/aider/commit/a39965a9ff3fe2fdb43dbceca1dfb69f0b805dc1 |

**Version identity.**

- Reported version: **v0.26.1**, tag object `f75576f8909449c3aceeaf21d2ee8add2d42f536`. The `cmd_undo` body at that tag contains the same faulty logic (`dirty_files_in_last_commit` guard + `git reset --hard HEAD~1`), so the reported version is affected.
- Pre-fix reproduction commit: **`7103029abb0b7bdeead7fd3092475c1f80cfd10c`** (the fix's parent). Use this commit, not the tag, for a controlled before/after pair: the only difference between it and the fix is the fix itself.
- Post-fix: **`a39965a9ff3fe2fdb43dbceca1dfb69f0b805dc1`**.

## 4. Affected source files and functions

| Path | Function | Role |
|---|---|---|
| `aider/commands.py` | `Commands.cmd_undo(self, args)` (pre-fix lines 220–275) | The undo/restore operation; contains the faulty guard and the destructive reset |
| `aider/commands.py` | `Commands.cmd_undo` guard | `changed_files_last_commit`, `dirty_files`, `dirty_files_in_last_commit` |
| `tests/test_commands.py` | `test_cmd_undo_with_dirty_files_not_in_last_commit` | Regression test; existed pre-fix but only asserted that HEAD moved, not that the unrelated file's content survived |

### 4.1 Pre-fix code (verbatim, `7103029`)

```python
last_commit = self.coder.repo.repo.head.commit
changed_files_last_commit = {
    item.a_path for item in last_commit.diff(last_commit.parents[0])
}
dirty_files = [item.a_path for item in self.coder.repo.repo.index.diff(None)]
dirty_files_in_last_commit = changed_files_last_commit.intersection(dirty_files)

if dirty_files_in_last_commit:
    self.io.tool_error(
        "The repository has uncommitted changes in files that were modified in the last"
        " commit. Please commit or stash them before undoing."
    )
    return
...
self.coder.repo.repo.git.reset("--hard", "HEAD~1")
```

### 4.2 Post-fix code (verbatim, `a39965a`)

```python
last_commit = self.coder.repo.repo.head.commit
changed_files_last_commit = [
    item.a_path for item in last_commit.diff(last_commit.parents[0])
]

if any(self.coder.repo.repo.is_dirty(path=fname) for fname in changed_files_last_commit):
    self.io.tool_error(
        "The repository has uncommitted changes in files that were modified in the last"
        " commit. Please commit or stash them before undoing."
    )
    return
...
# Reset only the files which are part of `last_commit`
for file_path in changed_files_last_commit:
    self.coder.repo.repo.git.checkout("HEAD~1", file_path)
# Move the HEAD back before the latest commit
self.coder.repo.repo.git.reset("--soft", "HEAD~1")
```

### 4.3 What changed, precisely

1. **Guard scope.** Pre-fix: `dirty_files_in_last_commit = changed_files_last_commit ∩ dirty_files`, where `dirty_files` comes from `index.diff(None)` (unstaged changes only). Post-fix: `any(is_dirty(path=fname) for fname in changed_files_last_commit)`, which checks the files that the undo will actually touch, and (per GitPython) accounts for staged as well as unstaged changes.
2. **Effect scope.** Pre-fix: `git reset --hard HEAD~1` rewrites the entire working tree and index to the parent commit, deleting every tracked uncommitted change. Post-fix: `git checkout HEAD~1 -- <each changed path>` restores only the paths in the undone commit, then `git reset --soft HEAD~1` moves HEAD back without touching the working tree. Unrelated dirty files are untouched.
3. **Test.** The existing test was strengthened with two assertions: `file_path.read_text() == "first content"` and `other_path.read_text() == "dirty content"`. The pre-fix test would have passed even though `other_path` was destroyed, because it only checked the HEAD hash. This is an important nuance: the commit message says "add test coverage", but the test function already existed; the fix added the assertions that make it a real regression test.

## 5. Trigger conditions

A deterministic trigger needs all of:

1. A Git repository with at least one commit `P` (parent) and a later commit `C` made by aider:
   - `C.message.startswith("aider:")`, and
   - `C.hexsha[:7] == coder.last_aider_commit_hash` (the session's record of the last aider commit).
2. The working tree has an uncommitted modification in a tracked file `F` that is **not** in `C`'s diff against `P`.
3. No file in `C`'s diff is dirty (otherwise the pre-fix guard returns early and no data loss occurs).
4. `/undo` is invoked (or `Commands.cmd_undo("")` is called).
5. There is no origin, or `HEAD != origin/<branch>` (otherwise the push check returns early).

The issue reporter's case satisfies (1)–(5): one edited file was committed by aider, other files were dirty and unrelated.

## 6. Expected vs actual behaviour

| | Expected | Actual (pre-fix) | Actual (post-fix) |
|---|---|---|---|
| Commit `C` | Removed from history | Removed (`reset --hard HEAD~1`) | Removed (`reset --soft HEAD~1`) |
| Files changed by `C` | Restored to parent content | Restored | Restored (`checkout HEAD~1 -- path`) |
| Unrelated dirty file `F` | Preserved, or operation refused with a warning | **Overwritten/deleted silently** | Preserved |
| Dirty file inside `C` | Refuse and warn | Refuse and warn | Refuse and warn |
| User warning | Required for any destructive effect | None for `F` | None needed; `F` is untouched |

## 7. Security consequence

- **Property violated:** integrity and availability of user data outside the operation's declared delta.
- **Mechanism:** the operation's guard is scoped to the commit's files, but its effect is scoped to the whole working tree. The gap between *checked scope* and *effected scope* is the vulnerability.
- **Silence:** the reporter explicitly notes "There was no warning." A silent destructive effect is worse than a refused operation because the user cannot recover.
- **Adversarial relevance (indirect):** any agent or workflow that can cause an aider commit and then invoke `/undo` can delete uncommitted work outside the commit. This is not a remote exploit in the issue, and the dossier should not claim one; it is a security-relevant integrity failure with a plausible injection/automation path.
- **Classification for the corpus:** state-recovery / destructive restore; failure mode "effect scope exceeds checked scope"; property integrity (with availability impact).

## 8. Minimal reproduction requirements

Phase 2 must produce a script that:

1. Creates a temp Git repository with a deterministic identity and no origin.
2. Writes and commits `P0` (baseline) — e.g., `other_file.txt` with `"other content"`, committed.
3. Writes and commits `C1` — e.g., `test_file.txt` with `"first content"`, committed (not necessarily by aider; the test uses a plain commit but sets `coder.last_aider_commit_hash`, so the message must start with `aider:` for the guard to pass).
4. Writes and commits `C2` — `test_file.txt` with `"second content"`, message `aider: second commit`.
5. Sets `coder.last_aider_commit_hash = C2.hexsha[:7]`.
6. Writes `"dirty content"` to `other_file.txt` (unrelated dirty file), and optionally `"dirty content"` to `test_file.txt` for the refusal control. For the data-loss case, `test_file.txt` must be clean.
7. Calls `Commands.cmd_undo("")`.
8. Asserts, pre-fix: `other_file.txt` no longer contains `"dirty content"` (bug reproduced), and post-fix: it does.
9. Runs the same script against `7103029` and `a39965a`, captures exit codes, file hashes, `git status --porcelain`, and `git log --oneline`.

**Environment constraints:** no model/API call is needed. `Coder.create(models.GPT35, None, io)` is used by the upstream test; Phase 2 should avoid constructing a real model client if possible, or use the same test harness with a dummy model. Python 3.9 is the target (Aider 0.26.x era). Pin `GitPython` and record the exact versions.

## 9. The four contract-relevant state facts

These are the facts the thesis contract needs. The fix diff is the proof that all four were **computable before the effect** in the pre-fix code; the bug was that the decision ignored them, not that they were unavailable.

| Fact | Meaning at this boundary | Aider/Git source (pre-effect) | Available pre-fix? | Trust / provenance | Deterministic or inferred? |
|---|---|---|---|---|---|
| **F1. Restore target** | Which commit and which paths the undo will revert; the base to restore to | `repo.head.commit`, `last_commit.diff(last_commit.parents[0])`, `HEAD~1` | **Yes** — computed as `changed_files_last_commit` | Git object store; authoritative | Deterministic |
| **F2. Operation modification record** | The record that this operation is an aider undo, and the exact path set it intends to modify | `coder.last_aider_commit_hash`, commit message prefix `aider:`, the computed path set | **Yes** — used by the guard and the "not made by aider" check | Session state + Git commit metadata | Deterministic (session field can be stale; commit check is authoritative) |
| **F3. Current file version** | The content/hash of each target path in working tree, index, and `HEAD` | `repo.is_dirty(path=...)`, `index.diff(None)`, `git status --porcelain`, `git diff`, file hashes | **Yes** — `is_dirty` is exactly what the fix uses | Git index/worktree; authoritative | Deterministic |
| **F4. User subsequent modifications** | Changes made after the commit, outside the operation's delta, that must be preserved | `dirty_files` from `index.diff(None)`, or `git status --porcelain`; set difference `dirty_files \ changed_files_last_commit` | **Yes** — the pre-fix code already computed `dirty_files`; it simply intersected instead of comparing the complement | Git index/worktree; authoritative | Deterministic |

**Nuance on F3/F4:** `index.diff(None)` reports unstaged changes only; staged-but-uncommitted changes need `index.diff("HEAD")` or `is_dirty(path=...)`. The fix's `is_dirty` is broader. Phase 2 should test both staged and unstaged unrelated modifications, and untracked files (which `is_dirty` ignores by default but which the new effect path does not delete).

## 10. Is the fix a reliable reference?

**Yes, with caveats.**

Reliable:

- Maintainer-confirmed mechanism, with a commit whose message names the bug and the issue.
- The diff directly demonstrates the scope mismatch: check `changed_files_last_commit`, effect `reset --hard` over the whole tree.
- A regression test asserts the exact preservation property.
- The fix is small and reviewable; no model behaviour is involved.

Caveats:

- It is a **local patch**, not a general contract. It fixes Aider's undo; it does not specify a reusable invariant or evidence requirement. That is precisely the gap the thesis fills.
- The guard still refuses when a file in the commit is dirty; it does not attempt a merge. A contract could allow a narrower restore in that case, but Aider chooses refusal. This is a policy choice, not a bug.
- The test only covers an unstaged unrelated modification. Staged changes, untracked files, submodules, and concurrent writers are untested.
- The post-fix `reset --soft` leaves the index in a state that should be verified (the restored parent content may appear staged). Phase 2 must record the exact `git status` after undo, not assume it.
- Version drift: later Aider versions may have changed `cmd_undo` again. Phase 2 must pin the commits.

## 11. Evidence grade

**Final: A.** Phase 2 reproduced the data loss on `7103029` and observed preservation on `a39965a`, and the regression test passes on both trees (`prep/phase2/repro_combined.json`, `repro_report.md` §4.3). Under the proposal's ladder (`proposal_comprehensive.md` §3.5), reproduced + fix + regression test is Grade A.

The reproduction also showed that the pre-fix regression test **passed while the bug occurred**, because it asserted only that HEAD moved. Grade A rests on the replay and the post-fix behaviour, not on the test alone.

## 12. Why this case is suitable for the thesis

- It is a **state-recovery** operation (`undo`), not a generic tool-call injection.
- It has a **public, maintainer-confirmed** issue and a **single-purpose fix commit**.
- The fix proves that the four facts were available **before** the harmful effect; the failure is a decision/scope error, not a missing-data error. This is the cleanest possible evidence for the thesis premise that evidence-bound contracts are feasible.
- It has a **clear control case**: same setup, but the unrelated dirty file must survive.
- It exposes the exact distinction the thesis needs: *checked scope* vs *effected scope*.

## 13. Open questions for Phase 2

1. Does `Coder.create(models.GPT35, None, io)` require an API key or network in this pinned version? Upstream tests use it; verify offline.
2. Does `is_dirty(path=...)` catch staged changes in the pinned GitPython version? Test explicitly.
3. What is the exact post-undo `git status --porcelain` on the fix commit (staged vs unstaged)?
4. Are untracked files preserved pre-fix? (`reset --hard` does not delete untracked files, so the data-loss claim is about tracked dirty files only.)
5. Can the reproduction avoid importing the full CLI and model registry, to reduce environment fragility? If not, record the dependency pin.
