# Paper note — ref26: *When Context Gets Root — Privilege Escalation in LLM Harnesses*

## 1. Identity

- **Title:** When Context Gets Root: Privilege Escalation in LLM Harnesses
- **Authors:** Xingbang He, Yuanwei Chen, Yi Qian, Haiyang Wei, Ligeng Chen, Zenan Fu, Linzhang Wang, Hao Wu, Bing Mao (Nanjing University / Honor Device)
- **Status:** Preprint
- **arXiv:** 2608.27299
- **Local artifact:** `prep/phase1/papers/ref26_privilegeescalation.pdf`; text `prep/phase1/text/ref26_privilegeescalation.txt`
- **Read depth:** Abstract, §1–§4 (attack paradigm, mechanisms, root cause, evaluation) and discussion read. Page citations are PDF pages.

## 2. Problem addressed

Instruction hierarchy is a model-side defense that assigns privilege by source (system > user > tool). Harnesses reconstruct context for each model call; this reconstruction can **elevate low-level content to a higher instruction level**, granting it model-facing privilege it should not have. The paper names this **instruction privilege escalation** and demonstrates it across six coding-agent harnesses (p. 1, Abstract; §1).

## 3. Corpus source and inclusion criteria

- **No bug corpus.** Evaluation is an attack suite: 13 attack objectives spanning confidentiality, integrity, availability, and RCE, realized through multi-agent mechanisms on six coding-agent harnesses (p. 1, Abstract; §3).
- Attack mechanisms include delegation to subagents, persistent goals, scheduled tasks, and custom subagent loading (pp. 1–3).
- Cases are authored attacks, not maintainer-confirmed failures.

## 4. What counts as reliable evidence

- **All 13 objectives achieved on all six harnesses** with unrestricted action execution; all 13 on all three harnesses that offer automatic permission review (p. 1, Abstract).
- **Root-cause analysis**: the harness's context reconstruction drops original provenance; role labels are reconstructed without the source boundary (p. 4, §4). This is mechanism-level evidence, stronger than an ASR number alone.
- The attack is reproduced using harness-provided persistent goals and scheduled tasks (p. 1, Abstract), showing it is not an artifact of a synthetic wrapper.
- Trust assumption exposed: both the working agent and the permission reviewer rely on **role labels faithfully reflecting provenance** — which they do not.

## 5. How rules/policies/contracts are induced

- **None.** The paper is an attack study; it derives the root cause and recommends preserving provenance across context reconstruction (p. 4, §4), but does not construct a contract language.
- The **root-cause finding** is directly usable as a contract requirement: "the instruction level of a fact must be derivable from its recorded origin, not from its position in the reconstructed prompt".

## 6. Evaluation and transfer methodology

- Six coding-agent harnesses, 13 objectives, two permission modes. This is multi-harness **attack reproduction**, not policy transfer.
- The same attack generalizes across harnesses, which is evidence that harnesses share a provenance-handling weakness. It is *not* evidence that a defense transfers.
- No T1–T4.

## 7. Claims relevant to cross-harness transferable security contracts

1. **Provenance loss during context reconstruction is a harness-generic failure.** Any contract that depends on "who authorized this" must require provenance that survives reconstruction. This is the same requirement as our adapter's `trust`/`origin` fields.
2. **Role labels are not evidence.** A harness that relabels tool output as user content has destroyed the fact a contract needs. Our checker must not accept relabeled content as authorization.
3. **Permission reviewers can be fooled by the same provenance gap.** A separate reviewer is not a defense if it reads reconstructed history. This argues for checking facts at the point of effect, against authoritative state.
4. **Multi-harness reproduction is not transfer measurement.** The paper shows the *attack* transfers; our thesis must show whether a *contract* transfers. This distinction is important for the gap memo.

## 8. Gaps / pre-emption risk

- **Not pre-empting:** no contracts, no evidence grading, no recovery operation, no decision equivalence.
- **Overlap:** provenance preservation and harness-level privilege are established concerns. Cite for the threat model.
- **Pre-emption risk if we claim "provenance is lost in harnesses":** this paper demonstrates it. Our contribution is to make provenance an explicit **evidence requirement** in recovery contracts and to measure whether harnesses can supply it.
- **Design implication:** the adapter schema needs an `origin`/`authority` field that is independent of the prompt role, plus a way to mark "authority unknown/relabeled".

## 9. Verbatim anchors

- "agent harnesses construct context for each model invocation. This construction can elevate low-level content to a higher instruction level and grant it greater model-facing privilege." (p. 1, Abstract).
- "Both defenses rely on a crucial assumption: the role labels faithfully reflect the true provenance of the content. We find that this assumption is heavily flawed." (p. 1, §1).
- "With unrestricted action execution, the attacks achieve all 13 objectives on all six harnesses." (p. 1, Abstract).
