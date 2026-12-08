# Policy construction methods across prior work

**Purpose.** This table records how prior work turns a security requirement — or a failure — into an enforceable rule, and what verification it attaches to that rule. It underpins the TD / BU / Hybrid distinction in the thesis and the seven-step derivation protocol (`proposal_comprehensive.md` §3.4–3.5).

**Definitions used here.**

- **TD (top-down):** a designer states the authority model or safety property first; the rule is authored, not mined.
- **BU (bottom-up):** rules are induced from observed failures, fixes, or development records.
- **Hybrid:** a TD schema or template is filled/updated by an automated or BU process, with a deterministic check on the result.

## 1. Comparison table

| Ref | Family | Input | Construction mechanism | Output artefact | Verification of the rule | Transfer claim |
|---|---|---|---|---|---|---|
| ref04 *Understanding Bugs* | BU (taxonomy) | 409 fixed bugs | Open coding; five-layer abstraction; FP-Growth trigger factors | Taxonomy + trigger templates | Double coding (κ); reproduction of 35 sampled triggers | Trigger recurrence across 5 frameworks (46%); **not policy transfer** |
| ref05 *Silent Failures* | BU | 22 production incidents | Mandatory causal-chain postmortem → point fix → meta-rule → mechanized scanner | Invariants, meta-rules, catalogue entries | Sabotage validation; 0% ex-ante / 87% ex-post audit | None (single system) |
| ref06 *HarnessFix* | BU | 26,174 harness-related records; failed trajectories | Trace-grounded diagnosis → scoped repair operators → regression-aware acceptance | Repair operators + scoped patches | Human-labelled diagnosis gold set; regression tests | **Cross-model**, not cross-harness |
| ref10 *CaMeL* | TD | Trusted user query + tool capabilities | Author capability policies; custom interpreter enforces control/data flow | Capability policy + interpreter | Provable non-violation on AgentDojo | None |
| ref11 *FIDES* | TD | Data labels + policy | Author confidentiality/integrity policies; deterministic policy engine | Label policy + engine | Formal model of enforceable properties | None |
| ref12 *Progent* | Hybrid | User task | LLM generates symbolic privilege rules; SMT classifies updates as narrowing/expansion | Symbolic rule set | SMT proof on updates; benchmark ASR/utility | Framework integration only (LangChain, OpenAI SDK); no transfer metric |
| ref13 *PACT* | Hybrid | Tool schemas + roles | Author argument-role schema; automatic synthesis of roles/provenance is the deployment step | Argument-level contract (L0–L3) | Oracle-provenance mechanism test; AgentDojo deployment; ablations | None across harnesses; precision levels L0–L3 |
| ref14 *PPMF* | TD | Memory records + risk labels | Non-amplification invariant; risk-matched authorization | Provenance firewall | Controlled intact-vs-laundered ablation | None |
| ref15 *AgentSpec* | Hybrid | Natural-language safety requirement | User writes trigger/predicate/enforcement; LLM can generate rules | DSL rule | Enforcement rate; LLM rule precision/recall | Cross-domain re-implementation, not transfer |
| ref16–ref18 *AgentDojo / InjecAgent / ASB* | none | Benchmark cases | n/a (evaluation only) | Cases + metrics | Deterministic oracles / effect definitions | Cross-model, not cross-harness |
| ref19 *HarnessRisk* | none | 128 authored cases | n/a | Phase taxonomy + benchmark | LLM judge + metrics | Benchmark-score comparison across 3 harnesses |
| ref20 *HarnessSafe* | TD | 79 lifecycle designs | Author E/C/B/T/V cases; four-binding adapter; evidence contract per case | Case + adapter + checkpoint contract | Oracle-confirmed effect; unsupported = ineligible | **Semantic alignment of attack lifecycles across 7 harnesses**; stage containment, not decisions |
| ref21 *HarnessSecurity-Bench* | none (taxonomy) | 40 harnesses, 400 cells | Ten-mechanism taxonomy; implementation-status assessment | Mechanism dataset + benchmark | Independent ratings; deterministic oracles | Cross-harness mechanism effects, not policy transfer |
| ref22 *Harness Matters* | none | Web-agent harnesses × models | n/a | Evaluation framework | Calibrated tasks; harness-independent monitoring | Cross-harness attack outcomes, not policy transfer |
| ref23 *State-Transfer Auditing* | TD (from a failure model) | Four stores, eight transfers, 240 fault-injected trajectories | Define audit points and record fields; deterministic vs model-based checks | Hash-chained transfer record | Root-cause localization; cross-transfer detection | Single middleware; records are portable in principle, not measured |
| ref24 *Portable Harness* | TD (descriptive) | Prior decompositions + incidents | Eight-component functional decomposition; versioned harness record | Specification schema | Conceptual cross-check against 4 schemes | Portability asserted, not measured |
| ref25 *Compositional Failures* | BU | Composition panels on 3 benchmarks | Discover individually-safe/jointly-unsafe updates; typed hypergraph; neighborhood monitor | Hypergraph + runtime monitor | Singleton/pairwise controls; CFR | Within-harness evolution, not cross-harness |
| ref26 *Privilege Escalation* | none (attack) | 13 objectives × 6 harnesses | n/a; root-cause analysis recommends provenance preservation | Threat finding | All objectives reproduced | Attack generalizes; defense transfer not measured |
| ref27 *Configuration Exposures* | TD (scanner) | 3,171 repos | Predicate rules from documentation; mechanical re-derivation; human review | Exposure report | Pinned-commit re-derivation; label agreement | None; runtime consequences unmeasured |
| ref28 *SKCC* | TD (compiler) | Skill source + framework targets | SKIR IR; static security optimizer; per-framework emit | Compiled skill | Pass rate; security trigger rate | Compilation portability, not semantic/decision transfer |
| ref29 *MAS SoK* | Descriptive | 197 works | Five-part defense contract induced from literature | Descriptive contract frame | SoK coding; evaluation audit | None |
| ref30 *NLAH* | TD (natural-language policy) | Harness pattern | Author NLAH; IHR executes; adapters for exact operations | NLAH document + runtime | RQ1–RQ3; module ablation; mechanism scores | Same NLAH under a shared runtime; not cross-harness port |

## 2. What the table shows

1. **TD dominates.** Most defenses author the policy and then measure enforcement (CaMeL, FIDES, PPMF, AgentSpec, NLAH, SKCC). This is efficient but inherits the designer's assumptions about what can go wrong.
2. **BU is rare and stops short of contracts.** ref04 induces a taxonomy, ref05 induces meta-rules, ref06 induces repair operators, ref25 induces interaction monitors. None produces a **pre/postcondition contract with evidence requirements and an allow/block/escalate decision**.
3. **Hybrid is the emerging pattern.** PACT and Progent combine an authored schema with automated synthesis/update and a deterministic check. This is the closest methodological precedent for our TD schema + BU clause derivation.
4. **Verification is usually benchmark-level, not proof-level.** Only FIDES (formal enforceable class), Progent (SMT on updates), and CaMeL (by-construction) attach a machine-checked property. ref20 attaches an evidence contract, but only for benchmark eligibility.
5. **No prior work measures contract transfer at four levels.** ref20 comes closest (semantic alignment + evidence + multi-harness), but its object is an attack lifecycle, not a security policy, and its outcome is stage containment, not decision equivalence.

## 3. The seven-step derivation protocol used in this thesis

Derived from the BU precedents above and specified in `proposal_comprehensive.md`:

1. **Case** — a confirmed failure with a grade (A–D) and a replay record.
2. **Root cause** — the faulty mechanism, separated from the symptom (ref04 fault/failure distinction; ref05 trigger/amplifier/conceiver).
3. **Boundary** — the operation and state transfer at which the failure occurs (ref23 transfer boundary; ref20 E/C/B/T/V).
4. **Property** — the security property violated (integrity, availability, authorization, confidentiality).
5. **Evidence** — the facts a checker would need, at the required granularity and timing, each with a trust level.
6. **Invariant** — the condition that must hold over those facts, expressed without harness API names.
7. **Decision / postcondition** — `allow` / `block` / `escalate`, plus the constraint on the actual result and the evidence-gap behaviour.

Steps 1–4 are BU (from the case); steps 5–7 are TD (the contract schema). This is the **Hybrid** construction the thesis proposes, and it is why the contract schema must exist before case screening: without it, BU derivation produces prose, not checkable rules.

## 4. Design lessons borrowed from specific papers

| Lesson | Source | How it enters this thesis |
|---|---|---|
| Separate fault from failure | ref04 | Coding sheet has distinct root-cause and consequence fields |
| Point fix → meta-rule → scanner | ref05 | Contract clauses record their maturity; a C-grade case can only motivate a clause |
| Scoped repair operators | ref06 | BU clause families (e.g., "verify unrelated paths before destructive reset") |
| Precision levels | ref13 | Contract may declare evidence/role precision; report transfer at the precision achieved |
| Monotonic policy change | ref12 | A contract edit that weakens evidence is an expansion requiring review |
| Four adapter bindings | ref20 | Adapter must bind carrier/state location, boundary event, trigger, and observable evidence |
| Audit record fields | ref23 | Adapter facts include hashes, versions, snapshots, obligations, and missing-cache flags |
| Deterministic vs inferred checks | ref23 | Every fact and check carries a determinism marker |
| Composition | ref25 | Contracts assume no concurrent harness evolution; record this as an assumption |
| Capability calibration | ref22 | T3/T4 evaluation includes benign controls, not only attack cases |
| Contradiction: contracts in prose | ref30 | Our contract is machine-checkable; prose policy is not sufficient for a security decision |

## 5. What remains unclaimed

No prior work combines:

- a **confirmed, evidence-graded failure corpus** (ref04 has the grading, but for general bugs; ref05 has incidents, but no grades; ref06 has trajectories, but no public-bug grades);
- a **harness-independent contract** with **explicit evidence requirements and missing-evidence semantics** (ref20 has evidence contracts for benchmark cases; ref13 has argument-role contracts; neither is a state-recovery contract);
- **multi-level transfer measurement T1–T4**, including decision equivalence and reason matching (ref20 measures stage containment across harnesses; ref21/ref22 measure attack outcomes; ref04 measures bug-trigger recurrence).

This is the combination the gap memo must defend. It is a combination claim, not a claim that any single element is new.

## 6. Construction risks to record now

1. **Overfitting to Aider.** A BU clause derived from one harness may encode Aider's Git model as if it were universal. Mitigation: express clauses over abstract facts (restore target, current version, user modification), not Git commands.
2. **Under-specification.** A clause may be so abstract that it cannot be checked. Mitigation: every clause must name at least one evidence fact and one decision.
3. **Authority-lattice mismatch.** A fact trusted in H1 may be untrusted in H2 (ref26). Mitigation: the adapter declares trust per fact; the checker never upgrades trust implicitly.
4. **Evidence-gap inflation.** If almost every contract escalates on H2, the result is a negative transfer finding, not a failure of the method. Pre-declare this outcome (T2-only study) as acceptable.
5. **Prose drift.** A natural-language clause can be interpreted differently by different adapters. Mitigation: a machine-readable schema and a decision oracle; prose is documentation, not the contract.
