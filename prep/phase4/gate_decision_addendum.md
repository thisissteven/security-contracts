# Gate 4 addendum: post-screen reproduction

**Date:** 2026-12-02
**Applies to:** `gate_decision.md`, `prisma_flow.md`, `README.md` (their grade counts are the screen-time snapshot)
**Superseding evidence:** `prep/phase5/reproduction_matrix.md`, `prep/phase5/gate_decision.md`, `prep/phase4/double_coding_independent.md`

> **Round-2 supersession (2026-12-02):** the membership in this addendum is historical. `ARI-330` and `ORION-46` were later removed and replaced by `CLINE-13550` and `QWEN-16926`; see `gate_decision_addendum_round2.md` and `screening_round2.md`. Counts are unchanged (A=5, B=6, C=2, D=1).

## What changed after the screen

1. **Three grades upgraded by reproduction:**
   - `ARI-330` B → A (`ad25a57` → `9069b03`; pre-fix `DATA_LOSS`, post-fix `PRESERVED`)
   - `ORION-46` B → A (`5281963` → `791c3af`; binary corruption reproduced/fixed; collision fix source-verified)
   - `QWEN-18334` B → A (`deeafba7` → PR head `cb3a95e`; `INTERMEDIATE_VERSION` → `CORRECT`)
2. **Reproduction count:** 2 → 5 (`AIDER-513`, `OPENCODE-54577` by maintainer, `ARI-330`, `ORION-46`, `QWEN-18334`), meeting the proposal's 4–6 target.
3. **Grade distribution:** A=2/B=9/C=2 → **A=5/B=6/C=2**, plus the D-grade context case.
4. **Double-coding completed** by a disclosed independent LLM coder; raw grade agreement 61.5% (κ=0.392), property 92.3% (κ=0.00 with a one-category ceiling), sensitivity 12/13 (κ=0.851). See `prep/phase5/double_coding_reconciliation.md`.

## What did not change

- The 21-candidate freeze and the 7 full-record exclusions.
- The 13 core + 1 context composition; no case was added, removed, or replaced.
- `ROO-9530` and `ZED-28676` remain Grade C, motivating-only.
- No contract derivation, Harness B port, or transfer run was performed.

The Phase 4 verdict (**PASS** for screening) stands. Use the Phase 5 gate for the current corpus state.
