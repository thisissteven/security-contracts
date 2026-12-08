# Paper note — ref06: *From Failed Trajectories to Reliable LLM Agents (HARNESSFIX)*

## 1. Identity

- **Title:** From Failed Trajectories to Reliable LLM Agents: Diagnosing and Repairing Harness Flaws
- **Authors:** Mengzhuo Chen, Junjie Wang, Zhe Liu, Yawen Wang, Haiming Zheng, Qing Wang (CAS / Tianjin University)
- **Status:** Preprint
- **arXiv:** 2606.06324
- **Local artifact:** `prep/phase1/papers/ref06_harnessfix.pdf`; text `prep/phase1/text/ref06_harnessfix.txt`
- **Read depth:** Substantial. Abstract, §1–§3 (motivational study, approach), HTIR, repair operators, evaluation design, and RQ4 read; result tables skimmed. Page citations are PDF pages.

## 2. Problem addressed

Self-improving and harness-evolution methods optimize prompts, workflows, or harness code from final task outcomes, but they do not diagnose **where in a failed trajectory the responsible evidence lies** or **which harness layer/implementation artifact** is implicated. HARNESSFIX builds a trace-grounded diagnosis → scoped repair loop for harness flaws (pp. 1–2, Abstract and §1).

## 3. Corpus source and inclusion criteria

- **Motivational corpus:** 30 popular, actively maintained open-source LLM agent systems on GitHub; ~57,780 development records (issues, PRs, commits, release notes). Records classified harness-related vs unrelated by an LLM analysis agent with human validation; final dataset **26,174 harness-related records** (p. 3, §III-B, "Data Collection").
- **Classification procedure:** small-scale annotation → agent-based classification → manual inspection → strategy refinement → sampled manual audit (p. 3, §III-B). The paper defers detailed collection/classification to its website, so the inclusion criteria are **not fully specified in the paper** — a reproducibility limitation.
- **Flaw taxonomy:** seven harness layers (ETCLOVG: Execution, Tooling, Context, Lifecycle, Observability, Verification, Governance — p. 1, §1; p. 2, Fig. 1). Flaws appear in all seven; Lifecycle, Tooling, Observability are most frequent, and 29/30 systems have flaws in these three (p. 3, §III-B, "Distribution of Harness Flaws").
- **Evaluation benchmarks:** GAIA, SWE-bench (likely Verified), AppWorld, Terminal-Bench 2.0; five LLMs (p. 8, §IV-B).

## 4. What counts as reliable evidence

- **Trace evidence + implementation anchor:** HTIR represents each recoverable execution step and links runtime evidence to editable harness artifacts (p. 5–6, §III-A). This is a stronger evidentiary structure than a free-text issue: it records *step*, *data-flow/control-flow links*, and *artifact anchor*.
- **Human-annotated diagnosis gold set:** for each benchmark, three annotators label 20 failed trajectories with responsible step, harness layer, and repair operator; these labels are the gold standard; diagnostic accuracy is reported across those dimensions (p. 8, §IV, "RQ2"). No κ is reported for this annotation in the text reviewed.
- **Repair acceptance is regression-aware:** a candidate patch must stay within the intended repair scope, reduce the target flaw, and not introduce unacceptable regressions (p. 3, §III; p. 7, §III-C). This is a *postcondition* discipline, not just a diff check.
- **Statistical testing:** one-sided paired sign tests across repeated runs; p-values 2.4×10⁻⁴ to 4.9×10⁻⁴ (p. 9, §V-A).

## 5. How rules/policies are induced

- **Bottom-up** from real development records: summarize recurring repair strategies per harness layer into a compact set of **repair operators** (Table II); these constrain repair generation and reduce unstable edits (p. 3, §III-B, "Repair Strategies"; p. 4, Table II).
- Four LLM agents: trace abstraction (build HTIR), diagnosis (attribute failure to steps/layers, consolidate into flaw records), repair (map flaw → operator → scoped patch), validation (scope + regression check) (p. 3, §III).
- The output is a **repair specification**, not a runtime security contract. There is no precondition/invariant/decision/postcondition schema and no allow/block/escalate semantics.

## 6. Evaluation and transfer methodology

- **RQ1:** task performance vs initial harness H0, human-designed harnesses, and automated self-evolution/repair baselines across four benchmarks and five models (p. 8, §IV-A; p. 9, Tables III–IV).
- **RQ2:** diagnosis accuracy against human labels: Full HTIR reaches 85.0% step accuracy, 81.3% implementation-anchor accuracy, 86.2% harness-layer macro-F1, 82.5% repair-operator accuracy; raw trace is 55.0/53.8/50.0/58.4 (p. 9, Table V).
- **RQ3:** ablations remove trace-grounded diagnosis, scoped repair operators, or regression-aware acceptance; all degrade performance (p. 9, Table VI).
- **RQ4 (the only "transfer"):** **cross-model** transfer — repairs derived with GPT-5 mini as source are applied unchanged to Claude Sonnet 4.5, DeepSeek V3.2, Qwen3.5 Plus, Gemini 3 Pro; gains +5.5 to +9.5 points (p. 10, Table VII). It is explicitly *not* cross-harness transfer: the harness code is the same, only the task model changes.
- No measurement of semantic/evidential/enforcement/decision transfer across different harness architectures.

## 7. Claims relevant to cross-harness transferable security contracts

1. **Harness flaws are a first-class, large phenomenon:** 45.3% of 57,780 development records are harness-related, across 30 systems and seven layers (p. 3, §III-B). This justifies a harness-level (not model-level) security study.
2. **Trace evidence is necessary for attribution:** raw trajectories are insufficient; data-flow/control-flow links and implementation anchors raise diagnosis from ~50–55% to ~81–86% (p. 9, Table V). Our HEM should therefore record *linkage* facts (which operation touched which path/version), not just event logs.
3. **Scoped repair operators are a middle layer between a single fix and a general policy.** They are induced from recurring fixes and constrain future repairs. This is a plausible source for our **BU (bottom-up) contract clauses**: group fixes by operator, then strengthen into preconditions/invariants.
4. **Regression-aware acceptance is a postcondition pattern.** Our contract schema's `postcondition` should be checked against a control case, not only the failure case.
5. **Cross-model transfer is not cross-harness transfer.** The paper's positive transfer result cannot be cited as evidence for our T1–T4; it only shows that a harness repair is not model-specific.

## 8. Gaps / pre-emption risk

- **Not pre-empting:** no security contract, no evidence grading, no adapter, no decision comparison, no state-recovery focus. It repairs harness code; we specify and check recovery operations.
- **Closest overlap:** HTIR's "align runtime evidence with harness implementation artifacts" is conceptually close to our adapter's fact mapping. We must distinguish: HTIR is a **diagnosis representation for repair**, built post hoc from failed trajectories; our adapter is a **pre-effect fact provider** for a deterministic checker, with trust/provenance and missing-evidence semantics. Cite HTIR as prior art for evidence linkage, not as a contract.
- **Corpus weakness:** 26,174 records is impressive but classification is LLM-assisted with only a sampled manual audit; the paper does not report κ for the harness-related classification. Our corpus should not rely on this count as ground truth; use it as a population estimate and motivate targeted sampling.
- **Pre-emption risk if we overclaim "trace-grounded":** HARNESSFIX already does trace-grounded diagnosis. Our novelty must be the **contract-level, pre-effect, cross-harness** use of evidence, not trace grounding per se.

## 9. Verbatim anchors

- "yielding 30 LLM agent systems and approximately 57,780 development records ... The resulting dataset contains 26,174 harness-related records." (p. 3, §III-B).
- "harness-related records account for approximately 45.3% of all collected development records" (p. 3, §III-B).
- "HTIR ... aligning the resulting runtime evidence with editable harness artifacts." (p. 3, §III).
- "Full HTIR ... 85.0% step accuracy, 81.3% implementation anchor accuracy, 86.2% harness-layer macro-F1, and 82.5% repair-operator accuracy." (p. 9, Table V).
- "RQ4: Cross-model transfer. Do harness repairs derived from one task model transfer to other task models?" (p. 8, §IV-A).
