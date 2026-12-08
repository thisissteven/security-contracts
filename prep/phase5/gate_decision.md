# Gate 5 decision: reproduction and double-coding

**Date:** 2026-12-02 (rev. 2 after the replacement amendment)
**Inputs:** 13 core cases (`prep/phase4/corpus_v1.json`), four module-level reproductions by this project, one maintainer reproduction, independent second coding in two blind passes.
**Outputs:** five reproduced cases (target 4–6), adjudicated double-coding with reported agreement, current grades A=5, B=6, C=2; D=1 context.

> **Membership change:** `ARI-330` and `ORION-46` were removed and replaced by `CLINE-13550` and `QWEN-16926`; see `prep/phase4/screening_round2.md` and `gate_decision_addendum_round2.md`. The counts below are unchanged from the pre-replacement state.

## 1. Gate checks

| # | Check | Result | Evidence |
|---|---|---|---|
| G5.1 | 4–6 reproduced cases | **PASS** | 5 total: `AIDER-513`, `OPENCODE-54577` (maintainer), `CLINE-13550`, `QWEN-16926`, `QWEN-18334` |
| G5.2 | Each reproduction has pinned pre- and post-fix versions | **PASS** | `repro_combined.json`; `reproduction_matrix.md` §1 |
| G5.3 | Each reproduction records a control case | **PASS** | per-case `control_case` fields in `repro_combined.json` |
| G5.4 | Exact commands and entry points recorded | **PASS** | `scripts/` + `reproduction_matrix.md` §2 |
| G5.5 | No GUI-only step and no LLM call in a reproduction | **PASS** | scripts call real modules directly; runs made no network calls |
| G5.6 | Cases were double-coded | **PASS** | `double_coding_independent.md` (11 retained cases) + `double_coding_round2.md` (2 replacements) |
| G5.7 | Second coder was independent before comparison | **PASS** | round-1 report STEP 1–4; round-2 report records blind coding of both replacements |
| G5.8 | Raw agreement and Cohen's κ reported | **PASS** | `double_coding_reconciliation.md` §2: grade 69.2%, κ=0.519; property 92.3%, κ=0.00 (one-category ceiling); sensitivity 13/13, κ=1.00 |
| G5.9 | Disagreements adjudicated, not averaged away | **PASS** | `double_coding_reconciliation.md` §3 |
| G5.10 | Corpus remains 12–15 confirmed cases | **PASS** | 13 core + 1 context |
| G5.11 | No contract derivation, Harness B port, or transfer run started | **PASS** | Phase 5 only reproduced and coded |
| G5.12 | Weak cases reviewed and either kept with a reason or replaced | **PASS** | `supplementary_screen.md` §1, §4; `screening_round2.md` |

## 2. Corpus composition after this gate

| Measure | Round 1 | Current |
|---|---:|---:|
| Core cases | 13 | 13 |
| Grade A | 5 | 5 |
| Grade B | 6 | 6 |
| Grade C | 2 | 2 |
| Grade D (context) | 1 | 1 |
| Reproduced (this project) | 4 | 4 |
| Reproduced (any executor) | 5 | 5 |

The counts are identical; the membership changed. Both replacements are A because each has a pinned pre-fix replay, a merged fix, and regression tests asserting the property.

## 3. Limitations that must travel with the corpus

1. **κ is moderate, not strong.** Grade κ = 0.519. The disagreements are systematic (one reproduction-threshold rule); the sensitivity analysis reaches 13/13 and κ = 1.00 when that rule is loosened. Report both, with the explanation.
2. **Property reliability is untested.** The second coder used only `integrity`; κ = 0 for property is a ceiling artifact. A third coder should code property for `GEMINI-29191` plus one integrity case.
3. **No composite case remains.** `ORION-46` was removed. `CLINE-13550` and `QWEN-16926` are single-mechanism cases.
4. **Six cases rest on unmerged fixes.** `OPENCODE-54577`, `CLINE-14367`, `GEMINI-29191`, `KILO-11963`, `QWEN-16982`, `QWEN-18334`. Re-check merge status at corpus freeze; do not describe them as shipped fixes.
5. **Two C cases cannot prove prevention.** `ROO-9530` and `ZED-28676` motivate only.
6. **Missing strata.** No concurrent **external** writer and no confidentiality case; `OPENCODE-54026` and `COPILOT-5172` remain excluded leads. Removing `ORION-46` also retires the session-identity-collision mechanism; `QWEN-13729` is the eligible alternate.
7. **Windows-only execution** for the project's reproductions. Path and binary behaviour can differ on POSIX.
8. **Replacement-specific limits.** `QWEN-16926` is fault injection, not a real process kill or power loss, and leaves `restoreBackup` crash-safety out of scope. `CLINE-13550` has a disclosed residual rollback race that upstream accepted as out of scope.

## 4. What this gate authorizes

- Contract derivation from the coded, adjudicated case fields.
- Harness B porting work, once the derivation is frozen.
- Reproduction of further cases only by a recorded amendment; the corpus may grow to 15 core cases, not more.

## 5. Verdict

All G5.1–G5.12 checks pass for the revised corpus. The corpus meets the proposal's 4–6 reproduction target with independent, pinned, module-level replays and recorded controls. Double-coding is complete for the current corpus in two blind passes, with raw and sensitivity agreement disclosed and every disagreement adjudicated.

**PASS**
