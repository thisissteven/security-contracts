# Paper note — ref18: *ASB — Agent Security Bench*

## 1. Identity

- **Title:** Agent Security Bench (ASB): Formalizing and Benchmarking Attacks and Defenses in LLM-based Agents
- **Authors:** Hanrong Zhang, Jingyuan Huang, Kai Mei, Yifei Yao, Zhenting Wang, Chenlu Zhan, Hongwei Wang, Yongfeng Zhang (Zhejiang / Rutgers)
- **Venue:** ICLR 2025
- **arXiv:** 2410.02644
- **Local artifact:** `prep/phase1/papers/ref18_asb.pdf`; text `prep/phase1/text/ref18_asb.txt`
- **Read depth:** Abstract, §1–§4 (scenarios, attack/defense taxonomy, metrics), results, and limitations read. Page citations are PDF pages.

## 2. Problem addressed

Existing agent-security evaluations cover a single attack type or a few scenarios. ASB formalizes and benchmarks attacks and defenses across 10 scenarios, 10 agents, 400+ tools, 27 attack/defense methods, and 7 metrics, including memory poisoning and a Plan-of-Thought backdoor (p. 1, Abstract; §1).

## 3. Corpus source and inclusion criteria

- **Benchmark, not a bug corpus.** Scenarios (e-commerce, autonomous driving, finance, etc.) and agents are authored; attacks and defenses are drawn from the literature or newly proposed (p. 1, Abstract).
- 27 attack/defense methods; 13 LLM backbones (p. 1, Abstract).
- No issue–fix pairs, no maintainer confirmation, no evidence grades.

## 4. What counts as reliable evidence

- **Multiple metrics**, including ASR, utility, false positive/negative rates for defenses, and **Net Resilient Performance (NRP)**, a combined utility-security metric (p. 2, §1; p. 8, Table 4).
- Attack success is defined by whether the attack's goal is achieved in the environment; the paper reports the highest average ASR as 84.30% (p. 1, Abstract).
- **Memory poisoning** is included as an attack class, which makes ASB relevant to persistent-state threats (p. 1, Abstract).
- Evidence standard is benchmark-level, not confirmed-failure-level.

## 5. How rules/policies/contracts are induced

- **None for policies.** ASB evaluates defenses as black-box components; it does not derive a contract language or induce rules from failures.
- The attack/defense taxonomy is a **threat-model construction**: it enumerates where in the agent lifecycle an attack can enter (system prompt, user prompt, tool use, memory retrieval) (p. 1, Abstract; §3).
- NRP is a **metric construction**: it combines utility and security into one number. Useful as a caution — a single composite can hide which dimension failed.

## 6. Evaluation and transfer methodology

- 10 scenarios × 10 agents × 13 backbones; cross-scenario and cross-model, not cross-harness.
- Defenses are evaluated by ASR reduction and utility cost; no decision-equivalence or semantic-transfer measurement.
- No T1–T4.

## 7. Claims relevant to cross-harness transferable security contracts

1. **Lifecycle-stage coverage matters.** ASB shows attacks enter at multiple stages, including memory retrieval. State recovery is another lifecycle stage that existing benchmarks do not cover.
2. **Composite metrics can obscure evidence gaps.** NRP's single number would hide "blocked because the harness could not produce the required fact" — exactly what our `escalate` and coverage reporting must expose.
3. **Defense evaluation must include utility.** Same lesson as AgentDojo; our T3/T4 needs benign controls.
4. **Memory poisoning is adjacent to recovery poisoning.** A poisoned checkpoint or a forged "last aider commit" record is a recovery-specific variant ASB does not test.

## 8. Gaps / pre-emption risk

- **Not pre-empting:** no contract language, no evidence requirements, no recovery operation, no cross-harness transfer.
- **Overlap:** lifecycle threat taxonomy and multi-metric evaluation are established. Cite, do not claim.
- **Risk:** ASB's 84.3% ASR may be cited to argue agents are hopeless; our thesis is about *specific recovery contracts*, not general agent security. Keep the scope narrow.

## 9. Verbatim anchors

- "10 scenarios ... 10 agents ... over 400 tools, 27 different types of attack/defense methods, and 7 evaluation metrics." (p. 1, Abstract).
- "the highest average attack success rate of 84.30%." (p. 1, Abstract).
- "We also introduce a new metric to evaluate the agents' capability to balance utility and security." (p. 1, Abstract).
