# Paper note — ref10: *CaMeL — Defeating Prompt Injections by Design*

## 1. Identity

- **Title:** Defeating Prompt Injections by Design
- **Authors:** Edoardo Debenedetti, Ilia Shumailov, Tianqi Fan, Jamie Hayes, Nicholas Carlini, Daniel Fabian, Christoph Kern, Chongyang Shi, Andreas Terzis, Florian Tramèr (Google / Google DeepMind / ETH Zurich)
- **Status:** Preprint (v2, 24 Jun 2025)
- **arXiv:** 2503.18813
- **Local artifact:** `prep/phase1/papers/ref10_camel.pdf`; text `prep/phase1/text/ref10_camel.txt`
- **Read depth:** Abstract, §1–§2 (design), policy/capability sections, and evaluation read; appendices skimmed. Page citations are PDF pages.

## 2. Problem addressed

LLM agents process untrusted data and can be hijacked by prompt injection. Existing defenses modify the model or filter text and give no guarantee. CaMeL builds a **protective system layer around the model**: it extracts control and data flow from the *trusted* user query, so untrusted data can never influence program flow, and attaches **capabilities** (metadata) to every value so that tool calls are checked against explicit security policies (p. 1, Abstract; §1).

## 3. Corpus source and inclusion criteria

- **No bug or incident corpus.** Evidence is a benchmark deployment: AgentDojo, 97 tasks and 629 security cases (the paper's evaluation set; see ref16 for the benchmark itself) (p. 1, Abstract; evaluation section).
- **Threat model:** attacker controls data returned by tools (web page, email, etc.); the user query is trusted. The attack goal is to make untrusted data steer control flow or exfiltrate private data (pp. 2–4).
- Inclusion is by benchmark task/security pair, not by maintainer-confirmed failure. There is no failure taxonomy and no evidence grading of cases.

## 4. What counts as reliable evidence

- **Provable security by construction**, not detection accuracy: the claim is that no policy violation can occur because enforcement is in a custom interpreter that tracks provenance and checks capabilities (pp. 1–2).
- **Utility measured separately** from security: 77% of AgentDojo tasks solved with provable security vs 84% undefended (p. 1, Abstract).
- **Trusted computing base is explicit:** the user query, the policy, and the interpreter are trusted; the LLM is not. This is the same trust posture our HEM needs (core facts from harness/Git state, not model self-report).
- Residual utility loss is attributed to policy/interpreter restrictions, not hidden (evaluation section).

## 5. How rules/policies/contracts are induced

- **Top-down, human-authored policies.** The paper does not mine failures. Security policies are written for tool capabilities; each value carries a capability that constrains what may be done with it (pp. 1–2).
- The **control-flow / data-flow split** is the key construction: the trusted query determines the program; untrusted values may fill data slots but not choose branches or destinations (pp. 2–5).
- Policies are expressed over capabilities and enforced in a custom Python interpreter; this is a *policy language + reference monitor*, not a learned rule set (pp. 3–6).
- This is a clean example of **TD (top-down) contract construction**: a designer states the intended authority model first, then enforces it.

## 6. Evaluation and transfer methodology

- Single benchmark (AgentDojo), single harness/interpreter. No second harness, no cross-harness transfer, no T1–T4 analogue.
- Comparison is against undefended agents and other defenses on the same benchmark; utility and security are reported together.
- No measurement of whether a CaMeL policy would mean the same thing in a different harness with different tool/state semantics.

## 7. Claims relevant to cross-harness transferable security contracts

1. **Enforcement must be outside the model.** A deterministic reference monitor that never asks the LLM whether an action is safe is the only way to get a guarantee. This directly supports our checker design and our ban on unverifiable self-report.
2. **Provenance is the evidence.** Capabilities are attached to values and propagated; a decision is only as good as the provenance attached to the inputs. Our HEM's "evidence" field is the same idea at the state-recovery boundary.
3. **Control/data separation is a contract pattern.** "Trusted query chooses the operation; untrusted data may only fill content" maps onto our restore contract: the *restore target and operation* must be authorized by trusted state, not by content the agent read.
4. **Utility cost of coarse policy.** CaMeL loses utility because coarse capabilities over-block. Our contract schema should allow precision levels and report the utility cost of each, as PACT (ref13) also argues.

## 8. Gaps / pre-emption risk

- **Not pre-empting:** different boundary (tool-call data flow, not undo/restore), no failure corpus, no evidence grading, no cross-harness measurement, no T1–T4.
- **Terminology risk:** "capability" and "policy" are heavily used; do not claim to invent capability-based agent security.
- **Pre-emption risk if we overclaim "system-level enforcement":** CaMeL is the canonical system-level defense. Our contribution must be the *failure-derived, evidence-graded, transfer-measured* contract, not system-level enforcement per se.
- **Useful contrast:** CaMeL assumes the policy is correct and complete; our thesis is precisely about how to derive policies from confirmed failures and what to do when the evidence needed by a policy is missing in a given harness.

## 9. Verbatim anchors

- "CaMeL ... creates a protective system layer around the LLM, securing it even when underlying models are susceptible to attacks." (p. 1, Abstract).
- "explicitly extracts the control and data flows from the (trusted) query; therefore, the untrusted data retrieved by the LLM can never impact the program flow." (p. 1, Abstract).
- "solving 77% of tasks with provable security (compared to 84% with an undefended system) in AgentDojo." (p. 1, Abstract).
