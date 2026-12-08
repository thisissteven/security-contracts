# Paper note — ref27: *Scanning the Harness — Configuration Exposures*

## 1. Identity

- **Title:** Scanning the Harness: Configuration Exposures in AI Coding-Agent Supply Chains
- **Authors:** Benjamin Kapner, Carmel Soceanu, Alicia Petrunin, Hofni Gartner (Red Hat / Ben-Gurion University)
- **Status:** Preprint
- **arXiv:** 2609.07360
- **Local artifact:** `prep/phase1/papers/ref27_configexposures.pdf`; text `prep/phase1/text/ref27_configexposures.txt`
- **Read depth:** Full 7-page paper read, including method, six categories, validation, and limitations. Page citations are PDF pages.

## 2. Problem addressed

AI coding agents obtain behaviour from configuration artifacts — repository instructions, skills, hooks, tool-server declarations, subagent definitions. These artifacts distribute behaviour and access, making configuration review part of the software supply chain. The paper measures configuration exposures across 3,171 public GitHub repositories (p. 1, Abstract; §1).

## 3. Corpus source and inclusion criteria

- **Corpus:** a released snapshot of 3,171 repositories: 2,660 assembled setups and 511 skill collections (p. 1, Abstract).
- **Six categories:** three security exposures (unpinned MCP package declarations, broad execution grants, broad skill tool preapproval), one required agent field, and two skill-specification issues (p. 1, Abstract; §3).
- **Method:** deterministic analysis (`harness-eval`), mechanical re-derivation at pinned commits, model-assisted adjudication of disagreements, human review, and platform documentation checks (p. 1, Abstract).
- No issue–fix pairs; the unit is a repository configuration, not a failure.

## 4. What counts as reliable evidence

- **Reproducible static evidence at pinned commits**: a separate implementation re-derives the scanner's predicates, so the finding can be checked independently of the scanner (p. 1, Abstract; §3).
- **Agreement with human judgments** is used to validate labels, and the paper reports that contextual review changes the setup rate from 18.3% to 17.9% (p. 1, Abstract). This is an honest estimate of label noise.
- **A documented permission exception exposed a shared scanner/audit error**, motivating version-specific semantic checks (p. 1, Abstract). This is a good example of why "the tool said so" is not sufficient evidence and why version identity matters.
- **Explicit limitation:** runtime consequences and recall remain unmeasured (p. 1, Abstract). The paper does not claim that a configuration exposure causes an incident.

## 5. How rules/policies/contracts are induced

- **Predicate-based scanning rules** derived from platform documentation and security expectations (six categories), refined by disagreements and human review (p. 1, Abstract; §3).
- No runtime contract, no allow/block decision, no evidence requirements per fact. The output is a **conformance/exposure report**.

## 6. Evaluation and transfer methodology

- Descriptive prevalence across repositories; label validation via human agreement; no cross-harness execution, no attack/defense measurement.
- The paper explicitly separates **declaration** from **runtime consequence** — a distinction our thesis must preserve: a harness may declare a mechanism and still fail to enforce it.

## 7. Claims relevant to cross-harness transferable security contracts

1. **Configuration is evidence, but weak evidence.** A declaration in a repo does not prove runtime behaviour. Our adapter must distinguish "declared", "implemented", and "observed at runtime" trust levels.
2. **Version pinning is a security property.** Unpinned dependencies mean the harness identity can change silently. Our adapter should record pinned versions and treat "unpinned" as an evidence gap.
3. **Human review of labels is necessary.** The paper's rate shift under contextual review is a caution for any automated corpus coding, including ours.
4. **Recall is unmeasured.** Prevalence studies cannot tell you what they missed. Our corpus should report its own coverage limits, not just counts.

## 8. Gaps / pre-emption risk

- **Not pre-empting:** no contracts, no failure corpus, no recovery, no decisions, no transfer.
- **Overlap:** harness configuration as attack surface and supply-chain review. Cite for the configuration-evidence dimension.
- **Risk:** reviewers may see "harness configuration" as the whole thesis. Clarify that we study *recovery contracts and their evidence*, not configuration scanning.

## 9. Verbatim anchors

- "We study 3,171 public GitHub repositories: 2,660 assembled setups and 511 skill collections." (p. 1, Abstract).
- "Unpinned MCP package declarations occur in 9.8% of setups, broad execution grants in 2.5%, and broad skill tool preapproval in 3.8%." (p. 1, Abstract).
- "runtime consequences and recall remain unmeasured." (p. 1, Abstract).
