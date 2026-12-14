# Phase 5 artifacts: reproduction and double-coding

**Status:** complete; gate PASS (rev. 2 after the replacement amendment).
**Date:** 2026-12-02.

**Archive (2026-12-09):** cross-harness working files that this phase did not need were moved to `archive/` (52 files: the 734-record index across all screened repos, the recovery-titled PR mining, the whole-corpus dossiers and timelines, and the generic fetch/peek scaffolding). Nothing above depends on them; provenance sentences that cite `remaining_index.jsonl` or `dossier.md` now refer to `archive/`. See `archive/README.md` for the grouping.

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
| `grade_a_expansion2_cases_zh.md` | Chinese case sheet: the 20 cases verbatim with issue/PR/fix-commit links |
| `grade_a_expansion3.md` | 20 further cases: 10 Aider + 10 OpenCode, every fix officially merged (commit ancestor of the default branch), with per-case dossiers and duplicate resolution |
| `grade_a_expansion3.json` | Machine-readable companion for the third expansion: commit metadata, merge-ancestry check and replay records |
| `grade_a_expansion3_replay.md` | Local replay log for the third expansion: all 20 base FAIL / fix PASS |
| `build_grade_a_expansion3.py` | Builds the third expansion's JSON, dossiers, replay log, plain-language text, run results and per-case logs; re-verifies merge ancestry against the local clones |
| `replay_report_cases_en3.json` | Plain-language titles, explanations, steps and evidence notes for the merged-only 20 |
| `replay-results3.json` / `.md` | Run records for the merged-only batch |
| `logs_expansion3/` | Per-case base/fix logs for the merged-only batch, each headed by its command |
| `build_replay_report.py` | Builds the English HTML evidence report for either batch from the dossiers, plain-language text, metadata, run results and logs (`--variant expansion2` by default, `expansion3` for the merged-only batch); `--lang zh` renders the same page in Chinese |
| `replay_report_cases_en.json` | Plain-language titles, explanations, steps and evidence notes for the second-expansion 20 |
| `replay_report_cases_zh.json` / `replay_report_cases_zh3.json` | Chinese translations of the two plain-language case files, used with `--lang zh` |
| `replay_report.html` | Self-contained English report of the 2026-12-08 run (20/20 `REPRODUCED`), stating that only `AIDER-882` has a merged fix |
| `replay_report_zh.html` | Chinese version of `replay_report.html` |
| `replay_report_official.html` | Self-contained English report of the 2026-12-09 merged-only run (20/20 `REPRODUCED`); every case links its upstream issue or pull request and its fix commit |
| `replay_report_official_zh.html` | Chinese version of `replay_report_official.html` |
| `grade_a_expansion2_zh.md` | Chinese plain-language report for the second expansion: reproduction method, all 20 cases (symptom, mechanism, pre/post fix, boundary property), the plan for deriving contracts, and why only Aider/OpenCode |
| `bilf_matrix.md` | BILF (Boundary / Integrity / Liveness / Fail-safe) tag matrix for all Aider and OpenCode cases, with per-cell counts and the Aider/L four-case probe |
| `bilf_matrix.json` | Machine-readable tag matrix: definitions, per-case tags and rationales, strict-A vs A-eligible counts |
| `bilf_split.md` | Expanded derivation/held-out split: per BILF class across both harnesses, 4-6 derivation + 2-3 held-out cases (B 6+3, I 6+3, L 4+3, F 6+3; 15 distinct cases, all tags counted) |
| `bilf_split.json` | Machine-readable split with cell assignments, side per case, reserve list and validation |

**Expansion (2026-12-04):** `grade_a_expansion.md` and `grade_a_expansion.json` add 20 A-eligible state-recovery cases selected from the remaining 726 records. They are reproduction-ready but were not independently replayed in this phase; strict protocol Grade A remains pending the replay queue in §7 of the expansion report.

**Expansion 2 (2026-12-04):** `grade_a_expansion2.md` and `grade_a_expansion2.json` add 10 Aider and 10 OpenCode cases, none overlapping the existing 14 or the first 20. Local replay is complete: all 20 are strict Grade A (base FAIL → fix PASS). `OPENCODE-39736` was re-grounded on the core-side fix PR #62727 after its client-side test failed on base only on API absence; the core tests fail with the reported `Session.MessageNotFoundError`. Details are in `grade_a_expansion2_replay.md`. A team-facing guide with copy-paste commands for re-running all 20 cases is `../../REPLAY_GUIDE.md`; the automated drivers are `../../replay.ps1` (Windows) and `../../replay.sh` (macOS/Linux/WSL). A self-contained English evidence report is `replay_report.html`; regenerate it from any run with `build_replay_report.py` (see `../../REPLAY_GUIDE.md` §5.8).

**Expansion 3 (2026-12-09):** `grade_a_expansion3.md` and `grade_a_expansion3.json` add 10 further Aider cases (February 2024 to June 2025) and 10 further OpenCode cases (April to August 2026), none overlapping the previous 40. This batch is restricted to **officially merged fixes**: for every case, `git merge-base --is-ancestor <fix> origin/<default>` succeeds against Aider's `main` or OpenCode's `dev` (verified 2026-12-09 at `5dc9490bb3` and `3bb9ae356f`). All 20 were replayed on Windows 11 and are strict Grade A; the regression test is copied onto the fix's parent and fails there for the reported reason. Cases are identified by commit; each case in the report also links the upstream issue or pull request that records the bug, except `AIDER-a57d9e55`, which landed as a direct commit with no linked report. Where a fix also added a new source module (`OPENCODE-5970c12d90`), the replay uses only pre-existing test files so a missing module cannot be mistaken for the bug. The batch's report is `replay_report_official.html`; regenerate it with:

```
python build_replay_report.py --md grade_a_expansion3.md --cases grade_a_expansion3.json \
  --notes grade_a_expansion3_replay.md --plain replay_report_cases_en3.json \
  --results replay-results3.json --logs logs_expansion3 \
  --out replay_report_official.html --variant expansion3
```

Add `--plain replay_report_cases_zh3.json --lang zh --out replay_report_official_zh.html` for the Chinese page. The second expansion's Chinese page is built the same way with `replay_report_cases_zh.json` and `--variant expansion2`.

The second expansion's report was corrected at the same time: it no longer claims every case has a merged fix. It now states the measured split (1 merged, 14 open, 5 closed unmerged) in the summary, the summary table, a limits bullet and a per-case fix-state column. The strict-A total is **42** Aider/OpenCode cases: the 40 from the second and third expansions plus `AIDER-513` and `OPENCODE-54577`; the BILF matrix and split still cover only the first 22 and have not yet been extended to this batch.

**BILF matrix and split (2026-12-06):** `bilf_matrix.md` tags the first 22 strict-A Aider/OpenCode cases (one per case, from the earlier batches) against B/I/L/F (a case may carry several tags). Counts are Aider 4/8/3/5 and OpenCode 10/8/4/4. Aider/L is the binding cell at 3, so a per-harness 4+ derivation cell is not reachable without lowering the bar. The frozen split is therefore per BILF class across both harnesses: `bilf_split.md` assigns 4-6 derivation + 2-3 held-out cases per class (B 6+3, I 6+3, L 4+3, F 6+3), with every case wholly on one side. The five A-eligible expansion-1 OpenCode cases are not needed for this matrix and remain outside the split.

**Replacement cases (round 2):** `CLINE-13550` and `QWEN-16926` replaced `ARI-330` and `ORION-46`. Their reproduction scripts live in `prep/phase4/repro/cline-prefix/`, `cline-postfix/`, `qwen-atomic-prefix/`, and `qwen-atomic-postfix/`.

**Reproduction worktrees** (not part of the artifact; re-create from the pins in `repro_combined.json`):

- `prep/phase4/repro/cline-prefix`, `cline-postfix`
- `prep/phase4/repro/qwen-atomic-prefix`, `qwen-atomic-postfix`
- `prep/phase4/repro/qwen-prefix`, `qwen-postfix`
- `prep/phase4/repro/ari-prefix`, `ari-postfix` (audit only)
- `prep/phase4/repro/orion-parent`, `orion-postfix` (audit only)

The independent second coder's raw reports are `prep/phase4/double_coding_independent.md` (round 1, eleven retained cases) and `prep/phase4/double_coding_round2.md` (round 2, the two replacements).

**Do not** treat the upgraded grades as permission to skip contract derivation controls; the C cases remain motivating-only, and the disclosed residual limits in `CLINE-13550` and `QWEN-16926` must travel with any derived contract.
