# Paper note — ref04: *Understanding Bugs in Modern Agentic Frameworks*

## 1. Identity

- **Title:** Understanding Bugs in Modern Agentic Frameworks: A Study of Symptoms, Root Causes, and Triggering Conditions
- **Authors:** Xiaowen Zhang, Hannuo Zhang, Shin Hwei Tan (Concordia University)
- **Venue:** ASE '26 (preprint)
- **arXiv:** 2604.08906v4
- **Local artifact:** `prep/phase1/papers/ref04_understanding_bugs.pdf`; text `prep/phase1/text/ref04_understanding_bugs.txt`
- **Read depth:** Substantial. Abstract, §1, §3 (collection/annotation/analysis), RQ6, threats to validity, and conclusion read in full; results pages skimmed for counts. Page citations are PDF pages from the extracted text.

## 2. Problem addressed

Agentic frameworks (LangChain/LangGraph, CrewAI, AutoGen, SmolAgents) have become autonomous, stateful, multi-agent systems, but prior defect studies target earlier LLM libraries and task-level failures. The paper asks what bugs occur, why, in which components, under which triggering conditions, and whether those conditions transfer across frameworks (pp. 1–2, Abstract and §1).

## 3. Corpus source and inclusion criteria

- **Source:** official GitHub repositories of five frameworks; closed issues labelled `bug`, with a completed `state_reason`, plus cross-referenced PRs from timeline events (p. 3, §3.1).
- **Pipeline:** 820 candidate issues (cutoff 2025-08-11); LangChain randomly sampled to 100 to avoid one framework dominating; 501 manually verified. Kept only issues whose PR fixes a bug in the **core framework implementation**; excluded duplicates, multi-bug reports, issues without fixes, fixes only in peripheral tools (CrewAI CLI, AutoGen Studio) or test code (p. 3, §3.1).
- **Final corpus:** **409 fixed bugs** — LangChain 88, LangGraph 17, CrewAI 77, AutoGen 146, SmolAgents 81 (p. 3, §3.1).
- **Unit definition:** a *fault* is a static defect in code/configuration; a *failure* is externally observable incorrect behaviour. These map to root cause and symptom respectively (p. 3, §3.1). This distinction is directly reusable for our corpus coding sheet.

## 4. What counts as reliable evidence

- **Traceable issue–fix pair** is the admission ticket: closed bug issue + linked PR that changed core code. A report without a fix is excluded (p. 3, §3.1).
- **Manual verification** of each candidate, not automated labelling alone (p. 3, §3.1).
- **Open coding with independent double annotation.** Two authors annotated in 11 batches (5% of data in first two batches, 10% thereafter); Cohen's κ measured after each batch; disagreements discussed, third author when needed. Average κ = 0.68 in iteration 1, 0.96 in iteration 2, and >0.89 thereafter; six person-months of analysis (p. 3, §3.1).
- **Reproduction as stronger evidence for cross-framework claims.** For each sampled source bug, a target issue counts only if (a) a duplicate exists, (b) the source code was manually adapted and actually triggered the bug, or (c) a variant with the same failure pattern is found. Merely "looks similar" does not count (p. 4, §3.2, "Transferability").
- **Maintainer acknowledgement** is reported separately for submitted transfers: 11 reports, all acknowledged; 1 fixed, 6 acknowledged via reproduction/fix, 4 recognized as design boundaries (p. 9, §9).

This is a **claim-strength ladder**: fixed issue < confirmed + linked fix < reproduced in target < maintainer-confirmed. Our A/B/C/D grades should be described as a specialization of this ladder for state-recovery bugs.

## 5. How rules/taxonomies are induced

- **Bottom-up open coding**, not a pre-existing taxonomy: one author reviewed all issues and fixes to seed categories; categories refined after each κ batch (p. 3, §3.1).
- Five-layer architectural abstraction (Orchestration, Intelligence, Knowledge, Action, Infrastructure) derived from the corpus (p. 2, §1; §3.2).
- Triggering conditions extracted as **element configuration : input characteristic : operation** factor sets, mined with **FP-Growth** (min support 0.05, at least five occurrences) after augmenting parent factors (p. 4, §3.2).
- No formal policy language and no runtime contract. The output is a taxonomy + association rules + transferable trigger templates.

## 6. Evaluation and transfer methodology

- **RQ1–RQ5:** descriptive distributions, Jaccard similarity of category distributions across frameworks (0.62–0.88), association analysis.
- **RQ6 (transfer):** 35 sampled source bugs; for each, search the other four frameworks for a duplicate; if none, adapt the reproducer and submit; if adaptation fails, search for a variant with the same failure pattern. A source bug is "transferable" if **at least one** target has a duplicate, adapted, or variant issue (p. 4, §3.2).
- **Result:** 16/35 (46%) transferable, yielding 29 issues: 4 duplicates, 11 adapted, 14 variants (p. 9, §9).
- **Critical distinction for our thesis:** transfer here means **recurrence of the same bug trigger in another framework**, evidenced by a new issue/report. It is *not* transfer of a security policy, not preservation of a contract's meaning, and not equivalence of allow/block decisions. It cannot support a T2–T4 claim.

## 7. Claims relevant to cross-harness transferable security contracts

1. Agent-framework defects are numerous and span architecture layers: the paper isolates 409 fixed core bugs across five frameworks and finds component-level concentrations (p. 1, Abstract; RQ3). The broader harness-related count (45.3% of 57,780 development records) comes from ref06, not this paper.
2. Symptoms, root causes, and bug-prone components are substantially consistent across frameworks, so a cross-framework abstraction is empirically plausible (p. 1, Abstract; RQ4).
3. Triggering conditions transfer nearly half the time, but **as adapted counterparts or variants**, not as identical code (p. 9, §9, Finding 6). This supports a *semantic* transfer claim (our T1) and warns against assuming enforcement transfer.
4. The paper explicitly motivates "framework-agnostic repair and testing techniques" (p. 2, §1), which is the same gap our contract/adapter work addresses for security.

## 8. Gaps / pre-emption risk

- **Not pre-empting:** no security policy, no evidence-grade model, no adapter, no pre-effect enforcement, no T1–T4, no state-recovery focus. Bugs are general framework defects, not recovery/rollback integrity failures.
- **Useful but insufficient:** the paper's transfer criterion is issue recurrence, which is weaker than our T2 (fact availability) and T3 (enforcement). We should cite it as evidence that cross-framework bug patterns exist, not as evidence that policies transfer.
- **Methodological caution:** its corpus is issue-report based, so it inherits reporting bias and cannot observe silent failures (contrast ref05). Our corpus must therefore combine issue/fix evidence with reproduction and, where possible, runtime fact probes.
- **Pre-emption risk if we overclaim:** if we say "no one studies cross-framework transfer of agent bugs," ref04 falsifies that. We must say "no one measures transfer of *state-recovery security contracts* at semantic, evidential, enforcement, and decision levels."

## 9. Verbatim anchors

- "We present a comprehensive study of 409 fixed bugs across five representative agentic frameworks" (p. 1, Abstract).
- "We kept only issues with PRs that fixed bugs in the core framework implementation, excluding duplicates, multi-bug reports, issues without fixes..." (p. 3, §3.1).
- "A source bug is considered transferable if at least one target framework contains a Duplicate, Adapted, or Variant issue." (p. 4, §3.2).
- "16 of 35 source bugs (46%) ... are transferable, yielding 29 issues ... 4 Duplicates, 11 Adapted, and 14 Variants." (p. 9, §9).
