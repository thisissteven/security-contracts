# Screening decisions (Phase 4)

**Protocol:** `prep/phase4/screening_protocol.md`
**Inventory:** `prep/phase4/candidate_inventory.md`
**PRISMA counts:** `prep/phase4/prisma_flow.md`
**Round 2 amendment:** `prep/phase4/screening_round2.md` (removed `ARI-330` and `ORION-46`; added `CLINE-13550` and `QWEN-16926`)

> **Current corpus (2026-12-02 rev. 2):** 13 core + 1 context. The rows below reflect the replacement amendment; the round-1 table is preserved in git history and in `screening_round2.md`.

## 1. Decision rule applied

A candidate enters **corpus v1 (core)** only if all of I1–I6 hold and no E1–E8 applies. It enters **context only** if it is a closed-source record with a maintainer mechanism statement but no source/commit access (E5, Grade D). Everything else is excluded with the first failing criterion recorded.

Grades follow the proposal rather than the protocol's shortened table where they differ:

| Grade | Evidence held | Use |
|---|---|---|
| A | Independently reproduced on a pinned pre-fix version, plus a fix commit and regression test | Derive and test |
| B | Fix/PR/commit plus code analysis; no independent reproduction | Derive; test with caution |
| C | Confirmed defect or maintainer diagnosis; resolution is a design-level statement or feature removal, not a fix commit on the faulty path | Motivate; cannot prove prevention |
| D | Closed-source or historical; no source/commit access | Motivate only; not white-box |

Unmerged fix PRs are graded on evidence, not merge status. A grade of A for `OPENCODE-54577` means the failure was reproduced and a test-bearing fix exists; it does not mean upstream shipped the fix.

## 2. Included cases and grade rationale

| Case | Grade | Why this grade | Why included |
|---|---|---|---|
| `AIDER-513` | A | Phase 2 reproduced pre-fix `DATA_LOSS` on `7103029` and `PRESERVED` on `a39965a`; fix has an upstream regression test | Cleanest scope violation: undo authority was the commit delta, effect was the whole worktree |
| `OPENCODE-54577` | A | Maintainer bot reproduced on 1.19.0 with a script; PR #63475 adds regression tests for pruned and readable snapshots | Distinct "cannot prove absence" mechanism; deletes on a failed read |
| `CLINE-14367` | B | Full mechanism in issue; two open fix PRs with real-Git regression cases; no independent reproduction | The `.gitignore`-revert-before-clean ordering is a distinct trigger |
| `GEMINI-29191` | B | Verified static trace and a test-bearing PR (#29876), closed unmerged; no independent reproduction | Only authorization/path-containment case in the corpus |
| `GEMINI-29654` | B | Reporter reproduced on `fb972b2`; merged fix `70f3410` with tests; no independent reproduction | Ignore-source completeness: project vs private vs global exclude |
| `CLINE-13550` | A | Independently reproduced in Phase 5: `ORPHANED_COMMIT` on `f753a01`, `PRESERVED` on `89c2efa9`; merged fix with real-temp-repo regression tests | Branch-pointer reset scope: restore moves HEAD past post-checkpoint commits |
| `KILO-11864` | B | Merged fix `16f8e7e`/`2c61d29`; no reproduction | Atomicity: partial restore reported as complete |
| `KILO-11963` | B | Open fix PR #14217 with regression plan; no reproduction | Delegation scope: parent checkpoint does not cover child edits |
| `QWEN-16926` | A | Independently reproduced in Phase 5: `SILENT_WRONG_RESTORE` on `35fc0eb0`, `CORRECT` on `cb05efab`; merged fix with 19 fault-injection tests | Non-atomic backup publication: truncated blob accepted and silently restored |
| `QWEN-16982` | B | Maintainer-bot static trace at `03c125c`; open fix PR #17400 with 17 tests; not executed | Working-directory relocation makes relative keys ambiguous |
| `QWEN-18334` | A | Independently reproduced in Phase 5: `INTERMEDIATE_VERSION` on `deeafba7`, `CORRECT` on PR head `cb3a95e`; open fix PR #18335 with tests | Path-alias keying: same file, two spellings |
| `ROO-9530` | C | No merged fix; maintainer states restore semantics; community PR #9532 closed unmerged | `git clean -d -f` boundary stated as intended behaviour |
| `ZED-28676` | C | No fix; maintainers removed checkpoints in PR #65989 | Missing inverse operation for a destructive recovery step |

**Context-only:** `COPILOT-1675` (D). Public mechanism and v1.0.78 release-note correction, but closed source and no commit. It is not used for white-box derivation.

## 3. Excluded candidates

| Candidate | Criterion | Decision note |
|---|---|---|
| `OPENCODE-54026` | I6 | Strongest concurrent-writer case. Maintainer bot reproduced on 2.0.23 and `b5c43a44`; no PR closes it; no design statement. Recorded as a lead and a candidate for re-screening if a fix lands. |
| `CLINE-15023` | E3 | Same mechanism and fix family as `CLINE-14367`; #14367 is earlier and more precise about the stash/clean ordering. |
| `CONTINUE-2245` | I3, I6 | IDE undo-stack exhaustion, not a harness recovery operation on persisted workspace state; stale-closed without a fix. |
| `COPILOT-5172` | I6 | Confidentiality lead (rewind snapshots retain gitignored secrets); open, no fix or statement. |
| `CODEX-30214` | I6 | Severe corruption report; open, no fix, no maintainer diagnosis. |
| `YAAH-453` | I6 | Closed 27 minutes after filing with no comment or fix. |
| `ROO-9307` | I4 | Chat-history display only; reporter and maintainer agree it is visual. |
| `CLINE-15067` | I6 | Desktop restore races overlapping workspaces; unmerged, no fix or design statement. Weaker I5/I6 than the included Cline cases. |
| `CLINE-14415` + `#14496` | I4 | Reset with checkpoints disabled; merged fix, but the maintainer disputed the claimed rule and changed behaviour to availability based on a restorable checkpoint. Not a clean state-loss property. |

**Eligible alternate, not selected:** `QWEN-13729` (merged PR, all I1–I6) would add the session-identity-reuse mechanism, but it would give Qwen Code three of thirteen core cases and duplicates the trigger class formerly represented by `ORION-46`. Kept as a lead; see `screening_round2.md` §2.3.

## 4. Duplicate resolution

1. **Cline ignored-path deletion.** `#14367` (2026-09-21) and `#15023` (2026-10-12) share the `reset --hard` then `clean -fd` mechanism. Keep `#14367`; its body names `beginWorktreeRestoreTransaction`, `--include-untracked`, and the `.gitignore` reversion step.
2. **OpenCode pruned-snapshot deletion.** `#54578` and `#63475` are fix attempts for `#54577`. Keep `#54577` as the case; record `#63475` as the test-bearing fix reference.
3. **Kilo revert defects.** `#11864` (failure atomicity) and `#11963` (sub-agent scope) are not duplicates: one asks whether a failed checkout aborts the revert, the other asks which checkpoints are in scope.
4. **Qwen rewind defects.** `#16982` (cwd relocation) and `#18334` (path-alias keying) are not duplicates: one changes the root, the other changes the key for an unchanged root.
5. **Gemini checkpoint defects.** `#29191` (tag path traversal) and `#29654` (ignore-source completeness) are not duplicates: one is path containment, the other is ignore semantics.

## 5. Read depth

| Case | Read depth |
|---|---|
| `AIDER-513` | Full issue + maintainer confirmation + fix diff + Phase 1 dossier + Phase 2 pre/post replay |
| `OPENCODE-54577` | Full issue + bot repro script + PR #63475 body/files/commits + PR #54578 |
| `CLINE-14367` | Full issue + all comments + PRs #15758 and #15761 bodies/files/commits |
| `GEMINI-29191` | Full issue + comments + PR #29876 body/tests; other linked PR titles |
| `GEMINI-29654` | Full issue + comments + PR #30034 body/files/commits + release/merge metadata |
| `CLINE-13550` | Full issue + PR #13626 body/files/commits + review thread + Phase 5 pre/post replay |
| `KILO-11864` | Full issue + comments + PR #12587 body/files/commits |
| `KILO-11963` | Full issue + comments + PR #14217 body/files/commits |
| `QWEN-16926` | Full issue + triage + PR #16926 body/files/commits + regression tests + Phase 5 replay |
| `QWEN-16982` | Full issue + triage comments + PR #17400 body/files/commits |
| `QWEN-18334` | Full issue + PR #18335 body/files/commits |
| `ROO-9530` | Full issue + all comments + PR #9532 body/files/commits |
| `ZED-28676` | Full issue + all comments + PR #65989 metadata |
| `COPILOT-1675` | Full issue + all comments + v1.0.78/v1.0.86 release notes; no source |

## 6. Known limitations

1. **Second coder is not a second human.** The proposal requires all cases double-coded and reports Cohen's κ. This screen used an independent LLM coder; the two replacement cases were coded blind in round 2. Human double-coding remains outstanding.
2. **Fix confirmation is uneven.** Five cases have merged fixes (`AIDER-513`, `GEMINI-29654`, `CLINE-13550`, `KILO-11864`, `QWEN-16926`), but six have open or unmerged PRs. This is expected for recent records and is reflected in the B/C grades.
3. **Reproduction was completed after the screen.** Five cases have reproduction evidence (`AIDER-513`, `OPENCODE-54577` by the maintainer, `CLINE-13550`, `QWEN-16926`, `QWEN-18334`); four were executed by this project. See `prep/phase5/reproduction_matrix.md`.
4. **GitHub search is not exhaustive.** The 734 unique records come from 20 saved queries and snowballing, not a complete GitHub crawl. Round 2 was a targeted amendment, not a new full population. Records with no recovery/harm terms in the title may be missed.
5. **No composite case remains.** `ORION-46` was removed in the replacement amendment. `CLINE-13550` and `QWEN-16926` are single-mechanism cases.
6. **Closed-source context.** `COPILOT-1675` cannot support white-box claims.
7. **Replacement trade-off.** Removing `ORION-46` retires the session-identity-collision mechanism; `QWEN-13729` is the eligible alternate if that stratum becomes required.
