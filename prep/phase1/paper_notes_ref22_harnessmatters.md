# Paper note — ref22: *Harness Matters — Security Resilience in Web Agents*

## 1. Identity

- **Title:** Harness Matters: Measuring and Dissecting Security Resilience in Web Agents
- **Authors:** Xinyi Wu, Jiagui Chen, JiaYi Dong, Geng Hong, Xudong Pan, Jiarun Dai, Mingxuan Liu, Min Yang (Fudan / Shanghai Innovation Institute / Zhongguancun Lab)
- **Status:** Preprint
- **arXiv:** 2611.11971
- **Local artifact:** `prep/phase1/papers/ref22_harnessmatters.pdf`; text `prep/phase1/text/ref22_harnessmatters.txt`
- **Read depth:** Abstract, §1–§4 (harness abstraction, benchmark, calibration, monitoring), results, and limitations read. Page citations are PDF pages.

## 2. Problem addressed

Web agents depend on execution harnesses that interpret goals, perceive pages, plan, and ground actions into browser operations. Prior work recognizes that security depends on more than the model, but does not quantitatively measure how **harness design** shapes security. The paper characterizes web-agent harnesses as a four-stage workflow and builds WEBTRAP FARM to evaluate them (p. 1, Abstract; §1).

## 3. Corpus source and inclusion criteria

- **Benchmark/evaluation framework, not a bug corpus.** Three attack categories: malicious user prompts, malicious prompt injection, and deceptive web design (p. 1, Abstract; §1).
- The framework is populated with tasks across open-source harnesses and commercial web agents, each instantiated with multiple backend models (p. 2, §1).
- **Paired usability calibration tasks** are constructed for each attack task to separate genuine defense from task incapability (p. 1, Abstract; p. 4, §3.1.2).
- No issue–fix pairs, no maintainer confirmation.

## 4. What counts as reliable evidence

- **Calibration is the key methodological contribution.** Without a paired benign task, a harness that cannot complete the task looks "secure" because the attack also fails. This is a false-safety failure mode our T3/T4 evaluation must control for.
- **Execution monitoring independent of the harness** measures task outcomes and attack effects from outside the agent (p. 4, §3.1.3), which is the right evidence posture for cross-harness comparison.
- **Mixed-effects logistic regression** shows harness, backend model, and execution configuration all significantly affect security outcomes (p < 10⁻⁴⁵) (p. 2, §1).
- Harness-intrinsic unsafe behaviours occur even without explicit attack content (p. 1, Abstract) — evidence that "no attack" does not mean "safe".

## 5. How rules/policies/contracts are induced

- **None.** The paper measures and localizes defensive behaviour across workflow stages; it does not construct a contract language.
- Its **four-stage harness abstraction** (goal interpretation, webpage perception, reasoning/planning, action execution) is a construction we can borrow for adapter stage labels.
- It identifies "more secure design mechanisms" (RQ3) as actionable guidance, but not as formal rules.

## 6. Evaluation and transfer methodology

- **Cross-harness and cross-model**: the same attack/calibration task set is run across representative harnesses and backends, with harness-independent monitoring.
- This is genuine multi-harness measurement, but of **attack outcomes**, not of a policy's semantic or decision transfer.
- No adapter bindings, no common-support accounting, no T1–T4.

## 7. Claims relevant to cross-harness transferable security contracts

1. **Capability confounding is a first-order threat.** A harness can appear secure because it is incompetent. Our transfer measurement must include benign controls and report utility alongside block decisions.
2. **Harness and model jointly determine security.** A cross-harness contract cannot assume the model is the only variable; the adapter must record model/harness configuration as evidence.
3. **Harness-intrinsic failures exist.** Some unsafe behaviour needs no attacker. Recovery contracts should therefore include invariants that hold even when no adversarial input is present (e.g., undo must not delete unrelated user work).
4. **Stage localization is useful but not enforcement.** Knowing where defence emerges does not tell you what evidence was required or whether the decision transfers.

## 8. Gaps / pre-emption risk

- **Not pre-empting:** no contracts, no evidence grading, no state recovery, no decision equivalence.
- **Overlap:** "harness as security boundary" and cross-harness measurement are established. Our claim must be about *contract transfer*, not about harness importance.
- **Pre-emption risk if we claim "cross-harness security measurement":** ref22, ref19, ref21, and ref20 all do variants. Cite them as the measurement landscape and position our T1–T4 as a different object (policy meaning and decisions, not attack success).

## 9. Verbatim anchors

- "we use paired usability calibration tasks to separate genuine defensive behavior from capability limitations." (p. 1, Abstract).
- "both harness and backend model significantly affect security outcomes." (p. 1, Abstract).
- "some unsafe behaviors occurring even without explicit attack content, revealing harness-intrinsic security failures." (p. 1, Abstract).
