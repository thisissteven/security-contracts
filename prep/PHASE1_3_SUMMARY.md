# Phases 1–3 summary and gate report

**Date:** 2026-12-02
**Scope executed:** `plan.md` Phase 1 (literature extraction, synthesis, Aider dossier, novelty memo), Phase 2 (deterministic reproduction, fact availability, adapter feasibility), Phase 3 (contract/adapter schemas, checker interface, illustrative mapping).
**Scope not executed:** failure-case screening, TD/BU/Hybrid contract construction, Harness B port, corpus metrics. These are explicitly outside this plan.

## Result

| Gate | Decision | One-line evidence |
|---|---|---|
| Gate 1 — not pre-empted; Aider evidence sufficient | **PASS** | 24 paper notes; no single work combines graded failure corpus + evidence-bound recovery contract + T1–T4; Aider has maintainer confirmation, fix commit, regression test |
| Gate 2 — deterministic reproduction; facts extractable | **PASS** | Pre-fix `7103029` loses unrelated dirty/staged work; post-fix `a39965a` preserves it; all four facts read before the effect |
| Gate 3 — schemas validated | **PASS** | Both Draft 2020-12 schemas valid; 5 valid examples pass; 5 invalid examples rejected for the intended reason; five expected decisions reproduced, including fail-closed evaluation |

**The plan stops here, before failure-case screening.** No `prep/FINAL_BLOCKER_REPORT.md` is written because no gate failed.

## Key findings

1. **The thesis is not pre-empted as a combination, but its novelty must be narrowed.** ref20 (HarnessSafe) already has evidence contracts and multi-harness adapters; ref23 already has state-transfer audit records; ref13 has argument-level provenance contracts; ref04 has the strongest public-bug evidence ladder; ref30 has explicit harness policy. The open combination is: **a failure-derived, evidence-graded state-recovery contract with explicit evidence requirements and T1–T4 decision transfer** (`prep/phase1/gap_memo.md` §4).
2. **Aider #513 is a clean existence proof for the premise.** The pre-fix guard checks the commit's files; `git reset --hard` rewrites the whole tracked tree. The fix narrows the effect, not the data source. The four facts were computable before the effect (`prep/phase2/fact_availability_matrix.md` §3).
3. **The staged case is a new finding.** The pre-fix guard uses `index.diff(None)` (unstaged only), so a staged unrelated change bypasses the guard and is destroyed. This is stronger evidence than the original issue.
4. **A passing regression test can be vacuous.** `test_cmd_undo_with_dirty_files_not_in_last_commit` passes on the pre-fix commit because it asserts only HEAD movement. The fix adds content assertions. Any evaluation that treats "tests pass" as safety evidence is wrong here.
5. **Missing evidence is the sharpest differentiator.** ref20/ref21/ref23 treat missing/unsupported evidence as ineligible or unresolved. The schema makes it a first-class `escalate` with `escalate_action=insufficient_evidence`, and three independent schema mechanisms forbid `allow` on a gap.
6. **The schemas expose, rather than hide, the hard trust problem.** `effect_scope_paths` is an adapter prediction; timestamps and trust are adapter-supplied. These are recorded as threats to validity, not papered over.

## Artifact index

### Phase 1 — `prep/phase1/`

| Artifact | Content |
|---|---|
| `paper_notes_ref04…ref30_*.md` | 24 structured notes (identity/read depth, problem, corpus, evidence, policy induction, evaluation, transfer claims, gaps, verbatim anchors) |
| `paper_meta.json` | ref → arXiv → pages/bytes mapping |
| `text/`, `papers/` | Page-marked texts and source PDFs |
| `scripts/fetch_papers.py`, `scripts/locate.py` | Reproducible retrieval and page/line location |
| `evidence_grading_methods.md` | Cross-paper evidence table; admission criteria; A–D ladder; runtime evidence rules |
| `policy_construction_methods.md` | TD/BU/Hybrid comparison; seven-step derivation protocol; construction risks |
| `aider_513_dossier.md` | Issue, maintainer confirmation, fix/parent hashes, pre/post code, trigger, consequence, F1–F4, grade A |
| `gap_memo.md` | Pre-emption test; what is taken; what remains open; claim adjustments; recommendation |
| `gate_decision.md` | Gate 1 PASS |

### Phase 2 — `prep/phase2/`

| Artifact | Content |
|---|---|
| `setup.sh` | Re-runnable environment setup (POSIX; Windows commands in the report) |
| `repro_aider_513.py` | Deterministic driver, four scenarios, real `Commands.cmd_undo` |
| `run_repro.py` | One command running both pinned trees and asserting expected verdicts |
| `probe_facts.py` | Pre-effect fact probe (no undo) |
| `repro_prefix.json`, `repro_postfix.json`, `repro_combined.json` | Raw and compared results |
| `facts_unstaged.json`, `facts_staged.json`, `facts_target.json`, `facts_untracked.json` | Raw fact probes |
| `repro_report.md` | Exact environment/commands, observed behaviour, divergence, confidence |
| `fact_availability_matrix.md` | F1–F4 source, pre-effect availability, trust, determinism, instrumentation, missing cases |
| `adapter_feasibility.md` | Eight adapter operations, existing vs instrumented, 12 failure modes |
| `gate_decision.md` | Gate 2 PASS |

### Phase 3 — `prep/phase3/`

| Artifact | Content |
|---|---|
| `contract_schema.json`, `contract_schema.md` | Contract schema, field semantics, trust lattice, validation rules, invalid examples |
| `adapter_schema.json`, `adapter_schema.md` | Evidence bundle schema, version slots, gaps, effect scope, postconditions, invalid examples |
| `checker_interface.md` | Deterministic input/output, decision order, reason codes, T1–T4 observability |
| `examples/contract_aider_513.json` | Candidate contract (scope containment, dirty-target block, version drift, stale record, gaps) |
| `examples/adapter_aider_513_*.json` | Pre-fix block, post-fix allow, dirty-target block, missing-parent escalate, absent-operand escalate |
| `examples/invalid/*.json` | Five contracts/bundles that must be rejected |
| `validate_schemas.py`, `validation_results.json`, `validation.log` | Schema + semantic + decision validation |
| `aider_mapping_example.md` | Fact-by-fact mapping, decision table, clean vs unclean mappings |
| `schema_review.md` | Ambiguities, unrepresentable facts, changes made, HEM/T1–T4 fit |
| `gate_decision.md` | Gate 3 PASS and final gate status |

## What a human should review before screening

1. **Novelty wording.** Adopt the narrowed claim in `prep/phase1/gap_memo.md` §4; do not claim evidence contracts, adapters, provenance, or cross-harness measurement as new.
2. **The decision alphabet.** The schemas use `allow/block/escalate` with `escalate_action` for `revalidate` / `insufficient evidence`. Confirm this is the T4 comparison basis.
3. **Adapter trust.** `effect_scope_paths`, timestamps, and `trust` are adapter-supplied. Decide whether the evaluation must include a deliberately dishonest adapter (a sabotage condition) or only an honest one.
4. **Schema freeze.** If Gate 3 is accepted, freeze schema v1.0.0 before screening. Changes to fit individual cases would undermine the transfer measurement.

## Reproduction entry points

```powershell
cd "C:\Users\Steven\Desktop\thesis work\agent-harness-contracts\prep\phase2"
.\.venv\Scripts\python.exe run_repro.py

cd "..\phase3"
..\phase2\.venv\Scripts\python.exe validate_schemas.py
```

Both exit 0 on the recorded environment (Python 3.9.1, Git 2.33.0.windows.2, GitPython 3.1.40, pytest 7.4.4).

## Status

**READY FOR HUMAN REVIEW. Do not begin failure-case screening until the three decisions in “What a human should review” are accepted.**
