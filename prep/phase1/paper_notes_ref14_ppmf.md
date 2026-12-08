# Paper note — ref14: *PPMF — Memory Provenance Laundering*

## 1. Identity

- **Title:** Memory Provenance Laundering in LLM Agents: A Non-Amplification Firewall for Persistent Memory
- **Authors:** Jinghan Xu, Yiyong Xiao, Wanru Shao, Hankai Liu, Xinjin Li
- **Status:** Preprint
- **arXiv:** 2607.29167
- **Local artifact:** `prep/phase1/papers/ref14_ppmf.pdf`; text `prep/phase1/text/ref14_ppmf.txt`
- **Read depth:** Abstract, §1–§4 (failure definition, firewall design, evaluation), and limitations read. Page citations are PDF pages.

## 2. Problem addressed

Long-term memory turns untrusted observations into persistent action context. During **LLM-based memory consolidation**, an external observation can be rewritten as apparent user history or workflow support, preserving the action trigger while **erasing the low-trust source** that should limit its authority. The paper calls this **memory provenance laundering** and builds PPMF, a memory middleware that preserves provenance and authorizes tool calls by matching action risk to the authority of action-relevant memories (p. 1, Abstract; §1).

## 3. Corpus source and inclusion criteria

- **No issue/fix corpus.** Evaluation is "schema-grounded" with fixed risk policies: constructed memories and actions across risk levels, including vulnerable consolidated memories and intact-provenance controls (p. 1, Abstract; evaluation section).
- **Threat model:** attacker influences content that is later consolidated into memory and retrieved in a different task (pp. 1–2).
- Cases are author-constructed, not maintainer-confirmed production failures.

## 4. What counts as reliable evidence

- **Platform-maintained provenance** is the trusted evidence: source, confirmation state, and risk labels must survive consolidation. With intact provenance, no evaluated unauthorized high-risk action passes the gate; without it, ASR reaches 1.000 (p. 1, Abstract).
- The comparison is a **controlled ablation on provenance integrity**, which isolates the evidence variable — a useful methodological template for our T2 (fact availability) experiments.
- **Confirmation** and **risk labels** are treated as first-class evidence, not inferred from text. This matches our ban on agent self-report.
- Missing or laundered provenance is treated as a reason to deny/ escalate, not as benign.

## 5. How rules/policies/contracts are induced

- **Top-down risk policy**: fixed risk policies map action risk to required memory authority (p. 1, Abstract).
- The firewall is a **non-amplification** rule: consolidation may not increase the authority of a memory above its source. This is an invariant, not a learned classifier.
- The paper does not derive policies from failures; it defines the boundary formally and instantiates it.

## 6. Evaluation and transfer methodology

- Schema-grounded evaluation with fixed policies; compares vulnerable vs intact provenance. No cross-harness or cross-framework transfer.
- The result is a **mechanism demonstration** ("if provenance is intact, the gate holds"), not a measurement of how often provenance is intact in real harnesses.
- No T1–T4 analogue.

## 7. Claims relevant to cross-harness transferable security contracts

1. **Evidence can be destroyed by a legitimate transformation.** Consolidation is semantically lossy; a contract that requires "source = user" fails silently when the harness rewrote the source. This is the strongest concrete analogue to our **evidence degradation** problem.
2. **Non-amplification is a contract invariant.** "No operation may rely on authority greater than the authority of its evidence" is directly reusable for state recovery: an undo must not treat a file as "aider-owned" if the evidence for that ownership was lost.
3. **Risk-matched authorization**: the required evidence strength scales with the consequence of the action. Our contract schema should allow `evidence` requirements to vary by operation risk (e.g., destructive restore vs read-only revalidate).
4. **Missing provenance must not default to trusted.** Same rule as HarnessSafe's "unsupported ≠ safe"; our `escalate` decision is the runtime counterpart.

## 8. Gaps / pre-emption risk

- **Not pre-empting:** memory consolidation boundary, not workspace recovery; no bug corpus, no evidence grades, no cross-harness transfer.
- **Overlap:** provenance preservation across transformations and non-amplification are prior art. Cite them; do not claim to invent provenance-aware authorization.
- **Pre-emption risk if we claim "evidence can be lost during state transformation":** PPMF says this for memory. Our claim must be specific to **recovery facts across harness checkpoint/undo implementations**, with a transfer measurement.

## 9. Verbatim anchors

- "we identify memory provenance laundering: during LLM-based memory consolidation, an external observation may be rewritten as apparent user history or workflow support, preserving an action trigger while erasing the low-trust source that should limit its authority." (p. 1, Abstract).
- "with intact platform-maintained provenance, confirmation, and risk labels, no evaluated unauthorized high-risk action passes the PPMF gate." (p. 1, Abstract).
- "vulnerable consolidated memories reach up to 1.000 attack success rate (ASR)." (p. 1, Abstract).
