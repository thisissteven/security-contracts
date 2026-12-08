# Gate 4 addendum: replacement amendment (round 2)

**Date:** 2026-12-02
**Applies to:** `gate_decision.md`, `prisma_flow.md`, `screening_decisions.md`, `candidate_inventory.md`, `corpus_v1.md`, `corpus_v1.json`
**Superseding evidence:** `prep/phase4/screening_round2.md`, `prep/phase4/double_coding_round2.md`, `prep/phase5/reproduction_matrix.md`

## What changed

1. **`ARI-330` and `ORION-46` removed** at the user's direction because Ari and Orion Code are not widely adopted coding harnesses. This is a sample-profile decision, not an evidence failure.
2. **`CLINE-13550` and `QWEN-16926` added** after a targeted full-record screen. Both pass I1–I6 and are Grade A:
   - `CLINE-13550`: merged PR #13626; `ORPHANED_COMMIT` → `PRESERVED` in this project's module replay.
   - `QWEN-16926`: merged PR #16926; `SILENT_WRONG_RESTORE` → `CORRECT` in this project's fault-injection replay.
3. **Counts unchanged:** 13 core + 1 context; A=5, B=6, C=2, D=1.
4. **Reproduction count unchanged:** five total, four by this project.
5. **Double coding repeated for the replacements:** both coded blind, both A. Combined current-corpus grade agreement is 9/13 (69.2%, κ=0.519); property agreement is 12/13 (92.3%, κ=0.00 ceiling); the looser-threshold sensitivity is 13/13 (κ=1.00). See `prep/phase5/double_coding_reconciliation.md`.
6. **The composite-case warning is retired** with `ORION-46`; no current case is composite.
7. **Both replacement reproductions were re-run** after the amendment; all four runs (bug/control at both pins) reproduced the recorded verdicts (`prep/phase5/repro_rerun_round2.md`).

## What did not change

- I1–I6 and E1–E8 in the frozen protocol.
- The round-1 734-record population and 21-candidate freeze as a historical record; round 2 is a documented amendment, not a new population.
- `ROO-9530` and `ZED-28676` remain Grade C, motivating-only.
- `COPILOT-1675` remains D-grade context only.
- No contract derivation, Harness B port, or transfer run was performed.

## Residual limitations

1. **Identity-collision stratum retired.** `ORION-46` was the identity-collision case; `QWEN-13729` is the eligible alternate if that stratum becomes required.
2. **No concurrent external writer.** `QWEN-16926` covers concurrent captures inside one session, not an independent external writer; `OPENCODE-54026` remains excluded on I6.
3. **QWEN-16926 is fault injection, not a real crash.** The PR leaves a crash during `restoreBackup` out of scope; do not generalize to “Qwen restore is crash-safe.”
4. **CLINE-13550 has a disclosed residual rollback race** that upstream accepted as out of scope.
5. **Second coder is an LLM, not a human.** Human double-coding remains outstanding.

## Verdict

The replacement amendment preserves the corpus floor, the reproduction target, and the protocol's evidence thresholds. The Phase 4 screening gate remains **PASS** for the revised corpus.
