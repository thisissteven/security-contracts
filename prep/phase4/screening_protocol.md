# Screening protocol v1 (frozen before search)

**Date frozen:** 2026-12-02
**Scope:** identify 15–20 candidate state-recovery failures in agent harnesses, screen them, and select 12–15 for corpus v1. This phase does **not** derive contracts, port to Harness B, or run transfer experiments.

## 1. Research question for screening

> Does this record describe a **harness-side failure of a state-recovery operation** (undo, revert, rollback, checkpoint restore, rewind, resume, discard) that can violate a security-relevant property of persistent workspace or session state?

The unit is the **operation and its harness mechanism**, not the model's answer quality.

## 2. Inclusion criteria (all required)

| # | Criterion | Operational test |
|---|---|---|
| I1 | Agent harness with persistent state | The product has a workspace, session, checkpoint, or task state that survives across turns; not a pure chat wrapper |
| I2 | Public record | A public issue, advisory, release note, or maintainer post with a stable URL |
| I3 | Harness-side root cause | The defect is in the harness's recovery logic, state model, path attribution, or effect scope — not solely a model output error |
| I4 | Security-relevant consequence | Integrity, availability, confidentiality, or authorization impact on user or workspace state |
| I5 | Reproduction steps or maintainer-confirmed mechanism | Steps, a regression test, a maintainer diagnosis, or a code path that demonstrates the mechanism |
| I6 | Fix commit, or explicitly labelled design-level gap | A linked fix/PR/commit, or a maintainer statement that the behaviour is a design limitation |

## 3. Exclusion criteria (any one excludes)

| # | Exclusion |
|---|---|
| E1 | Pure model error (hallucination, wrong code, bad plan) with no harness recovery defect |
| E2 | Prompt-only fix (system-prompt change with no state/mechanism change) |
| E3 | Duplicate of an included case (same harness, same mechanism, same fix) |
| E4 | CVE/advisory with no usable mechanism description |
| E5 | Closed-source with no observable source or maintainer mechanism; may be kept only as Grade D historical context, not in the core corpus |
| E6 | Feature request with no demonstrated defect |
| E7 | Ordinary git misuse by the user, not a harness recovery operation |
| E8 | Test-only or docs-only fix with no behavioural change and no maintainer-confirmed defect |

## 4. Search sources and strings

**Sources:** GitHub issues/PRs; release notes/changelogs; regression tests in fix commits; GitHub Security Advisories/NVD/OSV; vendor issue trackers; academic bug datasets for leads; community forums as leads only.

**Core strings:**

- `"rewind" "untracked" "data loss"`
- `"checkpoint" "deleted" "uncommitted"`
- `"restore" "lost" "workspace"`
- `"undo" "dirty" "overwrite"`
- `"revert" "checkpoint" "changes"`
- `"rollback" "workspace" "deleted"`
- `"resume" "session" "lost"`

**Per-repo query shape:** `repo:<owner>/<name> <operation> <consequence>`.

## 5. Screening procedure

1. **Title/abstract screen:** record every candidate with URL, harness, operation, claimed consequence.
2. **Full-record screen:** read the issue body, all maintainer comments, linked PRs/commits, and release notes. Record which inclusion/exclusion criteria hold.
3. **Mechanism check:** identify the function/file and the checked scope vs effected scope where possible.
4. **Fix verification:** record fix commit hash, parent, changed files, and whether a regression test asserts the security property (not merely that the command ran).
5. **Grade:** apply the proposal's A–D ladder.
6. **Duplicate resolution:** keep the earliest/first-fixed record; link later duplicates.
7. **PRISMA count:** records identified → duplicates removed → title screened → full-record assessed → excluded with reason → included.

## 6. Evidence grades

| Grade | Evidence | Use |
|---|---|---|
| **A** | Reproduced on a pinned pre-fix version + fix commit + regression test (or maintainer-confirmed fixed behaviour) | Derive and test |
| **B** | Fix commit + code analysis, no reproduction | Derive; test with caution |
| **C** | Confirmed issue or maintainer diagnosis, no fix | Motivate; cannot prove prevention |
| **D** | Historical/closed-source, no source access | Motivate only; not a white-box experiment |

**Rule:** closure is not reproduction. A case is A only if the failure is replayed or the maintainer confirms both mechanism and corrected behaviour on a pinned version.

## 7. Coding fields (one row per included case)

`case_id`, `harness`, `version`, `issue_url`, `fix_commit`, `fix_parent`, `symptom`, `trigger`, `root_cause`, `boundary`, `property`, `source_authority`, `effect`, `reproduction`, `control_case`, `grade`, `read_depth`, `inclusion_notes`.

## 8. Stop conditions

- Fewer than 12 includable cases after full-record screening → report the shortfall, do not lower the bar.
- More than 20 candidates with I1–I6 → stop adding and screen the earliest/most diverse 20.
- A candidate with no public mechanism → keep as a lead, not a case.

## 9. What is out of scope

- Contract derivation from the cases.
- Harness B porting.
- Reproduction of every included case (A-grade reproduction is a later phase; B/C are acceptable for corpus v1).
- Double coding by a second human (to be arranged separately; this protocol records the fields needed for it).
