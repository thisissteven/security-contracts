# Gate 4 decision: screening and corpus v1 selection

**Date:** 2026-12-02
**Protocol:** `prep/phase4/screening_protocol.md` (frozen before search)
**Inputs:** 734 unique public records from 20 saved searches; 21 issue-level full-record assessments; 14 linked fix PR/commit records.
**Outputs:** 13 core cases + 1 context-only case; all exclusions and duplicate decisions recorded.

> **Superseded composition (2026-12-02, round 2):** this file records the screen-time corpus, which included `ARI-330` and `ORION-46`. Both were later removed at the user's direction and replaced by `CLINE-13550` and `QWEN-16926`; G4.7–G4.9 and §2 below are historical. The current composition and verdict are in `gate_decision_addendum_round2.md`. Counts are unchanged (13 core + 1 context; after reproduction A=5, B=6, C=2, D=1).

## 1. Gate checks

| # | Check | Result | Evidence |
|---|---|---|---|
| G4.1 | Protocol frozen before screening | PASS | `screening_protocol.md` header and §1–§9 |
| G4.2 | Search sources and strings recorded | PASS | `prisma_flow.md` §2; saved `search_*.json`, `repo_*.json`, `q_*.json` |
| G4.3 | PRISMA-style counts present and add up | PASS | `prisma_flow.md` §1: 764 → 734 → 21 → 14 (7 excluded) |
| G4.4 | Every candidate tested against I1–I6 | PASS | `candidate_inventory.md` table, 21 rows |
| G4.5 | Exclusions carry an E/I reason | PASS | `prisma_flow.md` §3; `screening_decisions.md` §3 |
| G4.6 | Duplicates resolved, earliest kept | PASS | `prisma_flow.md` §5; Cline #15023 → #14367 |
| G4.7 | 12–15 cases selected | PASS | 13 core + 1 context = 14; within 12–15 |
| G4.8 | Every core case has I1–I6 | PASS | `candidate_inventory.md`; `corpus_v1.md` |
| G4.9 | Evidence grades assigned | PASS | A=2, B=9, C=2 core; D=1 context |
| G4.10 | Every claim traceable to URL + hash | PASS | `corpus_v1.md` per-case issue/fix fields |
| G4.11 | No contract derivation, Harness B port, or transfer run | PASS | This phase only screened and coded cases |
| G4.12 | Fix status recorded honestly (merged vs open vs design) | PASS | `corpus_v1.md` per-case "fix status"; `screening_decisions.md` §6 |

## 2. Corpus composition

- **Core (13):** `AIDER-513`, `OPENCODE-54577`, `CLINE-14367`, `GEMINI-29191`, `GEMINI-29654`, `ARI-330`, `KILO-11864`, `KILO-11963`, `ORION-46`, `QWEN-16982`, `QWEN-18334`, `ROO-9530`, `ZED-28676`.
- **Context only (1, Grade D):** `COPILOT-1675`.
- **Harnesses (screen time, 11):** Aider, OpenCode, Cline, Gemini CLI, Ari, Kilo Code, Orion Code, Qwen Code, Roo Code, Zed, Copilot CLI. **Current (8 core + 1 context):** Aider, OpenCode, Cline, Gemini CLI, Kilo Code, Qwen Code, Roo Code, Zed, plus Copilot CLI as context.
- **Properties:** integrity (13), authorization (1). Confidentiality and pure availability are not represented by a core case; `COPILOT-5172` is the confidentiality lead, excluded on I6.
- **Grades:** A = 2, B = 9, C = 2, D = 1 (context).
- **Fix status:** 5 merged fixes, 6 open/unmerged PRs, 2 design-level resolutions.

## 3. Deferred obligations (not gate failures)

1. **Reproduction target.** The proposal's G1 requires 4–6 reproduced cases by corpus freeze. This screen has 2 independent reproductions. Reproduction is explicitly out of scope for Phase 4 (protocol §9) and is the next phase's work. Do not treat the corpus as G1-final until 4–6 cases are replayed and controls are recorded.
2. **Double-coding.** The proposal requires all cases double-coded with Cohen's κ. This screen is single-coded. Arrange the second coder (human or disclosed LLM) before the corpus is used for derivation.
3. **Concurrent-writer stratum.** `OPENCODE-54026` is the strongest concurrent-writer case but fails I6 (no fix, no design statement). If a fix lands, add it through a protocol amendment; do not stretch `OPENCODE-54577` to cover it.
4. **Composite case (closed in round 2).** `ORION-46` bundled four defects and was removed with the replacement amendment; no current case is a composite.
5. **Unmerged fixes.** Six cases rest on open or closed-unmerged PRs. Their B grade is evidential, not a claim that upstream shipped the behaviour. Re-check merge status at corpus freeze.
6. **Closed-source context.** `COPILOT-1675` must not be used for white-box claims.

## 4. What this gate authorizes

- Phase 5 may reproduce the 13 core cases and build control cases.
- Phase 5 may begin failure-grounded contract derivation from the coded fields, subject to the deferred obligations above.
- Phase 5 may **not** silently add cases, change inclusion criteria, or treat the context case as core.

## 5. Verdict

All G4.1–G4.12 checks pass. The corpus is within the 12–15 target, every core case meets I1–I6, exclusions and duplicates are recorded, and no out-of-scope derivation or porting was performed.

**PASS**
