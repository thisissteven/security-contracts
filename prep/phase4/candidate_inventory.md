# Candidate inventory (Phase 4 full-record screen)

**Frozen:** 2026-12-02 (rev. 2, replacement amendment)
**Scope:** 21 issue-level candidates assessed in round 1, plus 5 replacement candidates assessed in round 2. Fix PRs are listed as evidence, not as separate candidates.
**Criteria:** I1 persistent state; I2 public record; I3 harness-side root cause; I4 security-relevant consequence; I5 reproduction or maintainer-confirmed mechanism; I6 fix/PR/commit or explicitly labelled design-level gap. E-codes are in `screening_protocol.md` §3.
**Decision:** `core` = corpus v1 derivation case; `context` = D-grade context only; `exclude` = not in corpus v1.

| # | Candidate | Harness | Operation | Claimed harm | I1 | I2 | I3 | I4 | I5 | I6 | Fix / resolution | Grade | Decision |
|---:|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | `AIDER-513` [issue](https://github.com/Aider-AI/aider/issues/513) | Aider | `/undo` | Dirty files outside the undone commit deleted | ✓ | ✓ | ✓ | ✓ | ✓ repro | ✓ `a39965a` | merged fix + regression test | A | core |
| 2 | `OPENCODE-54577` [issue](https://github.com/anomalyco/opencode/issues/54577) | OpenCode | revert / `/undo` | Pruned snapshot makes revert delete the file and later edits | ✓ | ✓ | ✓ | ✓ | ✓ bot repro | ✓ PR #63475 `61fe757` | open fix PR with tests | A | core |
| 3 | `CLINE-14367` [issue](https://github.com/cline/cline/issues/14367) | Cline | checkpoint restore | Uncommitted `.gitignore` reverts, then `git clean -fd` deletes ignored files | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ PR #15761 `6100522` | open fix PRs #15761/#15758/#14377 | B | core |
| 4 | `GEMINI-29191` [issue](https://github.com/google-gemini/gemini-cli/issues/29191) | Gemini CLI | checkpoint load/delete | `../` tag escapes checkpoint dir and deletes/reads outside `.json` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ PR #29876 `21d6572` | closed unmerged fix + tests | B | core |
| 5 | `GEMINI-29654` [issue](https://github.com/google-gemini/gemini-cli/issues/29654) | Gemini CLI | `/restore` | Shadow repo misses `.git/info/exclude` and `core.excludesFile`; ignored files deleted/reverted | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ `70f3410` | merged PR #30034 / `0df3daa` | B | core |
| 6 | `CLINE-13550` [issue](https://github.com/cline/cline/issues/13550) | Cline | checkpoint restore | `reset --hard` moves branch pointer; post-checkpoint commits knocked off branch | ✓ | ✓ | ✓ | ✓ | ✓ repro | ✓ `89c2efa` | merged PR #13626 + real-repo tests | A | core |
| 7 | `KILO-11864` [issue](https://github.com/Kilo-Org/kilocode/issues/11864) | Kilo Code | revert | Partial revert when a checkout fails; UI reports full success | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ `16f8e7e` | merged PR #12587 / `b20986b` | B | core |
| 8 | `KILO-11963` [issue](https://github.com/Kilo-Org/kilocode/issues/11963) | Kilo Code | session revert | Sub-agent edits outside the parent checkpoint persist after revert | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ PR #14217 `02ed904` | open fix PR | B | core |
| 9 | `QWEN-16926` [issue](https://github.com/QwenLM/qwen-code/issues/16896) | Qwen Code | `/rewind` | Truncated backup accepted as valid; silent wrong restore | ✓ | ✓ | ✓ | ✓ | ✓ repro | ✓ `cb05efa` | merged PR #16926 + 19 fault-injection tests | A | core |
| 10 | `QWEN-16982` [issue](https://github.com/QwenLM/qwen-code/issues/16982) | Qwen Code | `/rewind` after `/cd` | Old relative keys restore into new cwd, overwriting an unrelated same-named file | ✓ | ✓ | ✓ | ✓ | ✓ static trace | ✓ PR #17400 `c28cbff` | open fix PR + 17 tests | B | core |
| 11 | `QWEN-18334` [issue](https://github.com/QwenLM/qwen-code/issues/18334) | Qwen Code | `/rewind` | Two spellings of one path key separately; wrong version restored, reported success | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ PR #18335 `a4e3bf8` | open fix PR + tests | A | core |
| 12 | `ROO-9530` [issue](https://github.com/RooCodeInc/Roo-Code/issues/9530) | Roo Code | checkpoint rollback | `git clean -d -f` deletes untracked files outside the checkpoint | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ design statement; PR #9532 `752f699` | maintainer calls it restore semantics; PR closed unmerged | C | core |
| 13 | `ZED-28676` [issue](https://github.com/zed-industries/zed/issues/28676) | Zed | checkpoint restore | Restore is irreversible; no undo of the restore; uncommitted work lost | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ design gap | checkpoints removed by PR #65989 | C | core |
| 14 | `COPILOT-1675` [issue](https://github.com/github/copilot-cli/issues/1675) | Copilot CLI | checkpoint restore | `git clean -fd` deletes untracked output the agent never created | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ release v1.0.78 | closed-source; release-note behaviour only | D | context |
| 15 | `OPENCODE-54026` [issue](https://github.com/anomalyco/opencode/issues/54026) | OpenCode | revert | Step diff attributes concurrent external writes; unscoped revert discards other sessions' work | ✓ | ✓ | ✓ | ✓ | ✓ bot repro | ✗ no fix or design statement | lead | n/a | exclude (I6) |
| 16 | `CLINE-15023` [issue](https://github.com/cline/cline/issues/15023) | Cline | session restore | Gitignored folder permanently deleted | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ same fix family | duplicate of #14367 | n/a | exclude (E3) |
| 17 | `CONTINUE-2245` [issue](https://github.com/continuedev/continue/issues/2245) | Continue | inline-edit undo | Large edits exhaust IDE undo history | ✓ | ✓ | ✗ editor undo stack | ✓ | ✓ | ✗ | stale-closed, no fix | n/a | exclude (I3/I6) |
| 18 | `COPILOT-5172` [issue](https://github.com/github/copilot-cli/issues/5172) | Copilot CLI | `/rewind` | Snapshots retain gitignored secret files in plaintext | ✓ | ✓ | ✓ | ✓ confidentiality | ✓ | ✗ | open, no fix/statement | n/a | exclude (I6) |
| 19 | `CODEX-30214` [issue](https://github.com/openai/codex/issues/30214) | Codex | rollback | Repeated rollbacks corrupt turn-diff git repo; workspace files lost | ✓ | ✓ | ✓ | ✓ | ✓ report | ✗ | open, no fix/diagnosis | n/a | exclude (I6) |
| 20 | `YAAH-453` [issue](https://github.com/buchenberg/yaah/issues/453) | Yaah | fork/rollback rewind | Untracked files and scratch dirs removed | ✓ | ✓ | ✓ | ✓ | ✓ report | ✗ | closed in 27 min, no fix/statement | n/a | exclude (I6) |
| 21 | `ROO-9307` [issue](https://github.com/RooCodeInc/Roo-Code/issues/9307) | Roo Code | checkpoint restore | Chat history appears cleared | ✓ | ✓ | ✓ UI refresh | ✗ visual only | ✓ | ✓ PR #9309 | UI refresh | n/a | exclude (I4) |

## Notes

- **Replacement note:** rows 6 and 9 are the round-2 replacements. `ARI-330` (j35dev/Ari) and `ORION-46` (orion-agents/orion-code) were removed because those harnesses are not widely adopted; their full records and reproductions remain in `screening_round2.md` and the Phase 5 archive. No evidence failure is implied.
- **I5 for QWEN-16982** is a maintainer-bot static trace at `03c125c`, not an executed repro. The triage comment says so explicitly.
- **I5 for QWEN-16926** includes an author fault-injection replay plus this project's independent module-level replay at the fix parent and merge commit.
- **I6 for ROO-9530** rests on the maintainer comment of 2026-01-07 ("Because it is restoring the state of your repo from the point at which you roll it back to") plus the closed, unmerged community PR #9532. This is a design-level statement, not a fix.
- **I6 for ZED-28676** rests on the maintainer decision to remove checkpoints in PR #65989 (merged 2026-10-26), recorded in the issue on 2026-11-02.
- **No composite case remains.** `ORION-46` bundled four defects and was removed; the current cases are single-mechanism.
- **COPILOT-1675** is retained as D-grade context because it is the clearest public description of repository-wide clean semantics, but it has no source or commit access and is not a white-box case.

## Round 2 candidates not added

| Candidate | Harness | I1–I6 | Decision | Detail |
|---|---|---|---|---|
| [`QWEN-13729`](https://github.com/QwenLM/qwen-code/pull/13729) | Qwen Code | all pass | eligible alternate, not selected | Merged identity-reuse fix. Would give Qwen three of thirteen core cases and duplicate the trigger formerly represented by `ORION-46`; keep for a future amendment. |
| [`CLINE-15067`](https://github.com/cline/cline/issues/15067) | Cline Desktop | I6 fails | exclude | Concurrent workspace restore; unmerged, no fix or design statement. |
| [`CLINE-14415`](https://github.com/cline/cline/issues/14415) + [`#14496`](https://github.com/cline/cline/pull/14496) | Cline | I4 marginal | exclude | Reset with checkpoints disabled; maintainer disputed the claimed rule and changed behaviour to availability. |
