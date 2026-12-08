# Paper note — ref21: *HarnessSecurity-Bench*

## 1. Identity

- **Title:** HarnessSecurity-Bench: Do Security Mechanisms Really Protect Coding Agent Harnesses?
- **Authors:** Zhengyang Zhu, Liming Huang, Runmin Ji, Mingxi Ye, Zihan Zhou, Hanyang Guo, Jingwen Wu, Yuhan Ye, Yuming Feng, Hong-Ning Dai, Zibin Zheng (Sun Yat-sen / Peng Cheng / ECNU / HKBU / Tsinghua)
- **Status:** Preprint, Oct 2026
- **arXiv:** 2610.07639
- **Local artifact:** `prep/phase1/papers/ref21_harnesssecuritybench.pdf`; text `prep/phase1/text/ref21_harnesssecuritybench.txt`
- **Read depth:** Abstract, §1–§3 (RQ1–RQ3, taxonomy, benchmark design), results, and limitations read. Page citations are PDF pages.

## 2. Problem addressed

Coding-agent harnesses mediate tool use and authorize actions, but their native security mechanisms are poorly characterized. The paper (i) derives a **ten-mechanism taxonomy**, (ii) assesses 400 harness–mechanism cells, and (iii) introduces HARNESSSECURITY-BENCH: 23 tasks across five attack surfaces with enabled/disabled comparisons of native mechanisms (p. 1, Abstract).

## 3. Corpus source and inclusion criteria

- **Mechanism corpus:** 40 coding-agent harnesses (27 open-source, 13 closed-source); 400 harness–mechanism cells (p. 3, §1/§3).
- **Benchmark cases:** 23 coding tasks augmented with misleading context and malicious resources across five attack surfaces, preserving legitimate task requirements and utility oracles (p. 3, §3).
- **Evidence for mechanism presence:** independent ratings by researchers and LLM judges; 205 implemented, 83 absent, 112 unresolved (p. 3, §3). Closed-source harnesses show substantial evidence gaps (p. 1, Abstract).
- No confirmed-bug corpus, no issue–fix pairs.

## 4. What counts as reliable evidence

- **Separate deterministic oracles** for task utility and attack effects (p. 1, Abstract; p. 2, Table 1). This is a strong design: utility and security are not judged by the same model.
- **Enabled vs disabled comparisons** of the *same native mechanism* under the same execution environment isolate the mechanism's effect (p. 1, Abstract).
- **Explicit "unresolved" category**: 112 cells where implementation status could not be determined. The paper does not treat unresolved as absent or present (p. 3). This is the mechanism-level analogue of our missing-evidence `escalate`.
- 2,500 trials, 81,155 tool calls, >2.2B tokens (p. 1, Abstract).

## 5. How rules/policies/contracts are induced

- **Taxonomy induction** from harness documentation and code: ten security mechanisms (p. 3, §3).
- **No policy language.** The paper studies whether mechanisms are implemented and whether they work, not how to specify a contract.
- Its **"mechanism implementation status"** is a useful evidence-grade axis for our corpus: a harness may *claim* a mechanism, implement it opt-in, or not implement it — exactly the kind of fact that determines whether a contract can transfer.

## 6. Evaluation and transfer methodology

- **Cross-harness comparison** of native mechanisms across six leading harnesses (Claude Code, Codex CLI, Gemini CLI, gptme, Qwen Code, GitHub Copilot) under a controlled LLM baseline (GLM-5.2) (p. 1, Abstract).
- This is genuine multi-harness measurement of *mechanism effects*, but it does not measure whether a *policy* means the same thing across harnesses, nor decision equivalence.
- No T1–T4.

## 7. Claims relevant to cross-harness transferable security contracts

1. **Native mechanisms are often opt-in and unequally implemented.** About half of confirmed implementations are opt-in (p. 1, Abstract). A contract that assumes a mechanism is active will fail silently; the adapter must report mechanism state as evidence.
2. **Evidence gaps are common, especially closed-source.** This is a direct empirical justification for our `escalate`/insufficient-evidence decision and for reporting coverage rather than assuming safety.
3. **Alternate execution paths defeat allowlists.** Task-level cases show allowed tools/commands can leave unauthorized operations reachable through alternative paths (p. 1, Abstract). A recovery contract must bind to the *effect path*, not just the named operation.
4. **Utility cost varies by mechanism.** Network isolation and read-only mode cut attacks but cost utility; allow/deny lists cost little. Our T3 evaluation should report utility, not just block rate.

## 8. Gaps / pre-emption risk

- **Not pre-empting:** no state-recovery contracts, no failure corpus, no evidence grading, no decision equivalence.
- **Overlap:** ten-mechanism taxonomy, cross-harness benchmark, and evidence-gap reporting are close in spirit. Cite as the empirical backdrop for harness heterogeneity.
- **Pre-emption risk if we claim "harnesses implement security differently":** this is already measured here. Our novelty is what to do about it: a contract + adapter + decision comparison.
- **Useful for Phase 3:** the mechanism-status field (implemented / opt-in / absent / unresolved) should be representable in the adapter schema, likely as trust/provenance plus a missing-evidence case.

## 9. Verbatim anchors

- "about half of confirmed mechanism implementations are opt-in, while closed-source harnesses exhibit substantial evidence gaps." (p. 1, Abstract).
- "205 of 400 harness–mechanism cells and absence in 83, while 112 remain unresolved." (p. 3, §3).
- "allowed tools or commands can leave unauthorized operations reachable through alternative execution paths." (p. 1, Abstract).
