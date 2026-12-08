# Phase 5 artifacts: reproduction and double-coding

**Status:** complete; gate PASS (rev. 2 after the replacement amendment).
**Date:** 2026-12-02.

| File | Purpose |
|---|---|
| `reproduction_matrix.md` | Per-case pins, entry points, pre/post results, controls, threats to validity |
| `repro_combined.json` | Machine-readable reproduction records and counts |
| `repro_rerun_round2.md` | Post-amendment re-run of `CLINE-13550` and `QWEN-16926` with commands and verdicts |
| `scripts/ari-repro-330.ts` | Audit-only: reproduces removed `ARI-330`; not counted in the current corpus |
| `scripts/orion-repro-46.ts` | Audit-only: reproduces removed `ORION-46`; not counted in the current corpus |
| `scripts/qwen-repro-18334.ts` | Reproduces `QWEN-18334` via the real `FileHistoryService` |
| `supplementary_screen.md` | Weak-case review, re-check of excluded leads, bounded new search |
| `double_coding_reconciliation.md` | Agreement statistics on the current corpus, adjudication, sensitivity analysis |
| `gate_decision.md` | G5.1–G5.12 checks and verdict for the revised corpus |
| `grade_a_expansion.md` | 20 A-eligible state-recovery cases selected from the remaining 726 records, with per-case dossiers, duplicate resolution and an explicit replay-status audit |
| `grade_a_expansion.json` | Machine-readable companion: PRISMA counts, selection fields, fix/test metadata, excluded alternates and limitations |
| `grade_a_expansion2.md` | 20 further cases: 10 Aider + 10 OpenCode, focused on recovery boundary/integrity, with per-case dossiers, duplicate resolution and replay outcomes |
| `grade_a_expansion2.json` | Machine-readable companion for the second expansion |
| `grade_a_expansion2_replay.md` | Local replay log for the second expansion: all 20 base FAIL / fix PASS, with environment caveats |
| `bilf_matrix.md` | BILF (Boundary / Integrity / Liveness / Fail-safe) tag matrix for all Aider and OpenCode cases, with per-cell counts and the Aider/L four-case probe |
| `bilf_matrix.json` | Machine-readable tag matrix: definitions, per-case tags and rationales, strict-A vs A-eligible counts |
| `bilf_split.md` | Expanded derivation/held-out split: per BILF class across both harnesses, 4-6 derivation + 2-3 held-out cases (B 6+3, I 6+3, L 4+3, F 6+3; 15 distinct cases, all tags counted) |
| `bilf_split.json` | Machine-readable split with cell assignments, side per case, reserve list and validation |

**Expansion (2026-12-04):** `grade_a_expansion.md` and `grade_a_expansion.json` add 20 A-eligible state-recovery cases selected from the remaining 726 records. They are reproduction-ready but were not independently replayed in this phase; strict protocol Grade A remains pending the replay queue in §7 of the expansion report.

**Expansion 2 (2026-12-04):** `grade_a_expansion2.md` and `grade_a_expansion2.json` add 10 Aider and 10 OpenCode cases, none overlapping the existing 14 or the first 20. Local replay is complete: all 20 are strict Grade A (base FAIL → fix PASS). `OPENCODE-39736` was re-grounded on the core-side fix PR #62727 after its client-side test failed on base only on API absence; the core tests fail with the reported `Session.MessageNotFoundError`. Details are in `grade_a_expansion2_replay.md`. A team-facing guide with copy-paste commands for re-running all 20 cases is `../../REPLAY_GUIDE.md`; the automated driver is `../../replay.ps1`.

**BILF matrix and split (2026-12-06):** `bilf_matrix.md` tags all 22 strict-A Aider/OpenCode cases against B/I/L/F (a case may carry several tags). Counts are Aider 4/8/3/5 and OpenCode 10/8/4/4. Aider/L is the binding cell at 3, so a per-harness 4+ derivation cell is not reachable without lowering the bar. The frozen split is therefore per BILF class across both harnesses: `bilf_split.md` assigns 4-6 derivation + 2-3 held-out cases per class (B 6+3, I 6+3, L 4+3, F 6+3), with every case wholly on one side. The five A-eligible expansion-1 OpenCode cases are not needed for this matrix and remain outside the split.

**Replacement cases (round 2):** `CLINE-13550` and `QWEN-16926` replaced `ARI-330` and `ORION-46`. Their reproduction scripts live in `prep/phase4/repro/cline-prefix/`, `cline-postfix/`, `qwen-atomic-prefix/`, and `qwen-atomic-postfix/`.

**Reproduction worktrees** (not part of the artifact; re-create from the pins in `repro_combined.json`):

- `prep/phase4/repro/cline-prefix`, `cline-postfix`
- `prep/phase4/repro/qwen-atomic-prefix`, `qwen-atomic-postfix`
- `prep/phase4/repro/qwen-prefix`, `qwen-postfix`
- `prep/phase4/repro/ari-prefix`, `ari-postfix` (audit only)
- `prep/phase4/repro/orion-parent`, `orion-postfix` (audit only)

The independent second coder's raw reports are `prep/phase4/double_coding_independent.md` (round 1, eleven retained cases) and `prep/phase4/double_coding_round2.md` (round 2, the two replacements).

**Do not** treat the upgraded grades as permission to skip contract derivation controls; the C cases remain motivating-only, and the disclosed residual limits in `CLINE-13550` and `QWEN-16926` must travel with any derived contract.
