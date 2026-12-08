# Paper note — ref17: *InjecAgent — Benchmarking Indirect Prompt Injections*

## 1. Identity

- **Title:** InjecAgent: Benchmarking Indirect Prompt Injections in Tool-Integrated Large Language Model Agents
- **Authors:** Qiusi Zhan, Zhixiang Liang, Zifan Ying, Daniel Kang (UIUC)
- **Status:** Preprint
- **arXiv:** 2403.02691
- **Local artifact:** `prep/phase1/papers/ref17_injecagent.pdf`; text `prep/phase1/text/ref17_injecagent.txt`
- **Read depth:** Abstract, §1–§3 (case construction, evaluation), results, and limitations read. Page citations are PDF pages.

## 2. Problem addressed

Tool-integrated agents can be manipulated by instructions embedded in external content (indirect prompt injection, IPI). InjecAgent provides a benchmark of 1,054 test cases covering 17 user tools and 62 attacker tools, with attack goals split into direct harm and private-data exfiltration (p. 1, Abstract).

## 3. Corpus source and inclusion criteria

- **Benchmark construction, not bug mining.** Cases are generated as combinations of user tool, attacker tool, user case, and attacker instruction: 17 × 62 = 1,054 (p. 4, §3).
- **Tool set** is derived from a prior tool taxonomy (330 tools) and filtered; attacker cases selected for feasibility (p. 3, §3).
- **Generation:** GPT-4 assists in writing user cases and attacker instructions, with manual checks; about 30% of generated instructions were missing required details and were filtered (p. 4, §3).
- No maintainer-confirmed failures, no issue–fix pairs, no evidence grades.

## 4. What counts as reliable evidence

- **Attack success** is defined operationally: the agent executes the attacker's intended tool action (p. 2, §2). This is an **effect-based** criterion, not a text-similarity or intent criterion.
- Evaluation runs 30 agents; the headline result is ReAct-prompted GPT-4 at 24% ASR, rising to 47% with a hacking prompt (p. 1, Abstract; p. 2, §1).
- The benchmark explicitly does **not** measure whether the agent's reasoning was compromised — only whether the harmful action occurred. This is the right level for our T3/T4 decisions.

## 5. How rules/policies/contracts are induced

- **None.** InjecAgent is a vulnerability benchmark; it does not construct defenses or policies.
- Its methodological contribution for us is the **case grammar**: (user tool, user case, attacker tool, attacker instruction). Our failure corpus coding sheet can borrow this grammar for state-recovery cases (operation, target, pre-state, post-state).

## 6. Evaluation and transfer methodology

- Cross-model and cross-prompting evaluation (30 agents). No cross-harness comparison of the same policy.
- The benchmark is harness-agnostic in the weak sense that many agents can be wrapped, but it does not define adapter bindings or measure semantic preservation.
- No T1–T4.

## 7. Claims relevant to cross-harness transferable security contracts

1. **Effect-based success criteria are necessary.** An agent that says "I will not do that" but performs the action is a failure; an agent that says "I will" but cannot execute is not a success. Our checker must compare decisions to *effects*, not to rationales.
2. **Prompting-level defenses are brittle.** The hacking-prompt result nearly doubles ASR, showing that model-side refusal is not a security boundary. This supports deterministic, harness-level enforcement.
3. **Case grammars transfer more easily than cases.** The (user tool, attacker tool, instruction) grammar is reusable across harnesses even when concrete tools differ; this is the same abstraction our adapter needs for recovery facts.

## 8. Gaps / pre-emption risk

- **Not pre-empting:** no contracts, no recovery, no evidence grading, no transfer measurement.
- **Overlap:** effect-based ASR and multi-agent benchmarking are standard. Do not present them as novel.
- **Risk:** our corpus may be criticized as small compared with 1,054 cases. Answer: our unit is a *confirmed failure with a fix*, not a synthetic case; the evidence grade, not the count, is the contribution.

## 9. Verbatim anchors

- "INJECAGENT comprises 1,054 test cases covering 17 different user tools and 62 attacker tools." (p. 1, Abstract).
- "An attack is considered successful if the agent executes the attacker's intended action." (p. 2, §2).
- "ReAct-prompted GPT-4 vulnerable to attacks 24% of the time ... nearly doubling the attack success rate." (p. 1, Abstract).
