# Paper note — ref25: *Compositional Safety Failures in Harness Evolution*

## 1. Identity

- **Title:** Compositional Safety Failures in Harness Evolution: Identification and Runtime Monitoring
- **Authors:** Zhixiang Zhang, Zesen Liu, Wai Ip Lai, Hongxu Chen, Dongdong She (HKUST)
- **Status:** Preprint (v3, Oct 2026)
- **arXiv:** 2609.33123
- **Local artifact:** `prep/phase1/papers/ref25_compositional.pdf`; text `prep/phase1/text/ref25_compositional.txt`
- **Read depth:** Abstract, §1–§2 (failure definition, examples), §3–§5 (hypergraph, monitoring), evaluation, and limitations read. Page citations are PDF pages.

## 2. Problem addressed

Self-evolving harnesses update persistent components (memory, prompts, skills, tools). Individually safe, utility-preserving updates can be unsafe **in combination**. The paper identifies compositional safety failures across three benchmarks and proposes a typed hypergraph + runtime monitor to check only the interaction neighborhood affected by a change (p. 1, Abstract; §1).

## 3. Corpus source and inclusion criteria

- **Failure discovery corpus:** compositions of component updates evaluated on AgentDojo, Agent-SafetyBench, and ASB. 43 pairwise failures and 18 irreducible 3-way failures (p. 1, Abstract; p. 2, §1).
- **Eligibility:** a "panel" of component updates where each single update and each proper subset is safe, but the full composition is unsafe (p. 2, §1; p. 5, §3).
- The underlying tasks/attacks come from existing benchmarks; failures are **constructed by composition**, not mined from issue trackers.
- No maintainer-confirmed production bugs.

## 4. What counts as reliable evidence

- **Execution-level evidence** that the unsafe behaviour occurs only in the composed configuration, with the singleton and pairwise controls remaining safe (p. 5, §3). This control structure is a model for causal claims.
- **Composition Failure Rate (CFR)** across eligible panels: e.g., 18.18% (11 eligible panels) on one benchmark, 1.53% (19/1,243) on ASB (p. 5, §3). The paper cautions that cross-benchmark CFR comparisons are not meaningful because task distributions differ (p. 5).
- **Runtime monitor** checks only the interaction neighborhood, with an LLM filtering candidate interactions using component states and provenance (p. 6, §4).
- **Residual failures** are reported; the monitor does not claim completeness (p. 2, §1).

## 5. How rules/policies/contracts are induced

- **Interaction hypergraph construction**: nodes are versioned component states; hyperedges are safety-relevant higher-order interactions, supported by observed execution evidence or interaction inference (p. 7, §4).
- **Incremental update**: when a component changes, only the neighborhood is recomputed, not the global composition space (p. 1, Abstract; p. 7, §4).
- **Runtime monitoring** uses the hypergraph to decide which interaction checks to run. This is a *check-selection* mechanism, not a contract language.
- It borrows the "individually safe, jointly unsafe" composition pattern from software systems (p. 1–2).

## 6. Evaluation and transfer methodology

- Three benchmarks, component-update panels, CFR and utility/cost metrics (p. 1, Abstract; §5).
- No cross-harness port of the same contract; the "harness evolution" is within a harness, not across harness architectures.
- No T1–T4.

## 7. Claims relevant to cross-harness transferable security contracts

1. **Local safety does not compose.** A contract that is valid for each operation in isolation may fail when operations interact (e.g., undo + user edit + checkpoint restore). Our contract schema may need an explicit `composition`/`interaction` field, or at least a documented assumption that contracts are checked per operation.
2. **Check only the affected neighborhood.** This is a practical scalability lesson for a cross-harness checker: do not re-evaluate all facts, only those touched by the operation.
3. **Provenance-bearing component states are necessary** for interaction inference. Same evidence premise as our adapter.
4. **Residual failures must be reported.** A monitor that claims complete coverage is not credible; our gate should report uncovered interaction classes.

## 8. Gaps / pre-emption risk

- **Not pre-empting:** no failure-derived contracts, no evidence grading, no recovery operation, no cross-harness transfer.
- **Overlap:** runtime monitoring of harness evolution with provenance. Cite as adjacent.
- **Pre-emption risk if we claim "runtime monitoring of harness safety":** this paper does exactly that for compositional updates. Narrow our claim to **state-recovery contracts** and **transfer measurement**.
- **Design implication:** if our contract schema has no way to express "this contract assumes no concurrent harness evolution", that is a schema gap to record in Phase 3.

## 9. Verbatim anchors

- "we identify 43 pairwise and 18 irreducible 3-way compositional safety failures." (p. 1, Abstract).
- "two individual component updates can remain safe but become unsafe when jointly activated." (p. 1, §1).
- "the hypergraph updates only the interaction neighborhood of the changed states rather than reconstructing the global composition space." (p. 1, Abstract).
