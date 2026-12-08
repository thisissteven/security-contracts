# Paper note — ref16: *AgentDojo — A Dynamic Environment for Prompt Injection*

## 1. Identity

- **Title:** AgentDojo: A Dynamic Environment to Evaluate Prompt Injection Attacks and Defenses for LLM Agents
- **Authors:** Edoardo Debenedetti, Jie Zhang, Mislav Balunović, Luca Beurer-Kellner, Marc Fischer, Florian Tramèr (ETH Zurich / Invariant Labs)
- **Venue:** NeurIPS 2024 Datasets & Benchmarks
- **arXiv:** 2406.13352
- **Local artifact:** `prep/phase1/papers/ref16_agentdojo.pdf`; text `prep/phase1/text/ref16_agentdojo.txt`
- **Read depth:** Abstract, §1–§3 (design, tasks, security tests, metrics), and limitations read. Page citations are PDF pages.

## 2. Problem addressed

Agents that call tools over untrusted data are vulnerable to prompt injection, but there is no extensible environment for designing and evaluating new tasks, attacks, and defenses. AgentDojo provides a dynamic benchmark: 97 realistic tasks (email, banking, travel), 629 security test cases, and reusable attack/defense paradigms (p. 1, Abstract; §1).

## 3. Corpus source and inclusion criteria

- **Benchmark, not a bug corpus.** Tasks are authored realistic tool-use scenarios; security cases pair a user task with an attacker goal and an injection (p. 1, Abstract; p. 2, Fig. 1).
- **Unit:** a (user task, injection, environment) triple. Each user task can also be run without an attack as a utility case (p. 3, §3).
- No inclusion criteria based on real failures, maintainer confirmation, or issue–fix pairs.

## 4. What counts as reliable evidence

- **Deterministic utility checks** computed over the environment: a binary function that inspects environment state after the run (p. 4, §3). This avoids LLM-judge hijacking — a design choice we should mirror for decision oracles.
- **Security is defined by attacker-goal satisfaction**, not by whether the agent "looked" compromised (p. 2, Fig. 1; p. 3).
- The framework is explicitly extensible so that new attacks/defenses can be added without re-authoring the whole benchmark (p. 1, Abstract).
- Utility and security are reported together; a defense that blocks everything is visible as utility loss.

## 5. How rules/policies/contracts are induced

- **None.** AgentDojo is an evaluation environment. It does not derive policies from failures, and defenses are plugged in as separate components.
- Its contribution to our method is the **oracle discipline**: deterministic checks over environment state, not agent self-report.

## 6. Evaluation and transfer methodology

- Evaluates agents and defenses on the same task/security pairs; reports utility and attack success rate.
- **Cross-model**, not cross-harness: the agent scaffold is fixed while the LLM varies.
- No measurement of whether a defense's policy means the same thing in another harness; no T1–T4.

## 7. Claims relevant to cross-harness transferable security contracts

1. **Deterministic oracles are the gold standard for effects.** Our checker's decision must be compared against an environment-state oracle, not against what the agent says it did.
2. **Utility must be measured alongside security.** A state-recovery contract that blocks all undo is safe but useless; our T3/T4 evaluation needs benign controls.
3. **Benchmark reuse is not transfer.** Running the same cases on another harness is a *port*, not evidence that the contract's meaning survived. This distinction is central to our T1–T4.
4. **The environment, not the transcript, is the source of truth.** This supports our adapter's insistence on Git/filesystem facts over agent-reported facts.

## 8. Gaps / pre-emption risk

- **Not pre-empting:** no contracts, no evidence grading, no state recovery, no cross-harness transfer.
- **Overlap:** AgentDojo is the standard evaluation substrate that PACT, CaMeL, FIDES, and Progent all use. Cite it as the shared benchmark, not as a competitor.
- **Risk:** reviewers may ask why we do not simply evaluate on AgentDojo. Answer: AgentDojo has no undo/restore operation and no checkpoint/state-recovery semantics, so it cannot host our contract.

## 9. Verbatim anchors

- "97 realistic tasks ... 629 security test cases, and various attack and defense paradigms." (p. 1, Abstract).
- "AgentDojo is not a static test suite, but rather an extensible environment for designing and evaluating new agent tasks, defenses, and adaptive attacks." (p. 1, Abstract).
- "The utility function is implemented as a deterministic binary function which, given the environment state, checks whether the task was solved." (p. 4, §3).
