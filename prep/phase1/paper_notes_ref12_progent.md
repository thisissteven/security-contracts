# Paper note — ref12: *Progent — Securing AI Agents with Privilege Control*

## 1. Identity

- **Title:** Progent: Securing AI Agents with Privilege Control
- **Authors:** Tianneng Shi, Jingxuan He, Zhun Wang, Hongwei Li, Linyu Wu, Wenbo Guo, Dawn Song (UC Berkeley / UCSB / NUS)
- **Status:** Preprint
- **arXiv:** 2504.11703
- **Local artifact:** `prep/phase1/papers/ref12_progent.pdf`; text `prep/phase1/text/ref12_progent.txt`
- **Read depth:** Abstract, §1–§3 (policy language, update mechanism), evaluation on AgentDojo/ASB and real frameworks, and limitations read. Page citations are PDF pages.

## 2. Problem addressed

Agents need different privileges per task and per execution state, but security must be deterministic while agent behaviour is probabilistic. Progent represents privilege as **symbolic rules over tool names and arguments**, checks every tool call against the policy, and lets an LLM **generate and update** the policy — with an SMT solver deciding whether an update is a narrowing (auto-applied) or an expansion (requires approval), giving **monotonic confinement** (p. 1, Abstract).

## 3. Corpus source and inclusion criteria

- **No failure corpus.** Evaluation uses AgentDojo and Agent Security Bench (ASB) plus case studies in LangChain and the OpenAI Agents SDK (p. 1, Abstract).
- **Threat model:** indirect prompt injection can induce unauthorized tool calls; the policy is the defense (pp. 1–2).
- Cases are benchmark attacks, not confirmed production bugs.

## 4. What counts as reliable evidence

- **Deterministic enforcement**: every tool call is checked against a symbolic policy by a deterministic procedure (p. 1, Abstract).
- **SMT-checked policy updates**: the solver proves that an update is a subset (narrowing) or not (expansion). This is a *proof obligation on policy change*, not a confidence score (pp. 1–3).
- **Utility measured on benchmarks** alongside attack success; the paper reports both, rather than claiming security alone.
- Trust assumption: the initial policy generation is LLM-based and therefore fallible; the SMT check only constrains *updates*, not the initial policy's correctness. This is a residual evidence gap the paper acknowledges.

## 5. How rules/policies/contracts are induced

- **Initial policy:** LLM generates symbolic rules from the user's task (top-down, per task).
- **Updates:** LLM proposes; SMT decides narrowing vs expansion. Narrowing is applied automatically; expansion requires explicit approval. This yields a **monotone** privilege lifecycle.
- Rules are over tool names and arguments — a flat, invocation-level language (unlike PACT's argument roles). It cannot express state-recovery facts such as "the file was modified after the commit being undone".
- This is the clearest prior example of **policy construction with a machine-checked change discipline**, which we can borrow for contract versioning: a contract edit that weakens a requirement should be treated as an expansion and require review.

## 6. Evaluation and transfer methodology

- AgentDojo and ASB: attack success rate down, utility maintained (p. 1, Abstract; evaluation section).
- **Framework case studies** in LangChain and OpenAI Agents SDK demonstrate integration, but they are not a controlled cross-harness comparison: no shared case set, no decision-equivalence measurement, no transfer metric.
- No T1–T4 analogue.

## 7. Claims relevant to cross-harness transferable security contracts

1. **Monotonic confinement is a reusable safety invariant.** Any runtime policy update that expands authority must be gated. Our contract schema's `version`/`scope`/`assumptions` metadata should support a similar "does this edit weaken the contract?" check.
2. **Policy generation and policy checking must be separated.** LLM-generated policies are acceptable only because a deterministic checker enforces them. This is the same division our thesis relies on.
3. **Invocation-level policies are too coarse for state operations.** Progent's rules cannot say "block undo if path P has post-commit user edits"; this gap is exactly our contract's reason to exist.
4. **Silent privilege escalation** is named as the failure to prevent. State recovery has an analogous silent **authority** escalation: undoing a commit can silently discard user work that was never authorized for deletion.

## 8. Gaps / pre-emption risk

- **Not pre-empting:** no state-recovery boundary, no bug corpus, no evidence grading, no T1–T4.
- **Overlap:** deterministic policy enforcement, LLM-assisted policy construction, and cross-framework *integration* are established. We must distinguish integration from **transfer measurement**.
- **Pre-emption risk if we claim "LLM-generated policies with verification":** Progent already does SMT-verified updates. Our novelty must be the failure-derived evidence requirements and the transfer levels.
- **Useful for Phase 3:** borrow the narrowing/expansion vocabulary for `decision` and for contract-diff validation.

## 9. Verbatim anchors

- "Progent represents privilege as a security policy consisting of symbolic rules over tool names and arguments." (p. 1, Abstract).
- "Each proposed update is determined by an SMT solver to be either a narrowing (applied automatically) or an expansion (requiring explicit approval), ensuring that the agent's effective action space can only shrink without approval (monotonic confinement)." (p. 1, Abstract).
- "This deterministic update mechanism preserves utility and prevents silent privilege escalation, even when adversarial inputs are present." (p. 1, Abstract).
