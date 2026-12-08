# Paper note — ref23: *State-Transfer Auditing and Controls in the Agent Harness*

## 1. Identity

- **Title:** Securing and Auditing Long-Horizon LLM Agents: State-Transfer Auditing and Controls in the Agent Harness
- **Authors:** Deep Shah, Nehal Kathrotia (Google LLC)
- **Status:** Preprint
- **arXiv:** 2611.23346
- **Local artifact:** `prep/phase1/papers/ref23_statetransfer.pdf`; text `prep/phase1/text/ref23_statetransfer.txt`
- **Read depth:** Full main paper (pp. 1–9) read, including the failure model, audit points, controls, and 240-trajectory evaluation; appendices skimmed. This is the closest prior work on state-transfer evidence. Page citations are PDF pages.

## 2. Problem addressed

Long-horizon agents move state between working context, session history, persistent memory, and the external environment. Conventional traces log prompts and tool calls but not **what crosses state boundaries**. Failures occur when a transfer admits unchecked content, rewrites state lossily (dropping user constraints or source authority), or restores state incompletely (e.g., a workspace rollback leaving aborted KV state active). The paper defines a **state-transfer audit architecture** for the harness (p. 1, Abstract; §1).

## 3. Corpus source and inclusion criteria

- **Fault-injection corpus:** 240 multi-step trajectories, constructed to exercise transfer failures across coding and GUI settings (p. 1, Abstract; evaluation section).
- **Failure model** is derived from the four stores and the transfers between them; three failure modes: unchecked admission, lossy rewrite, incomplete restore (p. 2, §II–III).
- The corpus is **injected**, not mined from maintainer-confirmed bugs. This is the key difference from our proposed corpus.
- Case construction targets transfer boundaries (eight transfers) and cross-transfer propagation (p. 2, §II; p. 3, §III-D).

## 4. What counts as reliable evidence

- **Hash-chained transfer records** at each audit point: the minimal record the harness emits, binding internal context, memory, and inference-server cache state to external actions (p. 1, Abstract; p. 3, §IV).
- **Deterministic checks separated from model-based semantic checks** (p. 1, Abstract; p. 3). This is directly relevant to our trust model: deterministic facts first, semantic checks only where necessary.
- **Records must support causal attribution**: where content came from, whether it was authorized, and what it became after the transfer (p. 2, §II).
- Evaluation shows transfer records localize root causes and catch cross-transfer violations missed by lifecycle/tool-only logs, at microsecond deterministic overhead (p. 1, Abstract).
- **Limitation:** the records are an audit substrate; they do not themselves decide whether an action is allowed. The paper argues the same records *can* supply durable state for controls, but the evaluation is attribution, not enforcement.

## 5. How rules/policies/contracts are induced

- **Audit-point specification**, not policy induction: for each transfer, define the record fields and the checks it enables, shaped by a trust model and three principles (p. 3, §IV).
- **Controls are sketched as consumers of the records** — least-privilege capabilities, replay-resistant authorization outside the prompt, IFC, obligation monitors, transactional recovery (p. 1, Abstract; §V).
- No contract language with pre/postconditions, no evidence grades, no decision enum.
- The **field list** (p. 4, §IV) is the most reusable artifact for our adapter schema: identifiers, content hashes, labels, checks and results, active obligations, snapshots, cache/session IDs, and explicit flags when the server does not expose cache state. The last item is a model of honest missing-evidence representation.

## 6. Evaluation and transfer methodology

- **Single harness middleware**, 240 fault-injection trajectories. The paper analyzes multimodal GUI adaptations but does not port the middleware to a second independent harness and measure decision equivalence.
- Metrics: root-cause localization, cross-transfer violation detection, overhead. No T1–T4, no semantic/decision transfer.
- The transfer records are designed to be portable in principle, but portability is not measured.

## 7. Claims relevant to cross-harness transferable security contracts

1. **State transfers are the right unit of evidence.** Our recovery contracts operate on exactly these boundaries (workspace ↔ commit history ↔ checkpoint). Cite this paper as the strongest argument that transfer-level records are necessary.
2. **Incomplete restore is a named failure mode.** "Workspace rollbacks leaving aborted KV state active" is the same family as Aider #513's undo discarding unrelated work: the restore is partial relative to the user's state.
3. **Deterministic vs model-based checks must be separated.** Our adapter/checker should mark each fact and each check as deterministic or inferred, and never let an inferred fact silently satisfy a deterministic requirement.
4. **Honest missing-evidence flags.** Their "flag when the server does not expose cache state" is a direct precedent for our `unavailable` representation.
5. **Audit ≠ enforcement.** Their records enable attribution; our checker must make a pre-effect decision. This is the clearest differentiation: same evidence objects, different use (audit vs prevention).

## 8. Gaps / pre-emption risk

**Pre-emption risk: MEDIUM–HIGH on "state-transfer evidence model", LOW on "transfer measurement".**

- **Already done:** transfer-level audit records, deterministic/model-based check separation, hash-chained provenance, incomplete-restore failure mode, 240-trajectory evaluation.
- **Not done:** deriving the required evidence from a **confirmed failure corpus with grades**; a **contract** with preconditions/invariants/decisions; **pre-effect enforcement** rather than audit; **cross-harness** adapter bindings and **T1–T4** decision transfer.
- **Required adjustment:** cite ref23 as the closest evidence-model prior art. Do not claim to invent transfer records or state-transfer auditing. Claim the *contractual, pre-effect, cross-harness* use.
- **Schema test:** if our adapter schema cannot represent ref23's record fields (hashes, snapshots, obligation IDs, cache/session binding, missing-cache flag), it is too narrow.

## 9. Verbatim anchors

- "At each transfer boundary, we define an audit point specifying the minimal hash-chained record the harness emits." (p. 1, Abstract).
- "a transfer can ... restore state incompletely (workspace rollbacks leaving aborted KV state active on the inference server)." (p. 1, Abstract).
- "we ... evaluate a reference harness middleware across 240 multi-step fault-injection trajectories, showing that transfer records localize root causes and catch cross-transfer violations missed by lifecycle and tool-only logs." (p. 1, Abstract).
- "Fields ... include ... a flag when the server does not expose cache state." (p. 4, §IV).
