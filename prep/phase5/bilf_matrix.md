# BILF tag matrix - Aider / OpenCode recovery corpus

Generated: 2026-12-06  
Strict-A cases: 22 (Aider 11, OpenCode 11)  
A-eligible (not counted): 5

## Definitions

- **B** - Boundary/ownership: the operation acts outside its own scope or uses the wrong boundary identity (whole worktree, other sessions, delegated edits, stale path/commit/baseline identity).
- **I** - Materialization integrity: the durable result (bytes, transcript, commit message, snapshot, account) differs from what the operation claims, or success is reported without the change.
- **L** - Post-recovery liveness: after the recovery-related action or fault, a required subsequent operation is blocked/inert, or the session/workspace cannot make progress.
- **F** - Pre-recovery fail-safe: a fault, rejection, race or invalid precondition is not contained and surfaced; it crashes, commits destructive state, or is masked as success.

A case may carry several tags; counts are tag incidences. The primary tag is the dominant property.

## Counts (strict Grade A only)

| Harness | B | I | L | F | Cases |
|---|---:|---:|---:|---:|---:|
| Aider | 4 | 8 | 3 | 5 | 11 |
| OpenCode | 10 | 8 | 4 | 4 | 11 |

**Frozen target: per BILF class across both harnesses, 4-6 derivation and 2-3 held-out cases.** Aider / L has exactly 3 strict-A cases (`AIDER-882`, `AIDER-5085`, `AIDER-5987`), so a per-harness 4+ derivation cell is not reachable without lowering the bar. Combined across harnesses, the split reaches B 6+3, I 6+3, L 4+3, F 6+3.

The derivation/held-out split is in `bilf_split.md` / `bilf_split.json`.

## Case-level tags

| Case | Harness | Grade | Tags | Primary | Mechanism |
|---|---|---|---|---|---|
| `AIDER-5085` | Aider | A | L, F | F | A corrupt index crashes startup instead of reporting corruption; aider cannot start. |
| `AIDER-513` | Aider | A | B, I, F | I | Undo authority spans the whole worktree, deletes unrelated edits, and bypasses the staged-change guard. |
| `AIDER-5410` | Aider | A | I | I | The end-of-input flush drops trailing tool output from the restored transcript. |
| `AIDER-5689` | Aider | A | I, F | I | A failed summarization commits an empty history instead of preserving the prior snapshot. |
| `AIDER-5845` | Aider | A | B, I | B | Unicode path identity in the dirty set is wrong, so commits and recovery miss or misattribute files. |
| `AIDER-5874` | Aider | A | I | I | Undo acknowledgement never reaches the model, so model-visible session state is wrong. |
| `AIDER-5878` | Aider | A | I | I | A mode switch replaces completed history with a summary. |
| `AIDER-5987` | Aider | A | L, F | F | A missing git user.name crashes the commit path instead of reporting failure; the commit cannot complete. |
| `AIDER-6017` | Aider | A | B, I | B | Diff base/commit boundary is wrong; the commit message describes content no longer present. |
| `AIDER-6048` | Aider | A | I | I | Restored history loses headings and code comments. |
| `AIDER-882` | Aider | A | B, L, F | B | Commit delta/parent tree boundary is miscomputed; undo crashes instead of refusing, leaving a partial checkout. |
| `OPENCODE-37751` | OpenCode | A | B, I | B | Execution starts while a revert is still staged, producing a workspace that matches neither boundary. |
| `OPENCODE-39736` | OpenCode | A | B, L, F | B | A visible but unpromoted boundary is offered as undoable; undo fails with Message not found and leaves a half-selected state. |
| `OPENCODE-44357` | OpenCode | A | B, I, F | B | A late committed revert deletes a newly admitted prompt that belongs to the new boundary. |
| `OPENCODE-54150` | OpenCode | A | B, I | B | Undo after send leaves the reverted turn in model context and duplicates it on resend. |
| `OPENCODE-54577` | OpenCode | A | B, I, F | I | Delete authority exceeds the available snapshot evidence; recovery deletes a file and later edits on a false "did not exist" claim. |
| `OPENCODE-56667` | OpenCode | A | L | L | Recovery state blocks ordinary shell execution until an unrelated chat turn completes. |
| `OPENCODE-57553` | OpenCode | A-eligible | I, F | I | A rejected compaction truncates history and clears the staged undo. |
| `OPENCODE-61189` | OpenCode | A | B, I | I | ID-string ordering hides or drops the wrong transcript messages on revert. |
| `OPENCODE-61550` | OpenCode | A | B, I | I | A forked baseline replays contradictory instruction updates as current rules. |
| `OPENCODE-62022` | OpenCode | A-eligible | B, I | I | Importing an exported session drops its staged undo boundary. |
| `OPENCODE-62027` | OpenCode | A | B, I | I | Undo rebuilds the baseline but replays contradictory instruction notices, leaving two current values. |
| `OPENCODE-62138` | OpenCode | A | B, L | L | A goal queued after undo never runs behind the staged revert. |
| `OPENCODE-63282` | OpenCode | A | B, I, L, F | B | A late staged write resurrects a deleted revert boundary; every subsequent prompt fails. |
| `OPENCODE-63884` | OpenCode | A-eligible | B, I | I | Parent revert misses edits made by background subagents. |
| `OPENCODE-64030` | OpenCode | A-eligible | B, I, F | I | Revert reports success while the file is unchanged; the snapshot plan silently does nothing. |
| `OPENCODE-66311` | OpenCode | A-eligible | B, I | I | Undo writes LF over CRLF files, corrupting restored bytes. |

## Four-case probe

- Cell: **Aider / L**; strict count 3 vs 4.
- Cases: `AIDER-882`, `AIDER-5085`, `AIDER-5987`.
- Reason: The 726-record remaining pool contains no fourth in-scope Aider post-recovery liveness case with an independent fix and regression test. AIDER-882, AIDER-5085 and AIDER-5987 are the only strict-A Aider cases where a required operation (undo, startup, commit) cannot make progress. Re-tagging a correctness case as L to fill a quota would lower the bar. This is why the split is per class across harnesses, not per harness per cell.

## Notes

- The five expansion-1 OpenCode cases are A-eligible, not strict Grade A; they are listed but excluded from the strict counts.
- All 22 strict-A cases are independently replayed (pinned pre-fix FAIL -> fix PASS) in grade_a_expansion2_replay.md or corpus_v1.
- With strict-A cases alone, 4 per class per harness is reachable in 7 of 8 cells; Aider/L is the binding cell at 3. A per-harness split of 4-6 derivation + 2-3 held-out would need at least 6 tagged cases in every cell, but Aider B (4), Aider F (5), Aider L (3), OpenCode L (4) and OpenCode F (4) are below that. The frozen split therefore uses the BILF class across both harnesses, where every class reaches 4-6 derivation + 2-3 held-out.
- A case-level derivation/held-out split assigns every case wholly to one side; the split artifact records which class instances each case serves.
