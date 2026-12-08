# Paper note — ref29: *SoK — When Safe Agents Fail Together*

## 1. Identity

- **Title:** SoK: When Safe Agents Fail Together: The Security of Multi Agent LLM Systems
- **Authors:** Rui Yang, Junjie Xu, Zhengyu Liu, Neil Fendley, Yang Hong, Ziyang Li, Yinzhi Cao (JHU / NTU)
- **Status:** SoK / preprint
- **arXiv:** 2609.00595
- **Local artifact:** `prep/phase1/papers/ref29_multiagentsok.pdf`; text `prep/phase1/text/ref29_multiagentsok.txt`
- **Read depth:** Abstract, §1–§3 (corpus, A-I-R framework), defense contract section, evaluation audit, and open challenges read. Page citations are PDF pages.

## 2. Problem addressed

Multi-agent systems (MAS) move information, state, decisions, and authority across principal boundaries, creating failures that local checks miss. The paper systematizes 197 works through an execution-centered analysis: six interaction interfaces, four adversary positions, seven system-level risks, eight attack paths, and an **A-I-R** framework (adversary position → interaction interface → resulting risk) (p. 1, Abstract; §1).

## 3. Corpus source and inclusion criteria

- **SoK corpus:** 197 works, selected through a systematic search and inclusion process; 44 of them are evaluation/benchmark works (p. 1, Abstract; p. 4, §3; p. 11, §"Benchmarks and Evaluation").
- **Unit of analysis:** the complete multi-agent execution, not an individual agent or component (p. 1, §1).
- Inclusion requires an execution-level security contribution; surveys and purely model-level robustness papers are organized separately.

## 4. What counts as reliable evidence

- **Execution-level trace** is the evidence standard: where the attack enters, which interface it uses, and what system-level failure it causes (p. 1, Abstract; §1).
- **Counterfactual controls** are recommended: a multi-agent failure should be shown to depend on interaction, not merely to occur in a multi-agent setting (p. 1, §1; p. 9).
- **Sabotage evaluations** are cited as necessary because defensive components can be vacuous (p. 8, §"Limitations").
- The SoK explicitly identifies **evidence-standard heterogeneity** across the literature as a barrier to comparison (p. 1, §1).

## 5. How rules/policies/contracts are induced

- **Five-part defense contract**: path target, observation, intervention, trust boundary, and **recovery** (p. 1, Abstract; §4).
- This is a *descriptive* contract schema induced from the literature, not a runtime policy language. It names what a defense must specify, but not the evidence required or the decision semantics.
- The SoK maps defenses onto the contract and finds gaps in **path closure, observer adequacy, intervention timing, mediation, and recovery** (p. 2, §1).
- "Containment is not recovery": removing the source does not restore the protected property; recovery requires tracing descendants and verifying restoration (p. 11, §"Open Challenges").

## 6. Evaluation and transfer methodology

- Audits 44 evaluation works and identifies four gaps: isolating interaction effects, comparable/diagnostic metrics, reuse across MAS designs, and open-system operation (p. 1, Abstract; p. 11).
- No primary experiments; no cross-harness transfer measurement.
- Its contribution to our method is the **evaluation-gap vocabulary**: what a benchmark must isolate and what it must report.

## 7. Claims relevant to cross-harness transferable security contracts

1. **Recovery is a named, under-studied contract component.** The SoK says recovery is much less studied than spread/prevention (p. 7–8). This is strong support for focusing the thesis on recovery.
2. **Containment ≠ recovery.** A defense that blocks the immediate action may leave corrupted state; a recovery contract must verify restoration, not just interruption. This maps directly onto Aider #513: the undo interrupted one change but did not restore unrelated user work.
3. **Evidence standards vary and must be explicit.** The SoK's complaint about incomparable evidence is the same problem our corpus grades address.
4. **Observer adequacy matters.** A defense is only as good as what it can observe. Our adapter's fact availability is the observer-adequacy question for recovery.

## 8. Gaps / pre-emption risk

- **Not pre-empting:** it is a SoK, not a contract language or transfer measurement. Its "contract" is a five-part descriptive frame, not pre/postconditions with evidence requirements.
- **Overlap:** the word "recovery" and the five-part contract. Cite carefully and distinguish **attack-path recovery** (restoring a protected property after an attack) from **state recovery** (undo/rollback of a workspace operation). They are related but not the same.
- **Pre-emption risk if we claim "recovery is under-studied":** the SoK already says this for MAS. Our claim must be specific to **state-recovery operations in single-agent harnesses**, with a contract and transfer measurement.
- **Useful for the gap memo:** cite the SoK's finding that recovery is under-studied as independent motivation, then show that no work supplies a recovery contract + evidence grading + T1–T4.

## 9. Verbatim anchors

- "We organize defenses through a five-part contract covering path target, observation, intervention, trust boundary, and recovery." (p. 1, Abstract).
- "Containment is not recovery. Removing the source ... does not [restore the protected property]." (p. 11, §"Open Challenges").
- "Recovery is much less studied than spread." (p. 7–8).
