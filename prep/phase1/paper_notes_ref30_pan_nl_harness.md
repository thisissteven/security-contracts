# Paper note — ref30: *Natural-Language Agent Harnesses (NLAH + IHR)*

## 1. Identity

- **Title:** Natural-Language Agent Harnesses
- **Authors:** Linyue Pan, Lexiao Zou, Shuo Guo, Jingchen Ni, Hai-Tao Zheng (Tsinghua SIGS / HIT Shenzhen)
- **Status:** Preprint (v2, 18 May 2026)
- **arXiv:** 2603.25723
- **Local artifact:** `prep/phase1/papers/ref30_pan_nl_harness.pdf`; text `prep/phase1/text/ref30_pan_nl_harness.txt`
- **Read depth:** Full main paper (pp. 1–10) read, including the four-layer architecture, NLAH writing principles, RQ1–RQ3, results, and limitations; appendices skimmed. Page citations are PDF pages.

## 2. Problem addressed

Agent performance is shaped by the harness, but harness logic is buried in tightly coupled controller code, making it hard to inspect, compare, transfer, and ablate. The paper asks whether a harness pattern can be represented as an **executable natural-language object** — a Natural-Language Agent Harness (NLAH) — executed by a shared **Intelligent Harness Runtime (IHR)** (p. 1, Abstract; §1).

## 3. Corpus source and inclusion criteria

- **No failure corpus.** Evaluation is three benchmark families: coding, terminal-use, and computer-use (p. 1, Abstract; §4).
- Harness realizations are compared: native code harness, prompted NLAH, and IHR-executed NLAH (p. 5, §4.2).
- No issue–fix pairs, no maintainer confirmation, no evidence grades.

## 4. What counts as reliable evidence

- **Task outcomes** comparable to code and prompted realizations (RQ1) (p. 1, Abstract; p. 6, Table 1).
- **Mechanism realization** (RQ2): pattern-preservation, prompt-contract, tool-surface, workflow-preservation, stage-coverage, and ordered-workflow scores; NLAH runs keep nontrivial scores, strongest in contracts, tools, and recovery (p. 7, §5).
- **Static conciseness**: the readable policy is much smaller than the native harness materials (p. 6, Table 2).
- **Module ablation** (RQ3): explicit modules can be removed/changed under a shared runtime (p. 8, Table 5).
- Evidence is benchmark-level, not confirmed-failure-level. No κ, no maintainer confirmation.

## 5. How rules/policies/contracts are induced

- **Four layers**: base agent (LLM loop + terminal), runtime policy (fixed instructions that make the agent IHR), NLAH (per-harness natural-language policy), and scripts/adapters (deterministic operations) (p. 3, §3.1).
- **Writing principles** include: state the task contract first; separate stages from mechanisms; make state and evidence explicit; write module boundaries so they can be ablated; prefer simple, enforceable language (pp. 4–5, §3.2).
- The NLAH specifies "stages, roles, state rules, verification rules, recovery rules, and stopping conditions" (p. 3, §3.1). This is a **task-completion policy**, not a security contract with pre/postconditions and evidence requirements.
- The paper explicitly keeps deterministic code "where precision matters" (tests, parsers, sandboxing, validators) and uses natural language for policy (p. 4, §3.1). Our thesis makes the same division, but for security decisions.

## 6. Evaluation and transfer methodology

- Three benchmark families; RQ1 compares realization media, RQ2 audits mechanism realization, RQ3 ablates modules.
- **Transfer here means executing the same NLAH under a shared runtime**, not porting a policy to a different harness with different state semantics. There is no adapter binding, no fact-availability measurement, no T1–T4.
- The runtime is deliberately shared, which controls for harness differences rather than measuring them.

## 7. Claims relevant to cross-harness transferable security contracts

1. **Harness policy can be made explicit and readable.** This supports our premise that a harness-independent contract is a meaningful object, not just code.
2. **Evidence discipline is already part of harness policy.** NLAHs tell agents what evidence must be preserved before answering. Our contract makes evidence a *machine-checkable requirement* with trust levels, rather than prose guidance.
3. **The natural-language/code boundary is real.** NLAH authors keep exact operations in code. Our checker is deterministic code; the contract is the declarative policy. Cite this as the design rationale.
4. **Module boundaries enable ablation.** Our T1–T4 design can be seen as ablating the adapter: remove a fact, see which transfer level drops.

## 8. Gaps / pre-emption risk

**Pre-emption risk: MEDIUM on terminology, LOW on the thesis combination.**

- **Already done:** explicit harness policy, shared runtime, contract-first authoring, evidence discipline in prose, module ablation, cross-benchmark evaluation.
- **Not done:** security contracts with **preconditions/invariants/decisions**; **evidence requirements with trust levels**; a **confirmed failure corpus with grades**; **adapter bindings** to heterogeneous harness state; **T1–T4 decision transfer**; **escalation on missing evidence**.
- **Required adjustment:** cite NLAH as the closest work on explicit harness policy. Do not claim to invent "harness policy as an explicit object." Claim the *evidence-bound security contract and its transfer measurement*.
- **Schema test:** if our contract schema cannot express an NLAH-style task contract (stages, roles, stopping conditions), that is fine — but we should say why security contracts are a different object. If our adapter schema cannot express "state stored in a file, reopened by a later agent", it is too narrow.

## 9. Verbatim anchors

- "We introduce Natural-Language Agent Harnesses (NLAHs), editable documents that describe run-level harness policy, and Intelligent Harness Runtime (IHR), a shared runtime." (p. 1, Abstract).
- "the NLAH ... describes the stages, roles, state rules, verification rules, recovery rules, and stopping conditions of a task run." (p. 3, §3.1).
- "Natural language is used for policy ... We keep deterministic code where precision matters." (p. 4, §3.1).
- "NLAH runs keep nontrivial prompt-contract, tool-surface, workflow-preservation, stage-coverage, and ordered-workflow scores." (p. 7, §5).
