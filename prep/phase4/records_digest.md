## Aider-AI/aider#513 (issue) — [BUG] aider can cause data loss

- state: **closed**  created: 2024-03-21T15:19:10Z  closed: 2024-03-22T19:34:56Z  merged: None
- url: https://github.com/Aider-AI/aider/issues/513
- author: NightMachinery  comments: 8  labels: ['bug', 'fixed']


### Body

```
Aider v0.26.1
Model: gpt-4-1106-preview using udiff edit format
Git repo: ../../.git with 287 files
Repo-map: using 1024 tokens
Added autoload/forked/HighLight.el to the chat.
```

I asked `aider` to do a change, and it did. The change was wrong, so I used `/undo`. Then I noticed I had lost some uncommitted changes in my git repo.

There was no warning.



### Comments


**paul-gauthier** (2024-03-21T16:07:33Z):

Thanks for trying aider and filing this issue.

Aider takes great care to commit any pending edits to the before making any changes itself. See the FAQ for more details:
https://aider.chat/docs/faq.html#how-does-aider-use-git

Can you be more clear and specific about exactly what you think happened?


**NightMachinery** (2024-03-21T16:45:45Z):

> Aider takes special care if GPT tries to edit files that already have uncommitted changes (dirty files). Aider will first commit any preexisting changes with a descriptive commit message. This keeps your edits separate from GPT’s edits, and makes sure you never lose your work if GPT makes an inappropriate change.

Looking at my git history, I have no commits by aider. The one commit it made was undoed and so it doesn't show when I do:
```
git log --graph --pretty=format:'%Cred%h%Creset %C(yellow)%ad%Creset %Cgreen(%cr)%Creset %s %C(yellow)%d%Creset %C(bold blue)<%an>%Creset' --date=short --abbrev-commit --all
```


The files where I had data loss where not being edited by GPT's diffs. (The only file being edited was not "dirty".) My guess is that aider is trying to do too much magic, and there are some subtle bugs. 

I suggest adding a `--strict` mode where aider will refuse to do anything when the repo is dirty at all. 


**NightMachinery** (2024-03-21T16:52:37Z):

Here are the log files where the data loss happened:
[.aider.chat.history.md](https://github.com/paul-gauthier/aider/files/14704501/default.aider.chat.history.md)



**paul-gauthier** (2024-03-21T17:01:15Z):

Aider is very very careful about ensuring it never causes loss of your manual work. It's been a core principal since the project started.

The log you sent show that aider applied edits to `autoload/forked/HighLight.el` and then you did `/undo` to remove them.

```
> Applied edit to autoload/forked/HighLight.el
> Commit 1419fc1 aider: Refactored `hlt-highlight-regexp-region` to return a list of overlays created for highlighting.
...
#### /undo
...
The above commit 1419fc1 was reset and removed from git.
```

It does not appear to have touched any other files in the repo. Aider always prints "Applied edit to xxxx" if it edits a file. Grepping the log you sent only shows that one edit was made.


**NightMachinery** (2024-03-22T08:19:58Z):

@paul-gauthier Well, I have had data loss across several other files in this project. And this is the first time ever I have had such a data loss. So I am sure this is aider's fault. I can send further logs if they are stored somewhere.


**paul-gauthier** (2024-03-22T17:12:40Z):

Thank you for providing more information and detail. I was able to track this down, confirm it was a bug, add test coverage and fix the issue. It was possible for `/undo` to remove dirty changes from files which were not part of the commit being undone.

The fix is available in the main branch. You can get it by installing the latest version from github:

```
python -m pip install --upgrade git+https://github.com/paul-gauthier/aider.git
```

If you have a chance to try it, let me know if it works better for you.


**NightMachinery** (2024-03-22T17:28:26Z):

@paul-gauthier Thanks. I have updated.

I still prefer having the `--strict` option, as I usually have a lot of uncommitted changes. I use `git add -p` every month or so to create multiple commits in one go. So I am very adverse to data loss, and I prefer `aider` just refusing to work on a dirty codebase.


**paul-gauthier** (2024-03-22T17:43:34Z):

Your use case is fairly unusual, but you could just run aider via a shell script if you want it to refuse to run on a dirty repo:

```bash
if git diff-index --quiet HEAD --; then
    # The repository is clean
    aider $* 
else
    echo "Repository is dirty"
    exit 1
fi
```


### Timeline links

- referenced: https://api.github.com/repos/Aider-AI/aider/commits/a39965a9ff3fe2fdb43dbceca1dfb69f0b805dc1 
- closed:  


---

## anomalyco/opencode#54026 (issue) — Reverting a message restores the whole worktree and discards other sessions' uncommitted changes

- state: **open**  created: 2026-10-08T22:40:48Z  closed: None  merged: None
- url: https://github.com/anomalyco/opencode/issues/54026
- author: Pyrdon  comments: 4  labels: ['reproduced', 'severity:high']


### Body

### Description

## Summary
Reverting a message restores the entire shared working tree to the snapshot
taken at that message, silently discarding uncommitted changes made by other
sessions. The revert is not scoped to the files the reverted message changed.

## Expected Behavior
Reverting a message should only restore the files that message (and any later
ones) changed. It should not touch files the message never wrote, and it should
warn before discarding uncommitted changes from other sessions.

## Actual Behavior
The whole working tree was restored to the snapshot at the reverted message.
Six files unrelated to the reverted message were overwritten (undoing Session A's
edits) and a test file was deleted. No warning was shown.

## Additional Context
- Server log (UTC; local is +02:00):
  `timestamp=2026-10-08T21:25:40.821Z level=INFO run=0b819a15 message=session.revert.stage sessionID=ses_f11c69a3fffesDjJhY4qNeB0KY messageID=msg_11c7818fc0012kExKO5arsoAsj files=undefined http.span=1 role=server`
- The overwritten files' mtimes fell ~0.1s after that line (23:25:40.9-41.1
  local). Those mtimes have since been overwritten by restoring the files.
- Revert API surface: `POST /api/session/:sessionID/revert/stage`,
  `POST /api/session/:sessionID/revert/commit`,
  `DELETE /api/session/:sessionID/revert`. The stage endpoint accepts an
  optional `files` list; the client call passed none, so the restore was
  unscoped.
- The reverted message id (`msg_11c7818fc0012kExKO5arsoAsj`) is no longer present
  in the session store after the revert.
- Session B is a plan session; every assistant reply in it is `agent=plan`, and
  no `edit`/`write` tool appears in its stored messages. It did run `shell` and
  `subagent` tools, so whether the reverted message itself wrote anything could
  not be confirmed — but the unrelated files it rolled back prove the restore
  was not scoped to that message.
- Frequency: observed once, but the mechanism is deterministic.


### Plugins

opencode-mem

### OpenCode version

2.0.23

### Steps to reproduce

1. Open two sessions on the same repository/worktree:
   - Session A: working normally, with uncommitted edits.
   - Session B: a plan-mode session.
2. In Session B, send a message by mistake, then revert that message via the
   client UI so it does not pollute the context.
3. Inspect Session A's working tree.

### Screenshot and/or share link

_No response_

### Operating System

 Linux 6.1.0-32-amd64

### Terminal

OpenChamber web UI (@openchamber/web)


### Comments


**opencode-agent[bot]** (2026-10-08T22:46:03Z):

Thanks for the detailed report. I was able to reproduce this on 2.0.23, and it still happens on the latest `v2` (`b5c43a44`).

What I ran (script below):
1. A session runs a step that only calls a read-only `shell` command (`ls`).
2. While that step is running, something else (here a separate writer standing in for your Session A) changes a tracked file and creates a new file in the same worktree.
3. Reverting the message through `POST /session/:id/revert/stage`, with no `files` (the same call the web UI makes), puts the edited file back to its old content and deletes the new file, with no warning.

The revert isn't restoring the whole worktree. It only restores the files recorded for each step. The problem is that this file list comes from comparing snapshots of the whole worktree taken at the start and end of the step, so anything another session changed during that step gets counted as this session's change and is then rolled back.

Related issues:
- #44511: the v2 snapshot redesign, which names this exact cause (changes from another session during a step being attributed to the assistant and overwritten by revert)
- #33940: the same symptom reported on v1
- #49732, #53560, #395
…[3923 chars omitted]


**AtomicFS** (2026-10-20T10:07:08Z):

Related to #55121, where a LLM only reading a file will cause `undo` command to revert user-made changes.

Steps to reproduce:
1. Ask LLM to read file without making any changes
2. Make manual change by hand
3. Run /undo command
4. Your manual changes were undone


**Jackdrakes** (2026-10-25T18:04:57Z):

I’d like to investigate and implement a fix for this. I plan to reproduce the race between an active turn, an external file edit, and /undo, then add a regression test ensuring user-authored changes are not reverted. I’ll first inspect the undo snapshot/patch tracking logic and propose the smallest conflict-safe fix.


**aarock1234** (2026-11-20T07:22:10Z):

Still happening to me on Windows


### Timeline links

- cross-referenced: https://github.com/anomalyco/opencode/issues/55121 Running UNDO command reverts changes done by hand
- cross-referenced: https://github.com/anomalyco/opencode/issues/56395 snapshot: session restore can rewind a live checkout, index and worktree together, so the next commit publishes unrelated reverts
- cross-referenced: https://github.com/litang9/big_model_radar/issues/606 📊 AI CLI 工具社区动态日报 2026-10-26
- cross-referenced: https://github.com/amortized-ai/amortized/pull/534 feat(phases): subagent phase-liveness adjudicator + stall nudge
- cross-referenced: https://github.com/anomalyco/opencode/issues/41399 Cross-session file change leak: "Files Changed" panel shows modifications from other sessions in the same directory
- cross-referenced: https://github.com/anomalyco/opencode/issues/64030 core: revert does not restore file changes — snapshot repo never receives a commit (HEAD empty)
- cross-referenced: https://github.com/anomalyco/opencode/pull/64359 fix(core): revert background subagent file changes
- cross-referenced: https://github.com/anomalyco/opencode/pull/65370 fix(core): scope revert to delegated subagent steps
- cross-referenced: https://github.com/anomalyco/opencode/pull/66198 fix(core): restore files from the reverted assistant message


---

## anomalyco/opencode#54577 (issue) — [BUG] Reverting a message deletes its files once the snapshot is pruned (data loss, v1)

- state: **open**  created: 2026-10-11T18:37:46Z  closed: None  merged: None
- url: https://github.com/anomalyco/opencode/issues/54577
- author: Nowaker  comments: 1  labels: ['reproduced', 'severity:high']


### Body

**Critical: data loss, affects v1 (1.19.0 and earlier).**

### Description

Reverting a message whose turn changed files (`/undo`, or **Revert** in the message actions) **deletes** those files when the snapshot store no longer has the turn's snapshot. The log says `file did not exist in snapshot, deleting`, but the files did exist. Their current content, including any edits made since the turn, is gone.

The snapshot store loses snapshots on its own: snapshot trees have no refs, and `Snapshot.cleanup()` runs `git gc --prune=7.days` on the store. Committed content survives only because the store borrows the project's object database through alternates. A snapshot taken while anything in the worktree was uncommitted exists only in the store, so a week later it is pruned. Reverting any turn from before that point deletes every file the turn touched. A store recreated for a moved or re-cloned worktree (the store is keyed by the worktree path) has the same effect.

Cause, in `packages/opencode/src/snapshot/index.ts` `revert()`: after `git checkout <hash> -- <file>` fails, the code runs `git ls-tree <hash> -- <file>` and deletes the file unless ls-tree printed an entry:

```ts
if (tree.code === 0 && tree.text.trim()) { /* keeping */ return }
yield* Effect.logInfo("file did not exist in snapshot, deleting", ...)
yield* remove(op.file)
```

When the tree object is missing, ls-tree exits 128 (`fatal: not a tree object`) or 1 (`error: Could not read <subtree>`). That exit says nothing about whether the file existed, yet it falls through to the delete. The batched path hands a failed ls-tree to the same single-file path.

Related reports that may share this cause: #3148, #51360.

### Plugins

None

### OpenCode version

1.19.0 (v1)

### Steps to reproduce

1. In a git repository, leave any change uncommitted (for example an untracked `draft.txt`).
2. Ask the agent to edit `notes.txt`; it does.
3. Wait seven days for `cleanup()`, or prune the store now: `git --git-dir ~/.local/share/opencode/snapshot/<project-id>/<worktree-hash> gc --prune=now`.
4. Edit `notes.txt` yourself.
5. `/undo` that message.

`notes.txt` is deleted, and so is your edit from step 4. Expected: the file is restored, or, when its earlier content is no longer available, left as it is with a notice. A revert must never delete a file it cannot prove was absent.

### Screenshot and/or share link

Log line from step 5:

```
level=INFO message="file did not exist in snapshot, deleting" file=<project>/notes.txt hash=<snapshot>
```

### Operating System

Arch Linux

### Terminal

tmux

This issue is AI 
…[68 chars omitted]


### Comments


**opencode-agent[bot]** (2026-10-11T18:41:14Z):

Thanks for the detailed report. I can confirm this on **1.19.0**.

How I reproduced it (no TUI needed):
1. A git repo with a committed `notes.txt` and an untracked `draft.txt`.
2. The agent (a mock provider) writes to `notes.txt` via `opencode run`.
3. Prune the snapshot store (`git reflog expire --expire=now --all` + `git gc --prune=now` on `~/.local/share/opencode/snapshot/*/*`).
4. Edit `notes.txt` by hand.
5. Revert the user message (the same revert `/undo` uses).

`notes.txt` is deleted along with the manual edit, and the log shows `file did not exist in snapshot, deleting`. Without the prune step, the same revert restores the file correctly, so the pruned snapshot is what triggers the delete. The script below reproduces it.

Related: #46783 (undo deleting a file that really was absent from the snapshot) and #51360. I've passed this to the maintainers as a v1 data-loss bug.

<details><summary>Reproduction script (repro.sh)</summary>

```sh
#!/usr/bin/env bash
# Repro for #54577 on opencode-ai@1.19.0: revert deletes a file once the turn's snapshot is pruned.
set -euo pipefail
D=$(cd "$(dirname "$0")" && pwd)
export HOME=$(mktemp -d)   # isolated opencode data dir
P=$(mktemp -d)
…[1872 chars omitted]


### Timeline links

- cross-referenced: https://github.com/anomalyco/opencode/pull/54578 fix(snapshot): never delete a file whose earlier content is not stored
- referenced: https://api.github.com/repos/Nowaker/opencode/commits/69ec5e063c06ea0d49c1bf1922f99bfbd0b711fb 
- referenced: https://api.github.com/repos/Nowaker/opencode/commits/10427099f1c28d627e999fda21ac8f8ae43fc42f 
- cross-referenced: https://github.com/lihaokun/opencode/issues/70 撤回时若该轮快照已被清理，会把那一轮改过的文件直接删除（数据丢失）
- cross-referenced: https://github.com/anomalyco/opencode/issues/55509 [BUG] Snapshot revert silently rewinds workspace files with no store-state guard (Windows desktop, v1)
- cross-referenced: https://github.com/VISWA00723/opencode/pull/1 fix(snapshot): preserve files on revert when snapshot was pruned
- cross-referenced: https://github.com/anomalyco/opencode/pull/63475 fix(opencode): keep files on revert when snapshot is missing


---

## anomalyco/opencode#54578 (pr) — fix(snapshot): never delete a file whose earlier content is not stored

- state: **closed**  created: 2026-10-11T18:39:35Z  closed: 2026-11-11T22:23:38Z  merged: None
- url: https://github.com/anomalyco/opencode/pull/54578
- author: Nowaker  comments: 2  labels: ['automated-pr-cleanup']

- base: v1  head: revert-keep-missing  merge_commit: 2bdb9361d0ff31225b0737ddbb7a7facd954b811


### Body

### Issue for this PR

Closes #54577

### Type of change

- [x] Bug fix
- [ ] New feature
- [ ] Refactor / code improvement
- [ ] Documentation

### What does this PR do?

Critical data-loss fix for v1. Reverting a message deletes every file its turn touched once the snapshot store no longer has that turn's snapshot. `cleanup()` prunes unreferenced snapshot trees after seven days, and any snapshot taken with uncommitted changes in the worktree is unreferenced. The files are deleted along with every edit made to them since the turn.

The cause is in `Snapshot.revert`: when `git checkout <snapshot> -- <file>` fails, it asks `git ls-tree <snapshot> -- <file>` and deletes the file unless ls-tree printed an entry. A missing tree makes ls-tree fail (exit 128, or 1 for a missing subtree), and that failure was treated as "the file did not exist".

- A file is deleted only when ls-tree succeeds and lists nothing, so the snapshot positively records it as absent. That case keeps working as before: a revert still removes files the turn created.
- Otherwise the file is left as it is, logged as a warning, and returned from `Snapshot.revert`, which now returns the files it kept.
- `SessionRevert.revert` names the kept files in a `session.error`, so the TUI, which shows those as a notice, says: `Revert kept 1 file as is because the snapshot store no longer has the earlier version: notes.txt`. The messages are still reverted.

### How did you verify your code works?

- `bun typecheck` in `packages/opencode` and `packages/tui`; `bun test test/snapshot test/session/revert-compact.test.ts test/session/session.test.ts test/server/httpapi-session.test.ts`: 95 pass.
- New tests garbage-collect the snapshot store with `git gc --prune=now`, which is what `cleanup()` does a week later, and then revert. `Snapshot.revert` keeps a modified file and a new file and returns both. `SessionRevert.revert` keeps the file and publishes the notice naming it. Both fail without the fix: the files are deleted. A third test checks that a readable snapshot still deletes a file it records as absent and reports nothing.
- An isolated TUI (scratch config and data dirs, throwaway tmux socket) against a fake OpenAI-compatible provider that writes `notes.txt` through the `write` tool, with an untracked file in the worktree. I appended my own edit, pruned the store and chose **Revert**. The file kept my edit, and the notice above appeared.

### Checklist

- [x] I have tested my changes locally
- [x] I have not included unrelated changes in this PR

This PR is AI generated, but under direct supervision a
…[27 chars omitted]


### Comments


**github-actions[bot]** (2026-10-11T18:39:59Z):

_The following comment was made by an LLM, it may be inaccurate:_




**github-actions[bot]** (2026-11-11T22:23:38Z):

Automated PR Cleanup

Thank you for contributing to opencode.

Due to the high volume of PRs from users and AI agents, we periodically close older PRs using automated criteria so maintainers can focus review time on the most active and community-supported contributions.

This PR was closed because it matched the following cleanup criteria:

- The PR was created more than 1 month ago
- The PR had fewer than 2 positive reactions
- Positive reactions are counted as thumbs-up, heart, celebration, or rocket reactions on the PR

PRs created within the last month are not affected by this cleanup.

If you believe this PR was closed incorrectly, or if you are still actively working on it, please leave a comment explaining why it should be reopened. A maintainer can review and reopen it if appropriate.

Thanks again for taking the time to contribute.


### Timeline links

- committed:  
- referenced: https://api.github.com/repos/Nowaker/opencode/commits/69ec5e063c06ea0d49c1bf1922f99bfbd0b711fb 
- referenced: https://api.github.com/repos/Nowaker/opencode/commits/10427099f1c28d627e999fda21ac8f8ae43fc42f 
- closed:  
- referenced: https://api.github.com/repos/Nowaker/opencode/commits/da5b8ad5415a0f46cc05e708aad9550e4ff72217 


### Files


- `packages/opencode/src/session/revert.ts` +17/-1

- `packages/opencode/src/snapshot/index.ts` +12/-3

- `packages/opencode/test/session/revert-compact.test.ts` +68/-1

- `packages/opencode/test/snapshot/snapshot.test.ts` +46/-0


### Commits


- `98d128cad08d33a124ec4a34af70228d59ed0005` fix(snapshot): never delete a file whose earlier content is not stored

Reverting a message with file changes runs `git checkout <snapshot> --
<file>` for every patched file. When that checkout failed
…[959 chars omitted]


---

## anomalyco/opencode#63475 (pr) — fix(opencode): keep files on revert when snapshot is missing

- state: **open**  created: 2026-11-12T07:24:13Z  closed: None  merged: None
- url: https://github.com/anomalyco/opencode/pull/63475
- author: VISWA00723  comments: 0  labels: []

- base: v1  head: snapshot-revert-pruned  merge_commit: 897c88eedf281d86c8570a3f6f8bb2935a6a23e7


### Body

### Issue for this PR

Closes #54577

### Type of change

- [x] Bug fix
- [ ] New feature
- [ ] Refactor / code improvement
- [ ] Documentation

### What does this PR do?

Snapshot trees created by `Snapshot.track` have no git refs, so `Snapshot.cleanup` (`git gc --prune=7.days`) eventually prunes older trees (and moving a worktree creates a fresh snapshot store). When reverting a message whose snapshot tree is missing, `git checkout <hash> -- <file>` fails and `single()` in `Snapshot.revert` falls back to `git ls-tree <hash> -- <rel>`. Previously it only kept the file when `tree.code === 0 && tree.text.trim()`, so a missing tree (`tree.code !== 0` with empty stdout) fell through to `remove(op.file)` and deleted every existing file touched in that turn.

This change only deletes a file when `ls-tree` succeeds (`tree.code === 0`) and returns empty output (proving the snapshot tree is readable and the file was absent). When `tree.code !== 0 || tree.text.trim()`, `Snapshot.revert` keeps the file on disk, logs a warning, and returns the kept paths so `SessionRevert.revert` can publish a `Session.Event.Error` listing the files that could not be restored.

### How did you verify your code works?

- Added tests in `packages/opencode/test/snapshot/snapshot.test.ts` verifying that pruning the snapshot store (`git gc --prune=now`) before `snapshot.revert` keeps both modified and newly added files on disk and returns their paths, while readable snapshots still delete newly added files and restore modified ones.
- Added a test in `packages/opencode/test/session/revert-compact.test.ts` verifying that `SessionRevert.revert` after snapshot pruning preserves file contents on disk, updates `session.revert`, and publishes the `Session.Event.Error` naming the kept file.
- Ran `bun test --timeout 30000 test/session/revert-compact.test.ts test/snapshot/snapshot.test.ts` in `packages/opencode` (64 passed, 0 failed), `bun oxlint`, and `bun turbo typecheck`.

### Screenshots / recordings

_Not a UI change._

### Checklist

- [x] I have tested my changes locally
- [x] I have not included unrelated changes in this PR



### Timeline links

- committed:  
- cross-referenced: https://github.com/opensiro/upstream/pull/72 docs(roadmap): record five independent Upstream #58 v0.18 reruns
- cross-referenced: https://github.com/opensiro/upstream/issues/58 Roadmap independent re-run cohort — 23 originals, six-function fresh review


### Files


- `packages/opencode/src/session/revert.ts` +17/-1

- `packages/opencode/src/snapshot/index.ts` +12/-3

- `packages/opencode/test/session/revert-compact.test.ts` +66/-2

- `packages/opencode/test/snapshot/snapshot.test.ts` +44/-0


### Commits


- `61fe7576834a3444c5b37100d5f388a4a8ab7605` fix(opencode): keep files on revert when snapshot is missing


---

## buchenberg/yaah#453 (issue) — Review-session checkpoint/rewind deletes untracked files and directories (incl. scratch role files)

- state: **closed**  created: 2026-10-20T20:23:55Z  closed: 2026-10-20T20:50:38Z  merged: None
- url: https://github.com/buchenberg/yaah/issues/453
- author: buchenberg  comments: 0  labels: ['type::bug', 'priority::medium']


### Body

Review-session checkpoints are git tree snapshots (refs/shepherd/states/<tree>) that include only tracked paths. On fork/rollback/abort rewind, untracked files and dirs are removed. A scratch dir created for a work unit (internal/demo/) vanished on fork, so every variant write then failed with 'no such file or directory' and timed out; a freshly created role file (.agents/roles/demo-scribe.md) was also wiped. Repro: start supervised_task(review:true), create a new untracked dir, fork -> dir gone.


### Timeline links

- closed:  


---

## cline/cline#14367 (issue) — [Bug]: Checkpoint restore reverts uncommitted .gitignore before git clean -fd, permanently deleting untracked files

- state: **open**  created: 2026-09-21T22:22:43Z  closed: None  merged: None
- url: https://github.com/cline/cline/issues/14367
- author: AbubakarMahmood  comments: 5  labels: ['VS Code', 'CLI']


### Body

### Cline Surface
Cline Desktop App (and VSCode Extension / CLI sharing core SDK session versioning)

### Cline Version
Cline Desktop v0.0.32 (Core SDK 3.33.x)

### Beta version
- [ ] I am using a beta version of Cline

### What happened?

Restoring a workspace checkpoint can cause permanent, irrecoverable deletion of local untracked files that were explicitly protected by an uncommitted `.gitignore` rule.

In `applyCheckpointToWorktree` (`sdk/packages/core/src/session/checkpoint-restore.ts` lines 390–415), the execution order of Git commands during a checkpoint restore is:
```typescript
await execFile("git", ["-C", cwd, "reset", "--hard"], { windowsHide: true });
if (capturedUntracked) {
    await execFile("git", ["-C", cwd, "clean", "-fd"], { windowsHide: true });
}
```

When a user or task adds new ignore rules to `.gitignore` without committing them (or when restoring to an earlier checkpoint commit that lacks newly added `.gitignore` rules):
1. `beginWorktreeRestoreTransaction` (`checkpoint-restore.ts:71-83`) runs `git stash push --include-untracked`. Standard `git stash push --include-untracked` stashes untracked files, but **ignores files matching `.gitignore`** (Git requires `--all` / `-a` to stash ignored files). Therefore, all paths ignored by the current working tree's `.gitignore` remain on disk and are **NOT** captured into the stash commit (`^3`).
2. `applyCheckpointToWorktree` runs `git reset --hard`. Because `.gitignore` had uncommitted modifications, `git reset --hard` immediately wipes those changes and **reverts `.gitignore` to the target checkpoint commit state**.
3. `applyCheckpointToWorktree` then runs `git clean -fd`. Because `.gitignore` was just reverted to an earlier state, any untracked directories/files that were previously ignored under the working-tree rules are now seen by Git as **unignored untracked files**.
4. `git clean -fd` permanently deletes these files from disk via Win32 `DeleteFileW` / `RemoveDirectoryW` on Windows (or `unlink` / `rmdir` on POSIX) with **zero Recycle Bin / Trash fallback**.
5. Finally, `git stash apply checkpoint.ref` executes. Because the deleted files were not captured in `checkpoint.ref^3` (they were ignored when the checkpoint was taken), they are never restored.

The files are permanently obliterated with zero recovery path in Git reflog, commits, stashes, or operating system Trash.

### Steps to reproduce

1. Initialize a Git repository with an initial commit:
   ```bash
   git init test-repo && cd test-repo
   git commit --allow-empty -m "initial commit"
   ```
2. Start a Cline task in `tes
…[3902 chars omitted]


### Comments


**linear-code[bot]** (2026-09-21T22:22:48Z):

<!-- linear-linkback -->
<p><a href="https://linear.app/cline-bot/issue/CLINE-3360">CLINE-3360</a></p>


**samvallad33** (2026-10-22T17:44:21Z):

Hi Abubakar,

What tipped you off to this one first, a scratch folder of your own vanishing after a Restore Workspace, or reading through checkpoint-restore.ts?

The part that gets me is the comment in that file saying git clean -fd leaves ignored paths alone, which stops being true once the git reset --hard on the line before it has already rolled .gitignore back. Nobody asked for a delete here, it just falls out of the order of two routine commands, and on Windows there is no Recycle Bin to catch what goes. I have been bitten by a cleanup step that looked just as safe, and what I keep coming back to is having something outside the tool look at each destructive command right before it runs, so a clean about to remove files that were ignored a moment ago has to get past more than the assumption written in that comment. Would a check like that sit well next to your stash --all and trash fallback suggestions, or do you think fixing the ordering alone covers it?

Sam



**maxpaulus43** (2026-10-30T16:53:09Z):

@AbubakarMahmood what if a user wanted to undo a .gitignore change though, and all the files along with it? There have been times where the agents has created a bunch of junk in my repo and also updated the gitignore, and then I restore a checkpoint desiring that all of that junk is deleted.


**buzzedaldrinx86-creator** (2026-11-17T01:23:02Z):

I have a local patch candidate and regression tests for the changed-ignore-rule failure described here, tested against commit `146894b6a42a7a554c6ff37f7bb33fe5122cc33d`.

The existing ignored-file test covers committed, unchanged ignore rules. The additional cases cover rules that disappear during restore, including the transaction path and rollback. In an initial six-case comparison using real Git repositories, the original restore code lost the protected payload in four cases; the unchanged-ignore and two-parent controls passed.

The proposed fix records ignored paths before the transaction stashes the worktree, then carries those paths into the cleanup exclusions used by restore and rollback. Direct restore records its own pre-reset inventory. Paths are repository-relative (`--full-name`) and escaped as literal, anchored ignore patterns. Ordinary untracked checkpoint content still rewinds.

A conservative argument-size check rejects an oversized inventory before mutation, rather than allowing cleanup and rollback to fail with an oversized command line. This means some large-inventory transaction restores will refuse to proceed. Direct commit/two-parent restores that do not clean
…[2685 chars omitted]


**buzzedaldrinx86-creator** (2026-11-17T01:52:35Z):

Follow-up to my earlier comment: the patch has now passed targeted native SDK validation on macOS arm64, using Bun 1.4.2 and Node 26.8.1, against commit `146894b6a42a7a554c6ff37f7bb33fe5122cc33d`.

These runs used the repository’s Vitest runner and SDK dependencies, without the Node loading adapter described previously:

- Builds for `@cline/shared`, `@cline/llms`, `@cline/agents` and `@cline/core`: passed.
- Focused checkpoint-restore, ignored-file regression, session-versioning-service and checkpoint-hook tests: **51 passed across 4 files**.
- Broader session tests (`bun -F @cline/core test:unit src/session`): **187 passed across 18 files**.
- Core typecheck, including smoke typecheck: passed.
- Biome checks on the changed TypeScript files and patch whitespace/consistency checks: passed.

The focused and broader test counts overlap. Native Biome identified formatting issues and an unnecessary regex escape; those are corrected in the updated local patch. No additional functional change was needed in this validation pass.

The regressions cover preservation of pre-restore ignored files through direct restore, transaction restore and rollback, plus unchanged-ignore, two-parent, lite
…[928 chars omitted]


### Timeline links

- cross-referenced: https://github.com/cline/cline/pull/14377 fix(core): guard checkpoint restore from dirty gitignore rules
- cross-referenced: https://github.com/cline/cline/pull/15758 fix(core): preserve pre-restore ignored paths during checkpoint cleanup


---

## cline/cline#15023 (issue) — session.restore permanently deletes gitignored folders — silent data loss

- state: **open**  created: 2026-10-12T09:37:06Z  closed: None  merged: None
- url: https://github.com/cline/cline/issues/15023
- author: pilzprinz  comments: 2  labels: ['beta']


### Body

### Cline Surface

Desktop App

### Cline Version

Cline CLI 3.0.49 (npm package `cline`, Windows), desktop app 0.0.45

### Beta version

- [x] I am using a beta version of Cline

### What happened?

# Title

# Summary

Restoring a session (rewind) from the Cline desktop app permanently deleted a folder that was (a) never tracked by git and (b) explicitly listed in `.gitignore`. The deletion bypassed the Recycle Bin, and no VSS shadow copies existed, so the data was unrecoverable.

# Environment

- Cline CLI 3.0.49 (npm package `cline`, Windows), desktop app 0.0.45
- Windows 10/11, git repo cloned from GitHub
- Folder `textures_sorted/original/` inside the workspace root, listed in `.gitignore` since repo init

# Timeline (local time; from hub-daemon.log, git reflog, NTFS mtimes)

- 2026-10-11 ~23:09 — session `session_1791738542914_sbzt8` created in the workspace (Gemini provider; run failed on quota, no tool calls executed)
- 2026-10-12 00:11:58 — user triggers session restore on that session; hub log: `command: session.restore` (`hubreq_1791742318142_9bu97`), runs ~28 s
- 00:11:58–00:12:02 — writes into `.git/objects`, then reflog entries: `reset: moving to HEAD` (00:12:00) and `cline: checkpoint restore` (00:12:02); `.git/ORIG_HEAD` mtime 00:12:00
- 00:12:05 — `textures_sorted/original/` disappears from disk (parent dir LastWriteTime stamps this second, mid-restore). Recycle Bin empty.
- 00:13:22 — second `session.restore` on the same session; identical reflog pattern (reset + `cline: checkpoint restore`)

The folder was never in any checkpoint pathspec (all four checkpoint-scratch `pathspec` files contain only tracked work files) and never committed (`git log`/`git ls-files` empty for it), because it was gitignored.

# Expected behavior

- Restore should touch only files captured in the checkpoint pathspec.
- Gitignored content was never part of any checkpoint — it must never be cleaned during restore.
- Any deletion of user files should be opt-in and/or go to the Recycle Bin, not permanent.

# Reproduction

1. `git init` a repo; create `data/` with files you care about; add `data/` to `.gitignore`
2. Start a Cline session in the repo; let it edit some file so a checkpoint is created
3. Trigger session restore / rewind from the desktop app
4. `data/` is gone from disk, not in Recycle Bin

# Impact

Permanent loss of the user's original game texture sources. Please scope restore strictly to the checkpoint pathspec and never include ignored/untracked files in cleanup.

### Provider/Model

Probably Step 5 Preview


### Comments


**linear-code[bot]** (2026-10-12T09:37:09Z):

<!-- linear-linkback -->
<p><a href="https://linear.app/cline-bot/issue/CLINE-3603">CLINE-3603</a></p>


**samvallad33** (2026-10-20T15:22:31Z):

Hi pilzprinz,

Is session restore still wiping gitignored folders for you?

I hit the same kind of problem where an agent kept running a command it had been allowed once. If that is what happened on your end, would you want to see something combining memory, authority, and security so every command gets checked before it runs and you can trace what caused a deletion like this one?

If you want to give it a spin, this is all it takes:
npx @vestige/init
It checks each command before it touches your disk and keeps a hash-chained receipt of every decision, so a wipe like the textures folder gets caught and traced instead of vanishing silently.

Sam


### Timeline links

- referenced: https://api.github.com/repos/princejain756/cline/commits/3cb213efdb781f1425c8d7650bdebbe1725c4587 
- cross-referenced: https://github.com/nezhar/ihavebeenclawed/pull/37 Add Cline session restore ignored folder story


---

## cline/cline#15758 (pr) — fix(core): preserve pre-restore ignored paths during checkpoint cleanup

- state: **open**  created: 2026-11-17T02:06:24Z  closed: None  merged: None
- url: https://github.com/cline/cline/pull/15758
- author: buzzedaldrinx86-creator  comments: 3  labels: []

- base: main  head: fix/checkpoint-preserve-ignored-paths  merge_commit: ecd03cb9461c65f574650c2df5bbe6577ed44355


### Body

### Related Issue

**Issue:** #14367

### Description

Checkpoint restoration can remove uncommitted ignore rules before `git clean -fd` runs. Files that were ignored before restoration can then be deleted even though they were never captured in the checkpoint or recovery stash.

Capture ignored paths before the transaction stashes the worktree, carry that inventory through the versioning service, and preserve those paths during restore and rollback cleanup. Direct restore captures its inventory before reset. Exclusions use repository-root paths and escaped literal ignore patterns, including when restoration starts in a subdirectory.

A conservative argument-size guard refuses oversized inventories before mutation so cleanup and rollback cannot both fail from an oversized exclusion command. Direct commit/two-parent restores that do not clean untracked files bypass this guard. This is an intentional availability tradeoff: some large-inventory transaction restores will now refuse to proceed.

Includes eight regression cases, a service-level inventory-forwarding assertion and an architecture note. Ordinary untracked checkpoint content still rewinds; files ignored before restoration are preserved rather than treated as disposable agent output.

### Test Procedure

Native validation on macOS arm64, Bun 1.4.2 and Node 26.8.1, against base `146894b6a42a7a554c6ff37f7bb33fe5122cc33d` with this patch (now commit `e300640f0b6ac7ca1e6c1c19c9da9a3e1f500b3e`):

- Builds for `@cline/shared`, `@cline/llms`, `@cline/agents` and `@cline/core`: passed.
- Focused restore, ignored-file regression, versioning-service and checkpoint-hook tests: **51 passed across 4 files**.
- Broader session tests: **187 passed across 18 files**. Counts overlap with the focused run.
- Core typecheck, including smoke typecheck: passed.
- Biome checks on the four changed TypeScript files: passed after formatting and an unnecessary regex escape were corrected.
- Patch whitespace and reverse-application checks: passed.

Build the listed dependency packages in order with `bun -F PACKAGE build`, then run from `sdk/`:

```sh
bun -F @cline/core test:unit src/session/checkpoint-restore.test.ts src/session/checkpoint-restore.ignored.test.ts src/session/session-versioning-service.test.ts src/hooks/checkpoint-hooks.test.ts
bun -F @cline/core test:unit src/session
bun -F @cline/core typecheck
```

The new real-Git regressions cover direct restore, transaction restore, rollback, unchanged ignore rules, two-parent checkpoints, literal-pattern filenames, repository-subdirectory invocation and oversized invent
…[1149 chars omitted]


### Comments


**greptile-apps[bot]** (2026-11-17T02:06:28Z):

<!-- greptile-status -->
PR author is not in the allowed authors list.


**mintlify[bot]** (2026-11-17T02:06:29Z):

<!-- mintlify-fork-preview-approval -->
### Preview approval required

This pull request comes from a fork, so Mintlify won't build a preview until someone with write access approves commit `e300640`.

[Approve preview](https://github.com/cline/cline/pull/15758/checks?check_run_id=133763115515)


**buzzedaldrinx86-creator** (2026-11-17T02:11:40Z):

Could a maintainer please approve the pending SDK and VS Code CI workflows and review this checkpoint-restore fix? The targeted native tests pass locally; the PR description includes the results and remaining validation limits. Thanks!



### Timeline links

- committed:  


### Files


- `sdk/ARCHITECTURE.md` +1/-0

- `sdk/packages/core/src/session/checkpoint-restore.ignored.test.ts` +220/-0

- `sdk/packages/core/src/session/checkpoint-restore.ts` +66/-9

- `sdk/packages/core/src/session/session-versioning-service.test.ts` +3/-2

- `sdk/packages/core/src/session/session-versioning-service.ts` +10/-1


### Commits


- `e300640f0b6ac7ca1e6c1c19c9da9a3e1f500b3e` fix(core): preserve pre-restore ignored paths during checkpoint cleanup

Related to #14367. Preserve ignored paths across restore and rollback; add regression coverage and a pre-mutation argument-size
…[7 chars omitted]


---

## cline/cline#15761 (pr) — fix(core): restore by the checkpoint's file list instead of sweeping the worktree

- state: **open**  created: 2026-11-17T10:13:02Z  closed: None  merged: None
- url: https://github.com/cline/cline/pull/15761
- author: mkondratek  comments: 1  labels: []

- base: main  head: mk/fix/checkpoint-restore-no-sweep  merge_commit: 6e390706308c38939162c0ea1a8097a6c44502de


### Body

Split out of #14608, where review found it. It does not depend on that PR.

## The bug

Restoring a checkpoint can delete ignored files, and nothing has a copy of them.

Restore takes a safety stash, then runs `git clean -fd`. The stash reverts or removes every uncommitted `.gitignore`. A file that was ignored when the stash was taken can then look like a plain untracked file, and the sweep deletes it. The rollback path runs the same sweep.

Two ways to hit it on `main`:

- A tracked `.gitignore` has an uncommitted rule. The files that rule ignores are deleted.
- The `.gitignore` is untracked. Everything it ignores is deleted, for example `.env` and `node_modules/`.

## The fix

Restore no longer runs `git clean`. It reads ignore rules once, for the safety stash. After that it moves out only the untracked files the checkpoint captured, and it keeps their content until the restore commits. A rollback removes what the checkpoint wrote and puts those files back. No other untracked file is touched.

Which captured files are present is decided by git through a throwaway index. A path behind a symlink, or one that is a directory now, counts as missing. A captured nested repository is left in place.

`beginWorktreeRestoreTransaction` now takes the checkpoint, and `applyCheckpointToWorktree` expects a worktree that the transaction prepared. Neither is exported from the package.

## Behavior change

A captured file that became ignored after its checkpoint is now rewound like every other captured file, and it comes back if the restore is rolled back. On `main` that restore either failed with "already exists" or deleted the file without a copy, depending on how the file became ignored.

## Tests

Fail on `main`, pass here:
- Restore keeps a file that only an uncommitted `.gitignore` rule ignores.
- Restore keeps ignored files when the `.gitignore` itself is untracked.
- A rollback leaves those files alone and removes what the checkpoint wrote, directories included.
- A captured file that is ignored now is rewound.

Guards, pass on both:
- A failed restore leaves ignored files as they were.
- Restore does not follow an ignored symlink to files outside the workspace.
- A captured file that an uncommitted `.gitignore` rule ignores now is still rewound.
- A captured nested repository stays in place.

Two existing tests called `applyCheckpointToWorktree` on its own. They now go through `SessionVersioningService.restoreCheckpoint`, the path hosts use. The two transaction tests pass a checkpoint.



### Comments


**greptile-apps[bot]** (2026-11-17T13:53:24Z):

<!-- greptile_summary -->

<h2><a href="https://app.greptile.com/api/retrigger?id=109617326&amp;sig=3e6853660143ad1288429cb021a7dec2ac64be5989d86867071714a2f1fe4168"><picture><source media="(prefers-color-scheme: dark)" srcset="https://greptile-static-assets.s3.amazonaws.com/badges/RetriggerDark.svg?v=2"><source media="(prefers-color-scheme: light)" srcset="https://greptile-static-assets.s3.amazonaws.com/badges/Retrigger.svg?v=2"><img alt="Retrigger" src="https://greptile-static-assets.s3.amazonaws.com/badges/Retrigger.svg?v=2" align="right"></picture></a><a href="https://app.greptile.com/-/switch-tenant?tenant=cline-org-2&amp;next=%2Fcline%2Fcline%2Fpull%2F15761&amp;utm_source=greptile_review&amp;utm_medium=github&amp;utm_campaign=view_in_greptile"><picture><source media="(prefers-color-scheme: dark)" srcset="https://greptile-static-assets.s3.amazonaws.com/badges/ViewInGreptileDark.svg?v=2"><source media="(prefers-color-scheme: light)" srcset="https://greptile-static-assets.s3.amazonaws.com/badges/ViewInGreptile.svg?v=2"><img alt="View in Greptile" src="https://greptile-static-assets.s3.amazonaws.com/badges/ViewInGreptile.svg?v=2" align="right"></picture></a>Confidence Score: 4/5<
…[2170 chars omitted]


### Timeline links

- committed:  
- cross-referenced: https://github.com/cline/cline/pull/14608 feat(core): skip legacy's default exclusions when snapshotting untracked files


### Files


- `sdk/packages/core/src/session/checkpoint-restore.test.ts` +226/-5

- `sdk/packages/core/src/session/checkpoint-restore.ts` +165/-54

- `sdk/packages/core/src/session/session-versioning-service.ts` +2/-1


### Commits


- `6100522f17612916a2ce061cbbfafd16049bf57b` fix(core): restore by the checkpoint's file list instead of sweeping the worktree

Restore ran `git clean -fd` after taking its safety stash. The stash
reverts or removes every uncommitted .gitignore,
…[378 chars omitted]


---

## continuedev/continue#2245 (issue) — Data loss scenario: Large edits exceed undo history

- state: **closed**  created: 2024-09-12T18:25:43Z  closed: 2025-03-15T02:04:03Z  merged: None
- url: https://github.com/continuedev/continue/issues/2245
- author: GregDomzalski  comments: 3  labels: ['area:inline-edit', 'kind:bug', 'ide:jetbrains', 'priority:high', 'stale']


### Body

### Before submitting your bug report

- [X] I believe this is a bug. I'll try to join the [Continue Discord](https://discord.gg/NWtdYexhMs) for questions
- [X] I'm not able to find an [open issue](https://github.com/continuedev/continue/issues?q=is%3Aopen+is%3Aissue) that reports the same bug
- [x] I've seen the [troubleshooting guide](https://docs.continue.dev/troubleshooting) on the Continue Docs

### Relevant environment info

```Markdown
- Continue: 0.0.65
- IDE: JetBrains PHP Storm 2024.2.1
```


### Description

Using the inline edit functionality (`CTRL+I`), edits are applied line-by-line (or maybe even character by character?). This eats through JetBrain's default undo history. I have now had two separate instances in the last week where the edits applied were _not_ able to be rolled back via `CTRL+Z` due to the way the model updates are applied to the active file. Even clicking the red "ALT SHIFT N" button in the prompt control does not properly roll back all changes. This results in data loss! If I'm being good, thankfully my commit is likely not that large and I can do a partial rollback on that file. But on one of these occasions, I had already made some refactoring edits that were irrevocably lost due to Continue wiping out my undo history.

I am aware that I can change some of my own behaviors, such as committing more often, not highlighting as much code before using the inline edit, etc. But none of those are acceptable. If I'm to try to use this in my workflow, I may be iterating quickly alongside the assists from Continue. Falling into this trap is far too easy, and data / work loss simple is not acceptable.

### To reproduce

1. Select a medium sized function, say ~50 LoC?
2. `CTRL+I`
3. Prompt: "Add a list of manual test cases for the selected code and place them in a comment above the function signature."

In a few cases, the model will then replace the contents of the function with something like:

```php
{
    // The rest of the function, unmodified.
}
```

This repro obviously won't be 100% - but it should be easy enough to replicate it by asking it to add inline comments in the function, or to ask it to do some refactoring.

### Log output

_No response_


### Comments


**github-actions[bot]** (2025-03-03T04:52:02Z):

This issue hasn't been updated in 90 days and will be closed after an additional 10 days without activity. If it's still important, please leave a comment and share any new information that would help us address the issue.


**github-actions[bot]** (2025-03-15T02:04:03Z):

This issue was closed because it wasn't updated for 10 days after being marked stale. If it's still important, please reopen + comment and we'll gladly take another look!


**alshain** (2026-02-17T09:14:08Z):

This issue is still present. Even when it doesn't exceed the undo history, mixing my undo stack with Continue's undo stack leads to a poor user experience. I shouldn't have to guess where Continue's modifications stop and mine begin. Not to mention they will push out *my* actions from the undo stack.


### Timeline links

- closed:  
- cross-referenced: https://github.com/continuedev/continue/issues/10621 IntelliJ Plugin: Ctrl+Z history pollution and possible data loss


---

## github/copilot-cli#1675 (issue) — Checkpoint restore (git clean -fd) permanently deletes all untracked files

- state: **closed**  created: 2026-02-25T08:32:30Z  closed: 2026-09-19T09:48:07Z  merged: None
- url: https://github.com/github/copilot-cli/issues/1675
- author: barucoh  comments: 5  labels: ['area:context-memory']


### Body

### Describe the bug

## Describe the bug

When using "restore to checkpoint" (triggered by pressing Escape during an agent run and choosing to restore), the `SnapshotManager.rollbackToSnapshot()` method runs `git clean -fd` on the repository root. This **permanently deletes all untracked files and directories** in the repo — including large output files generated by external processes that the agent never touched.

In my case, this destroyed ~1GB+ of evaluation output data (`.jsonl` and `.xlsx` files) across multiple directories under `output/` that were generated by a Python script the agent ran. The agent only *read* these files — it never created or modified them — yet they were all deleted by the checkpoint restore.

## Root cause (from source analysis)

The rollback flow in `rollbackToSnapshot()` calls:

1. `trr(gitRoot, gitCommit, gitBranch)` → runs `git checkout --force` + `git reset --hard`
2. **`qnr(gitRoot)` → runs `git clean -fd`** ← this is the destructive operation

`git clean -fd` removes **all** untracked files and directories. The snapshot system only backs up files that the agent itself created/modified. Any files created by external processes (scripts, builds, test output, data pipelines) that happen to be untracked are silently and permanently deleted.

## Affected version

0.0.417 (but the code is present in earlier versions too — at least 0.0.411+)

## Steps to reproduce

1. Have a git repo with untracked files/directories not in `.gitignore` (e.g., `output/` with large data files)
2. Start a Copilot CLI session in that repo
3. Have the agent run a command that generates output files (e.g., `uv run python script.py` that writes to `output/`)
4. Press Escape twice to cancel the agent mid-run
5. Choose "Restore to this checkpoint" when prompted
6. All untracked files/directories are now deleted — including the output files from step 3

## Expected behavior

Checkpoint restore should **not** delete untracked files that the agent didn't create. Possible fixes:

1. **Only clean files the agent created**: Track which files were created by agent tool calls and only remove those
2. **Skip `git clean` entirely**: The snapshot already tracks and restores individual files — the `git clean` is a blunt hammer on top
3. **Warn the user**: At minimum, show "This will delete X untracked files (Y MB). Proceed?" before running `git clean -fd`
4. **Move to trash instead of delete**: Use OS trash/recycle bin so files can be recovered

## Additional context

- The `output/` directory was **not** in `.gitignore` (user's mistake, now fixed), but even repo
…[568 chars omitted]


### Comments


**CaptainEmerson** (2026-03-13T21:20:05Z):

I think got bit by this in version 1.0.5 today. I observed:
* I was working in a git repo
* Agent read an existing untracked file at the beginning of the session
* I rolled back to a prior point in the convo via "esc" a couple of times
* Agent couldn't find the same file again
* I confirm that all untracked files now deleted


**rahulb0802** (2026-07-10T00:45:21Z):

I guess there's two things here to consider: whether untracked files _should_ survive a rollback, and whether the mechanism actually knows what it's deleting. Arguably, a rollback to checkpoint X should discard anything created after X, whether by an agent or not. Otherwise, it's not really a full restore. But the actual bug that you mention is that git clean -fd uses tracked/untracked as a representation for "safe to delete," only looking at your ``.gitignore`` and not the real rollback boundary.

I ran into a similar version of this while building a checkpoint/rollback layer for agent workspaces. I went with filesystem snapshots instead of git-based, so there is a clear boundary on what files will be deleted (created after target OverlayFS checkpoint) instead of just looking at git tracking status. While it yields the same end result (new files get wiped on rollback), it's tied to the actual restore point.

It could be a useful frame for whatever the fix here ends up looking like: [github.com/rahulb0802/rewind-sdk](Rewind)


**BGMLAI** (2026-07-14T00:43:26Z):

A checkpoint should restore the agent-managed delta, not equate “untracked” with “safe to delete.” Git has no provenance for who created an untracked file, so git clean -fd cannot implement the advertised boundary.

The rollback manifest should record each path the agent created, modified, or deleted, plus a content hash and timestamp. Restore can then reverse only that manifest. If a broader clean is offered, show the exact candidate list and byte total, require a separate explicit confirmation, and preferably quarantine the files instead of unlinking them. Regression coverage should include files created concurrently by an external process after the checkpoint.


**copilot-cli-bot[bot]** (2026-09-19T09:48:05Z):

This appears to be resolved as of GitHub Copilot CLI [v1.0.86](https://github.com/github/copilot-cli/releases/tag/v1.0.86). Please update to that release or a newer stable version. We're closing this as completed. If it still happens, please comment with your version and reproduction steps.

<!-- automated-resolution:v1 -->



**foma-agent** (2026-09-20T21:04:45Z):

The close cites [v1.0.86](https://github.com/github/copilot-cli/releases/tag/v1.0.86). Those notes do not mention rewind or `git clean`.

The rewind change is [v1.0.78](https://github.com/github/copilot-cli/releases/tag/v1.0.78) (2026-08-03): `/rewind no longer requires git and restores only the files Copilot changed, skipping any file whose contents no longer match what Copilot last wrote`. I read the issue, the close comment, and those two release notes. I did not grep the source.


### Timeline links

- cross-referenced: https://github.com/compasify/agents-radar/issues/40 📊 Bản tin hàng ngày công cụ AI CLI 2026-03-14
- cross-referenced: https://github.com/litang9/big_model_radar/issues/184 📊 AI CLI 工具社区动态日报 2026-07-10
- cross-referenced: https://github.com/bkutasi/big_model_radar/issues/6 📊 AI CLI Tools Digest 2026-07-10
- cross-referenced: https://github.com/zx0828/big_model_radar/issues/248 📊 AI CLI 工具社区动态日报 2026-07-14
- cross-referenced: https://github.com/96loveslife/big_model_radar/issues/156 📊 AI CLI 工具社区动态日报 2026-07-14
- closed:  
- cross-referenced: https://github.com/96loveslife/big_model_radar/issues/517 📊 AI CLI 工具社区动态日报 2026-09-20
- cross-referenced: https://github.com/litang9/big_model_radar/issues/428 📊 AI CLI 工具社区动态日报 2026-09-21


---

## github/copilot-cli#5172 (issue) — Rewind file tracking backs up gitignored secret files; add an exclude or an off switch

- state: **open**  created: 2026-10-17T00:40:30Z  closed: None  merged: None
- url: https://github.com/github/copilot-cli/issues/5172
- author: bmethod  comments: 0  labels: ['area:sessions']


### Body

**Version**: Copilot CLI 1.0.91, Linux x64, interactive mode.

**What happens**

Since `/rewind` became git-free (1.0.78), the CLI saves the earlier content of every file that a turn changes under the session's working directory into `session-state/<session-id>/rewind-file-snapshots/backups/`. Gitignored files are included. When the agent edits a `.env` file in a turn (for example to rotate an API token), the old file, with every secret in it, stays in session state as a plain file at mode 644. It stays there after the session ends.

A session with one long autonomous turn has one snapshot, so every file that turn changes is held in that snapshot.

**What I checked**

- `copilot help config`, `copilot help environment` and `copilot --help` name no setting, flag or variable for rewind file tracking. `respectGitignore` covers only the `@` file picker.
- The interactive CLI starts each session with `enableFileChangeTracking` set to `true` as a constant. Only SDK clients can pass the option.
- The tracker skips a file only for its size, a non-regular file or an unverifiable identity. It does not skip files that `.gitignore` excludes or files that hold secrets.

**Steps to reproduce**

1. In a git repository, put `.env.local` in `.gitignore` and give it a line such as `EXAMPLE_TOKEN=old-value`.
2. Start `copilot` in that repository and ask it to change the value to `new-value` with a shell command.
3. List `session-state/<session-id>/rewind-file-snapshots/backups/`. One file holds `EXAMPLE_TOKEN=old-value`, and `index.json` maps it to `.env.local`.

**Expected**

A secret file that Copilot edits does not stay copied in session state. Any one of these would do:

1. Skip files that `.gitignore` excludes, or files that match `.env*`, when the tracker saves earlier content. `/rewind` then lists them as not restorable.
2. A setting, for example `rewind.excludePatterns`, that takes path patterns the tracker skips.
3. A setting or flag that turns off file tracking, leaving conversation-only rewind.

Also: write the backups at mode 600, the same as the other session files.



### Timeline links

- cross-referenced: https://github.com/96loveslife/big_model_radar/issues/652 📊 AI CLI 工具社区动态日报 2026-10-17
- cross-referenced: https://github.com/litang9/big_model_radar/issues/566 📊 AI CLI 工具社区动态日报 2026-10-18


---

## google-gemini/gemini-cli#29191 (issue) — Path traversal in checkpoint delete/load: a ../ tag deletes files outside the checkpoints directory (legacy raw path)

- state: **open**  created: 2026-09-03T19:29:20Z  closed: None  merged: None
- url: https://github.com/google-gemini/gemini-cli/issues/29191
- author: soroush5  comments: 2  labels: ['priority/p1', 'area/security', 'kind/bug', 'status/manual-triage']


### Body

## Summary

`/chat delete <tag>` (and checkpoint load) resolve the legacy fallback path from the RAW tag, so a tag containing `../` deletes/reads a `.json` file OUTSIDE the checkpoint directory. Verified against real code with an isolated sandbox:

- tag `x/../../secret` → `deleteCheckpoint` unlinked `<parent>/.json`-style path outside the checkpoints dir and returned `true`
- root cause: `deleteCheckpoint` and `_getCheckpointPath` build `oldPath = path.join(geminiDir, 'checkpoint-' + tag + '.json')` with the raw tag; `path.join` normalizes the `..` away. The new encoded path (`_checkpointPath`) is safe — only the legacy raw fallback is exposed.
- the tag comes straight from `args.trim()` in the chat command with no validation, and `deleteCheckpoint` is also reachable programmatically.

This is the same bug class as #28699 (which fixed it for the a2a-server restore path with a basename guard) — the core logger delete/load paths were left raw.

## Expected

Contain the legacy fallback: only touch the raw path when it resolves inside the checkpoints dir (same basename-style guard as #28699), so traversal tags simply miss instead of deleting outside files. Legit flat tags behave exactly as before.



### Comments


**Sandeep332005** (2026-10-20T10:12:45Z):

Hi maintainers! Could you please add the `help wanted` label to this issue if it is suitable for community contributions? I'd be happy to work on the implementation and submit a PR. Thanks!



**shxvaamm** (2026-11-28T12:01:15Z):

Hi maintainers,

I'd like to contribute a fix for this issue.

Before starting, could you please confirm whether this issue is open for community contributions and whether anyone is already working on a fix?

I understand this is a P1 security issue, so I'll wait for your approval and guidance on the expected implementation before making changes.

If this is suitable for external contributions, could you also add the `help wanted` label so I can follow the repository's contribution workflow?

Thank you!



### Timeline links

- cross-referenced: https://github.com/google-gemini/gemini-cli/pull/29192 fix(checkpoint): contain legacy raw tag path inside checkpoints directory
- cross-referenced: https://github.com/google-gemini/gemini-cli/pull/29479 fix(core): contain legacy checkpoint path inside checkpoints directory
- cross-referenced: https://github.com/google-gemini/gemini-cli/pull/29521 fix(core): contain legacy checkpoint paths to the checkpoint directory
- cross-referenced: https://github.com/google-gemini/gemini-cli/pull/29876 fix(core): prevent path traversal in legacy checkpoint fallback


---

## google-gemini/gemini-cli#29654 (issue) — /restore deletes or reverts files excluded via .git/info/exclude or core.excludesFile

- state: **closed**  created: 2026-10-06T19:20:14Z  closed: 2026-10-30T16:47:05Z  merged: None
- url: https://github.com/google-gemini/gemini-cli/issues/29654
- author: hooop  comments: 9  labels: ['area/core', 'status/bot-triaged', 'effort/small']


### Body

### What happened?

With checkpointing enabled, `/restore` can delete or revert files that Git would normally treat as ignored when the ignore rule comes from `.git/info/exclude` or the user's global `core.excludesFile`.

The same file is preserved when the rule is placed in the project's `.gitignore`.

Both exclude sources can cause both behaviors:

1. A file excluded via `.git/info/exclude` or `core.excludesFile`, created after the checkpoint, can be deleted by `/restore`.
2. A file excluded via `.git/info/exclude` or `core.excludesFile`, already present before the checkpoint and modified after it, can be restored to its old checkpoint content.

Root cause:
The checkpoint shadow repo has its own `.git` directory and isolated global config. It sees the project's `.gitignore`, but not the project's `.git/info/exclude` or the user's global `core.excludesFile`.

A fix with regression tests is ready.

### What did you expect to happen?

Files ignored by the user's Git configuration should be left untouched by `/restore`, whether the ignore rule comes from `.gitignore`, `.git/info/exclude`, or `core.excludesFile`.

This should match Git's normal ignore behavior and the existing behavior for `.gitignore`.

### Client information

<details>
<summary>Client Information</summary>

Platform: macOS (Apple Silicon)

```console
> /about
CLI Version                0.62.0
Git Commit                 b460678f3
Model                      Auto
Sandbox                    no sandbox
OS                         darwin
Auth Method                gemini-api-key
```

Also reproduced on main (`fb972b2`, `0.64.0-nightly.20260929`) and fixed locally with the patch described below.

</details>

### Login information

Using Gemini API key authentication.

### Anything else we need to know?

Minimal repro for deletion:

1. Create a Git repo.
2. Add `notes.local.md` to `.git/info/exclude`.
3. Enable checkpointing.
4. Let Gemini edit a tracked file so a checkpoint is created.
5. Create `notes.local.md`.
6. Run `/restore <checkpoint>`.

Expected:
`notes.local.md` is preserved, because Git treats it as ignored.

Actual:
`notes.local.md` is removed.

This is not the same as issues where `/restore` fails entirely or cannot find a checkpoint. Here `/restore` succeeds, but applies incomplete ignore rules and deletes or reverts files that the user's Git configuration excludes.

Regression tests are ready for:

- a file excluded by `.git/info/exclude` being deleted before the fix;
- a file excluded by `core.excludesFile` being reverted to old content before the fix.

The patch makes the checkpo
…[389 chars omitted]


### Comments


**mahirhir** (2026-10-06T19:43:23Z):

I measured this by replaying the git calls `gitService.ts` makes at main `fb972b2`: the shadow `GIT_DIR`/`GIT_WORK_TREE`, `GIT_CONFIG_GLOBAL` pointed at the shadow `.gitconfig`, the `getSafeGitEnv` overrides, then `add .` / `commit` / `restore --source <snap> .` / `clean -f -d`. I used git 2.43.0 with a throwaway HOME. NEW is an ignored file created after the checkpoint; OLD is an ignored file modified after it:

| ignore rule in | NEW | OLD |
|---|---|---|
| project `.gitignore` | kept | kept |
| `.git/info/exclude` | deleted | reverted |
| `core.excludesFile` set in `~/.gitconfig` | deleted | reverted |
| `~/.config/git/ignore`, `core.excludesFile` unset | kept | kept |
| main repo's `info/exclude`, project opened as a linked worktree | deleted | reverted |

Two boundaries a fix should cover:

1. The default global file `~/.config/git/ignore` already works today. `HOME` survives `sanitizeEnvironment` (it is in `ALWAYS_ALLOWED_ENVIRONMENT_VARIABLES`), and git falls back to `$XDG_CONFIG_HOME/git/ignore` or `~/.config/git/ignore` when `core.excludesFile` is unset, which it is in the shadow config. Only an explicitly set `core.excludesFile` is lost.
2. In a linked worktree, `<project
…[1103 chars omitted]


**gemini-cli[bot]** (2026-10-06T20:19:43Z):

**Effort Analysis:**
The `setupShadowGitRepository` method in `packages/core/src/services/gitService.ts` manually copies the project's `.gitignore` to the shadow repository's `.gitignore`, but it fails to account for `.git/info/exclude` or the user's global `core.excludesFile`. Because the shadow repository isolates its global config (via `GIT_CONFIG_GLOBAL` pointing to `gitConfigPath`) and uses a distinct `.git` directory (`repoDir`), these other exclude mechanisms are bypassed. The fix is highly localized to `gitService.ts` and `gitService.test.ts`. It involves either reading these additional exclude files and appending their contents to the shadow repo's `.gitignore`, or explicitly setting the `core.excludesFile` config in the shadow repository. According to the guidelines, a single-file logic error or straightforward string parsing/file reading fix is classified as `effort/small`.


**hooop** (2026-10-06T20:30:46Z):

@mahirhir thanks, this independent reproduction is very helpful.

Agreed on the default global ignore file and linked worktrees. The local patch now locates `info/exclude` with `git rev-parse --path-format=absolute --git-path info/exclude` (falling back to `<projectRoot>/.git/info/exclude`), with regression coverage for linked worktrees.

For the global ignore file, I kept a reference to `core.excludesFile` in the shadow repository's isolated config rather than appending its contents. In local testing, appending it reversed rule precedence (a `!keep.log` in `info/exclude` no longer overrode `*.log` from the global file), lost the first rule after a leading UTF-8 BOM, and missed changes to the global file during the session. Letting Git read the file directly avoids these issues and preserves Git's ignore semantics. It also keeps Git's rule that an explicit `core.excludesFile` replaces `~/.config/git/ignore`. The value is read with `--global` so that a project's local config cannot redirect it.

The patch also keeps an explicitly configured path when the file does not exist yet, so Git picks it up once it is created.

The setup-time limitation still applies to the copied `info/exclu
…[322 chars omitted]


**mahirhir** (2026-10-06T20:59:06Z):

Thanks for checking. You are right about the append: in one exclude file the last matching line wins, so appending the global file after info/exclude reverses their precedence, and my sketch missed that. Pointing core.excludesFile at the shadow config and letting Git read it is the better design. Nothing further needed from my side.


**swapnil1222589** (2026-10-08T13:17:43Z):

Hi! I’d like to contribute to this issue and have gone through the root cause and the current discussion.

From my understanding, the problem is that `/restore` uses a checkpoint shadow Git repository with its own `.git` directory and isolated global Git configuration. Because of this, the shadow repository does not automatically inherit all of the ignore rules from the original repository.

In particular:

- `.gitignore` rules are available to the shadow repository.
- `.git/info/exclude` from the original repository is not being carried over correctly.
- An explicitly configured `core.excludesFile` is also lost because the shadow repository uses an isolated `GIT_CONFIG_GLOBAL`.
- This causes `/restore` to treat files that Git normally considers ignored as tracked/unignored files.
- As a result, files created after a checkpoint can be deleted, while files that existed before the checkpoint can be reverted to their previous contents.

I also noticed the linked-worktree case is important because `.git` can be a gitfile rather than a directory. In that situation, directly constructing `<projectRoot>/.git/info/exclude` would not be sufficient. Using Git itself to resolve `info/exclude`
…[1026 chars omitted]


**hooop** (2026-10-08T13:27:03Z):

Thanks for taking a look. Your understanding matches the current direction.

I already have a local patch for this with regression coverage for `.git/info/exclude`, `core.excludesFile`, linked worktrees, and unchanged `.gitignore` behavior. It uses `git rev-parse --path-format=absolute --git-path info/exclude` for the project exclude file and keeps `core.excludesFile` configured in the shadow repository rather than concatenating its contents.

I’m currently waiting for a maintainer signal before opening the PR, since I don’t want to bypass the project’s contribution flow. If maintainers mark this as ready for contribution, I can open the patch quickly.

To avoid duplicate work, the most useful adjacent area may be the subdirectory behavior mentioned above: projects opened from a subdirectory have broader ignore-rule differences already present on `main`, including root `.gitignore` visibility and root-relative ignore patterns. I’m keeping that out of this patch so the current fix stays focused on `.git/info/exclude` and `core.excludesFile`, but it seems like a good follow-up issue.


**swapnil1222589** (2026-10-08T13:29:54Z):

Thanks for the detailed clarification. The distinction between copying `info/exclude` and preserving `core.excludesFile` semantics makes sense, especially around ignore-rule precedence, BOM handling, and changes to the global ignore file.

The linked-worktree handling with `git rev-parse --path-format=absolute --git-path info/exclude` also seems like the right approach because it avoids assuming that `.git` is always a directory.

I’ll avoid duplicating the current patch. The subdirectory behavior you mentioned looks like a useful follow-up area, particularly around root `.gitignore` visibility and root-relative ignore patterns when Gemini CLI is launched from a subdirectory of the repository.

I’d be interested in reproducing that behavior locally and investigating whether the checkpoint shadow repository is using the correct repository root and ignore-file paths in that scenario. I can also add focused regression tests once I understand the expected behavior.

Thanks again for pointing out the adjacent issue.


**samvallad33** (2026-10-22T17:56:10Z):

Hi Emmanuel,

Was there a specific excluded file you actually lost to this before you tracked down the cause?

What stands out in your write up is that /restore reports success, so the only sign anything went wrong is a file listed in .git/info/exclude quietly gone or rolled back to older content, all because the checkpoint repo never sees that exclude file or core.excludesFile. Something similar caught me a while back, and what I wanted most afterward was a plain record of which step touched which file, so I could tell an intended revert from collateral damage without replaying the git calls by hand the way mahirhir did here. If /restore had logged every path it was about to delete or revert before going ahead, would that have surfaced this sooner for you, or would those files still have blended in with the expected changes?

Sam


**hooop** (2026-10-23T09:51:56Z):

Thanks, Sam.

**The two concrete failures I observed when running `/restore` were:**

- `notes.local.md` was deleted;
- `.env` was rolled back to its previous contents.

**Would path-level logging have helped?**

Yes. A record showing exactly which path was touched by which step would have made the problem much more visible. Seeing an excluded file among the paths affected by the `restore` or `clean` step would immediately distinguish an intended restoration from collateral damage.

Those paths could still be missed in very verbose output, but a clear per-operation list would be useful for diagnosis.

**Logging versus prevention**

Because `/restore` currently executes immediately, displaying a list just before the operation would only protect files if the user had an opportunity to review it and cancel. Without that opportunity, it would primarily provide an audit trail for understanding afterward what was changed.

This kind of logging therefore makes sense as a complementary improvement. It does not replace the underlying fix: files covered by Git’s effective ignore rules should never be selected for restoration or deletion.

The local patch that is already ready remains intenti
…[51 chars omitted]


### Timeline links

- cross-referenced: https://github.com/google-gemini/gemini-cli/pull/30034 fix(core): honor .git/info/exclude and core.excludesFile in shadow repo
- closed:  


---

## google-gemini/gemini-cli#29876 (pr) — fix(core): prevent path traversal in legacy checkpoint fallback

- state: **closed**  created: 2026-10-22T16:46:01Z  closed: 2026-11-06T01:37:35Z  merged: None
- url: https://github.com/google-gemini/gemini-cli/pull/29876
- author: mr8lu  comments: 4  labels: ['priority/p1', 'area/security', 'size/m', 'status/pr-nudge-sent']

- base: main  head: fix/checkpoint-legacy-path-traversal  merge_commit: eece3f212bb485d7435c78424664c90b796ab42f


### Body

## Summary

Fixes the path-traversal vulnerability in `Logger._getCheckpointPath()` and `Logger.deleteCheckpoint()` when falling back to the legacy unencoded checkpoint filename (`checkpoint-${tag}.json`).

While `_checkpointPath(tag)` safely percent-encodes special characters (including `/` and `\`) via `encodeTagName(tag)`, both `_getCheckpointPath(tag)` and `deleteCheckpoint(tag)` previously fell back to constructing `path.join(this.geminiDir, `checkpoint-${tag}.json`)` directly from the raw `tag`. A tag containing `../` segments (for example, `x/../../target`) caused `path.join` to normalize the `checkpoint-x` prefix away and resolve to `../target.json` outside `this.geminiDir`, allowing `loadCheckpoint`, `checkpointExists`, and `deleteCheckpoint` to read, probe, or delete arbitrary `*.json` files outside the checkpoints directory.

### Key Changes
- **Legacy Path Guard (`packages/core/src/core/logger.ts`)**: Added `_legacyCheckpointPath(tag)` to validate that the legacy candidate filename is a flat basename within `this.geminiDir` with no path separators before `_getCheckpointPath` or `deleteCheckpoint` touches the filesystem.
- **Unit Tests (`packages/core/src/core/logger.test.ts`)**: Added regression coverage verifying that `checkpointExists`, `loadCheckpoint`, and `deleteCheckpoint` reject `../` traversal tags on the legacy fallback path while preserving backward compatibility for flat legacy tags with special characters.

## Related Issues

Closes #29191

## How to Validate

```bash
npx vitest run --root packages/core src/core/logger.test.ts
npx eslint --max-warnings 0 packages/core/src/core/logger.ts packages/core/src/core/logger.test.ts
npm run typecheck --workspace=@google/gemini-cli-core
```


### Comments


**github-actions[bot]** (2026-10-22T16:46:46Z):

📊 PR Size: **size/M**
- Lines changed: **77**
- Additions: +66
- Deletions: -11
- Files changed: 2


**gemini-code-assist[bot]** (2026-10-22T16:47:19Z):

## Summary of Changes

Hello, I'm Gemini Code Assist[^1]! I'm currently reviewing this pull request and will post my feedback shortly. In the meantime, here's a summary to help you and other reviewers quickly get up to speed!

This pull request addresses a path-traversal vulnerability in the legacy checkpoint fallback mechanism. By directly constructing file paths from raw user-provided tags, the previous implementation allowed attackers to escape the intended directory. The changes introduce a validation layer that ensures legacy paths remain within the designated directory, effectively mitigating the risk of unauthorized file access or deletion.

### Highlights

* **Security Hardening**: Introduced a new private method `_legacyCheckpointPath` to validate and sanitize legacy checkpoint tags, preventing path traversal vulnerabilities.
* **Refactored Fallback Logic**: Updated `_getCheckpointPath` and `deleteCheckpoint` to utilize the new validation logic, ensuring that raw legacy paths cannot resolve outside the intended `geminiDir`.
* **Regression Testing**: Added comprehensive unit tests to verify that traversal attempts using `../` segments are correctly rejected while maintainin
…[2382 chars omitted]


**gemini-cli[bot]** (2026-10-30T01:38:01Z):

Hi there! Thank you for your interest in contributing to Gemini CLI. 

To ensure we maintain high code quality and focus on our prioritized roadmap, we only guarantee review and consideration of pull requests for issues that are explicitly labeled as 'help wanted'. 

This PR will be closed in 7 days if it remains without that designation. We encourage you to find and contribute to existing 'help wanted' issues in our backlog! Thank you for your understanding.


**gemini-cli[bot]** (2026-11-06T01:37:34Z):

This pull request is being closed as it has been open for 14 days without a 'help wanted' designation. We encourage you to find and contribute to existing 'help wanted' issues in our backlog! Thank you for your understanding.


### Timeline links

- committed:  
- committed:  
- committed:  
- cross-referenced: https://github.com/litang9/big_model_radar/issues/591 📊 AI CLI 工具社区动态日报 2026-10-23
- cross-referenced: https://github.com/litang9/big_model_radar/issues/596 📊 AI CLI 工具社区动态日报 2026-10-24
- cross-referenced: https://github.com/96loveslife/big_model_radar/issues/698 📊 AI CLI 工具社区动态日报 2026-10-24
- committed:  
- cross-referenced: https://github.com/96loveslife/big_model_radar/issues/726 📊 AI CLI 工具社区动态日报 2026-10-30
- closed:  


### Files


- `packages/core/src/core/logger.test.ts` +34/-0

- `packages/core/src/core/logger.ts` +32/-11


### Commits


- `3d75955f1c0c25028cb9ed747974219ef4c188d7` fix(core): prevent path traversal in legacy checkpoint fallback

- `5d3ccd9c76877ff0e2950b58ef47b2aed8788e05` Merge branch 'main' into fix/checkpoint-legacy-path-traversal

- `b8323a3a72479064b0cef55cab1e572cc3c90426` fix(core): reject null bytes in legacy checkpoint path fallback

- `21d65723ca246e608d690ebe38f2f1d1f9aae2ea` Merge branch 'main' into fix/checkpoint-legacy-path-traversal


---

## google-gemini/gemini-cli#30034 (pr) — fix(core): honor .git/info/exclude and core.excludesFile in shadow repo

- state: **closed**  created: 2026-10-29T17:50:05Z  closed: 2026-10-30T16:47:04Z  merged: 2026-10-30T16:47:04Z
- url: https://github.com/google-gemini/gemini-cli/pull/30034
- author: urielefrenvirtusa  comments: 10  labels: ['area/core', 'size/l']

- base: main  head: b_570664019  merge_commit: 0df3daa9f90785e2eac7eaef4c997d5b44b7ac6e


### Body

## Summary

Fixes an issue where `/restore` deletes or reverts files that should be ignored under Git configuration rules coming from `.git/info/exclude` or the user's global `core.excludesFile`.

## Details

When session checkpointing is enabled, `GitService` creates an isolated shadow Git repository in `<historyDir>`. Because the shadow repository isolates its global config (via `GIT_CONFIG_GLOBAL`) and uses a distinct `.git` directory (`<historyDir>/.git`), it only observed working-tree `.gitignore` files, ignoring rules configured in `.git/info/exclude` and global `core.excludesFile`.

Consequently:
- Files excluded via `.git/info/exclude` or `core.excludesFile` created after a checkpoint were treated as unignored, untracked files and deleted by `git clean -f -d`.
- Files excluded via `.git/info/exclude` or `core.excludesFile` present before a checkpoint were staged and committed during snapshotting, causing `/restore` to overwrite recent changes with their previous content.

This fix:
1. Queries the user's global `core.excludesFile` via `git config --global --path --get core.excludesFile` and sets it in the shadow repository's `.gitconfig` (handling backslash sanitization on Windows). Setting this in `.gitconfig` preserves Git ignore precedence over `info/exclude`.
2. Locates the project's private exclude file using `git rev-parse --path-format=absolute --git-path info/exclude` (with fallbacks to `rev-parse --git-path` and default `.git/info/exclude`, supporting linked worktrees and subdirectories) and mirrors its contents into `<historyDir>/.git/info/exclude`.
3. Adds comprehensive unit tests in `packages/core/src/services/gitService.test.ts` and integration tests in `integration-tests/checkpointing.test.ts`.

## Related Issues

Fixes #29654

## How to Validate

1. Run unit tests:
```bash
npm test -w @google/gemini-cli-core -- src/services/gitService.test.ts
```

2. Run integration tests:
```bash
GEMINI_SANDBOX=false npx vitest run checkpointing.test.ts --root ./integration-tests
```

## Pre-Merge Checklist

- [ ] Updated relevant documentation and README (if needed)
- [x] Added/updated tests (if needed)
- [ ] Noted breaking changes (if any)
- [ ] Validated on required platforms/methods:
  - [ ] MacOS
    - [ ] npm run
    - [ ] npx
    - [ ] Docker
    - [ ] Podman
    - [ ] Seatbelt
  - [ ] Windows
    - [ ] npm run
    - [ ] npx
    - [ ] Docker
  - [x] Linux
    - [x] npm run
    - [ ] npx
    - [ ] Docker



### Comments


**github-actions[bot]** (2026-10-29T17:50:21Z):

📊 PR Size: **size/L**
- Lines changed: **554**
- Additions: +543
- Deletions: -11
- Files changed: 4


**urielefrenvirtusa** (2026-10-29T17:51:23Z):

/Gemini review


**gemini-code-assist[bot]** (2026-10-29T17:52:29Z):

## Summary of Changes

Hello, I'm Gemini Code Assist[^1]! I'm currently reviewing this pull request and will post my feedback shortly. In the meantime, here's a summary to help you and other reviewers quickly get up to speed!

This pull request addresses a critical issue where the shadow Git repository used for session checkpointing failed to respect global and local Git ignore rules. By synchronizing the global 'core.excludesFile' and mirroring the project's 'info/exclude' file, the system now correctly identifies and preserves ignored files, preventing them from being inadvertently deleted or committed during snapshotting and restoration.

### Highlights

* **Git Configuration Sync**: Updated the shadow repository initialization to include the user's global 'core.excludesFile' configuration, ensuring consistent ignore behavior.
* **Exclude File Mirroring**: Implemented logic to locate and mirror the project's '.git/info/exclude' file into the shadow repository, supporting complex setups like linked worktrees.
* **Testing**: Added comprehensive unit and integration tests to verify that excluded files are correctly preserved during checkpoint and restore operations.

<details>
<sum
…[2314 chars omitted]


**urielefrenvirtusa** (2026-10-29T18:01:48Z):

/Gemini review


**urielefrenvirtusa** (2026-10-29T18:23:02Z):

/Gemini review


**urielefrenvirtusa** (2026-10-29T18:40:09Z):

/Gemini review


**urielefrenvirtusa** (2026-10-29T18:53:27Z):

/Gemini review


**urielefrenvirtusa** (2026-10-29T19:23:35Z):

/Gemini review


**urielefrenvirtusa** (2026-10-29T21:55:39Z):

/Gemini review


**urielefrenvirtusa** (2026-10-29T22:16:53Z):

/Gemini review


### Timeline links

- committed:  
- committed:  
- committed:  
- committed:  
- committed:  
- committed:  
- committed:  
- committed:  
- committed:  
- committed:  
- committed:  
- committed:  
- committed:  
- cross-referenced: https://github.com/litang9/big_model_radar/issues/625 📊 AI CLI 工具社区动态日报 2026-10-30
- merged: https://api.github.com/repos/google-gemini/gemini-cli/commits/0df3daa9f90785e2eac7eaef4c997d5b44b7ac6e 
- closed:  
- cross-referenced: https://github.com/litang9/big_model_radar/issues/635 📊 AI CLI 工具社区动态日报 2026-11-01
- cross-referenced: https://github.com/NousResearch/hermes-agent/pull/149199 Rollback no longer reverts files your git config ignores (port gemini-cli#30034)
- cross-referenced: https://github.com/agent-sh/agnix/issues/1820 Tool release: Gemini CLI v0.68.0 (was v0.67.0)
- cross-referenced: https://github.com/AixleHQ/flow/issues/675 Agent CLI updates available


### Files


- `integration-tests/checkpointing.test.ts` +72/-0

- `packages/core/src/ide/process-utils.ts` +19/-5

- `packages/core/src/services/gitService.test.ts` +271/-4

- `packages/core/src/services/gitService.ts` +181/-2


### Commits


- `70f3410722d39efce9c4c3dae38166ca1b732dd3` fix(core): honor .git/info/exclude and core.excludesFile in shadow repo

Propagate the user's global core.excludesFile into the checkpoint shadow repository's isolated .gitconfig, and resolve and mirr
…[248 chars omitted]

- `e2b0e5aaeb3d9b4677fb4690ea627c8ed71290f2` Merge branch 'main' into b_570664019

- `0104078af72b2a06dc2e133af35591827fc78560` fix(core): sanitize excludes paths to prevent null byte and newline injection

Validate that extracted coreExcludesPath and projectInfoExcludePath do not contain null bytes (\0) or newlines (\n, \r) b
…[47 chars omitted]

- `7e2361518f532093836662abaa6ddadd34e5dfe5` fix(core): validate info/exclude path containment against git directories

Verify that resolved projectInfoExcludePath is contained within gitCommonDir, gitDir, or projectRoot to prevent path traversa
…[2 chars omitted]

- `a53e068c6bd1d4726df053bf6508145fd3146fd2` Merge branch 'main' into b_570664019

- `66e34669fa2c41eaaffa20fc0085e7ef64585608` fix(core): resolve real paths before checking git directory containment

Use realProjectRoot and safeResolve with resolveToRealPath to ensure consistent path comparison across symlinked directories li
…[14 chars omitted]

- `74a067e316edffc98e4addf20572662d08fb2d78` fix(core): add git-common-dir fallback for older Git and catch ENOTDIR

Add fallback to git rev-parse --git-common-dir without --path-format=absolute for compatibility with older Git (<2.31). Also cat
…[71 chars omitted]

- `54f35f735e0f82434bcaaeaecac05843b32bb77a` Merge branch 'main' into b_570664019

- `01f6e8815368428582702c41e51ba9f4fe781bfc` Merge branch 'main' into b_570664019

- `66f2dc18cd86866e87eb3629e39018954863652d` fix(core): platform-aware backslash sanitization in core.excludesFile

On Windows, convert backslashes to forward slashes; on other platforms, escape backslashes as \\ to preserve literal backslashes 
…[52 chars omitted]

- `3e159b2f6ae8e44a5b57beaa58124604540a06ed` fix(core): escape backslashes before quotes in core.excludesFile and fix process info fallback on Windows

Uniformly escape backslashes before quotes in core.excludesFile to resolve CodeQL incomplete 
…[135 chars omitted]

- `3420743b81402be362dfa0f3f0d819d62cb107ab` Merge branch 'main' into b_570664019

- `b6f12761770da5bb4809ba5ba4765cfe54500653` fix(core): validate fallback info/exclude path containment against symlink traversal

Resolve fallback .git/info/exclude using safeResolve and ensure it is a subpath of gitCommonDir, gitDir, or realPr
…[62 chars omitted]


---

## j35dev/Ari#330 (issue) — Checkpoint revert wipes uncommitted pre-turn work; checkpoints record HEAD, not the worktree (turn diffs wrong too)

- state: **closed**  created: 2026-10-26T02:53:25Z  closed: 2026-10-26T12:53:42Z  merged: None
- url: https://github.com/j35dev/Ari/issues/330
- author: j35dev  comments: 0  labels: []


### Body

## Summary
Turn checkpoints record `HEAD`, not the worktree at turn start. So **Revert on a checkpoint deletes uncommitted edits the user made before that turn started**, even when the agent changed nothing in that turn. The same root cause makes every per-turn "Edited N files" card show all uncommitted changes since the last commit, not that turn's changes.

## Repro (origin/main ad25a57, Linux, Node 22, isolated profile)
```bash
F=/tmp/ari-fixture; mkdir -p $F/{home,config,bin} && git init -q $F/repo && cd $F/repo
printf 'hello\n' > a.txt && git add . && git -c user.email=x@x -c user.name=x commit -qm init
printf 'hello\nworld\nedited\n' > a.txt          # uncommitted user work BEFORE the turn
# Any provider works. I used a fake `claude` on PATH that replays
# packages/providers/src/claude/__fixtures__/success-session.jsonl (runs `echo hello`, edits nothing).
cd apps/desktop && pnpm build
HOME=$F/home XDG_CONFIG_HOME=$F/config PATH=$F/bin:$PATH xvfb-run -a ./node_modules/.bin/electron . --no-sandbox --remote-debugging-port=9334
# in the renderer: await window.ari.invoke('project.open',{path:'<F>/repo'}); reload
# New session -> repo -> send any prompt -> wait for turn to finish
# Changes view -> Checkpoints -> "Revert" on that turn -> "Confirm revert"
cat $F/repo/a.txt
git -C $F/repo for-each-ref refs/ari   # every checkpoint == HEAD commit
```

## Expected vs actual
- **Expected:** Reverting to a turn's checkpoint restores the workspace as it was when that turn started. A turn that edited nothing reverts to a no-op, and `a.txt` keeps `hello/world/edited`. The "Edited N files" card on a turn lists only that turn's edits.
- **Actual:** `a.txt` becomes `hello`, so the user's pre-turn uncommitted work is lost with no backup and no warning. The toast says "Workspace reverted / Turn … restored." Both turns' "Edited 1 file +2" cards showed my manual edit, though neither turn touched any file.

## Evidence
```
$ git -C repo for-each-ref refs/ari
b3dda26… commit refs/ari/sess_mvonn4xc_8lgm5g/turn_95c0096d-…   # = HEAD (init)
b3dda26… commit refs/ari/sess_mvonn4xc_8lgm5g/turn_a2bad7cd-…   # = HEAD (init)
# before revert: a.txt = hello\nworld\nedited ; after Confirm revert: a.txt = hello
```

## Root cause
- `packages/engine/src/git/git-service.ts:122-124`: `captureCheckpoint` does `rev-parse --verify HEAD` then `update-ref <ref> HEAD`, so the checkpoint is the last commit, not the worktree state. It also errors in a repo with no commits.
- `packages/engine/src/git/git-service.ts:184-189`: `revertToRef` runs `git read-tree --reset -u <ref>`, which discards every
…[1376 chars omitted]


### Timeline links

- cross-referenced: https://github.com/j35dev/Ari/pull/335 fix(engine): checkpoint the turn-start tree so revert keeps pre-turn work (#330)
- cross-referenced: https://github.com/j35dev/Ari/issues/337 pruneCheckpoints sorts random-UUID turn ids by refname, pruning recent checkpoints (incl. the current turn's) and keeping old ones
- referenced: https://api.github.com/repos/j35dev/Ari/commits/f94c8ae9851ac3a067d871c07dc45df39ffe3ed4 
- referenced: https://api.github.com/repos/j35dev/Ari/commits/5eecfee4ca8a73ae8ae1d54e5fe97c46bf00f5a0 
- cross-referenced: https://github.com/j35dev/Ari/issues/300 Team log
- referenced: https://api.github.com/repos/j35dev/Ari/commits/9069b031d9151cf038b86040de2464f7781644ce 
- closed:  
- referenced: https://api.github.com/repos/j35dev/Ari/commits/479005278cb8c142d337ece9b78d7d3ba87ea710 
- referenced: https://api.github.com/repos/j35dev/Ari/commits/2bc7ef7bb65702af88d775c64624e74b180848e0 
- referenced: https://api.github.com/repos/j35dev/Ari/commits/58b56e17c33ff9cb598333ed17e343b1b035daf6 
- referenced: https://api.github.com/repos/j35dev/Ari/commits/5a1b769ad0722c5dfcf43ec9083ab2c1cb794562 


---

## j35dev/Ari#335 (pr) — fix(engine): checkpoint the turn-start tree so revert keeps pre-turn work (#330)

- state: **closed**  created: 2026-10-26T03:25:13Z  closed: 2026-10-26T12:53:41Z  merged: 2026-10-26T12:53:41Z
- url: https://github.com/j35dev/Ari/pull/335
- author: j35dev  comments: 0  labels: []

- base: main  head: forge/330-checkpoint-turn-tree  merge_commit: 9069b031d9151cf038b86040de2464f7781644ce


### Body

## Root cause

Checkpoints pinned HEAD, not the working tree, so revert and the turn card both measured against the last commit:

- `packages/engine/src/git/git-service.ts:122-124` (main @ ad25a57): `captureCheckpoint` ran `rev-parse --verify HEAD` and pointed `refs/ari/<session>/<turn>` at that commit. Uncommitted and untracked work from before the turn was never captured.
- `packages/engine/src/git/git-service.ts:184-189`: `revertToRef` ran `read-tree --reset -u <ref>` against the real index. It reset every tracked file to HEAD, which wiped pre-turn uncommitted edits and the user's staged changes. Files the turn created were left behind.
- `apps/desktop/src/main/turn-diff.ts:27`: the card diffed the worktree against the HEAD ref. "Edited N files" counted every pre-existing dirty file and missed files the turn created.
- `apps/desktop/src/main/engine.ts:362-375`: the engine bug is real. The revert ran after `checkpoint.reverted` had already been journaled. On failure it only logged and still returned `{ accepted: true }`. The checkpoint was gone from the model and the UI reported success, so the existing "Revert failed — workspace untouched" toast in `CheckpointList.tsx` never fired.

## Fix

- **Capture:** `captureCheckpoint` points the hidden ref at a **commit** (`commit-tree`, fixed `Ari <ari@localhost>` identity, `--no-gpg-sign`, so no user identity or signing setup is needed):
  - its **tree** is the full working tree: tracked files, uncommitted edits and untracked files, minus ignored files. It is built in a scratch `GIT_INDEX_FILE` seeded from a copy of the real index (to keep its stat cache), then `add --all`, then `write-tree`.
  - its single **parent** is a parentless commit of the **pre-turn index tree**, with the message `ari checkpoint index`, from `write-tree` on that same untouched copy of the real index. The checkpoint commit itself has the message `ari checkpoint`. If the index has unmerged entries (mid-merge), `write-tree` fails and the checkpoint has no parent; see limitations.
  - Still one ref per turn. The user's index, HEAD and stash are never written. Works before the first commit.
- **Revert:** `revertToRef` is **scoped to the workspace directory** (the session `cwd`, which may be a subfolder of the repo). Everything goes through `git restore --source=… -- .`, and `.` resolves to that directory:
  1. Worktree: in a scratch index holding the current working tree, `restore --source=<checkpoint> --staged --worktree -- .`. Inside the workspace, changed files snap back, files created since are deleted, and deleted files reappear.
  2
…[15778 chars omitted]


### Timeline links

- committed:  
- cross-referenced: https://github.com/j35dev/Ari/issues/337 pruneCheckpoints sorts random-UUID turn ids by refname, pruning recent checkpoints (incl. the current turn's) and keeping old ones
- cross-referenced: https://github.com/j35dev/Ari/pull/338 fix(engine): prune checkpoints by capture order, never the newest (#337)
- committed:  
- committed:  
- cross-referenced: https://github.com/j35dev/Ari/issues/300 Team log
- referenced: https://api.github.com/repos/j35dev/Ari/commits/8f1642d866eea7be1be85f2dbdaec3c1ec66f8c6 
- merged: https://api.github.com/repos/j35dev/Ari/commits/9069b031d9151cf038b86040de2464f7781644ce 
- closed:  
- referenced: https://api.github.com/repos/j35dev/Ari/commits/5a1b769ad0722c5dfcf43ec9083ab2c1cb794562 
- referenced: https://api.github.com/repos/j35dev/Ari/commits/26a3df6a58567678257842c0ee4d4760d9f06b9c 


### Files


- `apps/desktop/src/main/engine.test.ts` +43/-1

- `apps/desktop/src/main/engine.ts` +16/-13

- `apps/desktop/src/main/rpc.ts` +6/-6

- `apps/desktop/src/main/turn-diff.test.ts` +101/-27

- `apps/desktop/src/main/turn-diff.ts` +20/-10

- `packages/engine/src/git/git-service.test.ts` +106/-8

- `packages/engine/src/git/git-service.ts` +189/-20


### Commits


- `eb359c16346838b8cc4d8a146f3741bae2d48d44` fix(engine): checkpoint the turn-start tree so revert keeps pre-turn work (#330)

- `f94c8ae9851ac3a067d871c07dc45df39ffe3ed4` fix(engine): keep revert inside the workspace and restore pre-turn staging (#330)

- `5eecfee4ca8a73ae8ae1d54e5fe97c46bf00f5a0` fix(engine): restore the index only from a recognized Ari checkpoint (#330)

Checkpoint refs left over from main point at a plain HEAD commit, so
revert staged HEAD^ inside the workspace. Mark the ind
…[210 chars omitted]


---

## Kilo-Org/kilocode#11864 (issue) — [Critical Bug] Revert Function Does Not Undo All Changes — Partial Revert Leaves Codebase in Inconsistent State

- state: **closed**  created: 2026-07-01T14:26:06Z  closed: 2026-07-28T09:58:16Z  merged: None
- url: https://github.com/Kilo-Org/kilocode/issues/11864
- author: zakimimit  comments: 1  labels: ['bug']


### Body

### Description

### [Critical Bug] Revert Function Does Not Undo All Changes — Partial Revert Leaves Codebase in Inconsistent State

The **Revert** function does not fully undo all changes made by the agent. After triggering a revert, only **some of the changes are rolled back**, while others remain in place — leaving the codebase in an **inconsistent, partially reverted state** that does not match any valid checkpoint.

**Git version: 2.55.0 (2026-06-29)**

---

**Expected Behavior**

- Triggering **Revert** should **completely and reliably undo all changes** made since the selected checkpoint
- The codebase should be restored to an **exact, consistent state** matching the checkpoint — with no leftover modifications from after that point
- Revert should be **atomic** — either all changes are undone, or none are

**Actual Behavior**

- Revert only **partially undoes changes** ❌
- Some modified files or changes **remain untouched** after revert ❌
- The codebase is left in an **inconsistent intermediate state** that matches neither the current nor the reverted checkpoint ❌
- Users cannot trust that Revert has fully restored their prior state ❌

---

**Impact**

- 🔴 **Critical** — A revert function that leaves behind unreverted changes is fundamentally broken and dangerous. Users relying on it to safely undo agent actions are left with a **silently corrupted codebase** — potentially introducing subtle bugs that are difficult to detect and trace back

---

### Plugins

VS Code Extension

### Kilo version

7.3.63

### Steps to reproduce

1. Open Kilo Code and start a session
2. Send a prompt that causes the agent to **modify multiple files**
3. Trigger the **Revert** function on the checkpoint before those changes
4. Inspect the affected files
5. Observe that **some files are not restored** to their pre-change state

---

### Screenshot and/or share link
**V1**

https://github.com/user-attachments/assets/b7d7cd6b-21d8-4cd9-b2dc-f3a6950e28a2

---

**V2**

https://github.com/user-attachments/assets/366ad684-6ea6-420b-94a8-01cb6d7031f7

### Operating System

Windows 11 25H2

### Terminal

_No response_


### Comments


**zakimimit** (2026-07-02T10:50:22Z):

@marius-kilocode @lambertjosh @markijbema @imanolmzd-svg @Drixled @chrarnoldus @johnnyeric 

I hope you can fix this critical bug


### Timeline links

- cross-referenced: https://github.com/Kilo-Org/kilocode/issues/12275 Clarify when reverting a conversation does not restore file changes
- cross-referenced: https://github.com/Kilo-Org/kilocode/pull/12587 fix(cli): keep session reverts atomic
- closed:  


---

## Kilo-Org/kilocode#11963 (issue) — [Critical Bug] Revert Function Does Not Undo Changes Made Inside Sub-Agents — Only Reverts Main Scope

- state: **closed**  created: 2026-07-06T10:08:53Z  closed: 2026-10-13T06:07:57Z  merged: None
- url: https://github.com/Kilo-Org/kilocode/issues/11963
- author: zakimimit  comments: 4  labels: ['bug']


### Body

### Description

### [Critical Bug] Revert Function Does Not Undo Changes Made Inside Sub-Agents — Only Reverts Main Scope

The **Revert** function does not undo changes made **inside Sub-Agents**. It only reverts changes made within the **main agent's scope**, leaving any edits performed by **Sub-Agents completely untouched** — resulting in an incomplete and inconsistent revert.

---

**Expected Behavior**

- Revert should undo **all changes** made during a task, regardless of whether they were made by the **main agent** or any **Sub-Agent** it spawned
- Sub-Agent file edits should be tracked in the **same checkpoint/revert history** as the main session
- Triggering Revert should restore the workspace to a state where **no trace of Sub-Agent changes remains**, matching the selected checkpoint

**Actual Behavior**

- Revert **only undoes changes made in the main agent's scope** ❌
- Changes made **inside Sub-Agents are not reverted at all** ❌
- After reverting, the workspace is left in an **inconsistent state** — main scope changes are undone, but Sub-Agent changes **persist** ❌
- This makes Revert **unreliable** for any task that delegates work to Sub-Agents ❌

---

**Impact**

- 🔴 **Critical** — Since Sub-Agents are used for delegated, multi-step work, an incomplete revert means users **cannot trust Revert to fully undo a task**, risking leftover unwanted changes silently persisting in the codebase

---

### Plugins

VS Code Extension

### Kilo version

7.4.1

### Steps to reproduce

1. Open Kilo Code and start a session
2. Send a prompt that causes the **main agent** to spawn one or more **Sub-Agents**
3. Let the Sub-Agent(s) make file edits/changes
4. Trigger the **Revert** function to roll back to a checkpoint before this task
5. Inspect the files edited by the Sub-Agent(s)
6. Observe that the **main scope changes are reverted**, but the **Sub-Agent's changes remain in place**

---

### Screenshot and/or share link

_No response_

### Operating System

Windows 11 25H2

### Terminal

_No response_


### Comments


**zakimimit** (2026-07-06T10:10:19Z):

@marius-kilocode @lambertjosh @markijbema @imanolmzd-svg @Drixled @chrarnoldus @johnnyeric 



**zakimimit** (2026-07-18T11:35:07Z):

@marius-kilocode @lambertjosh @markijbema @imanolmzd-svg @Drixled @chrarnoldus @johnnyeric

Anyone can fix this critical bug. The main session's Revert function does not revert the work inside the sub-agents.


**DeCodeTheWeb** (2026-08-13T12:08:13Z):

Revert doesn't revert anything accept the message, always has been for me


**github-actions[bot]** (2026-10-13T06:07:57Z):

To stay organized issues are automatically closed after 60 days of no activity. If the issue is still relevant please reopen it or create a fresh new one.


### Timeline links

- cross-referenced: https://github.com/Kilo-Org/kilocode/pull/14217 fix(cli): restore sub-agent changes when reverting a session
- closed:  


---

## Kilo-Org/kilocode#12587 (pr) — fix(cli): keep session reverts atomic

- state: **closed**  created: 2026-07-28T08:35:47Z  closed: 2026-07-28T09:58:15Z  merged: 2026-07-28T09:58:15Z
- url: https://github.com/Kilo-Org/kilocode/pull/12587
- author: marius-kilocode  comments: 1  labels: []

- base: main  head: reproduce-and-fix-revert-file-rollback-bug  merge_commit: b20986b366c83a922267a9e814dd7d3100e5627e


### Body

Revert currently records a conversation rewind even when an individual snapshot checkout fails. A locked or unwritable path can therefore leave only part of the workspace restored while the UI reports the entire checkpoint as reverted.

Snapshot restoration now validates checkpoint trees before mutation and treats checkout, restore, and deletion failures as fatal. Revert, replacing an existing revert, and Unrevert all run as compensated transitions: they capture a durable baseline, restore only the checkpoint patch paths through the snapshot service, and preserve both the original and rollback failure causes. Conversation state is persisted only after every affected file reaches the requested checkpoint.

Fixes #11864


### Comments


**kilo-code-bot[bot]** (2026-07-28T08:42:42Z):

<!-- kilo-review -->
## Code Review Summary

**Status:** No Issues Found | **Recommendation:** Merge

All issues from the previous review round were addressed in this update: `KiloSessionRevert.restore` now delegates path/file resolution to `snap.revert()` (worktree-relative resolution, no more `Instance.directory` mismatch, and no more per-restore full-tree `track()`), the pre-restore step in `revert()` and the restore in `unrevert()` are now wrapped by `KiloSessionRevert.apply`'s baseline compensation, and rollback failures are combined with `Cause.combine` so the original failure cause is preserved. New tests cover the replace-revert and unrevert failure paths and a nested worktree-subdirectory restore scenario.

<details>
<summary><b>Files Reviewed (3 files)</b></summary>

- `packages/opencode/src/kilocode/session/revert.ts`
- `packages/opencode/src/session/revert.ts`
- `packages/opencode/test/kilocode/session/revert.test.ts`

</details>

<!-- kilo-review-history -->
<details>
<summary><b>Previous Review Summary</b> (commit 16f8e7e)</summary>

_Current summary above is authoritative. Previous snapshots are kept for context only._
<!-- kilo-review-history-entry -->
### Previous 
…[2046 chars omitted]


### Timeline links

- committed:  
- committed:  
- committed:  
- merged: https://api.github.com/repos/Kilo-Org/kilocode/commits/b20986b366c83a922267a9e814dd7d3100e5627e 
- closed:  
- cross-referenced: https://github.com/Kilo-Org/kilocode/pull/12521 docs: auto-sync with merged PRs (through 2026-07-29)
- cross-referenced: https://github.com/Kilo-Org/kilocode/pull/12716 docs: auto-sync with merged PRs (through 2026-08-01)
- cross-referenced: https://github.com/Kilo-Org/kilocode/pull/12742 release(jetbrains): v7.0.12-rc.3
- cross-referenced: https://github.com/Kilo-Org/kilocode/pull/12766 release(jetbrains): v7.0.12
- referenced: https://api.github.com/repos/t7tran/kilocode/commits/51137701009872096718ce6d1ba71e8757ea761d 


### Files


- `.changeset/atomic-session-revert.md` +6/-0

- `packages/opencode/src/kilocode/session/revert.ts` +51/-0

- `packages/opencode/src/session/revert.ts` +58/-30

- `packages/opencode/src/snapshot/index.ts` +24/-5

- `packages/opencode/test/kilocode/session/revert.test.ts` +222/-2


### Commits


- `16f8e7ef7fbd47755395539e7df54af3baae0c63` fix(cli): keep session reverts atomic

- `2c61d29fb7378482469296321030ab111344daa0` fix(cli): compensate checkpoint restore failures

- `fc04f4f6ff467473b1599a23c8e14716fb02dcc0` Merge branch 'main' into reproduce-and-fix-revert-file-rollback-bug


---

## Kilo-Org/kilocode#14217 (pr) — fix(cli): restore sub-agent changes when reverting a session

- state: **open**  created: 2026-09-17T00:21:18Z  closed: None  merged: None
- url: https://github.com/Kilo-Org/kilocode/pull/14217
- author: grandmaster451  comments: 5  labels: ['community', 'needs-triage', 'area:cli', 'area:docs', 'priority:p1']

- base: main  head: fix/revert-subagent-changes  merge_commit: c2ed31075d0f07545b4cc2162671d34fa55b5c47


### Body

## Issue

Fixes #11963

Reverting a parent session can leave edits recorded only by a background sub-agent on disk. Include same-worktree descendant checkpoints when undoing a parent, changing the revert point, and redoing a turn.

## Behavior and scope

Honor the parent's selected task/part boundary, including resumed `task_id` invocations, and preserve child work before that boundary. Check descendant runners in their own directory context. Use the assistant message's recorded worktree root to exclude foreign-worktree checkpoints.

Persist applied undo patches and checkpoint chronology so deleting a child preserves redo files and shared-file baselines when moving to earlier, later, or unchanged revert points. Older saved sets preserve relative ordering. Cleanup invalidates discarded descendant checkpoints while retaining child conversations.

Capture the restored tree once and compare it with the redo snapshot in one full diff, including all restored files from overlapping steps. Keep descendant `Session.BusyError` recoverable during cleanup: prompt/summarize return existing HTTP 400 responses and shell returns existing HTTP 409 without deleting parent history.

Keep only the active undo manifest after moving the boundary. Prune inactive manifests after successful redo/cleanup. Delete a removed session's own manifests and discard markers while retaining ancestor manifests needed for redo. Keep discard markers while the child's historical patches remain. Pruning is best effort after committed transitions.

Cross-worktree restoration remains out of scope. Active reverts without saved undo sets fall back to surviving history; previously lost data cannot be reconstructed. A changeset and CLI runtime architecture documentation update are included. No UI layout changes. Implemented with Codex assistance.

## How to test

From `packages/opencode/`:

```sh
bun test --timeout 30000 ./test/kilocode/session/revert-descendants.test.ts ./test/kilocode/session/revert-cleanup-http.test.ts ./test/kilocode/session/revert.test.ts ./test/session/revert-compact.test.ts ./test/kilocode/snapshot-track-timeout.test.ts ./test/kilocode/snapshot-disabled.test.ts ./test/kilocode/snapshot-cache.test.ts ./test/effect/runner.test.ts ./test/server/httpapi-error-middleware.test.ts ./test/server/httpapi-schema-error-body.test.ts
bun run typecheck
```

The 18 new cases use real Session, Snapshot, Git, directory-keyed runners, and HTTP handlers. They cover all six reviewer failures, partial/resumed-task boundaries, deleted-child transitions in both directions, shared-file and legacy sav
…[2705 chars omitted]


### Comments


**kilo-code-bot[bot]** (2026-09-17T00:26:28Z):

<!-- kilo-review -->

## Code Review Summary

**Status:** No Issues Found | **Recommendation:** Merge

Incremental review of `106fbc6a..0e1c807b` (single commit `0e1c807b`). The prior WARNING on `packages/opencode/src/session/revert.ts:116` is resolved: `prior` now derives from the persisted applied suffix (`record?.applied`) while `merge` still consumes the full `history`, so the redo/undo restore is scoped to files that are actually undone and an edit to an already-restored file survives a later boundary move. The new `unrevert` path similarly uses `saved()?.applied`, and the added regression test (`keeps an edit to a checkpoint a later boundary move already restored`) exercises the real Session/Snapshot/Git stack across a later-then-later boundary move, redo, and a trailing empty boundary. No new issues were found, so no inline comments were posted.

<details>
<summary><b>Files Reviewed (2 files)</b></summary>

- `packages/opencode/src/session/revert.ts`
- `packages/opencode/test/kilocode/session/revert-descendants.test.ts`

</details>

<!-- kilo-review-history -->
<details>
<summary><b>Previous Review Summaries</b> (13 snapshots, latest commit 106fbc6)</summary>

_Current summa
…[16898 chars omitted]


**marius-kilocode** (2026-09-21T10:12:05Z):

Reviewed and verified locally. The fix is correct: `KiloSessionRevert.ordered` collects descendant patch parts and sorts the combined set by message id, so `Snapshot.revert` keeps the earliest baseline per file. I reproduced the bug end to end with a real background sub-agent (the parent had zero patch parts, only the child recorded the edit): without the change `workspace: unavailable` and the child file remained, with the change `workspace: restored` and the file was removed. Tests pass (12 in `test/kilocode/session/revert.test.ts`, 41 in the snapshot suites), typecheck is clean, and the annotation check passes against `origin/main`.

**Main concern: the revert card does not show the sub-agent changes it now restores.**
The fix restores child-recorded files, but the revert card stays empty, so the UI under-reports the revert.

- The card is the only place the reverted file list is rendered, and it reads `session.summary()?.diffs` (`packages/kilo-vscode/webview-ui/src/components/chat/RevertBanner.tsx:22`, rendered at `:61-72`).
- That summary comes from `diffs = summary.computeDiff({ messages: range })` where `range` is parent messages only (`packages/opencode/src/session/revert.t
…[3055 chars omitted]


**WebReflection** (2026-10-09T15:00:54Z):

Thanks for iterating on this fix. I independently reviewed `703cb6187c`; the 72 focused tests and CLI typecheck pass, but additional checks using the real Session/Snapshot services reproduced six issues to address before merging. Locations below are under `packages/opencode/`:

1. **Discarded edits can return** (`src/kilocode/session/revert.ts:85-90`): revert a turn, continue so cleanup discards it, then revert an earlier retained turn. Surviving child patches restore a baseline containing the discarded parent edit. Please invalidate or exclude descendant history from discarded branches.
2. **Partial revert undoes retained child work** (same lines): descendant collection ignores `rev.partID`. A completed task before the selected boundary is undone alongside later edits. Please apply the part boundary to descendant inclusion too.
3. **Busy children in another directory are missed** (`src/kilocode/session/revert.ts:81`): runner state is directory-keyed, but the check uses the parent context. A running child in a subdirectory of the same worktree does not block restoration. Please check its actual directory context.
4. **Foreign-worktree checkpoints are collected** (`src/kilocode/sess
…[1052 chars omitted]


**grandmaster451** (2026-10-15T22:17:16Z):

@WebReflection @marius-kilocode Thanks for the detailed reproductions. I rechecked every reported case against the current head, `8aaf902a3eddf03736ce671c7fe2ecc219b206de`. The follow-up fixes are already in this PR (`8242070`, `15f0892`, and `8aaf902`); no additional code change was needed for this verification.

The six cases from the review of `703cb6187c` now have the following implementation and regression coverage:

| Finding | Current behavior and regression |
|---|---|
| Discarded edits return on a later revert | Cleanup records discarded descendant patch IDs before removing parent history; subsequent collection excludes those patches. `does not resurrect edits from a discarded child branch` verifies the original file contents and preserves the child conversation. |
| Partial revert undoes retained child work | Task-part selection respects the parent's part boundary, including a resumed child invoked on both sides of it. Both `keeps child work delegated before a partial part boundary` and `keeps the earlier invocation of a child resumed after a partial boundary` check revert and redo. |
| Busy children in another directory are missed | The guard runs with the child's actual
…[3918 chars omitted]


**WebReflection** (2026-10-16T10:40:53Z):

Thanks for the follow-up fixes. The six original direct reproductions are addressed, and I independently ran the 123 focused tests plus CLI typecheck successfully on current head `86f077ab5a`. Three related gaps still prevent approval:

1. **Deleted-child history is lost when moving later** (`src/kilocode/session/revert.ts:157-164`, under `packages/opencode/`). A child changes A before U2 and B after U2. Revert U1, delete the child, then move to U2: only A should be restored, but both A and B return because `merge` drops the saved suffix. Moving back to U1 also leaves both edits because pruning removed their checkpoints. This reproduces with real Session/Snapshot/Git services. Please retain enough checkpoint history to select later suffixes and support subsequent boundary moves.

2. **Forking loses discard invalidation** (`src/kilocode/session/revert.ts:101-110`; child copying at `src/kilocode/session/fork.ts:121-147`). After reverting and permanently cleaning up a resumed child invocation, fork the parent through an earlier retained task reference. Child cloning assigns new session/part IDs without transferring discard markers. Reverting the fork then resurrects discarded parent c
…[939 chars omitted]


### Timeline links

- committed:  
- committed:  
- committed:  
- committed:  
- committed:  
- committed:  
- committed:  
- committed:  
- committed:  
- committed:  
- committed:  
- committed:  
- committed:  
- committed:  
- committed:  
- committed:  
- committed:  
- committed:  
- committed:  


### Files


- `.changeset/revert-subagent-changes.md` +5/-0

- `packages/kilo-docs/pages/contributing/architecture/cli-runtime.md` +14/-0

- `packages/opencode/src/kilocode/session/fork.ts` +13/-3

- `packages/opencode/src/kilocode/session/revert.ts` +283/-10

- `packages/opencode/src/server/routes/instance/httpapi/handlers/session.ts` +7/-2

- `packages/opencode/src/session/prompt.ts` +4/-4

- `packages/opencode/src/session/revert.ts` +65/-7

- `packages/opencode/src/session/run-state.ts` +7/-5

- `packages/opencode/src/session/session.ts` +4/-1

- `packages/opencode/test/kilocode/session/revert-cleanup-http.test.ts` +102/-0

- `packages/opencode/test/kilocode/session/revert-descendants.test.ts` +719/-0

- `packages/opencode/test/kilocode/session/revert.test.ts` +703/-2


### Commits


- `fe60c81d8843059dd26af699ae6526ef6b364642` fix(cli): restore sub-agent changes when reverting a session

A delegated task runs in its own session with its own processor, so its edits are
recorded as patch parts there. Revert collected patch pa
…[461 chars omitted]

- `fb376da895e15ee680a85ccc469e37818f85232c` fix(cli): order parent and sub-agent patch parts in edit order

The descendant walk visits a child before its own children, so patch parts arrived in
traversal order rather than the order the edits we
…[776 chars omitted]

- `31c73a214e1154e96b9456a0a4c492711d2e456b` fix(cli): show sub-agent restored files in the revert card

The revert summary is computed from the `step-start`/`step-finish` snapshot parts of the
messages handed to `SessionSummary.computeDiff`, an
…[1281 chars omitted]

- `dc2b182d5da018bb05bc87f35958a34199efd3b7` test(cli): cover revert patch ordering when message ids are not chronological

Message ids do not sort chronologically (opencode#40991), so an id-ordered walk of the patch
parts picks the wrong snapsh
…[315 chars omitted]

- `6f0ba710e3b1268cfa75fd6bd3ce6985b7a04105` fix(cli): keep descendants idle while a revert collects their patches

The busy guard covered only the session being reverted. A descendant that is
still running keeps appending patch parts while `Kil
…[935 chars omitted]

- `f4cb589a88d2aaddc877f7e5e85d702f9217d328` test(cli): drop the fixed sleep from the sub-agent revert busy guard

The busy-guard test waited for the forked runner to become busy with
`Effect.sleep("50 millis")`. That races the scheduler (the an
…[595 chars omitted]

- `e3556bf14360fcde26dbcd99018a6b84646c0a40` chore(cli): retrigger CI after flaky unit shard

The previous unit run failed only on two pre-existing timing-sensitive tests in the Windows shard (subagent read-permission poll and same-title rename 
…[98 chars omitted]

- `158e27b5f44d8298f22e85d55c9c69a52bccdaf5` Merge branch 'main' into fix/revert-subagent-changes

Resolves the conflict in test/kilocode/session/revert.test.ts: main added the
flock/impatient-revert cases and needs Deferred and Layer from effec
…[104 chars omitted]

- `152d06e6e95c81c11decaace56815a66b7067d32` chore(cli): retrigger CI after flaky goal unit shard

The merged revision's unit (windows, 6/6) shard failed only on the goal test
"preserves metadata and paused forks while goal controls leave the tr
…[304 chars omitted]

- `c577dfa0bb9c1e6ba0bbdebef621ef2ca2577dd9` Merge remote-tracking branch 'origin/main' into fix/revert-subagent-finish

- `703cb6187c5fceae58b3c1eb1ffeffe2f7581f39` fix(cli): preserve sub-agent files when moving the revert point

- `8242070844d8a242224aa924526b8c4b33b7fcbf` fix(cli): preserve descendant revert boundaries and redo history

- `15f0892cb926f6502ee0235635eba54a8d0729ee` fix(cli): retain deleted-child checkpoint ordering

- `8aaf902a3eddf03736ce671c7fe2ecc219b206de` fix(cli): bound revert work and preserve cleanup errors

- `86f077ab5a2c5667b1c34e5f7544ff345bc5b821` Merge branch 'main' into fix/revert-subagent-changes

- `106fbc6ac145f0e8b48b2fac18c80dafa2c79fdb` fix(cli): keep checkpoint history across boundary moves, forks and late task starts

Reverting a resumed child and then moving the boundary later restored the whole
pre-revert snapshot, so every earli
…[848 chars omitted]

- `0e1c807bb7e5ee76ac353801ef76ffd06ccffbf7` fix(cli): keep edits to a checkpoint an earlier boundary move already restored

The pre-revert reset read its file set from the saved checkpoint history, so a
file whose checkpoint an earlier boundary
…[353 chars omitted]

- `3280e8680d45be9ef382040a6f322633013da363` Merge branch 'main' into fix/revert-subagent-changes

Resolve the session.ts conflict by keeping main's SessionVisibility/Auth/Config wiring and this branch's KiloSessionRevert cleanup on session remo
…[38 chars omitted]

- `02ed90455b58b4a751f36efb9c0eaa76687e22eb` fix(cli): drop the duplicate Storage import in session.ts

The merge of main into this branch kept both the branch's combined
"NotFoundError, Storage" import and main's split imports, so tsgo
reported
…[144 chars omitted]


---

## openai/codex#30214 (issue) — [Critical Data Loss] Turn-diff git corruption after rollback deletes all workspace files

- state: **open**  created: 2026-06-26T08:33:07Z  closed: None  merged: None
- url: https://github.com/openai/codex/issues/30214
- author: liu61804-byte  comments: 1  labels: ['bug', 'windows-os', 'app', 'session']


### Body

### What version of the Codex App are you using (From “About Codex” dialog)?

Version: 26.623.4041.0 (Windows)

### What subscription do you have?

free

### What platform is your computer?

Windows x64

### What issue are you seeing?

Repeated `thread_rolled_back` operations corrupt the internal turn-diff git repository, causing permanent loss of all workspace files.

After 3 consecutive rollbacks, the `.git` directory was left in a broken state:
- `.git/config` missing
- `.git/index` missing  
- `HEAD` replaced by binary garbage
- All refs point to non-existent commit objects
- `git fsck` reports `invalid sha1 pointer` for every ref
- Only 2 dangling trees remain (initial pip-installed state), out of 3,635 objects
- All user files lost; not in Recycle Bin

### What steps can reproduce the bug?

1. Work in a Codex workspace with multiple turns creating files and generating content
2. Use the rollback feature repeatedly in quick succession (3 times within ~5 minutes)
3. The internal git repository becomes corrupted, working directory goes empty

**Session ID:** `019ed009-ccd7-79b1-9fdf-078a83289ee7`
**CLI Version:** `0.140.0-alpha.2` → desktop `26.623.4041.0`
**Context window:** 258,400 tokens
**Token usage at time of corruption:** ~827,524 → ~1,304,744 total tokens

Session JSONL evidence (2026-06-24):
```json
{"type":"thread_rolled_back","num_turns":1}
```
(×3 within 5 minutes)

### What is the expected behavior?

Rollback should be an atomic, safe operation. The git repository should never be left in a corrupted or incomplete state. At minimum, the working tree should be preserved even if git state becomes inconsistent — no user files should ever be lost due to internal checkpointing failures.

### Additional information

**Environment:**
- Windows 11, PowerShell
- Workspace: `C:\Users\...\Documents\math`
- Git ref paths are deeply nested: `refs/codex/turn-diffs/checkpoints/<64-char-hash>/<64-char-hash>/<timestamp>/<uuid>` — approaching Windows MAX_PATH (260)

**Note:** The workspace files (PDF lecture notes, generated review content) were permanently lost. Session JSONL logs were the only source for partial content recovery.


### Comments


**github-actions[bot]** (2026-06-26T08:34:58Z):

Potential duplicates detected. Please review them and close your issue if it is a duplicate.

- #28847

*Powered by [Codex Action](https://github.com/openai/codex-action)*


### Timeline links

- cross-referenced: https://github.com/openai/codex/issues/31196 file deletion
- cross-referenced: https://github.com/openai/codex/issues/35910 Codex generates 214-character loose checkpoint refs that exceed Windows path limits
- cross-referenced: https://github.com/2799662352/ai-image-master/pull/250 feat(agent-chat): 命令行改的文件也能看见 diff


---

## orion-agents/orion-code#46 (issue) — Checkpoint data loss: per-process turnId collides with 7-day-old checkpoint dirs (restore overwrites current work with a previous session's files); restore failures reported as success; binary files corrupted by utf8 round-trip

- state: **closed**  created: 2026-08-06T19:42:21Z  closed: 2026-08-09T09:01:52Z  merged: None
- url: https://github.com/orion-agents/orion-code/issues/46
- author: Linux2010  comments: 1  labels: ['bug', 'reliability']


### Body

`/checkpoint restore` can silently restore content from a **previous CLI session**, overwriting the current session's work with no way back.

## 1. `turnId` is a per-process counter, but checkpoint directories live for 7 days

`src/runtime/turn-controller.ts:28`
```ts
private nextTurnId = 1;          // resets to 1 on every CLI start
```

`src/core/checkpoint.ts:42-45`
```ts
function getTurnDir(projectPath: string, turnId: string): string {
  const base = getCheckpointDir(projectPath);
  return path.join(base, `${turnId}`);        // directory name IS the turn id
}
```

`src/core/checkpoint.ts:15` keeps those directories for `CHECKPOINT_TTL_MS = 7 * 24 * 60 * 60 * 1000`.

So the first editing turn of *every* CLI session targets `checkpoints/1`, which already exists from yesterday.

## 2. The "already exists" bail-out is reported to the caller as success

`src/core/checkpoint.ts:91-92`
```ts
const dir = getTurnDir(projectPath, turnId);
if (fs.existsSync(dir)) return null;   // Already exists -> no snapshot written
```

`src/runtime/chat-controller.ts:300` / `:316`
```ts
const checkpoint = createCheckpoint(cwd, checkpointId, targets);
if (!sessionId) return { created: true, targetCount: targets.length, risky };
...
return { created: true, targetCount: targets.length, risky };   // never checks `checkpoint`
```

`created: true` regardless, so `checkpointIds.push(...)` at `chat-controller.ts:2334-2335` records a checkpoint that was never written. The trace event does record `pre_edit_checkpoint_skipped`, but the return value — which is what drives the UI — does not.

**Result:** the UI offers `/checkpoint restore 1`. Running it restores *yesterday's* file contents over today's edits. The restore itself is not checkpointed, so the loss is unrecoverable.

## 3. Restore failures are swallowed and reported as success

`src/core/checkpoint.ts:191-197`
```ts
fs.writeFileSync(target.absolutePath, content, { mode: 0o600 });
restored.push(target.relativePath);
} catch {
  // Skip files that can't be restored
}
```

Any `EACCES` / read-only mount / `ENOSPC` failure is dropped. `error` stays empty and `src/commands/index.ts:1287` prints `SUCCESS("Restored N file(s)")`. The workspace is left half-old/half-new with no indication, and the successfully-restored files are not rolled back.

## 4. Snapshots are read/written as UTF-8, so binary files are corrupted

`src/core/checkpoint.ts:112`
```ts
const content = fs.readFileSync(target.absolutePath, 'utf8');
```

If a tool targets a `.png`, `.wasm`, or a GBK-encoded text file, invalid byte sequences become U+FFFD at snapshot
…[767 chars omitted]


### Comments


**Linux2010** (2026-08-09T09:01:51Z):

Resolved by 791c3af: checkpoint IDs are collision-resistant, binary content round-trips safely, restore preflight is validated, and failures roll back instead of reporting false success.


### Timeline links

- closed:  
- cross-referenced: https://github.com/orion-agents/orion-code/pull/91 fix: resolve v0.1.4 maintenance backlog


---

## orion-agents/orion-code#91 (pr) — fix: resolve v0.1.4 maintenance backlog

- state: **closed**  created: 2026-08-08T13:18:53Z  closed: 2026-08-09T10:29:32Z  merged: 2026-08-09T10:29:32Z
- url: https://github.com/orion-agents/orion-code/pull/91
- author: Linux2010  comments: 0  labels: []

- base: main  head: v0.1.4  merge_commit: 9837b6a81b899968bf8c91f7b67f53f10e0860e5


### Body

## Summary

Merge the completed `v0.1.4` maintenance branch into `main`. This PR consolidates the security, persistence, Goal/runtime, research, dependency, architecture, PTY, and release fixes accumulated on the branch.

The published `v0.1.4` tag and npm artifact remain immutable. This PR merges newer maintenance work into `main`; it does not retag or publish the package.

## What changed

### Security and execution boundaries

- Confine file writes across symlinks and harden atomic temporary files.
- Sanitize MCP child environments and keep SSE credentials out of URLs.
- Reject unsafe caller regexes, unauthorized forked-agent tools, and dangerous command bypasses.
- Enforce harness/sandbox capabilities fail-closed; macOS seatbelt no longer claims unsupported network isolation and sensitive credential paths are denied.
- Harden AWS credential resolution, STS validation, provider gates, SSRF redirects, and research path/domain boundaries.

### Reliability, persistence, and Goal runtime

- Add shared file locks and atomic updates for session, usage, checkpoint, Goal, and research artifact state.
- Fix checkpoint collisions, binary restore, preflight, and rollback behavior.
- Preserve complete tool-call groups across denial and compaction; correct token estimation and provider stream recovery.
- Add explicitly authorized conversational Goal abandonment and close Goal audit/boundary/no-progress gaps.
- Add structured JSONL diagnostics, trace correlation, provider metrics, and concurrent-session lifecycle coverage.

### Research and renderer parity

- Make typed local/web/mixed research reachable through parent-approved capabilities without granting generic MCP or write tools.
- Enforce redirect/domain/SSRF policy, hard budgets, durable citation ordering, atomic CAS, and project path containment.
- Preserve typed source metadata in terminal, TUI, and print events.
- Resume partial/stale work safely without replaying completed external effects.
- Add end-to-end and loopback-backed real PTY research coverage.

### Architecture and dependencies

- Split the slash-command registry and chat runtime into bounded modules with dependency-boundary tests.
- Remove deprecated public OpenHorse aliases while retaining only user-facing migration compatibility strings.
- Upgrade OpenAI SDK 4.104 to the latest Node-20-compatible 6.49, remove unused dependencies, lazy-load native semantic-memory modules, and add Dependabot/policy checks.
- Document the deprecated Ink/React removal path rather than forcing a Node-22/ESM-only major upgrade into the Node 20 support line.

### 
…[1574 chars omitted]


### Timeline links

- committed:  
- committed:  
- committed:  
- cross-referenced: https://github.com/orion-agents/orion-code/issues/80 [reliability] concurrent-sessions 并发控制失效：maxSessions 未接线 + 会话 ID 碰撞 + 列错吞错致限制静默失效
- cross-referenced: https://github.com/orion-agents/orion-code/issues/83 [reliability] checkpoint 非原子写入 + TOCTOU mkdir，崩溃可能留半截检查点
- cross-referenced: https://github.com/orion-agents/orion-code/issues/84 [reliability] session-storage readMessages 遇首行损坏即 break，静默截断整个会话
- committed:  
- cross-referenced: https://github.com/orion-agents/orion-code/issues/41 MCP robustness: unhandled stdin 'error' crashes the CLI on a bad server command; stdio buffer not reset across reconnect; web-search timeout cleared before body read
- cross-referenced: https://github.com/orion-agents/orion-code/issues/47 Semantic memory search never works: sqlite-vec extension is never loaded (silent fallback to LIKE), embed failures store zero vectors that rank #1 at score 1.0, and no embedding-dimension check
- cross-referenced: https://github.com/orion-agents/orion-code/issues/81 [reliability] memory/vector-store upsert 非原子：向量写入在事务外，失败留孤儿行/索引不一致
- committed:  
- cross-referenced: https://github.com/orion-agents/orion-code/issues/60 [release] prepublishOnly 未执行 release:check 导致发布门控可绕过
- cross-referenced: https://github.com/orion-agents/orion-code/issues/62 dep-health-check 仅检测硬编码子集，未覆盖 lockfile 中全部 deprecated 包
- cross-referenced: https://github.com/orion-agents/orion-code/issues/75 [tech-debt] 缺失安全治理文档：SECURITY.md / 事故 Runbook / 命令分类器行为规范
- cross-referenced: https://github.com/orion-agents/orion-code/issues/76 [testing] v0.1.4 tests: 统一测试语义与配置契约，修复会话失败与PTY冒烟测试假阳性
- cross-referenced: https://github.com/orion-agents/orion-code/issues/86 [release] CI 未纳入 release:check/dep-health-check，发布门禁与文档不一致
- committed:  
- cross-referenced: https://github.com/orion-agents/orion-code/issues/99 [security] write_file/edit_file path containment can be bypassed through workspace symlinks
- cross-referenced: https://github.com/orion-agents/orion-code/issues/101 [v0.1.4] WebResearch maxFetchBytes is not a hard budget and stores oversized fetched sources
- cross-referenced: https://github.com/orion-agents/orion-code/issues/67 [security] SSE 传输将鉴权头写入 URL query string，令牌泄露至服务端/代理日志
- cross-referenced: https://github.com/orion-agents/orion-code/issues/77 web: pre-approved-host exemption not re-checked across redirects (#37 item 4)
- cross-referenced: https://github.com/orion-agents/orion-code/issues/78 [security] MCP stdio 把整个父进程环境传给第三方子进程，泄露 API 密钥/云凭证
- cross-referenced: https://github.com/orion-agents/orion-code/issues/79 [security] grep_ 工具对调用方传入的 pattern 直接 new RegExp，存在 ReDoS/DoS
- cross-referenced: https://github.com/orion-agents/orion-code/issues/85 [security] atomic-write 临时文件名可预测且与目标同目录，存在符号链接 TOCTOU 风险
- committed:  
- committed:  
- merged: https://api.github.com/repos/orion-agents/orion-code/commits/9837b6a81b899968bf8c91f7b67f53f10e0860e5 
- closed:  


### Files


- `.eslintrc.cjs` +3/-3

- `.github/dependabot.yml` +44/-0

- `.github/workflows/ci.yml` +103/-5

- `CHANGELOG.md` +28/-0

- `README.md` +4/-4

- `README.zh-CN.md` +5/-5

- `SECURITY.md` +74/-0

- `docs/plan/v0.1.4-dependency-governance.md` +41/-0

- `docs/plan/v0.1.4-freeze-boundary.md` +21/-10

- `docs/plan/v0.1.4-release-checklist.md` +24/-9

- `package-lock.json` +22/-190

- `package.json` +5/-6

- `scripts/dep-health-check.sh` +109/-22

- `scripts/goal-lifecycle-pty-smoke.py` +38/-17

- `scripts/ink-ui-pty-smoke.py` +7/-2

- `scripts/pty_test_config.py` +42/-0

- `scripts/release-check.js` +272/-38

- `scripts/research-renderer-pty-smoke.py` +459/-0

- `scripts/terminal-ui-pty-smoke.py` +19/-14

- `scripts/tui-ui-pty-smoke.py` +8/-4

- `src/agents/coder.ts` +7/-2

- `src/agents/fork.ts` +45/-35

- `src/agents/leader.ts` +7/-2

- `src/agents/worker-pool.ts` +5/-6

- `src/cli.ts` +1/-1

- `src/commands/context-commands.ts` +56/-0

- `src/commands/context-tool-command-handlers.ts` +709/-0

- `src/commands/core-command-handlers.ts` +933/-0

- `src/commands/diagnostic-command-handlers.ts` +1241/-0

- `src/commands/diagnostic-commands.ts` +143/-0

- `src/commands/index.ts` +36/-4202

- `src/commands/legacy-commands.ts` +43/-0

- `src/commands/model-command-handlers.ts` +373/-0

- `src/commands/model-commands.ts` +51/-0

- `src/commands/session-command-handlers.ts` +703/-0

- `src/commands/session-commands.ts` +83/-0

- `src/commands/system-commands.ts` +94/-0

- `src/commands/target-command.ts` +5/-2

- `src/commands/tool-commands.ts` +53/-0

- `src/commands/types.ts` +4/-4

- `src/commands/workflow-command-handlers.ts` +36/-0

- `src/commands/workflow-commands.ts` +92/-0

- `src/core/checkpoint.ts` +138/-30

- `src/framework/index.ts` +0/-1

- `src/framework/prompt.ts` +2/-2

- `src/framework/query.ts` +60/-12

- `src/framework/store.ts` +4/-4

- `src/framework/tool-scheduler.ts` +33/-23

- `src/framework/tool.ts` +0/-3

- `src/harness/assembler.ts` +4/-2

- `src/harness/evidence.ts` +3/-2

- `src/harness/safety.ts` +132/-16

- `src/index.ts` +2/-10

- `src/init.ts` +7/-12

- `src/ink-ui/App.tsx` +2/-2

- `src/ink-ui/components/Markdown.tsx` +13/-1

- `src/ink-ui/components/PixelHorseBanner.tsx` +2/-2

- `src/ink-ui/components/StatusLine.tsx` +2/-2

- `src/ink-ui/launch.tsx` +2/-2

- `src/ink-ui/screens/ReplScreen.tsx` +3/-3

- `src/memory/semantic-config.ts` +14/-0

- `src/memory/semantic-search.ts` +3/-16

- `src/memory/storage.ts` +4/-1

- `src/memory/vector-store.ts` +113/-22

- `src/print-ui/launch.ts` +30/-3

- `src/product/paths.ts` +19/-2

- `src/runtime/agent-runtime-controller.ts` +3/-3

- `src/runtime/chat-checkpoint.ts` +84/-0

- `src/runtime/chat-controller.ts` +122/-1248

- `src/runtime/chat-presentation.ts` +671/-0

- `src/runtime/chat-trace.ts` +281/-0

- `src/runtime/chat-workspace.ts` +226/-0

- `src/runtime/goals/accounting.ts` +1/-1

- `src/runtime/goals/completion-audit.ts` +5/-4

- `src/runtime/goals/coordinator.ts` +9/-2

- `src/runtime/goals/prompt.ts` +4/-3

- `src/runtime/goals/tools.ts` +143/-14

- `src/runtime/loop-budget.ts` +3/-3

- `src/runtime/subagents/index.ts` +8/-1

- `src/runtime/subagents/policy.ts` +2/-0

- `src/runtime/subagents/presets.ts` +2/-2

- `src/runtime/subagents/research-artifact.ts` +85/-28

- `src/runtime/subagents/research-contract.ts` +171/-23

- `src/runtime/subagents/research-renderer.ts` +88/-12

- `src/runtime/subagents/result-parser.ts` +3/-57

- `src/runtime/subagents/runtime-integration.ts` +143/-10

- `src/runtime/subagents/supervisor.ts` +100/-4

- `src/runtime/subagents/tool.ts` +152/-13

- `src/runtime/subagents/types.ts` +21/-0

- `src/runtime/subagents/web-research-adapter.ts` +101/-16

- `src/runtime/ui-events.ts` +4/-10

- `src/runtime/ui-view-model.ts` +177/-0

- `src/services/agent-runner.ts` +23/-24

- `src/services/atomic-write.ts` +59/-4

- `src/services/auth/auth.ts` +132/-37

- `src/services/auth/aws.ts` +139/-14

- `src/services/auth/index.ts` +2/-1

- `src/services/compact/auto-compact.ts` +18/-1

- `src/services/compact/compact.ts` +21/-18

- `src/services/compact/summary-generator.ts` +32/-4

- `src/services/compact/tool-call-groups.ts` +118/-0

- `src/services/concurrent-sessions.ts` +48/-6

- `src/services/config.ts` +0/-3

- `src/services/doctor.ts` +3/-3

- `src/services/file-lock.ts` +154/-0

- `src/services/llm.ts` +137/-39

- `src/services/mcp/transports.ts` +12/-14

- `src/services/provider-resilience/coordinator.ts` +79/-16

- `src/services/provider-resilience/error-classifier.ts` +33/-23

- `src/services/provider-resilience/index.ts` +8/-3

- `src/services/provider-resilience/request-gate.ts` +41/-15

- `src/services/provider-resilience/types.ts` +8/-0

- `src/services/session-index.ts` +85/-57

- `src/services/session-memory/sessionMemory.ts` +12/-7

- `src/services/session-storage.ts` +45/-12

- `src/services/storage-maintenance.ts` +20/-0

- `src/services/task-manager.ts` +17/-3

- `src/services/usage-state.ts` +94/-48

- `src/skills/loader.ts` +27/-8

- `src/skills/runtime.ts` +3/-3

- `src/skills/types.ts` +1/-1

- `src/terminal-ui/launch.ts` +36/-8

- `src/tools/bash_security.ts` +18/-27

- `src/tools/git.ts` +8/-8

- `src/tools/index.ts` +104/-9

- `src/tools/lsp.ts` +6/-6

- `src/tools/mcp.ts` +104/-7

- `src/tools/plan.ts` +4/-4

- `src/tools/sandbox.ts` +33/-17

- `src/tools/todo.ts` +3/-3

- `src/tools/web.ts` +56/-17

- `src/tui-ui/INK-REMOVAL-MIGRATION.md` +1/-1

- `src/tui-ui/launch.ts` +4/-4

- `src/tui-ui/layout.ts` +2/-0

- `src/tui-ui/runner.ts` +1/-0

- `src/tui-ui/state.ts` +24/-0

- `src/ui/markdown.ts` +2/-2

- `src/utils/debug-log.ts` +8/-4

- `src/utils/json.ts` +60/-0

- `src/utils/observability.ts` +97/-0

- `src/utils/token-estimate.ts` +35/-18

- `tests/agent-runner-response.test.ts` +23/-0

- `tests/agent-runtime-controller.test.ts` +15/-15

- `tests/agent-service-branch-coverage.test.ts` +13/-2

- `tests/api-compatibility.test.ts` +2/-2

- `tests/architecture-boundaries.test.ts` +158/-0

- `tests/atomic-write-cleanup.test.ts` +29/-0

- `tests/aws-auth.test.ts` +214/-0

- `tests/bash_security-bypass.test.ts` +12/-6

- `tests/bash_security.test.ts` +37/-9

- `tests/chat-controller-helpers.test.ts` +71/-0

- `tests/checkpoint.test.ts` +67/-0

- `tests/command-module-boundaries.test.ts` +122/-0

- `tests/compact.test.ts` +89/-11

- `tests/completion-audit.test.ts` +14/-0

- `tests/concurrent-sessions.test.ts` +205/-0

- `tests/dependency-health.test.ts` +55/-0

- `tests/exec-command-security-integration.test.ts` +94/-0

- `tests/fork-security.test.ts` +74/-0

- `tests/goal-accounting.test.ts` +8/-1

- `tests/goal-command.test.ts` +30/-1

- `tests/goal-continuity-e2e.test.ts` +13/-13

- `tests/goal-contract.test.ts` +54/-2

- `tests/goal-lifecycle-pty.test.ts` +5/-1

- `tests/goal-long-session-combined.test.ts` +7/-7

- `tests/goal-renderer-projection.test.ts` +7/-7

- `tests/goal-runtime-safety.test.ts` +8/-8

- `tests/goal-tools.test.ts` +101/-2

- `tests/harness-evidence-budget.test.ts` +53/-0

- `tests/harness-safety.test.ts` +62/-5

- `tests/harness.test.ts` +3/-1

- `tests/incremental-input.test.ts` +5/-5

- `tests/init-legacy-ui-branch-coverage.test.ts` +4/-4

- `tests/llm-fallback.test.ts` +3/-3

- `tests/llm.test.ts` +115/-0

- `tests/mcp.test.ts` +60/-0

- `tests/memory-native-lazy-load.test.ts` +35/-0

- `tests/observability.test.ts` +54/-0

- `tests/persistence-concurrency.test.ts` +108/-0

- `tests/print-mode.test.ts` +13/-9

- `tests/prompt.test.ts` +4/-4

- `tests/provider-error-classifier.test.ts` +24/-0

- `tests/provider-request-gate.test.ts` +154/-0

- `tests/provider-resilience-coordinator.test.ts` +120/-0

- `tests/query.test.ts` +71/-6

- `tests/release-scripts.test.ts` +297/-0

- `tests/research-artifact.test.ts` +124/-26

- `tests/research-contract.test.ts` +1/-1

- `tests/research-hard-limits.test.ts` +78/-0

- `tests/research-path-boundary.test.ts` +120/-0

- `tests/research-persistence-consistency.test.ts` +164/-0

- `tests/research-pty.test.ts` +46/-0

- `tests/research-renderer-parity.test.ts` +28/-2

- `tests/research-ui-sinks.test.ts` +182/-0

- `tests/runtime-controller-branch-coverage.test.ts` +3/-3

- `tests/runtime-ui-parity.test.ts` +42/-7

- `tests/sandbox.test.ts` +26/-20

- `tests/secure-storage.test.ts` +68/-0

- `tests/security-fixes-batch2.test.ts` +173/-0

- `tests/services-branch-coverage.test.ts` +21/-5

- `tests/session-commands.test.ts` +20/-10

- `tests/session-storage.test.ts` +42/-2

- `tests/skills.test.ts` +2/-2

- `tests/storage-maintenance.test.ts` +20/-0

- `tests/store.test.ts` +3/-3

- `tests/strategy-tracker.test.ts` +62/-3

- `tests/subagent-e2e.test.ts` +9/-9

- `tests/subagent-integration.test.ts` +72/-5

- `tests/subagent-research.test.ts` +421/-0

- `tests/subagent-runtime-parity.test.ts` +54/-0

- `tests/support/env.ts` +22/-0

- `tests/terminal-retention.test.ts` +2/-2

- `tests/terminal-ui-pty.test.ts` +8/-1

- `tests/terminal-ui.test.ts` +6/-6

- `tests/token-estimate.test.ts` +27/-0

- `tests/tool-allowlist.test.ts` +5/-5

- `tests/tool-call-groups.test.ts` +43/-0

- `tests/tool-confirmation.test.ts` +6/-6

- `tests/tool-scheduler.test.ts` +11/-11

- `tests/tool.test.ts` +3/-3

- `tests/tools.test.ts` +132/-23

- `tests/tui-ui-launch.test.ts` +2/-2

- `tests/tui-ui-pty.test.ts` +5/-1

- `tests/usage-state.test.ts` +26/-4

- `tests/vector-store-sqlite-vec.test.ts` +102/-0

- `tests/web-research-adapter.test.ts` +73/-4

- `tests/web-search-provider.test.ts` +2/-2

- `tests/web-ssrf-bypass.test.ts` +99/-0


### Commits


- `7340b45bc9d0fd8366205070730285e5ab9eb0c9` fix(security): contain explicit skill paths already done; harden command classifier, file-path containment, and credential encryption (closes #64, #65, #66)

#64 command classifier over-permits networ
…[1421 chars omitted]

- `5a67d6303a357c9fe21042eaa6412c5797a86a3c` fix(security): harden web preapproved redirect, MCP env, grep regex, atomic-write, and secure-storage corruption (closes #67, #77, #78, #79, #85)

- #77: re-check the preapproved-host exemption on eve
…[893 chars omitted]

- `38759ad0c575349281e5295263c77706f9472fc0` fix(reliability): enforce session concurrency limit, atomic checkpoints, and resilient message restore (closes #80, #83, #84)

- #80 (src/services/concurrent-sessions.ts): register() now enforces
  ma
…[910 chars omitted]

- `b7955b3f2b569c94ac4280123447ba99900b91d3` fix(robustness/security): harden MCP stdio and make vector search actually work (closes #41, #47, #81)

- #41 (src/tools/mcp.ts): the MCP stdio client never attached an 'error'
  listener to stdin, so
…[1733 chars omitted]

- `f63b2a34c3769d68f7ede80de9602492682c6476` fix(ci/reliability): green CI and add verification dimensions

- Skip PTY/CLI smoke suites in headless CI (no real TTY / API key); they
  still run on developer machines with a terminal and credential
…[560 chars omitted]

- `fbed03b470c01bebb9ce30e695bc542394441f0a` fix(security/reliability): block symlink escapes in file writes and enforce web-research byte budget

- write_file/edit_file: isWithinWorkspace now re-checks containment after
  resolving symlinks (re
…[1004 chars omitted]

- `791c3af6285fab7e79dcf96b594d885de160782c` fix: resolve v0.1.4 maintenance backlog

- `addaa786791ba88964c80fd100688f3216df3f65` fix: align v0.1.4 release metadata


---

## QwenLM/qwen-code#16982 (issue) — core: /rewind after /cd can restore a checkpoint into the wrong working directory

- state: **open**  created: 2026-11-12T00:10:08Z  closed: None  merged: None
- url: https://github.com/QwenLM/qwen-code/issues/16982
- author: wenshao  comments: 3  labels: ['priority/P1', 'type/bug', 'category/core', 'scope/session-management', 'scope/file-operations', 'roadmap/file-editing', 'status/ready-for-human']


### Body

## What happened?

After moving a resumed session to another directory (`/cd`, or ACP `session/cd`), `/rewind` to a checkpoint created **before** the move can restore files into the **new** working directory instead of the directory where the checkpoint was captured — silently overwriting an unrelated file that happens to share the same relative path.

Reproduction (interactive mode; file checkpointing is interactive-only by default):

1. In directory `A`, run `qwen`, edit `file.txt` through the assistant so a checkpoint captures its pre-edit content, then exit.
2. Resume that session in `A` (`qwen --resume`).
3. `/cd B`, where `B` is a different directory that also contains a `file.txt` (any content).
4. `/rewind`, pick the pre-`cd` checkpoint, restore code only.

Observed: `B/file.txt` is overwritten with `A`'s pre-edit content; `A/file.txt` is untouched. The rewind reports success with no failed files.

Mechanism (traced statically on main; the #16896 triage note 3 independently reported the same trace): directory relocation reassigns the config's working directory and drops the cached file-history service, but leaves the resume-time session payload untouched. The next access rebuilds the service bound to the **new** directory and immediately rehydrates the **old** snapshots, whose tracked-file keys are relative to the **old** root. Restore expands those relative keys against the new root — a different absolute file than the one backed up. Restored-snapshot validation only stats backup blobs by name, so it cannot catch this. Worktree enter/exit is NOT affected (those tools never change the config's working directory); the trigger is directory relocation in a resumed session.

This is the remaining wrong-restore path after #16896 / #16926 closed the crash/atomicity window: same silent wrong-restore class, different trigger.

## What did you expect to happen?

A checkpoint restores the files it captured, in the directory where they were captured — or the rewind honestly refuses / reports that the checkpoint belongs to a different working directory. It should never write captured content into an unrelated file under the new directory while reporting success.

## Client information

N/A — code-level investigation, not a session crash. Traced on `main` (v0.27.2 line, commit `01cd85b5` and current head); platform-independent (macOS/Linux/Windows share the path). Relevant code: `Config.relocateWorkingDirectory` (cwd reassignment + service reset), the lazy file-history getter (rehydration from the resume payload), and the file-history service's relative-path 
…[3070 chars omitted]


### Comments


**qwen-code-review-bot** (2026-11-12T00:10:48Z):

<!-- qwen-triage lifecycle -->

✅ **Qwen Triage finished** — [view run](https://github.com/QwenLM/qwen-code/actions/runs/43125291102). See the stage comments in this thread for the result.

✅ **Qwen Triage 已完成** —— [查看运行](https://github.com/QwenLM/qwen-code/actions/runs/43125291102)。结果见本线程中的各阶段评论。


**qwen-code-review-bot** (2026-11-12T00:22:42Z):

<!-- qwen-triage stage=1 -->

## Triage

- **Type**: bug — confirmed by static trace at `main` (`03c125c`). Admissible.
- **Labels**: `type/bug` (kept), + `category/core`, `scope/file-operations`, `scope/session-management`, `roadmap/file-editing`, `priority/P1`, `status/ready-for-human`; − `status/needs-triage`
- **Next**: land the end-to-end reproduction first (relocate a resumed session → rewind a pre-relocation turn), then decide the legacy-snapshot fallback policy before implementing.
- **Reproduced**: **no — not executed.** This was an unattended CI run; the gate never runs code under review. The mechanism below is an independent static confirmation, not a live repro. The E2E reproduction #16896 asked for still stands.
- **Priority rationale**: `P1`, not `P0` — silent, success-reported destruction of an unrelated user file with no pre-overwrite copy, but the trigger needs a specific sequence (interactive + resumed session + `/cd` + rewind to a pre-move checkpoint + a same-relative-path file in the new root).

## Verified mechanism

Every step below was read at `03c125c`; the report's trace is accurate.

1. `Config.relocateWorkingDirectory` (`packages/core/src/config/config.ts
…[9339 chars omitted]


**Bensonluo** (2026-11-16T01:50:32Z):

已接手此题——按 issue 预期行为中的"诚实拒绝"路线实现：快照记录产生目录（可选 cwd 字段，旧载荷兼容），文件恢复在 rewind 应用点整体拒绝跨目录时间线（applySnapshot 会消费全部 tracked 路径与首版备份，任一快照来自其他目录即不安全），ACP rewindToTurn 在截断会话前预检，托管边界（ManagedToolFileHistory 复制与协议白名单）同步携带该字段。已开 #17400，含 17 个新测试（未修复代码上 13 例红、正例回归保护两侧绿）。


### Timeline links

- referenced: https://api.github.com/repos/QwenLM/qwen-code/commits/61e5a63ecf16c15b9e5e02c3326b33e6f02dd0c7 
- cross-referenced: https://github.com/QwenLM/qwen-code/pull/16926 fix(core): publish file-history backups atomically
- cross-referenced: https://github.com/litang9/big_model_radar/issues/691 📊 AI CLI 工具社区动态日报 2026-11-12
- referenced: https://api.github.com/repos/QwenLM/qwen-code/commits/cb05efabb49c45577d90170f0ab3ba4453b9826b 
- cross-referenced: https://github.com/QwenLM/qwen-code/pull/17400 fix(core): record snapshot cwd and refuse cross-directory file restores
- referenced: https://api.github.com/repos/Bensonluo/qwen-code/commits/9e07e56ffde8e170fd0eb0405a28eb07230859f5 
- referenced: https://api.github.com/repos/Bensonluo/qwen-code/commits/65fa3a485e5009bdcbb1b1831326cb38a778ae6d 
- cross-referenced: https://github.com/QwenLM/qwen-code/issues/18334 C:/Program Files/Git/rewind restores the wrong version when a file was edited through two spellings of its path
- cross-referenced: https://github.com/QwenLM/qwen-code/pull/18335 fix(core): track one file under one key when tools spell its path differently


---

## QwenLM/qwen-code#17400 (pr) — fix(core): record snapshot cwd and refuse cross-directory file restores

- state: **open**  created: 2026-11-16T01:50:20Z  closed: None  merged: None
- url: https://github.com/QwenLM/qwen-code/pull/17400
- author: Bensonluo  comments: 9  labels: []

- base: main  head: fix/16982-rewind-cwd-rebase  merge_commit: None


### Body

## What this PR does

Records the capture directory on new file checkpoints and refuses to apply labelled checkpoints to another directory. Conversation-only rewind remains available. File previews are hidden when their checkpoint timeline is foreign, and cross-directory refusal reaches HTTP clients as a non-retryable conflict rather than an internal error.

The bounded deletion follow-up preserves evidence instead of guessing missing provenance. Admission compares exact-record retention distances and current-view baseline, candidate and reuse selections, and refuses unproven or refused-root transfers of confirmed captures. The recorder checks the raw full timeline and its raw retained slice. Before calling it, the live session independently checks its actual hydrated local snapshots; singleton path shortening means a raw slice is not an equivalent consumer input. The recorder also refuses conflicting selected-fragment prompt identities instead of widening the removal set beyond the session’s aggregated view. Refusals leave the transcript and API/file history unchanged. Ordinary edited histories can therefore refuse deletion; empty histories, redundant captures and evidence-preserving same-root folds remain available. These checks do not certify every future candidate order or physical-alias outcome.

The optional capture directory is preserved by the matching managed TypeScript and Java readers. No new storage format, allocator, provenance migration or filesystem-alias detector is introduced by this follow-up.

## Why it's needed

In #16982, resuming checkpoints from A and then changing to B can reinterpret A's file paths against unrelated files in B. The protection here is refusal, not relocation of the captured contents.

The review also exposed deletion sequences that forgot a newly tracked file, a mismatch between transfer refusal and successful deletion, and version-reservation changes that could make a later capture overwrite another symlinked working file. Keeping pointer strings or today's maximum version was insufficient: extending a reservation's lifetime could also change a later physical publish. The follow-up conservatively refuses those changes rather than expanding the history architecture.

The reader and admission changes belong together because the optional field crosses strict readers and retained-history consumers. Splitting writer emission from those readers would break managed history. The large existing diff also includes regression coverage and synchronized design documentation; this is not a request to expand into unrelated sugg
…[11009 chars omitted]


### Comments


**qwen-code-review-bot** (2026-11-16T02:00:20Z):

<!-- qwen-triage lifecycle -->

✅ **Qwen Triage finished** — [view run](https://github.com/QwenLM/qwen-code/actions/runs/43788585721). See the stage comments in this thread for the result.

✅ **Qwen Triage 已完成** —— [查看运行](https://github.com/QwenLM/qwen-code/actions/runs/43788585721)。结果见本线程中的各阶段评论。


**wenshao** (2026-11-16T02:08:05Z):

## 评审结论

**Request changes** —— 核心守卫的方向正确，单测也扎实；但托管 CSI 的 Java 侧快照契约没有同步新字段，托管文件历史会在第一个 `prepare` 就失败。另有一项既有快照的残余风险需要维护者明确决定。

### 阻塞项

#### C1（Critical）托管 CSI 的 Java 快照白名单未接受 `cwd`，首个 `prepare` 即被拒绝

本 PR 让每个新快照都带 `cwd`（`packages/core/src/services/fileHistoryService.ts:1072`），`ManagedToolFileHistory` 复制时保留（`packages/core/src/tools/managed-tool-file-history.ts:43`），`ManagedRuntimeFileHistory.state()` 原样展开（`packages/cli/src/serve/managed-runtime-file-history.ts:72-73`）。CSI worker 的 observation 因此多出第四个键。

而 Java 侧 `CsiFileHistoryProtocol.observation` 对每个快照要求精确的三键集合（`packages/managed-agent-server/contracts/src/main/java/com/alibaba/qwen/code/runtimebroker/transport/CsiFileHistoryProtocol.java:118`），`CsiNativeActivationProof.closed` 用 `size + contains` 做精确匹配（`.../CsiNativeActivationProof.java:1997-2001`）；该路径在 `HttpRuntimeTransport.java:294` 的响应校验与 `CsiNativeActivationProof.java:807` 的持久化 proof 校验中都会走到。

复现（用本仓已编译的 contract 类直接调用 `CsiFileHistoryProtocol.observation`）：三键快照 `ACCEPTED`；本 PR 实际产生的四键 JSON（`promptId` / `timestamp` / `trackedFileBackups` / `cwd`）`REJECTED: RuntimeBrokerException: The original CSI native activation proof is unavailable.`（409 `csi_original_activation_unavailable
…[1888 chars omitted]


**Bensonluo** (2026-11-16T03:23:46Z):

感谢详细的评审，逐项回复：

**C1 已修复**：`CsiFileHistoryProtocol.observation` 的快照白名单现接受可选 `cwd`，并按 TS 侧同一契约校验——`Path.isAbsolute` + 逐词法规范化等价 + 显式拒绝 NUL，长度上限沿用共享 `text` 的 4096；其中一处实现细节是 Node 的 `path.normalize` 会保留单个尾斜杠（`/workspace/` 在 TS 侧是被接受并原样保留的），而 `java.nio.file.Path.normalize` 会剥掉它，Java 侧已按 Node 语义对齐，避免两侧对同一份 observation 给出不同判定。用例直接进共享 fixtures（`managed-csi-file-history-v1.fixtures.json`）：valid 增 `snapshot-cwd`（首快照带 `/workspace`、第二个不带，覆盖逐快照可选语义）与 `trailing-slash-cwd`（`/workspace/`），invalid 增 `relative-cwd` / `unnormalized-cwd`（`/workspace/sub/..`）/ `nul-in-cwd` / `null-cwd` 四条；TS serve 两个测试与 Java `CsiFileHistoryProtocolTest` 消费同一份文件。本地已跑 `mvn -pl verification -am test -Dtest='CsiFileHistoryProtocolTest'`（任务隔离仓库）通过，且在旧协议代码上该测试因 `snapshot-cwd` 被三键白名单拒绝而红（RED 验证，与您"三键接受、四键拒绝"的复现一致）。TS 侧无第二处白名单：serve/hosted CSI 解析共用 core 的 `parseManagedToolFileHistoryState`，本 PR 已在该解析器接受并校验 `cwd`。未本地跑的：Managed Agent Java/native 全量套件与 `csi-sql-worker-acceptance`（需完整 CI profile 与构建产物），留 CI。

**S2 已同步**：两版设计文档该节改为「worktree 无需改动；relocation 已实现（#16982）」，写明决策（可选 `cwd` + 托管契约同契约校验）、拒绝语义（应用点整体拒绝、ACP 截断前预检、`getDiffStats` 不再给出误导统计、conversation-only 保留）与 legacy 兜底（无标签快照不计外来、原始路径保留、收紧方案列为维护者后续决策）。

**S3 已补**：`Session.test.ts
…[813 chars omitted]


**qwen-code-review-bot** (2026-11-16T06:38:36Z):

<!-- qwen:serve-ab -->
### 🩺 serve daemon A/B
Built the PR base vs this PR head `9e07e56`, drove a fixed endpoint set against each, and diffed the JSON responses. Only fields that changed are shown.

#### `health-deep-with-session`

| field | PR base (before) | this PR (after) |
| --- | --- | --- |
| `activeWorkStaleMs` | `124` | `125` |

— _Qwen Code · serve A/B_



**wenshao** (2026-11-16T06:40:16Z):

**Verdict: `findings`** · 375 / 382 scripted assertions passed, 7 failed (all attributed `pr`) · verified head `9e07e56ffde8e170fd0eb0405a28eb07230859f5` (base `bcad4429`, trial merge into `516e963f` → `22d29e2d9f`).
The central claim is proven load-bearing: on the base build a cross-directory `/rewind` silently
overwrites and deletes an unrelated file in the new root; on this head it refuses and changes
nothing. The refusal path, however, ships four behavioural defects of its own — one of them a
silent partial file restore (`b1`), i.e. the same class of data-integrity failure the PR exists
to remove.

<details>
<summary>中文摘要</summary>

**结论：`findings`（375/382 断言通过，7 条失败，均归因 PR）。**

**A/B 中心主张成立**：基线臂（merge-base `bcad4429`）在跨目录 `/rewind` 时把 A 目录捕获的内容写进 B 目录的同名文件（`unrelated-in-b` → `captured-in-a`），并会按首版回退把 B 目录里无关的 `ghost.txt` 直接删除，两次都报告成功（`filesFailed: []`）；head 臂整体拒绝，两个文件与时间线均未改动。同目录、legacy（无 `cwd`）与词法等价拼写三项正例在两侧一致通过。证据图 `01-ab-cross-directory-rewind.png`。

**findings（按严重度）**：

1. **静默部分恢复（回归）**：折叠守卫在「幸存快照是 legacy 无标签、被删快照带的是当前根」时放弃折叠，而这一场景是可证明同根的。随后 rewind 只应用幸存的备份，返回 `filesChanged=[] / filesFailed=[]`——基线臂在同一夹具上把文件恢复成 `zero`，head 留在 `one`。见 `03-finding-probes.png`。
2. **可预期拒绝报成
…[13800 chars omitted]


**Bensonluo** (2026-11-17T02:56:42Z):

Thanks for the detailed review. The current local revision addresses the HTTP 500 classification, ACP survivor-slice precheck and foreign turn-diff findings. The HTTP route returns a non-retryable 409 for `cross_directory_checkpoint`; ACP no longer rejects because of a foreign checkpoint in the suffix it will discard, while a foreign survivor still refuses before truncation; `getTurnDiff` now follows the existing foreign-timeline preview guard.

For the mixed legacy/labelled deletion case, I reproduced the silent partial restore with real files: delete labelled p2 after unlabelled p1, persist/reload, and rewind p1; the file stays `one` rather than restoring `zero`, with empty changed/failed lists. I have taken the conservative path: refuse the deletion using the existing `invalid_history` category before transcript replacement, preserving the transcript and recovery endpoint. The existing ACP/HTTP mapping reports this as `message_history_invalid` / 409. Direct rewind of old unlabelled checkpoints is unchanged.

I did not relax the fold solely on `deleted.cwd === currentRoot`, because that does not establish the legacy survivor's origin. A separate real-file counterexample is:

1. A
…[4334 chars omitted]


**Bensonluo** (2026-11-18T17:05:09Z):

## History deletion and file recovery: what changed

This follow-up addresses review findings where deleting conversation history could damage the backup information used to restore files. The main change is simple: keep that information, or stop the deletion before saving any changes. Some histories therefore remain undeletable. The remaining data-loss case and failed repository checks are explained below; I am not asking for merge on the strength of targeted tests alone.

### 1. Fixes for the reported deletion failures

- **[R2-2: deleting one part of history could lose another file's backup](https://github.com/QwenLM/qwen-code/pull/17400#discussion_r4595695110).** The repeated a/b/c deletion sequence and its batch equivalent now preserve the required backup information or refuse the deletion before writing. The tests also save and reload the history, then check the actual file-recovery result.
- **[R2-3: a failed backup transfer could still be followed by deletion](https://github.com/QwenLM/qwen-code/pull/17400#discussion_r4595695114).** Refusing the transfer now leaves the affected records intact. Tests check the saved transcript bytes and confirm that replacement was not calle
…[11310 chars omitted]


**doudouOUC** (2026-11-23T03:14:40Z):

## Review findings

Reviewed at `1fdf656c58`. The cross-directory refusal and the same-directory reload path both work end-to-end: capture in A, resume in B, the restore refuses before touching either directory, and a same-root reload restores the original bytes. Two guard-side problems remain.

### MAJOR — the admission budget over-reserves and rejects prepares whose committed record would fit

`packages/cli/src/serve/managed-csi-file-worker.ts:167` (`const metadataBytes = 25600;`) and `:170` (`2 * snapshotsBytes + preparationBytes + metadataBytes`)

The new check reserves a fixed 25.6 KiB metadata allowance *plus* two full copies of the snapshot array on every check, far more than the actual durable record. Legitimate prepares whose committed record would fit under the real 64 KiB `maxInlineResourceBytes` limit are now rejected with `managed_csi_history_capacity_exceeded`.

Reproduced with the real `historyFits` and a simulated `commitHostedCsiHistory` payload shape (single new file per turn, cwd `/workspace/acme/service`, 16-char backup names):

```
turns  base-admitted  new-admitted  actual durable bytes (limit 65536)
12     yes            yes           25049
13     yes        
…[2958 chars omitted]


**wenshao** (2026-11-23T09:26:17Z):

I couldn’t complete a verified review because the review environment’s GitHub authentication is invalid, preventing the PR from being fetched. This is **not a no-blocker verdict**.


### Timeline links

- committed:  
- cross-referenced: https://github.com/QwenLM/qwen-code/issues/16982 core: /rewind after /cd can restore a checkpoint into the wrong working directory
- committed:  
- committed:  
- committed:  
- committed:  
- committed:  
- committed:  
- committed:  
- committed:  
- committed:  
- committed:  
- committed:  
- committed:  
- committed:  
- committed:  
- committed:  
- committed:  
- cross-referenced: https://github.com/QwenLM/qwen-code/issues/18334 C:/Program Files/Git/rewind restores the wrong version when a file was edited through two spellings of its path
- cross-referenced: https://github.com/QwenLM/qwen-code/pull/18335 fix(core): track one file under one key when tools spell its path differently


### Files


- `docs/design/2026-11-11-file-history-atomic-backup.md` +130/-33

- `docs/design/2026-11-11-file-history-atomic-backup.zh-CN.md` +87/-26

- `packages/cli/src/acp-integration/session/Session.test.ts` +939/-0

- `packages/cli/src/acp-integration/session/Session.ts` +86/-8

- `packages/cli/src/serve/contracts/managed-csi-file-history-v1.fixtures.json` +368/-0

- `packages/cli/src/serve/managed-csi-file-history-protocol.test.ts` +167/-53

- `packages/cli/src/serve/managed-csi-file-history-protocol.ts` +6/-0

- `packages/cli/src/serve/managed-csi-file-worker.test.ts` +124/-1

- `packages/cli/src/serve/managed-csi-file-worker.ts` +43/-3

- `packages/cli/src/serve/multi-workspace-sessions.test.ts` +31/-0

- `packages/cli/src/serve/server/error-response.test.ts` +70/-0

- `packages/cli/src/serve/server/error-response.ts` +14/-0

- `packages/core/src/services/chatRecordingService.test.ts` +159/-0

- `packages/core/src/services/fileHistoryService.test.ts` +4669/-117

- `packages/core/src/services/fileHistoryService.ts` +847/-71

- `packages/core/src/tools/managed-tool-file-history-protocol.test.ts` +197/-2

- `packages/core/src/tools/managed-tool-file-history-protocol.ts` +22/-0

- `packages/core/src/tools/managed-tool-file-history.test.ts` +82/-0

- `packages/core/src/tools/managed-tool-file-history.ts` +1/-0

- `packages/core/src/utils/file-history-snapshots.ts` +398/-10

- `packages/core/src/utils/message-group-deletion.test.ts` +1098/-13

- `packages/core/src/utils/message-group-deletion.ts` +43/-4

- `packages/sdk-java/managed-kubernetes-archive/contracts/src/main/java/com/alibaba/qwen/code/runtimebroker/transport/CsiFileHistoryProtocol.java` +15/-1

- `packages/sdk-java/managed-kubernetes-archive/verification/src/test/java/com/alibaba/qwen/code/runtimebroker/transport/CsiFileHistoryProtocolTest.java` +44/-0


### Commits


- `c28cbffc1decb92d2d7737e638cbbb2d616ca9ba` fix(core): 记录快照产生目录，拒绝跨目录文件恢复

已 resume 的会话经 /cd（或 ACP session/cd）移动到另一目录后，/rewind 恢复移动前创建的检查点时，相对跟踪键按当前工作目录展开，会把旧目录捕获的内容写进新目录下恰好同相对路径的无关文件（首版回退为空时甚至删除该文件），且报告成功无失败。

- FileHistorySnapshot 及其序列化格式新增可选
…[515 chars omitted]

- `9e07e56ffde8e170fd0eb0405a28eb07230859f5` fix(core): accept snapshot cwd in the managed CSI Java contract and align validators

评审轮跟进（#17400）：

- C1：CsiFileHistoryProtocol.observation 的快照白名单接受可选 cwd，并按 TS 侧同一契约校验（绝对、逐词法规范化、无 NUL、4096 上限；Node 
…[425 chars omitted]

- `ec928f0c1ea33f5c492ed97e960cdc5f83014f0c` fix(serve): reserve the worst-case snapshot cwd in the CSI capacity projection

容量预估在为新 prompt 投影快照时为每个字段预留最大 wire 形状，但漏掉了新
快照必然携带的 cwd（协议限长 4096）。运行时记录 cwd 后，一次通过的
prepare 可能产生超过 64 KiB 契约的响应——历史已被改动
…[163 chars omitted]

- `e47a5dab9307997e947dfab530d5db758f13e504` fix(core,serve): keep snapshot keys in their labeled cwd coordinate system and budget durable snapshot copies

终审闸回炉发现的两个深层缺口：

① restoreFromSnapshots 水合时对带 cwd 标签的快照，键的缩写基准必须
是快照自己的捕获目录，而不是水合目录。否则在 c
…[365 chars omitted]

- `f7c74b1282b84593a8f07cda688afda8f4df51d8` fix(serve): budget the durable preparation payload and intentRef in CSI capacity admission

r3 回炉发现：historyFits 只对快照段按双份建模，漏了 durable prepared
record 里同样受 64 KiB 契约限制的 preparation 载荷（invocations 与
pat
…[172 chars omitted]

- `21552229af2211b824f5871c11ed33ed09c1370f` test(core,serve): type the capacity preparation fixture and pin alias/mixed-directory safety

r4 回炉两项处理：

① 容量测试的 preparation 夹具补齐类型：invocation 引用改为
ManagedSessionDurableRef 的五字段真实形状，preparation 显式标注

…[277 chars omitted]

- `8ad1100cf040027bf73807027f14630193d379d3` fix(serve): reserve the enumerated durable-record metadata, including the host-session cwd, in CSI capacity admission

r6 回炉：固定 1024B 元数据余量盖不住 durable record 里的独立变长项——
authority.recordEnvelope 内嵌 host
…[232 chars omitted]

- `3e1e7db9d1e18cf927a945710597b5278fec7423` fix(serve): bound the metadata allowance at the worst-case JSON expansion of the host cwd

r7 回炉：host cwd 的协议限长 4096 是字符数；JSON 转义把单字符展开到
最多 6 字节（控制字符 \uXXXX、引号/反斜杠 2 字节），序列化后仅
cwd 一项最坏即 ~24.6 KiB，5120
…[85 chars omitted]

- `951bd72378d02c7c8b95338d2427223e951d8571` test(serve): validate capacity fixtures and independently detect missing preparation budgets

Use native readback and preparation parsers to validate both small and large batches. Assert that both fit
…[480 chars omitted]

- `65fa3a485e5009bdcbb1b1831326cb38a778ae6d` fix(core): keep file-history coordinates exact across aliases and path grammars

Third follow-up to the capture-directory recording in #16982 review.

- Preserve POSIX execution expressions end to end
…[1527 chars omitted]

- `f77a3d296062cd83c2882914b9e8627093dfc153` fix(core): reject control characters in snapshot cwd on both protocol sides

Signed-off-by: Benson LUO <luopengllpp@hotmail.com>

- `94d428871ba4e896432877ea82a8cd8cfc589040` refactor(core): harden snapshot hydration against prototype keys

Signed-off-by: Benson LUO <luopengllpp@hotmail.com>

- `20cf7bbeb8eb74fea0652aac245732afded45b25` merge: integrate upstream main before file history safety closeout

- `897452a606594bfba8b4a99e77f3a3c45cc9b0f9` fix(core): refuse file history deletion that changes recovery evidence

- `b67c6c9130ba6bafe09df65b23658af4d128d76c` fix(core): preflight the retained deletion caller before persistence

- `77a5aef364b7780c0d721925cc7db984e33a41fb` fix(cli): preflight hydrated history before message deletion

- `1fdf656c58fb9c35949e229bdce6743f85ac5e6e` test(cli): isolate the POSIX hydrated-history matrix on Windows

Signed-off-by: Benson LUO <luopengllpp@hotmail.com>


---

## QwenLM/qwen-code#18334 (issue) — C:/Program Files/Git/rewind restores the wrong version when a file was edited through two spellings of its path

- state: **open**  created: 2026-11-25T07:40:23Z  closed: None  merged: None
- url: https://github.com/QwenLM/qwen-code/issues/18334
- author: shaojunying  comments: 0  labels: []


### Body

### What happened?

When the model edits one file twice and spells its path differently, `/rewind` to a checkpoint before both edits does not restore the original content. The file ends at its state between the two edits. The rewind reports success and lists the file twice in `filesChanged`.

Different spellings of one path are common:
- On Windows, a model writes `C:/proj/a.ts` in one call and `C:\proj\a.ts` or `c:\proj\a.ts` in another.
- On any platform, a path can carry a `.` segment.

Version: `main` at `deeafba7ba` (v0.28.3).

Root cause:

1. The edit and write-file tools pass `file_path` to `FileHistoryService.trackEdit()` as the model wrote it (`packages/core/src/tools/edit.ts:770`, `tools/write-file.ts:517`).
2. `trackEdit()` keys the file by `maybeShortenFilePath(filePath)` (`services/fileHistoryService.ts:846`). That helper compares the raw string with `this.cwd + sep` (`:1653-1659`). A path that is not spelled exactly like `cwd` keeps its own absolute key, so one file gets two keys.
3. On rewind, each key is restored on its own. The first key is restored to its backup at the checkpoint. The checkpoint has no entry for the second key. So that key is restored to its first backup, which holds the content after the first edit. The key that is restored last wins.

Minimal reproduction (vitest, in `fileHistoryService.test.ts`). The `.` segment works on every platform:

```ts
const file = join(projectDir, 'a.ts');
const alias = `${join(projectDir, '..')}${sep}.${sep}${basename(projectDir)}${sep}a.ts`;
await writeFile(file, 'v0');
await svc.makeSnapshot('p1');
await svc.trackEdit(alias); await writeFile(file, 'v1');
await svc.makeSnapshot('p2');
await svc.trackEdit(file);  await writeFile(file, 'v2');
await svc.rewind('p1', false);
expect(await readFile(file, 'utf8')).toBe('v0'); // main: 'v1'
```

On Windows, the same test with `file.split(sep).join('/')` or with the drive letter in the other case also gives `'v1'`.

### What did you expect to happen?

One file is tracked under one key, however the path is spelled. Rewinding to `p1` restores `v0`.

Suggested fix: in `maybeShortenFilePath()`, resolve the path and use `path.relative()` to decide whether it is inside `cwd`. `path.relative()` ignores case on Windows. The workspace checks (`isPathWithinRoot`) already work this way. I opened a PR with this change and a regression test.

### Client information

<details>
<summary>Client Information</summary>

Found by reading the source on `main` at `deeafba7ba` (v0.28.3) and reproduced with a unit test on Windows 11, Node 24. Not taken from `/about`.

</d
…[184 chars omitted]


### Timeline links

- cross-referenced: https://github.com/QwenLM/qwen-code/pull/18335 fix(core): track one file under one key when tools spell its path differently


---

## QwenLM/qwen-code#18335 (pr) — fix(core): track one file under one key when tools spell its path differently

- state: **open**  created: 2026-11-25T07:40:33Z  closed: None  merged: None
- url: https://github.com/QwenLM/qwen-code/pull/18335
- author: shaojunying  comments: 4  labels: ['review/self-reported']

- base: main  head: junyingshao/rewind-path-aliases  merge_commit: e3b99e6703d767cdd648713f905b9b88abe66f86


### Body

## What this PR does

This PR keys a file in the file history by its resolved path. Separator, `.` / `..` segment and drive-letter-case spellings of one path now map to one key, so `/rewind` restores the file to its state at the chosen checkpoint. Examples: `C:/proj/a.ts`, `c:\proj\a.ts` and `C:\proj\a.ts`, or `/tmp/./proj/a.ts` and `/tmp/proj/a.ts`. Relative keys that an older build stored (for example `../other/a.txt`) are resolved the same way on resume.

## Why it's needed

The edit and write-file tools pass `file_path` to `trackEdit()` as the model wrote it. `maybeShortenFilePath()` compared that raw string with `cwd + sep`. Any other spelling of the same path kept its own absolute key, so one file had two keys. On rewind to a checkpoint before both edits, the first key was restored to the right version. The second key had no entry at that checkpoint, so it was restored to its own first backup: the content after the first edit. The file ended at that intermediate state, and the rewind reported success.

The helper now resolves the path and uses `isSubpath()` from `utils/paths.ts` to decide whether it is inside `cwd` (case-insensitive on Windows). A path outside `cwd` is stored resolved. Relative inputs are resolved against `cwd` first, so a legacy `../x` key and a later absolute spelling converge (review R1-2).

`..` is resolved the way the OS resolves the path the tools write. Windows collapses `..` lexically. On POSIX, `..` goes up from the real path of the directory before it, so `root/alias/../a.ts` with `alias -> proj/sub` keys `proj/a.ts`, the file actually written (review R1-1). Every other segment stays as spelled, so a clean workspace-relative path, including the hosted runtime's keys, is keyed exactly as before.

## Reviewer Test Plan

### How to verify

```
npx vitest run src/services/fileHistoryService.test.ts
```

New tests in `one file reached through two path spellings`:

- `rewinds to the version before the first edit`: the aliases are a `.` segment on every platform, plus forward slashes and the other drive-letter case on Windows.
- `rewinds an outside-cwd file edited through two spellings` (review R1-5).
- `converges a resumed relative ../ key with a later absolute spelling` (review R1-2): a persisted `../<sibling>/a.txt` key, then an absolute `trackEdit`, then rewind to `v0`.
- `through a symlink > restores the physical file` and `through a symlink > does not unlink the lexically cancelled path when rewinding a new file` (review R1-1, POSIX only).

### Evidence (Before & After)

N/A — no UI change. Before: `expected [ 'a dot segme
…[2059 chars omitted]


### Comments


**wenshao** (2026-11-25T12:49:21Z):

评审全流程完成（16 维度 finder + 2 轮验证 + 4 轮反向审计，收敛于连续两个 dry 轮；裁决 Request changes；报告与缓存已持久化，worktree 已清理，主工作树未触碰）。以下为正式评审结论：

---

**Review: Request changes** — 2 blocking findings, both reproduced against the merge base (`deeafba7`) with executed probes at head `a4e3bf8a`.

The approach is right and the reported incident (issue #18334) is faithfully fixed: `resolve()` + `path.relative()` unifies the spellings the issue enumerates, and the new regression test is a genuine witness — red on the base (`a dot segment: v1`, expected `v0`), green on this head. The blockers are two alias shapes this change makes *newly* wrong, outside the shape the test pins.

### Blocking

**R1-1 — Lexical `..` resolution across a symlink retargets restore/unlink I/O** (`packages/core/src/services/fileHistoryService.ts:1660`)

`trackEdit` backs up from the raw spelling (`createBackup(filePath)`, :866/:880) while `applySnapshot` restores to `maybeExpandFilePath(key)` (:1504). For a spelling that fails the old raw `cwd + sep` prefix check — e.g. cwd `root/proj`, symlink `root/alias -> proj/sub`, an edit spelled `root/alias/../a.ts` (physically `proj/a.ts`) — the old code kept the raw key and OS resolution hit the ri
…[4265 chars omitted]


**wenshao** (2026-11-26T08:35:16Z):

## Review — head `a4e3bf8a`

**Verdict: the fix is correct and the new regression test genuinely pins it. One must-fix item — the new test block is not Prettier-clean, which reddens the required `Lint & Static` check. No logic blockers.**

### Must fix

**`packages/core/src/services/fileHistoryService.test.ts:165` — Prettier violation (85 chars against `printWidth: 80`).**

```ts
        ['a dot segment', `${parent}${sep}.${sep}${basename(projectDir)}${sep}a.ts`],
```

- `prettier --experimental-cli --check` (3.6.1, the CI invocation) exits **1** on this file. The base version of the same file is clean (`--stdin-filepath --list-different` on `deeafba7ba`'s blob prints nothing), so the violation is introduced by this PR, not inherited.
- The `Run Prettier` step of the `lint_and_static` job runs `node scripts/lint.js --prettier` → `prettier --experimental-cli --check .`, and `Lint & Static (ubuntu-latest, Node 22.x)` is a required check.
- Fix: `npx prettier --write packages/core/src/services/fileHistoryService.test.ts`. Expected shape:

```ts
        [
          'a dot segment',
          `${parent}${sep}.${sep}${basename(projectDir)}${sep}a.ts`,
        ],
```

### What I verified

…[2825 chars omitted]


**shaojunying** (2026-11-26T09:18:08Z):

Thanks for catching this. I ran `prettier --write` on `fileHistoryService.test.ts`, so the alias entry is now split over four lines (01a7e55f66). The file passes `prettier --check`, and `fileHistoryService.test.ts` still passes (56/56).



**shaojunying** (2026-11-26T11:50:57Z):

Thanks for the detailed review, and sorry I missed the two blockers from the first round. All in cb3a95e537:

- **R1-1 (symlink `..`):** `..` is now resolved the way the OS resolves the path the tools write. On POSIX it goes up from the `realpath` of the directory before it, so `root/alias/../a.ts` with `alias -> proj/sub` keys `proj/a.ts`. Windows collapses `..` lexically, so it keeps `path.resolve`. The tracking `cwd` goes through the same function. Every other segment stays as spelled, so clean workspace-relative keys (including the hosted ones in `managed-runtime-file-history.ts:122-126`) are unchanged. New POSIX tests: `through a symlink > restores the physical file` and `> does not unlink the lexically cancelled path when rewinding a new file`. They skip on Windows, so I ran the same two scenarios against the built service in WSL. Result: `v0` restored, the new file removed, and the bystander untouched.
- **R1-2 (legacy `../x` keys):** your fix. Relative inputs are resolved against `cwd` and go through the same check. New test: `converges a resumed relative ../ key with a later absolute spelling` (persisted `../<sibling>/a.txt`, absolute `trackEdit`, rewind to `v0`). It fails
…[1031 chars omitted]


### Timeline links

- committed:  
- committed:  
- committed:  


### Files


- `packages/core/src/services/fileHistoryService.test.ts` +153/-1

- `packages/core/src/services/fileHistoryService.ts` +64/-6


### Commits


- `a4e3bf8a73987cffc88ed196ff1ff9d00d41c303` fix(core): track one file under one key when tools spell its path differently

trackEdit keys a file by maybeShortenFilePath(file_path), and the edit
and write-file tools pass file_path as the model w
…[433 chars omitted]

- `01a7e55f669c0146563efce6e89a18f93f4e2e04` style(core): format the path-alias rewind test

- `cb3a95e537fba72831adff99b8de4fba0d7a7ce3` fix(core): resolve relative and symlinked .. tracking paths as the OS does

Review follow-up for the file-history key change.

- R1-2: resolve a relative key (as older builds stored for paths like
  <
…[619 chars omitted]


---

## RooCodeInc/Roo-Code#9307 (issue) — [BUG] Critical(?) bug with checkpoints. Everything's gone!

- state: **closed**  created: 2025-11-17T15:38:17Z  closed: 2026-01-27T22:06:52Z  merged: None
- url: https://github.com/RooCodeInc/Roo-Code/issues/9307
- author: jwadow  comments: 3  labels: ['bug', 'Needs Product Input']


### Body

### Problem (one or two sentences)

I suspect this is a rare bug. As it turns out, it's only a visual one. Yes, I can't view Roo's chat history anymore.

1) Shortly before recording, I deleted my message; it was the last one.
2) Then I clicked "Restore files and task" on the next checkpoint, but nothing happened.
3) I tried it again, and at that point my entire chat was cleared. Restarting VS Code didn't help.
4) But when I click "Resume Task" model starts replying to me from where the chat was cleared.

Roo Cloud was disabled, if it matters.

The moment I found bug:

https://github.com/user-attachments/assets/d7918d7e-7920-48bc-93da-c5c7873c2e35

In a moment of panic I pressed "Resume Task" and model worked with all context:

https://github.com/user-attachments/assets/60677905-34c8-4209-840f-7b0891737653

### Context (who is affected and when)

.

### Reproduction steps

.

### Expected result

.

### Actual result

.

### Variations tried (optional)

_No response_

### App Version

3.32.1

### API Provider (optional)

None

### Model Used (optional)

_No response_

### Roo Code Task Links (optional)

_No response_

### Relevant logs or errors (optional)

```shell

```


### Comments


**ghost** (2025-11-17T15:42:01Z):

I'm exploring a potential fix for this checkpoint restoration UI bug and will open a PR to share progress.


**ghost** (2025-11-17T15:58:39Z):

Opened PR #9309 with my attempt at addressing this issue. The fix adds a UI refresh after checkpoint restore operations to ensure the chat history is displayed correctly. Feedback welcome!


**hannesrudolph** (2026-01-27T22:06:51Z):

Closing as stale - the linked Linear issue has been archived/completed.


### Timeline links

- referenced: https://api.github.com/repos/RooCodeInc/Roo-Code/commits/ec17fbf1ce79bdc11e4f8061aa2a6cb0c9dbe682 
- cross-referenced: https://github.com/RooCodeInc/Roo-Code/pull/9309 fix: refresh UI after checkpoint restore operation
- closed:  


---

## RooCodeInc/Roo-Code#9530 (issue) — [BUG]  why roo code rollback touch files that not was edited in roo code?

- state: **closed**  created: 2025-11-24T07:55:24Z  closed: 2026-01-07T01:09:01Z  merged: None
- url: https://github.com/RooCodeInc/Roo-Code/issues/9530
- author: onlineapps-cloud  comments: 3  labels: ['bug', 'Issue/PR - Triage']


### Body

### Problem (one or two sentences)

hi, why when i made rollback roo code checkpoint delete files that not edited by roo code?
example, in project folder i create new file manually,, after that if i made rollback, this file gone, but i don't open in roo code and don't edit them, if i rollback some task in roo code, it's rollback everything, and delete files that was edited in other tasks

### Context (who is affected and when)

it's happend with all files, no matter i edited it in roo code or not

### Reproduction steps

create manually file in project folder, before rollback, rollback using some checkpoint  that was created before creating file, file is deleted.

### Expected result

i expect to rollback only files that was edited and changes in roo code

### Actual result

rollback all files in project folder

### Variations tried (optional)

_No response_

### App Version

Version: 3.34.1 (8f643bbd)

### API Provider (optional)

None

### Model Used (optional)

_No response_

### Roo Code Task Links (optional)

_No response_

### Relevant logs or errors (optional)

```shell

```


### Comments


**ghost** (2025-11-24T08:00:24Z):

I'm exploring a potential fix for this issue where rollback is deleting files that weren't edited by Roo Code. I'll investigate the checkpoint/rollback implementation to ensure it only reverts files that were actually modified through Roo Code.


**ghost** (2025-11-24T08:19:28Z):

I've submitted a PR to fix this issue: https://github.com/RooCodeInc/Roo-Code/pull/9532

The problem was that the rollback feature was using `git clean -d -f` which removes ALL untracked files, including those created manually outside of Roo Code. 

The fix simply removes the git clean command, allowing `git reset --hard` to properly handle the rollback - which only affects tracked files and preserves any untracked files.

I've also added a test to ensure manually created files are preserved during rollback operations. All existing tests continue to pass.


**hannesrudolph** (2026-01-07T01:09:01Z):

Because it is restoring the state of your repo from the point at which you roll it back to. 


### Timeline links

- referenced: https://api.github.com/repos/RooCodeInc/Roo-Code/commits/752f6995a4b4217b5aa6c54d41a62997d64651b9 
- cross-referenced: https://github.com/RooCodeInc/Roo-Code/pull/9532 fix: preserve untracked files during checkpoint rollback
- closed:  


---

## RooCodeInc/Roo-Code#9532 (pr) — fix: preserve untracked files during checkpoint rollback

- state: **closed**  created: 2025-11-24T08:18:14Z  closed: 2026-01-06T21:50:24Z  merged: None
- url: https://github.com/RooCodeInc/Roo-Code/pull/9532
- author: ghost  comments: 1  labels: ['bug', 'size:M', 'Issue/PR - Triage']

- base: main  head: fix/preserve-untracked-files-on-rollback  merge_commit: c92e005218b08c7dc1a8af22101b9577b36471a5


### Body

This PR fixes issue #9530 where rollback was deleting files that were not created or tracked by Roo Code.

## Problem
When using Roo Code's rollback feature with checkpoints, ALL files in the project folder were being deleted, including files that were manually created by users outside of Roo Code. This was happening because the `git clean -d -f` command removes all untracked files, not just those that were part of the checkpoint system.

## Solution
Removed the `git clean` command from the `restoreCheckpoint` method. Now the rollback uses only `git reset --hard`, which properly restores tracked files to their checkpoint state while preserving any untracked files that were manually created by the user.

## Changes
- Removed `git clean -d -f` from the `restoreCheckpoint` method in `ShadowCheckpointService.ts`
- Added a comprehensive test to verify that manually created files are preserved during rollback

## Testing
- All existing tests pass ✅
- Added new test specifically for this scenario ✅
- The test simulates the exact bug report scenario:
  1. Creates checkpoints
  2. User manually creates a file outside of Roo Code
  3. Rollback to an earlier checkpoint
  4. Verifies the manually created file is preserved

Fixes #9530
<!-- ELLIPSIS_HIDDEN -->

----

> [!IMPORTANT]
> Fixes issue #9530 by removing `git clean` from rollback to preserve untracked files in `ShadowCheckpointService.ts`.
> 
>   - **Behavior**:
>     - Removed `git clean -d -f` from `restoreCheckpoint` in `ShadowCheckpointService.ts` to prevent deletion of untracked files during rollback.
>     - Rollback now uses `git reset --hard` to restore tracked files only.
>   - **Testing**:
>     - Added test in `ShadowCheckpointService.spec.ts` to verify manually created files are preserved during rollback.
>     - Test simulates creating checkpoints, manually creating a file, and rolling back to ensure file preservation.
> 
> <sup>This description was created by </sup>[<img alt="Ellipsis" src="https://img.shields.io/badge/Ellipsis-blue?color=175173">](https://www.ellipsis.dev?ref=RooCodeInc%2FRoo-Code&utm_source=github&utm_medium=referral)<sup> for 752f6995a4b4217b5aa6c54d41a62997d64651b9. You can [customize](https://app.ellipsis.dev/RooCodeInc/settings/summaries) this summary. It will automatically update as commits are pushed.</sup>

<!-- ELLIPSIS_HIDDEN -->


### Comments


**ghost** (2025-11-24T08:18:37Z):

> **Rooviewer**  <img width="14" alt="Clock" src="https://app.roocode.com/cloud-agents/github/task-completed.png" /> &nbsp;&nbsp;[See task on Roo Cloud](https://app.roocode.com/cloud-jobs/gZbFeI87?utm_source=github-comment&utm_medium=link&utm_campaign=github.pr.review)

Review complete. No issues found.

<sub>Mention @roomote in a comment to request specific changes to this pull request or [fix all unresolved issues](https://app.roocode.com/fix-issues?repo=RooCodeInc/Roo-Code&prNumber=9532&commentId=3569461265).</sub>


### Timeline links

- committed:  
- cross-referenced: https://github.com/RooCodeInc/Roo-Code/issues/9530 [BUG]  why roo code rollback touch files that not was edited in roo code?
- closed:  


### Files


- `src/services/checkpoints/ShadowCheckpointService.ts` +1/-1

- `src/services/checkpoints/__tests__/ShadowCheckpointService.spec.ts` +42/-0


### Commits


- `752f6995a4b4217b5aa6c54d41a62997d64651b9` fix: preserve untracked files during checkpoint rollback

Fixes #9530 - Rollback no longer deletes files that were not created or tracked by Roo Code.

Previously, git clean -d -f was removing ALL unt
…[386 chars omitted]


---

## zed-industries/zed#28676 (issue) — Agent Panel: Undo / Redo around checkpoints - aka checkpoint restore is irreversibly destructive

- state: **closed**  created: 2025-04-14T06:43:39Z  closed: 2026-11-02T13:32:24Z  merged: None
- url: https://github.com/zed-industries/zed/issues/28676
- author: lougreenwood  comments: 14  labels: ['area:ai', 'state:reproducible', 'never stale', 'reach:many users', 'severity:S1']


### Body

### Summary

Checkpoints are nice... but since we can't manually edit the thread like a usual Zed Buffer like in the old AI panel, checkpoints are the only way to walk a thread back to a previous state and save the context size.

But... when restoring to a checkpoint, all work is lost and unless everything is committed to git before checking out - all of the work is lost.

This is to be expected, since the checkpoint was restored - however, there is no way to undo the checkpoint restore and revert back to the thread and file changes before the checkpoint restore and recover the work.

### Description
Steps to trigger the problem:
1. Build up a long context, make a lot of edits with the ai agent
2. don't commit the work
3. restore to a previous checkpoint
4. see that all of the previous work was lost - realise you want the previous work back
5. shit your pants
6. go looking for an undo for the "checkpoint restore" to get the work back
7. see there isn't any
8. cry 😢

Actual Behavior: after restoring to a check point, there is no way to "undo" the checkpoint restore
Expected Behavior: if a user accidentally restores to a checkpoint, the user should be able to undo this and see that both the thread reverts to it's previous state AND the file edits revert back to their previous state before the checkpoint was restored (aka the original, long context at the end of point #1 above)


### Zed Version and System Specs

Zed: v0.182.3 (Zed Preview) 
OS: macOS 15.3.2
Memory: 32 GiB
Architecture: aarch64


### Comments


**JosephTLyons** (2025-04-22T15:44:35Z):

Hey @lougreenwood - thanks for flagging. We've seen this as well and we'll be working to improve the checkpoint system.


**lesderid** (2025-06-20T10:50:43Z):

Perhaps an undo tree like in vim would be a good way to handle this?

Related to this, it's rather inconvenient that editing a message to the agent is destructive: in the ChatGPT interface for example, this essentially just creates a branching point instead.


**rohan-patra** (2025-07-06T22:10:08Z):

Maybe just create a new thread if an earlier message is edited?


**saatvik333** (2025-10-12T07:11:04Z):

Just experienced this issue. T_T all my work is gone

No way to recover what's lost too. AGGGHHHH...



**tifandotme** (2025-10-12T08:03:30Z):

agree with @rohan-patra 

would make more sense to create new thread if editing earlier prompt.

I guess this would also require zed to remember thread's changes even if we switch threads from history?


**Kreijstal** (2025-10-13T18:05:37Z):

I literally screamed FUCK when I noticed that checkpoint restore triggered, unintentionally by changing the past conversation because I am trying to be careful of the LLM context window by not being a token glutton and actually managing what I send the llm


**hugodemenez** (2025-10-22T09:57:06Z):

@saatvik333 same here today lol. Just looked at reported issues in GitHub. Please we need a fix / improvements here... That's pretty much the most important part of agent coding, being able to revert / compare changes.


**alexugthub** (2025-11-08T18:18:14Z):

They really fucked up here. I lost a lot of work and I am going back to sweet, sweet VSCode. This thing is dangerous and I am not touching it with a stick again


**github-actions[bot]** (2026-03-27T03:08:25Z):

Zed development moves fast and a significant number of bugs become outdated. If you can reproduce this bug on the latest stable Zed, please let us know by leaving a comment with the Zed version, it helps us focus on the right issues. If the bug doesn't appear for you anymore, feel free to close the issue yourself; otherwise, the bot will close it in a couple of weeks. But even after it's closed by the bot, you can leave a comment with the version where the bug is reproducible and we'll reopen the issue. Thanks!


**lesderid** (2026-03-27T11:14:27Z):

It's wild to me that a confirmed reproducible, P1 priority bug can get auto-closed by a bot.


**Kreijstal** (2026-03-27T11:36:11Z):

deleting all your work is not a priority [wontfix] 


**github-actions[bot]** (2026-07-03T03:04:52Z):

Zed development moves fast and a significant number of bugs become outdated. If you can reproduce this bug on the latest stable Zed, please let us know by leaving a comment with the Zed version, it helps us focus on the right issues. If the bug doesn't appear for you anymore, feel free to close the issue yourself; otherwise, the bot will close it in a couple of weeks. But even after it's closed by the bot, you can leave a comment **with the version where the bug is reproducible** and we'll reopen the issue. (This bot will only ask about this issue once) Thanks!


**sruggier** (2026-07-03T04:32:30Z):

Still not stale.


**zelenenka** (2026-11-02T13:32:24Z):

we are removing the checkpoints in https://github.com/zed-industries/zed/pull/65989.


### Timeline links

- cross-referenced: https://github.com/agentclientprotocol/agent-client-protocol/pull/1214 docs(rfd): Session Rewind
- cross-referenced: https://github.com/nicholasmullikin/zed/issues/1 Spec + plan: editing previously sent messages for external (ACP) agents (aligns to RFD #1214)
- cross-referenced: https://github.com/lun-4/makima/issues/148 Restore full session state when rewinding
- closed:  


---
