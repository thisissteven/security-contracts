# Phase 1 gate decision

**Date:** 2026-12-02
**Scope:** Literature extraction, synthesis tables, Aider #513 dossier, novelty/gap memo. No failure-case screening has begun.

## Decision

**PASS**

Gate 1 requires: (a) the gap memo says the thesis is not pre-empted; (b) Aider #513 has sufficient public evidence to attempt reproduction.

## Criterion-by-criterion check

| # | Criterion | Evidence | Result |
|---|---|---|---|
| 1 | All paper notes use the same template and cite exact sections | 24 notes under `prep/phase1/paper_notes_*.md`; each has the seven required sections plus identity/read depth and verbatim anchors | **PASS** |
| 2 | Aider dossier identifies commit hashes, source paths, and the four contract-relevant facts | `prep/phase1/aider_513_dossier.md` §3 (hashes), §4 (paths/functions), §9 (F1–F4 table with pre-effect availability) | **PASS** |
| 3 | Gap memo gives an explicit recommendation | `prep/phase1/gap_memo.md` §6: **Proceed to Phase 2**, with conditions | **PASS** |
| 4 | No failure-case screening has begun | No corpus screening artefacts; Phase 1 only reads literature and dossiers one confirmed case | **PASS** |
| 5 | Thesis not pre-empted | No single work combines graded failure corpus + harness-independent evidence-bound contract + T1–T4; see gap memo §1 | **PASS** |
| 6 | Aider evidence sufficient to attempt reproduction | Issue URL, maintainer confirmation (comment 2015540088), fix `a39965a` with parent `7103029`, affected `Commands.cmd_undo`, regression test, and a fix diff proving F1–F4 were computable pre-effect | **PASS** |

## What was actually read (honesty record)

- **Full or near-full:** ref04, ref05, ref06, ref13, ref20, ref23, ref24, ref27, ref29, ref30.
- **Substantial (abstract, intro, method, evaluation, limitations):** ref10, ref11, ref12, ref14, ref15, ref16, ref17, ref18, ref19, ref21, ref22, ref25, ref26, ref28.
- **Read depth is recorded in each note's §1.** No note claims a full read it did not perform.

## Key Phase 1 findings

1. The thesis is **not pre-empted as a combination**, but is **materially adjacent** to ref20 (HarnessSafe) and ref23 (state-transfer auditing). The novelty claim must be narrowed to the failure-derived recovery contract + T1–T4 decision transfer.
2. **Evidence contracts already exist** for benchmark cases (ref20) and audit records (ref23). The thesis must not claim to introduce them.
3. **Cross-harness measurement already exists** for attacks and mechanisms (ref19/ref21/ref22), but not for policy decisions.
4. **Aider #513 is a clean existence proof** for the Phase 2/3 premise: the fix diff shows all four required facts were available before the destructive effect; the failure was a decision/scope error.
5. **Missing-evidence handling is the sharpest differentiator**: ref20/ref21/ref23 treat it as ineligible/unresolved, not as a runtime `escalate` decision.

## Conditions carried into Phase 2

- Reproduce on **`7103029`** (pre-fix), confirm on **`a39965a`** (post-fix); do not rely on the reported tag `v0.26.1` (`f75576f`) except as context.
- Test **staged**, **unstaged**, and **untracked** unrelated modifications; do not assume `is_dirty` covers all three the same way.
- Record the exact post-undo `git status --porcelain` on the fix commit.
- Pin Python/GitPython/Aider dependency versions in `prep/phase2/setup.sh`.
- If the reproduction fails or the four facts are not extractable before the effect, **stop** and write `prep/FINAL_BLOCKER_REPORT.md`; do not substitute case screening.

## Next action

Phase 2 — environment setup, deterministic reproduction, fact-availability matrix, adapter feasibility, and Gate 2 decision.
