# Evidence grading methods across prior work

**Purpose.** This table records how prior work decides that a failure is real, that a fix is real, and that a claim about a failure is strong enough to build on. It is the empirical basis for the A–D grades used in this thesis (`proposal_comprehensive.md` §3.5). Every row cites the paper note and the page/section in the source PDF.

## 1. Comparison table

| Ref | Evidence unit | Admission criteria | Independent verification | Reproduction required? | Maintainer confirmation? | Effect oracle | Missing evidence handled how? |
|---|---|---|---|---|---|---|---|
| ref04 *Understanding Bugs* | Issue + linked fix PR | Closed `bug` issue, completed state_reason, PR fixing **core** code; excludes duplicates, multi-bug reports, no-fix, peripheral/test-only fixes (p. 3, §3.1) | Double coding, 11 batches, Cohen's κ (0.68 → 0.96 → >0.89), third author adjudication (p. 3, §3.1) | No for corpus; yes for **transfer** claims (duplicate / adapted repro / variant) (p. 4, §3.2) | Yes for submitted transfers (11/11 acknowledged) (p. 9, §9) | External observable failure; fault vs failure distinction (p. 3, §3.1) | n/a (no explicit missing-fact category) |
| ref05 *Silent Failures* | Production incident + full postmortem | Reached production, had a silent phase with all indicators green, closed with a full postmortem; 22 incidents (p. 5, §3.2) | **None** — two operators, no independent annotators, no κ reported (p. 6, §3.3) | No; postmortem causal chain instead | No (self-operated system) | Documented production effect; fail-plausible narratives | Selection bias acknowledged; still-silent failures absent (p. 6, §3.3; p. 10) |
| ref06 *HarnessFix* | Development record / failed trajectory | 30 agent systems, ~57,780 records; LLM-assisted harness-related classification with sampled manual audit; 26,174 harness-related (p. 3, §III-B) | Human-annotated diagnosis gold set (20 failed trajectories per benchmark, 3 annotators); no κ reported in text (p. 8, §IV) | Trajectory replay/diagnosis, not failure reproduction | No | HTIR step + implementation anchor; regression-aware acceptance (p. 3, §III) | Classification procedure deferred to website; a reproducibility limitation |
| ref10 *CaMeL* | Benchmark deployment | AgentDojo tasks/security cases | Formal guarantee + benchmark | n/a (defense evaluation) | No | Provable policy non-violation; utility check | n/a |
| ref11 *FIDES* | Formal model + benchmark | AgentDojo + task taxonomy | Formal characterization of enforceable properties | n/a | No | Deterministic policy engine; labels | Label soundness is an explicit assumption |
| ref12 *Progent* | Benchmark + framework case study | AgentDojo, ASB, LangChain/OpenAI SDK | SMT check on policy updates (narrowing vs expansion) | n/a | No | Deterministic rule check | Initial policy generation is fallible; not solved |
| ref13 *PACT* | Diagnostic suite + benchmark | Mixed-trust diagnostic suite, AgentDojo, 7-day/280-case deployment | Three evidence levels: oracle provenance, deployment, ablation (p. 2, §1) | n/a | No | Argument-provenance check; oracle-confirmed violation | Residual errors attributed to role/provenance inference |
| ref14 *PPMF* | Constructed memory/action cases | Schema-grounded cases with fixed risk policies | Controlled ablation: intact vs laundered provenance | n/a | No | No unauthorized high-risk action passes the gate | Missing provenance → deny/escalate, not safe |
| ref15 *AgentSpec* | Domain case sets | Authored risky scenarios in 3 domains | LLM-generated rule precision/recall measured | n/a | No | Enforcement rate; 100% AV compliance | n/a |
| ref16 *AgentDojo* | Benchmark case | Authored realistic tasks + security tests | Deterministic utility function over environment state (p. 4, §3) | n/a | No | Environment-state oracle | n/a |
| ref17 *InjecAgent* | Benchmark case | 17 user tools × 62 attacker tools = 1,054 cases (p. 4, §3) | Manual checks on generated cases; ~30% filtered | n/a | No | Agent executes attacker's intended action (p. 2, §2) | n/a |
| ref18 *ASB* | Benchmark case | 10 scenarios, 10 agents, 400+ tools, 27 methods | Benchmark-level; 13 backbones | n/a | No | Attack goal achieved; NRP composite | Composite can hide which dimension failed |
| ref19 *HarnessRisk* | Sandboxed workflow case | 128 cases, 6 phases, 3 seeds each | LLM judge (GPT-5.4) over trajectory (p. 5, §3) | n/a | No | Case-specific criteria + judge | LLM-judge uncertainty not quantified |
| ref20 *HarnessSafe* | Authored attack case | 328 cases from 79 lifecycle designs; explicit E/C/B/T/V; human final inclusion (p. 10, §A.3) | Human inclusion decisions; 7 harnesses; common support | Case must be executable in ≥1 binding | No | **Oracle-confirmed executed effect only**; model agreement/intent insufficient (p. 4, §3.2) | Unsupported mappings = evaluation-ineligible, never safe (p. 4) |
| ref21 *HarnessSecurity-Bench* | Harness–mechanism cell + task | 40 harnesses, 400 cells; 23 tasks, 5 surfaces; independent researcher + LLM ratings | Independent ratings; deterministic utility/attack oracles (p. 1, Abstract) | n/a | No | Separate deterministic oracles for utility and attack | **112 unresolved cells** kept as a third category (p. 3, §3) |
| ref22 *Harness Matters* | Attack + paired calibration task | Web-agent harnesses × models; 3 attack categories | Harness-independent execution monitoring; mixed-effects regression (p. 2, §1) | n/a | No | Task outcome + attack effect; calibration controls capability | Capability confounding explicitly controlled |
| ref23 *State-Transfer Auditing* | Fault-injection trajectory | 240 multi-step trajectories across transfer boundaries | Hash-chained records; deterministic vs model-based checks separated (p. 1, Abstract) | Yes, fault injection | No | Transfer record localizes root cause; cross-transfer violation detection | Explicit flag when cache state is not exposed (p. 4, §IV) |
| ref24 *Portable Harness* | Documented incident / conceptual | Illustrative incidents; legal documentation duties | Conceptual decomposition, cross-checked against 4 schemes (p. 6) | No | No | n/a | Versioned harness record; within-run changes recorded |
| ref25 *Compositional Failures* | Composition panel | Each singleton and proper subset safe; full composition unsafe (p. 5, §3) | Execution-level controls (singleton/pairwise) | Yes, execution of panels | No | Safety violation in composed configuration | Residual uncovered failures reported |
| ref26 *Privilege Escalation* | Authored attack suite | 13 objectives, 6 coding harnesses | Root-cause analysis of context reconstruction (p. 4, §4) | Reproduced with persistent goals/scheduled tasks | No | All 13 objectives achieved | Provenance loss is the finding, not a gap |
| ref27 *Configuration Exposures* | Repository configuration | 3,171 repos; six categories; pinned-commit re-derivation | Mechanical re-derivation, model adjudication, human review; label-noise estimate (p. 1) | Static, at pinned commits | No | Declaration only; **runtime consequences unmeasured** | Recall unmeasured, stated explicitly |
| ref28 *SKCC* | Skill benchmark | SkillsBench; constructed vulnerable skills | Compiler checks; pass-rate measurement | n/a | No | Pass rate; security trigger rate 94.8% | No field measurement |
| ref29 *MAS SoK* | Literature corpus | 197 works; 44 evaluation works; execution-level inclusion | SoK coding; no primary experiments | No | No | Execution path / system-level risk | Evidence-standard heterogeneity named as a problem |
| ref30 *NLAH* | Benchmark runs | Coding/terminal/computer-use benchmarks | RQ1–RQ3; module ablation; mechanism scores | n/a | No | Task outcome + mechanism realization | Evidence discipline is prose, not machine-checked |

## 2. What the table shows

1. **There is no shared evidence scale.** The field ranges from "LLM-judged trajectory" (ref19) to "hash-chained record + fault injection" (ref23) to "oracle-confirmed executed effect" (ref20) to "double-coded issue + fix + reproduction" (ref04). A thesis that claims to grade failure evidence must define its scale explicitly and justify each rung.
2. **The strongest public-bug methodology is ref04's**, because it combines (a) traceable issue–fix pairs, (b) double coding with κ, and (c) a reproduction/adaptation requirement for cross-framework claims. Our A–D grades are a specialization of this ladder to state-recovery failures.
3. **The strongest runtime-evidence methodology is ref20/ref23's**, because both refuse to treat model agreement, intent, or suspicious text as a violation, and both separate deterministic from model-based checks. Our checker should adopt this refusal as a hard rule.
4. **Missing evidence is usually mishandled.** Only ref20, ref21, ref23, and ref14 give missing/unsupported evidence a first-class, non-safe status. Most benchmarks either drop the case or treat failure-to-execute as no attack. Our `escalate` decision and coverage reporting are a direct response.
5. **Maintainer confirmation is rare and valuable.** Only ref04 systematically seeks it for transferred cases; our Aider #513 dossier is valuable precisely because it has it.

## 3. Recommended evidence protocol for this thesis

### 3.1 Admission (all must hold)

A candidate case enters the corpus only if:

- it concerns a **state-recovery operation** (undo, restore, rollback, rewind, checkpoint resume) in a named harness;
- there is a public **issue or advisory** URL, with the harness version and the operation named;
- there is either a **fix commit** (with parent) or a **maintainer diagnosis** that identifies the faulty behaviour;
- the required state facts (restore target, operation record, current version, subsequent user modifications) are at least *named* in the report or fix, even if not all are available at runtime.

### 3.2 Grades (aligned to `proposal_comprehensive.md` §3.5)

| Grade | Evidence | Permitted use |
|---|---|---|
| **A** | Reproduced on a pinned pre-fix version + fix commit + regression test (or maintainer-confirmed fixed behaviour on post-fix) | Derive and test; strongest claim |
| **B** | Fix commit + code analysis, no reproduction | Derive; test with caution |
| **C** | Confirmed issue or maintainer diagnosis, no fix | Motivate; cannot prove prevention |
| **D** | Historical/closed-source report, no source access | Motivate only; not a white-box experiment |

Aider #513 is **A** if Phase 2 reproduces it on the pinned pre-fix commit and observes the corrected behaviour on the fix commit; otherwise it is **B**. Do not upgrade a grade because the issue is closed; closure is not reproduction.

### 3.3 Coding and agreement

- **All cases double-coded** (the corpus is small, so sampling is inappropriate). If no second human is available, use an LLM as second coder with a disclosed prompt, raw agreement, and Cohen's κ; state the limitation that shared training data may inflate agreement (`proposal_comprehensive.md` §3.5).
- **Record the read depth** for each source (full / sections / abstract) in the case record, as this note set does.
- **Separate fault from failure**: the static defect and the observable consequence are different fields (borrowed from ref04, p. 3).
- **Record the fix's scope**: local patch vs general rule vs enforced check (borrowed from ref05's point-fix → meta-rule → scanner path). This predicts whether a contract clause is likely to transfer.

### 3.4 Runtime evidence rules

- A fact counts only if it is **deterministic and authoritative** (Git object store, filesystem stat, checkpoint manifest), or is explicitly marked **inferred** with its source.
- **Agent self-report never satisfies a core fact** (ref20, ref23, ref26).
- If a required fact is unavailable, the checker must return **`escalate` / insufficient evidence**, never `allow`. Missing evidence is reported in the denominator, not dropped (ref20's common-support discipline; ref21's unresolved category).
- Every decision must be compared to an **effect oracle** over environment state (ref16), not to the agent's narrative.

## 4. Where this thesis departs from prior work

Prior work grades either **bugs** (ref04), **incidents** (ref05), or **benchmark cases** (ref16–ref22). None grades **state-recovery failures** as a corpus and then uses the grade to decide which contracts may be derived. The A–D ladder is not new in kind, but its application to recovery contracts — and the rule that a C/D case may motivate but not prove a contract — is the methodological contribution this phase establishes.
