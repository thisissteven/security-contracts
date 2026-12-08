# Paper note — ref11: *FIDES — Securing AI Agents with Information-Flow Control*

## 1. Identity

- **Title:** Securing AI Agents with Information-Flow Control
- **Authors:** Manuel Costa, Boris Köpf, Aashish Kolluri, Andrew Paverd, Mark Russinovich, Ahmed Salem, Shruti Tople, Lukas Wutschitz, Santiago Zanella-Béguelin (Microsoft)
- **Status:** Preprint (v2, 3 Sep 2025)
- **arXiv:** 2505.23643
- **Local artifact:** `prep/phase1/papers/ref11_fides.pdf`; text `prep/phase1/text/ref11_fides.txt`
- **Read depth:** Abstract, §1–§3 (formal model, labels, policy engine), evaluation on AgentDojo, and limitations read; proofs/appendices skimmed. Page citations are PDF pages.

## 2. Problem addressed

Indirect prompt injection lets untrusted content steer a planner into unsafe tool calls. FIDES applies **information-flow control (IFC)**: every value carries confidentiality and integrity labels; a deterministic policy engine decides whether a consequential action may execute. The paper also gives a formal model that characterizes **which security properties are enforceable by dynamic taint tracking** (p. 1, Abstract; §1).

## 3. Corpus source and inclusion criteria

- **No failure corpus.** Evaluation is AgentDojo plus a hand-built taxonomy of task types used to study security/utility trade-offs (p. 1, Abstract).
- **Threat model:** attacker controls some inputs/tool outputs; the planner is untrusted; labels are attached to data and propagated through the agent loop (pp. 1–2, Fig. 1).
- Cases are benchmark tasks, not maintainer-confirmed production bugs.

## 4. What counts as reliable evidence

- **A formal model** of planner expressiveness and a characterization of the enforceable property class. This is stronger than an empirical detector claim: it states what *cannot* be enforced by dynamic taint tracking (p. 1, Abstract).
- **Label soundness is the trusted assumption.** The guarantee holds only if labels faithfully reflect data origin and the policy engine is correct. The paper is explicit that this is an assumption, not something the LLM establishes (pp. 2–4).
- **Security and utility are measured jointly** on AgentDojo; the taxonomy is used to explain where utility is lost (evaluation section).
- Novel primitives for **selective hiding/revealing** are introduced to recover utility without weakening the policy (p. 1, Abstract).

## 5. How rules/policies/contracts are induced

- **Top-down policy authoring over labels**: policies are expressed in terms of confidentiality/integrity labels and enforced deterministically by the policy engine (pp. 2–4).
- The planner may propose any action; the engine allows or denies based on labels. There is no induction from failures and no learning of policy.
- The formal model is used to reason about **expressiveness**: some policies cannot be enforced by taint tracking alone, which is a limit our contract language must also respect.

## 6. Evaluation and transfer methodology

- AgentDojo evaluation with security guarantees and utility measurements; ablations on label precision/primitives.
- Single harness; no cross-harness transfer. The paper does not test whether the same label policy means the same thing in a harness with different state stores or tool semantics.
- The task taxonomy is a form of *coverage* argument (which task types are representable), not a transfer measurement.

## 7. Claims relevant to cross-harness transferable security contracts

1. **Integrity labels are evidence.** FIDES's integrity dimension is essentially "how trustworthy is this fact", which is exactly the per-fact trust level our adapter schema must record.
2. **There is a formal ceiling on what evidence can enforce.** The paper's characterization of enforceable properties is a caution for our HEM: some contracts may be inexpressible with the facts a harness can supply, and that must be reported as an evidence gap, not silently allowed.
3. **Deterministic policy engine, untrusted planner.** Same architecture as our checker: the planner/agent proposes, the monitor disposes.
4. **Hiding/revealing to preserve utility** is a design option for `escalate`/`revalidate`: instead of blocking, the harness can demand a trusted re-derivation of a fact.

## 8. Gaps / pre-emption risk

- **Not pre-empting:** tool-call IFC, no state recovery, no failure corpus, no evidence grading, no cross-harness transfer.
- **Overlap:** the label lattice and deterministic monitor are prior art for "evidence-tagged facts + deterministic decision". We must not present those as novel.
- **Pre-emption risk if we claim "formal characterization of enforceable contracts":** FIDES already does this for taint-tracked planners. Our formal contribution, if any, must be specific to state-recovery facts and multi-harness evidence availability.
- **Useful for Phase 3:** the adapter schema's `trust` field should be compatible with a confidentiality/integrity pair, or explicitly justify a simpler lattice.

## 9. Verbatim anchors

- "We present a formal model to reason about the security and expressiveness of agent planners." (p. 1, Abstract).
- "we characterize the class of properties enforceable by dynamic taint-tracking." (p. 1, Abstract).
- "FIDES, a planner that tracks confidentiality and integrity labels, deterministically enforces security policies, and introduces novel primitives for selectively hiding and revealing information." (p. 1, Abstract).
