# Paper note — ref24: *Towards Portable Specification of the Agent Harness*

## 1. Identity

- **Title:** Towards Portable Specification of the Agent Harness
- **Authors:** Nicolas Gertler, Claudio Novelli, Luciano Floridi (Yale Digital Ethics Center / University of Bologna)
- **Status:** Perspective / preprint
- **arXiv:** 2610.40917
- **Local artifact:** `prep/phase1/papers/ref24_portableharness.pdf`; text `prep/phase1/text/ref24_portableharness.txt`
- **Read depth:** Full main text read (pp. 1–10), including the eight components, the specification table, and the security discussion. Page citations are PDF pages.

## 2. Problem addressed

"The harness" has no settled definition, yet it determines what a model can do and how it fails. The paper decomposes the harness into **eight functional components** and proposes a **portable specification framework** recording which model ran in which harness, versioned across releases and even within a run (p. 1, Abstract; §1).

## 3. Corpus source and inclusion criteria

- **No empirical corpus.** This is a conceptual/policy paper: it reviews prior decompositions, legal documentation duties (EU AI Act, Colorado, South Korea), and documented incidents (rug-pull, tool-schema poisoning, execution-record spoofing) (pp. 1–3; §"Security failures arise in harness components").
- Evidence is documentary and illustrative, not a systematic case collection.
- The eight components are derived by functional analysis and checked against existing schemes (CAR, HarnessCard, a six-component survey taxonomy, and Pan et al.'s six-part specification) (p. 6).

## 4. What counts as reliable evidence

- **A versioned harness record**: model pairing, release identity, and records of changes made during a run (p. 4, Table 1/Table 2).
- **Separation of control surfaces**: sandboxing sets the enforceable execution boundary; permissions determine which actions within that boundary need approval. A single "security layer" field cannot distinguish a permission failure from a sandbox escape (p. 5–6). This is a precise argument for why coarse harness metadata is insufficient.
- **Documented incidents** are used as existence proofs, not as graded evidence.
- The paper is explicit that current model cards and agent cards do not establish the sequence of effective configurations within a run (p. 1, Abstract).

## 5. How rules/policies/contracts are induced

- **Functional decomposition** into eight components grouped into cognitive (orchestration, context, tools, operational knowledge), control (sandboxing, permissions), and assurance (verification, runtime) (p. 7, Fig. 1).
- **Specification schema**: a small mandatory core plus extensible domain profiles, with retention criteria applied to candidate fields (p. 6).
- It explicitly places **contracts** as cutting across components, and notes that Pan et al.'s contracts include permission boundaries while low-level execution/sandbox enforcement sits in the runtime (p. 6).
- No runtime decision logic, no evidence requirements per fact, no contract language.

## 6. Evaluation and transfer methodology

- No empirical evaluation. The argument for portability is conceptual: components "keep the same meaning from one implementation to the next" and can be versioned independently (p. 3).
- It cites large cross-harness performance differences (e.g., same model 2% vs 12% on SWE-Bench Mobile) as motivation, but does not measure semantic transfer of a policy.
- No T1–T4.

## 7. Claims relevant to cross-harness transferable security contracts

1. **Harness identity must be versioned.** A contract can only be evaluated against a *specific* harness configuration; "Aider" or "Claude Code" is not a sufficient identity. Our adapter should record harness name + version + configuration + model.
2. **Control surfaces must not be collapsed.** Sandbox boundary vs permission policy are different facts; a contract that needs "was this path writable" cannot be satisfied by "the harness has a permission system".
3. **Contracts cut across components.** This supports our decision to define a harness-independent contract and push realization into an adapter, rather than baking contracts into a component taxonomy.
4. **Self-modification within a run** (agents editing their own tools/config) means the harness identity can change mid-run. Our evidence model should record the harness version at the time of the operation, not just at session start.

## 8. Gaps / pre-emption risk

- **Not pre-empting:** no security contracts, no failure corpus, no decisions, no transfer measurement. It is a specification/disclosure proposal.
- **Overlap:** harness decomposition and versioned harness records. Cite for the definition of "harness" and for configuration identity.
- **Pre-emption risk if we claim "harness-independent specification":** this paper proposes portable harness specification. Our claim must be narrower: portable **security contracts with evidence requirements**, not portable harness description.
- **Useful for Phase 3:** the "small mandatory core + extensible profiles" design is a good pattern for our schemas; the sandbox/permission distinction should appear in adapter fact names.

## 9. Verbatim anchors

- "we decompose the harness into eight functional components that can be specified and compared across systems, and we propose a portable specification framework that records which model ran in which harness." (p. 1, Abstract).
- "sandboxing sets the enforceable execution boundary, while permissions determine which actions within that boundary the agent may take without asking." (p. 5–6).
- "Contracts cut across components." (p. 6).
