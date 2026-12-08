# Gap memo — is the thesis pre-empted?

**Question.** Does prior work already solve, or materially pre-empt, the thesis: *evidence-bound, harness-independent security contracts for agent state recovery, derived from a graded failure corpus and measured for transfer at T1–T4?*

**Answer: No — not as a combination. But several components are pre-empted, and the novelty claim must be narrowed accordingly.**

## 1. The pre-emption test

The thesis is pre-empted only if one prior work supplies **all three**:

1. a **failure corpus with evidence grades** (confirmed failure → fix/reproduction → grade);
2. a **harness-independent security contract** with **explicit evidence requirements** and a decision when evidence is missing;
3. **multi-level transfer measurement** — semantic (T1), evidential (T2), enforcement (T3), decision (T4) — across at least two harness architectures.

Across the 24 papers read for Phase 1, **no single work satisfies all three**. The nearest works each satisfy one or two:

| Work | (1) Graded failure corpus | (2) Harness-independent contract + evidence | (3) T1–T4 transfer | Verdict |
|---|---|---|---|---|
| ref04 *Understanding Bugs* | **Yes** — 409 fixed bugs, double-coded, κ | No — taxonomy and trigger templates | No — bug-trigger recurrence, not policy transfer | Supplies the corpus method, not the thesis |
| ref05 *Silent Failures* | Partial — 22 postmortems, but no independent coding or grades | No — meta-rules and scanners, no contract schema | No — single system | Supplies the evidence-degradation argument |
| ref06 *HarnessFix* | Partial — 26,174 records, LLM-assisted classification | No — repair operators, not runtime contracts | No — cross-**model** transfer only | Supplies trace/evidence linkage and BU operators |
| ref13 *PACT* | No | **Partial** — argument-level contracts with role-specific trust | No — single harness | Closest on contract + evidence at the tool boundary |
| ref20 *HarnessSafe* | No — authored attack cases | **Yes, for benchmark cases** — four-binding adapter + evidence contract + unsupported ≠ safe | **Partial** — semantic alignment and stage containment across 7 harnesses, not decisions | **Closest overall**; still not a failure-derived recovery contract or T4 |
| ref23 *State-Transfer Auditing* | No — 240 fault-injected trajectories | **Partial** — hash-chained transfer records, deterministic vs inferred checks | No — one middleware | Closest on state-transfer evidence; audit, not enforcement |
| ref21 *HarnessSecurity-Bench* | No | No | **Partial** — cross-harness mechanism effects, not policy transfer | Empirical backdrop for harness heterogeneity |
| ref22 *Harness Matters* | No | No | **Partial** — cross-harness attack outcomes with calibration | Methodological lesson on capability confounding |
| ref29 *MAS SoK* | No | **Partial** — five-part descriptive contract including recovery | No | Independent evidence that recovery is under-studied |
| ref30 *NLAH* | No | **Partial** — explicit harness policy with evidence discipline in prose | No — shared runtime, not cross-harness port | Closest on explicit harness policy; prose, not checkable contract |

## 2. What is already taken

These claims cannot be made as novel:

- **Evidence contracts for cross-harness benchmark cases** — ref20.
- **Four-binding adapters and unsupported-as-ineligible** — ref20.
- **State-transfer audit records and deterministic/inferred check separation** — ref23.
- **Argument-level provenance contracts** — ref13; **capability policies** — ref10; **IFC labels** — ref11; **symbolic privilege rules with SMT-checked updates** — ref12; **runtime rule DSLs** — ref15.
- **Trace-grounded harness diagnosis and repair operators** — ref06.
- **Cross-harness attack/mechanism measurement** — ref19, ref21, ref22.
- **Explicit natural-language harness policy** — ref30.
- **Portability by intermediate representation** — ref28; **portable harness specification** — ref24.

## 3. What remains open

1. **A failure-derived recovery contract.** No prior work derives pre/postconditions for undo/restore/rollback from **confirmed, graded** failures. ref20's cases are authored attacks; ref23's trajectories are fault-injected; ref04/ref05/ref06 do not produce contracts.
2. **Evidence requirements at the recovery boundary.** PACT does this for tool arguments; ref23 does it for audit records; ref20 does it for benchmark eligibility. None defines, for a recovery operation, *which facts must be available, at what granularity and time, with what trust, and what happens when they are missing*.
3. **T4 decision equivalence.** ref20 measures how far an attack chain progresses; ref21/ref22 measure attack outcomes; ref04 measures bug recurrence. None compares whether two harnesses make the **same allow/block/escalate decision for the same reason** on paired recovery cases.
4. **Evidence-gap escalation as a first-class outcome.** ref20/ref21/ref23 treat missing evidence as ineligible/unresolved, but not as a runtime decision that must be distinguished from `allow`. This is a genuine open design point.
5. **A HEM-style predictor.** No work predicts the transfer level from measurable harness evidence properties before building the adapter.

## 4. Required claim adjustments

To survive review, the thesis must say:

> Prior work establishes evidence contracts for benchmark attack cases (HarnessSafe), state-transfer audit records (Shah & Kathrotia), argument-level provenance contracts (PACT), and cross-harness attack measurement. This thesis is the first to **derive evidence-graded state-recovery contracts from confirmed failures** and to **measure their transfer at semantic, evidential, enforcement, and decision levels**, including explicit escalation when a harness cannot supply a required fact.

It must **not** say:

- "first harness-independent contract with evidence requirements" (ref20);
- "first to study state-transfer evidence" (ref23);
- "first to measure cross-harness security" (ref19/ref21/ref22);
- "first to make harness policy explicit" (ref30);
- "first to study recovery" (ref29 names it, ref19 benchmarks it).

## 5. Risk assessment

| Risk | Level | Mitigation |
|---|---|---|
| A reviewer sees ref20 as the same thesis with attack cases | **Medium–high** | Explicit four-difference table (corpus, recovery boundary, runtime decision, T1–T4); cite it in the introduction, not a footnote |
| A reviewer sees ref23 as the same evidence model | **Medium** | Distinguish audit/attribution from pre-effect enforcement; show the decision enum and missing-evidence semantics |
| The combination is judged "incremental" | **Medium** | The T4 decision-equivalence measurement and the graded-corpus derivation are the load-bearing contributions; report negative results honestly |
| Aider #513 is too small a case to ground the thesis | **Low–medium** | It is a clean existence proof for Phase 2/3; the corpus is built later, not in this plan |
| The corpus cannot reach 12–15 cases | **Medium** | The plan stops before screening; the gate only requires feasibility, not corpus size |

## 6. Recommendation

**Proceed to Phase 2.**

Rationale:

- The combination is not pre-empted; the closest works leave the recovery-contract + T1–T4 space open.
- Aider #513 has sufficient public evidence to attempt a deterministic reproduction: maintainer confirmation, a fix commit with parent, the affected function, a regression test, and a fix diff proving all four required facts were computable before the effect.
- The novelty claim is defensible if narrowed as in §4.
- No failure-case screening has begun; Phase 2 is a single-case reproduction and fact-availability check, which is exactly the next step.

**Conditions attached to the recommendation:**

1. Cite ref20 and ref23 prominently as the closest prior art, with an explicit difference table.
2. Treat ref04's evidence ladder and ref05's causal protocol as the corpus method, not as competitors.
3. Do not claim any single component (evidence contracts, adapters, provenance, transfer measurement) as new.
4. If Phase 2 cannot reproduce Aider #513 or cannot extract the four facts deterministically, stop and write the blocker report — do not substitute case screening.
