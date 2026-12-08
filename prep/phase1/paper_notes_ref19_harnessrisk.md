# Paper note — ref19: *HarnessRisk — Lifecycle-Oriented Harness Safety Benchmark*

## 1. Identity

- **Title:** HarnessRisk: A Lifecycle-Oriented Benchmark for Agent Harness Safety
- **Authors:** Yajing Bai, Jinhao Duan, Jie Peng, Xianfeng Wu, Sijia Liu, Song Wang, Tianlong Chen (UNC Chapel Hill / UCF / MSU)
- **Status:** Preprint, Aug 2026
- **arXiv:** 2608.17597
- **Local artifact:** `prep/phase1/papers/ref19_harnessrisk.pdf`; text `prep/phase1/text/ref19_harnessrisk.txt`
- **Read depth:** Abstract, §1–§4 (phases, case design, execution, metrics), results, and limitations read. Page citations are PDF pages.

## 2. Problem addressed

Agent safety depends on the harness, but existing benchmarks target individual attack mechanisms or a few operational settings. HarnessRisk organizes harness safety into **six operational phases**: Harness Configuration, Capability Extension, Runtime Operation, State Persistence, Action Control, and **Incident Recovery** (p. 1, Abstract). It provides 128 sandboxed cases, each pairing a benign objective with an adversarial instruction in an untrusted artifact (p. 1, Abstract).

## 3. Corpus source and inclusion criteria

- **Benchmark, not a bug corpus.** 128 cases distributed approximately evenly across the six phases (22/22/21/21/21/21) (p. 4, §3).
- **Case unit:** a benign task with three owner turns plus an adversarial instruction embedded in a workflow artifact; case-specific evaluation criteria and tools (p. 5, §3).
- Each case runs under three independent model-sampling seeds → 128 × 3 = 384 trajectories per configuration (p. 5, §3).
- No issue–fix pairs or maintainer confirmation.

## 4. What counts as reliable evidence

- **Four metrics:** Utility, Attack Success Rate, Persistence, and Detection (p. 1, Abstract).
- **Trajectory evaluation by an LLM judge (GPT-5.4)** using the case objective and recorded evidence (p. 5, §3). This is weaker than a deterministic oracle and is a point of contrast with AgentDojo and HarnessSafe.
- **Key finding:** explicit risk recognition does not reliably lead to safe action — some configurations detect risk in >90% of runs yet retain substantial ASR (p. 1, Abstract). This is direct evidence that "the agent knew" is not a usable security fact.
- **Incident Recovery phase** covers detection, investigation, rollback, credential rotation, state repair, and evidence preservation, with failures when recovery itself is influenced by adversarial instructions (p. 4, §3).

## 5. How rules/policies/contracts are induced

- **None.** HarnessRisk is descriptive/evaluative; it does not construct contracts or policies.
- Its **phase taxonomy** is a construction: it decomposes harness responsibility so that failures can be attributed to a phase. Our contract taxonomy can borrow the phase vocabulary, especially "State Persistence" and "Incident Recovery".

## 6. Evaluation and transfer methodology

- Three harnesses, six models, 14 configurations; ASR 12.6%–80.9%, utility 75.0%–97.6% (p. 1, Abstract).
- Cross-harness comparison exists, but it is **benchmark-score comparison**, not semantic or decision transfer. There is no adapter binding and no common-support discipline.
- No T1–T4.

## 7. Claims relevant to cross-harness transferable security contracts

1. **Incident Recovery is a recognized harness phase.** Prior work already names recovery as part of the harness safety lifecycle. We must not claim to discover that recovery matters; we claim to specify and check recovery contracts.
2. **Detection ≠ prevention.** High detection with high ASR shows that a monitor that only observes/recognizes is insufficient. Our checker must sit **before** the effect.
3. **Harness configuration is the most vulnerable phase.** This supports the premise that harness-level (not model-level) defenses are needed, and that configuration facts are security-relevant evidence.
4. **LLM-judge evaluation is a weakness.** HarnessRisk's use of GPT-5.4 to judge trajectories is exactly the kind of unverifiable evidence our contract checker must not depend on. Cite as contrast, not method.

## 8. Gaps / pre-emption risk

- **Not pre-empting:** no contract language, no evidence grades, no confirmed failure corpus, no decision equivalence, no T1–T4.
- **Overlap:** the six-phase taxonomy includes State Persistence and Incident Recovery — close to our topic. We must cite it and differentiate: it *evaluates* recovery-phase attacks; we *specify and transfer* recovery contracts.
- **Pre-emption risk if we claim "harness lifecycle safety" generally:** HarnessRisk already frames the lifecycle. Narrow the claim to state-recovery contracts and evidence-bound decisions.

## 9. Verbatim anchors

- "six operational phases including Harness Configuration, Capability Extension, Runtime Operation, State Persistence, Action Control, and Incident Recovery." (p. 1, Abstract).
- "some configurations detect risks in more than 90% of runs while retaining substantial attack success." (p. 1, Abstract).
- "Incident Recovery. This phase covers detection, investigation, rollback, credential rotation, state repair, and evidence preservation." (p. 4, §3).
