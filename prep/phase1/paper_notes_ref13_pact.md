# Paper note — ref13: *PACT — Provenance-Aware Capability Contracts*

## 1. Identity

- **Title:** The Granularity Mismatch in Agent Security: Argument-Level Provenance Solves Enforcement and Isolates the LLM Reasoning Bottleneck
- **Authors:** Linfeng Fan, Ziwei Li, Yuan Tian, Yichen Wang, Rongsheng Li, Xiong Wang
- **Status:** Preprint
- **arXiv:** 2605.11039v1
- **Local artifact:** `prep/phase1/papers/ref13_pact.pdf`; text `prep/phase1/text/ref13_pact.txt`
- **Read depth:** Substantial. Abstract, §1–§3 (threat model, contract definition, provenance/checking), evaluation and limitations read; proofs and appendices skimmed. Page citations are PDF pages.

## 2. Problem addressed

Tool-level defenses are too coarse for mixed-trust workflows: external content may legitimately fill a summary argument but must not determine a recipient, command, path, or credential. PACT reframes agent security as **authority binding** and enforces trust at the **argument level** of a tool call (pp. 1–2, Abstract and §1).

## 3. Corpus source and inclusion criteria

- **No bug corpus.** The paper does not mine issues or postmortems. Its evidence is:
  - a **mixed-trust diagnostic suite** built to isolate the mechanism (oracle provenance);
  - **AgentDojo** full deployments across five models;
  - a 7-day deployment study with 280 cases (p. 9, §6).
- **Threat model:** autonomous function-calling agent; attacker controls untrusted tool outputs; goal is to make untrusted content bind an authority-bearing argument (p. 4, §3.1).
- **Inclusion logic:** diagnostic cases are constructed to separate benign mixed-trust use from authority hijacking; benchmark cases are the standard AgentDojo task/security pairs (pp. 7–8).

## 4. What counts as reliable evidence

- **Three evidence levels** are explicitly named (p. 2, §1):
  1. controlled mechanism evaluation under **oracle provenance** — establishes that the enforcement rule works when provenance/contracts are correct;
  2. **full AgentDojo deployment** — tests whether the advantage survives automatic provenance inference and contract synthesis;
  3. **ablations** — remove semantic roles or cross-step provenance to isolate necessity.
- **Trusted computing base:** runtime monitor, tool contracts, provenance-preserving framework, trusted discharge procedures at L3; assumes conservative provenance propagation and contracts that encode intended authority semantics. Errors in synthesis/inference are acknowledged as outside the guarantee (p. 5, §3.1).
- **Residual errors are attributed, not hidden:** deployment errors concentrate in role assignment and provenance inference, which the paper calls the remaining bottleneck (p. 2, §1; p. 9).
- **Contract precision is a first-class evidence variable:** L0–L3 move from opaque blocking to certified routing; coarser contracts are safe but over-block, finer contracts recover utility (pp. 5–6, §3.1).

## 5. How rules/policies/contracts are induced

- A tool contract for tool `t` with `k` arguments is a tuple `(ℓ, {a_i}, o)`: precision level `ℓ ∈ {L0,L1,L2,L3}`, per-argument semantic role `a_i` (target, command, credential, content, …), and an `OutputSpec` `o` assigning provenance/trust to outputs (p. 5, §3.1, "Argument-Level Contracts").
- **Roles are the policy interface**, not a linguistic taxonomy: they separate arguments that direct authority from arguments that legitimately carry content (p. 5).
- **Provenance lattice:** `TRUSTED > USER > TOOL_OUTPUT > EXTERNAL`; every runtime value carries a provenance tag; combination propagates provenance (pp. 5–6, §3.2).
- **Checking:** immediately before tool execution, each argument's origin is checked against the trust requirement induced by its role; violation blocks the call (p. 6, Algorithm 1).
- **Contract synthesis:** automatic inference of roles/provenance is the deployment bottleneck; the paper treats it as a separate learned/LLM step and measures its errors (p. 9; p. 14 limitations).
- This is the closest prior art to a **harness-independent contract with explicit evidence requirements** in the tool-call boundary. But the contract is about *argument authority*, not state-recovery pre/postconditions, and it is not evaluated across harness architectures.

## 6. Evaluation and transfer methodology

- **Mechanism:** under oracle provenance, PACT achieves 100% utility and 100% security on mixed-trust diagnostic suites; flat invocation-level monitors incur false positives and/or false negatives (p. 1, Abstract; p. 7).
- **Deployment:** AgentDojo, five models. On the three strongest models, 100% security while recovering 38.1–46.4% utility, 8–16 points above CaMeL at the same security level (pp. 1, 8).
- **Precision sweep:** security stays 100% across L0–L3 while utility rises from 8.3% at L0 to 58.3% at L3 on the diagnostic suite (p. 8).
- **Ablations:** removing semantic roles collapses benign utility by ~60 points; removing cross-step provenance reduces security from 100% to 80% (p. 9).
- **Latency:** P99 below 272 µs, negligible relative to LLM API latency (p. 9).
- **Transfer:** none across harnesses. "Deployment" means one agent framework on AgentDojo, not a second harness with different state/checkpoint architecture.

## 7. Claims relevant to cross-harness transferable security contracts

1. **Contracts can be gradual.** A contract has a precision level; coarser contracts are safe but over-block, finer contracts recover utility. This is a strong design idea for our contract schema: allow a contract to declare its evidence/role precision, and report the precision at which it transfers.
2. **The evidence requirement must be explicit and role-specific.** PACT's per-argument trust requirement is the tool-call analogue of our per-fact evidence requirement. It shows that "which fact, at what granularity, from what source" is a tractable contract interface.
3. **Enforcement requires provenance, not self-report.** PACT tracks value provenance across replanning; it does not ask the model whether an argument is safe. This supports our rule that core facts must come from authoritative harness/Git state, not agent self-report.
4. **Residual failures localize to contract synthesis.** This is directly analogous to our expected finding that failures localize to evidence gaps or granularity mismatches, not to the checker logic. It gives us a vocabulary for T2 failure diagnosis.
5. **Contract precision is not the same as transfer level.** PACT's L0–L3 is a *policy precision* axis; our T1–T4 is a *transfer* axis. Do not conflate them. A useful thesis table could cross-tabulate precision × transfer level.

## 8. Gaps / pre-emption risk

- **Terminology overlap is high.** "Capability contracts", "role-specific trust contract", and "contract synthesis" are established. Our thesis must not claim to invent contract-based agent security. The novelty is the **state-recovery boundary + evidence-graded failure corpus + T1–T4 transfer measurement**.
- **Different boundary:** PACT mediates tool arguments; we mediate undo/restore/rollback operations and their effects on the workspace. PACT has no notion of restore target, current file version, or user subsequent modifications.
- **Different evidence source:** PACT's provenance is runtime-taint evidence; ours is repository/checkpoint/filesystem evidence with version identity. The trust lattice is inspirational but not directly reusable (file paths and commit diffs need their own authority model).
- **No bug-study grounding:** PACT's cases are synthetic/benchmark, not maintainer-confirmed production bugs. It cannot tell us which contracts are worth writing.
- **Pre-emption risk if we claim "argument-level" novelty:** we are not doing argument-level provenance; say so explicitly and position PACT as complementary (tool-call boundary) rather than competing.

## 9. Verbatim anchors

- "PACT ... assigns semantic roles to tool arguments, tracks value provenance across replanning steps, and checks whether each argument's origin satisfies its role-specific trust contract." (p. 1, Abstract).
- "Each tool is equipped with an argument-level contract assigning semantic roles such as target, command, credential, and content." (p. 2, §1).
- "L0–L3 contract precision moves from opaque blocking to certified routing, while the trust lattice orders sources as TRUSTED > USER > TOOL_OUTPUT > EXTERNAL." (p. 4, Figure 2 caption).
- "The remaining deployed errors concentrate in role assignment and provenance inference, identifying the next bottleneck." (p. 2, §1).
