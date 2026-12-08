# Supplementary screen and weak-case review

**Date:** 2026-12-02
**Question:** are any corpus v1 cases too weak to keep, and can a bounded re-screen replace them with fix-backed cases?

> **Superseded in part (2026-12-02, round 2):** `ORION-46` was removed at the user's direction and replaced by `QWEN-16926`; `ARI-330` was replaced by `CLINE-13550`. Sections 1, 3 and 4 below are retained as the round-1/Phase-5 record. The authoritative replacement account is `prep/phase4/screening_round2.md`; the reproduction counts are unchanged (5 total, 4 by this project).

## 1. Cases reviewed as weak

| Case | Grade | Why it is weak | Decision |
|---|---|---|---|
| `ROO-9530` | C | No merged fix. I6 rests on a maintainer comment calling repository-wide restore intended, plus a closed community PR. The maintainer statement reads as a rejection of the report, not a labelled limitation. | **Keep as motivating-only (C).** It is the clearest statement that `git clean -d -f` on rollback is intended behaviour; it cannot prove prevention. |
| `ZED-28676` | C | No fix commit on the faulty path; the feature (checkpoints) was removed. I6 rests on that removal decision. | **Keep as motivating-only (C).** Only case about a missing inverse operation. |
| `ORION-46` | A | Composite of four defects behind one bundled maintenance fix; post-fix collision verification is source-level, not end-to-end. | **Removed in round 2** (harness not widely adopted); the composite-warning is retired. Replaced by `QWEN-16926`, a single-mechanism case. |
| `GEMINI-29191` | B | Fix PR closed unmerged; no maintainer confirmation. | **Keep.** Reproducible static mechanism and a test-bearing PR; grade B is honest. |
| `CLINE-14367`, `GEMINI-29654`, `KILO-11864`, `KILO-11963`, `QWEN-16982` | B | No independent replay (one exception: Gemini's reporter replayed the Git commands). | **Keep.** All have a fix or fix PR; B is the correct grade. |

The two C cases are admissible under the frozen protocol (I6 accepts a fix **or** an explicitly labelled design-level gap) and under NFR1 (>= 12 confirmed cases; >= 8 with a fix or maintainer diagnosis). Dropping both would leave 11 core cases, below the 12-case floor, so replacement — not removal — would be required.

## 2. Re-screen of the two excluded leads

| Lead | Excluded on | Re-check 2026-12-02 | Result |
|---|---|---|---|
| `anomalyco/opencode#54026` | I6 | Still open; 4 comments; no PR closes it; no design statement. | Remains excluded. It is the only strong concurrent-writer record and should be re-screened if a fix lands. |
| `github/copilot-cli#5172` | I6 | Still open; no comments, no fix, no statement. | Remains excluded. Confidentiality lead only. |

## 3. Bounded supplementary search

Three GitHub searches were run for the two underrepresented strata (concurrent writer; secrets/confidentiality), plus a rollback/untracked query:

- `rewind concurrent writer checkpoint in:title,body state:closed`
- `checkpoint snapshot secret gitignore in:title,body`
- `rollback deleted untracked files in:title,body state:closed`

Outcome: no candidate in an established harness with (a) a harness-side recovery mechanism, (b) a security-relevant state effect, and (c) a fix or maintainer design statement. The closest hits were:

| Record | Why not advanced |
|---|---|
| `NousResearch/hermes-agent#149199` | Open; explicitly a port of `gemini-cli#30034`, already represented by `GEMINI-29654`. |
| `AadiJo/turnal#42` | Open; small project, no fix landed, no maintainer diagnosis. |
| `blamechris/chroxy#9110` | Open; confidentiality mechanism, no fix. Same gate failure as `COPILOT-5172`. |
| `Under-Research-Labs/CONTINUUM#1975` | Closed test PR in an unrelated project; not an agent harness. |

## 4. Consequences

1. **No corpus change.** The 13 core + 1 context composition stands. The 21-candidate freeze is not re-opened.
2. **Property gap disclosed.** 13 integrity, 1 authorization; no core confidentiality or pure availability case. The proposal's stratification note lists concurrent writer as a trigger stratum; this corpus does not cover it. This is a limitation for transfer claims, not a screening failure.
3. **Grade upgrades from reproduction (round 1).** `ARI-330`, `ORION-46`, and `QWEN-18334` were raised to A (see `prep/phase5/reproduction_matrix.md`), lifting A from 2 to 5 and lowering B from 9 to 6. Round 2 removed the first two and added two replacement A cases; the distribution is unchanged at A=5, B=6, C=2.
4. **Replacement threshold.** If a fix lands for `OPENCODE-54026` or `COPILOT-5172`, add it by protocol amendment (corpus would become 15 total, still inside the 12–15 target) rather than stretching an existing case.
