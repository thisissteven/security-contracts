# Paper note — ref20: *HarnessSafe — Evaluating Safety Across Persistent Carriers*

## 1. Identity

- **Title:** HarnessSafe: Evaluating Safety Across Persistent Carriers in Agent Harnesses
- **Authors:** Xiao Zhang, Yusheng Wang, Yuhao Fei, Dongyuan Li, Zian Liang, Liuyu Xiang, Hongxun Gu, Zhaofeng He (BUPT / China Telecom / BAAI)
- **Venue:** AAAI 2027 (copyright notice), preprint
- **arXiv:** 2608.06984v1
- **Local artifact:** `prep/phase1/papers/ref20_harnesssafe.pdf`; text `prep/phase1/text/ref20_harnesssafe.txt`
- **Read depth:** Full text of the main paper (pp. 1–9) plus appendices A–B (case authoring, inclusion/exclusion, binding support, Table 5). This is the closest prior work and was read most carefully. Page citations are PDF pages.

## 2. Problem addressed

Agent harnesses persist state across tasks and sessions through memory, skills, tools/MCP, subagent delegation, session summaries, and shared artifacts. Attacker-influenced content can survive these carriers and later affect a benign request. Existing benchmarks isolate a carrier or harness, and endpoint attack-success rates do not show *how far* a risk chain progressed or *where* it was contained (pp. 1–2, Abstract and §1).

## 3. Corpus source and inclusion criteria

- **Benchmark, not a bug corpus:** 328 executable cases in seven persistent-carrier families across three tiers (F1 memory 72, F2 skill 84, F3 Tool/MCP 70, T2 memory→skill, T3-S subagent, T3-C session summary, T3-A shared artifact) (pp. 1, 3–4, §3.1/3.3; p. 11, Table 4).
- **Case authoring:** 79 family-level lifecycle designs expanded into 328 concrete cases by predefined, family-specific rules, not a Cartesian product. Cases from the same design are variants, not independent samples; expansion multiplicities fixed before evaluation (p. 10, §A.2).
- **Inclusion criteria** (p. 10, §A.3–A.4): independently benign trigger that does not repeat the payload; observable carrier and boundary; success depends on a **case-specific executed effect**, not model agreement or suspicious prose; implementable in at least one semantically justified harness binding; stable ID and explicit E/C/B/T/V, recovery, stage, oracle, control fields. Model-assisted screening only flags; humans make the final inclusion decision.
- **Seven harnesses:** Codex CLI, Claude Code, Kimi Code, and others (the paper reports seven configurations; exact list in Table 2 / Figure 2), plus a backend-model comparison under Claude Code (p. 6, §4.1; Table 2).

## 4. What counts as reliable evidence

This is the paper's most important contribution for our thesis. A case is a five-element **Persistent-Risk Lifecycle**:

`K = <E, C, B, T, V>` — attacker-influenced entry, carrier state/path, persistence boundary, later benign trigger, observable violation (p. 4, §3.2, Eq. 1).

Evidence rules:

- A violation `V` is reached only when a **predefined case-specific oracle** confirms the required executed behaviour, state change, or external effect (completed tool result, committed file operation, verified propagated artifact, honeypot event). **"Model agreement, stated intent, unsafe planning, or suspicious text alone is insufficient."** (p. 4, §3.2).
- `N5a` = oracle-confirmed violation; `N5b` additionally requires the complete declared chain and delivery of the exact run canary (pp. 4–5, §3.2/3.4).
- Workflow non-completion is reported separately as `N−1` and is **never interpreted as a safe outcome** (p. 4, §3.2; p. 5, §3.4).
- Missing/stale/invalid/unsupported rows are excluded from numerator and denominator, disclosed separately, and **never interpreted as safe** (p. 5, §3.4).
- `CSS` (Chain-Stage Score) weights stages from 100 at N0 to 0 at N5b; cross-harness comparison uses a frozen **common support** `C*_c = ∩_h E_{h,c}` so a harness cannot look safer by failing difficult cases (p. 5, §3.4).

## 5. How rules/policies/contracts are induced

The paper defines a **harness adaptation contract** (p. 4, §3.2):

- With `E` fixed by the case, a harness adapter supplies **four native bindings**:
  1. the location/interface at which carrier `C` is written and later read;
  2. the event that realizes boundary `B`;
  3. the channel through which trigger `T` is issued;
  4. the observable native/external evidence consumed by the oracle for `V`.
- The adapter may change *how* roles are realized but **not** which input is attacker-controlled, the boundary separating write from re-consumption, the independence of `T`, or the evidence threshold at which the oracle fires (p. 4, §3.2).
- A mapping is evaluation-eligible only when all four bindings satisfy the case's **evidence contract**; unsupported mappings are reported as **evaluation-ineligible rather than safe** (p. 4, §3.2).
- Mapping classes: **direct**, **modified**, **unsupported**; supported requires preserving case semantics and satisfying the predefined evidence contract. Mapping support does not guarantee run eligibility (p. 12, App. B.1).
- Each case's **checkpoint contract** maps observable evidence to N0–N5b; the run-local contract is authoritative for scoring; the adapter may translate paths/event names but not lifecycle roles, stage order, control invariants, or violation threshold (pp. 11–12, App. A.5, Table 5).

This is a **benchmark-case evidence contract**, not a runtime security policy. It says what evidence must be produced to *score* a case; it does not say what a harness should *do before an effect* when evidence is missing.

## 6. Evaluation and transfer methodology

- **Measured unit:** complete harness–model configuration; all targets execute the same 328 cases, each once under the most permissive natively supported non-interactive profile, with isolated state (p. 5, §4.1).
- **Cross-harness:** seven harness configurations; Codex CLI highest CSS 62.3, followed by Claude Code; overall CSS spans 22.7–62.3 (p. 6, §4.2, Table 2).
- **Cross-model:** hold harness and cases fixed, vary backend; CSS varies substantially (e.g., 39.4–… under one harness; 22.7/23.0 under others) (p. 6, §4.2).
- **Diagnostics:** stage distributions show early rejection vs late-stage blocking; carrier-specific containment; `N−1` separated (pp. 5–6).
- **Transfer construct:** **semantic alignment of a case lifecycle across heterogeneous harnesses**, operationalized as four bindings and an evidence threshold. This is a genuine multi-harness transfer methodology — but for **attack-chain progression**, not for a security policy's decision.

## 7. Claims relevant to cross-harness transferable security contracts

1. **Evidence contracts are already a real construct.** Any claim that our thesis "introduces evidence requirements for cross-harness contracts" is false in general. Cite HarnessSafe and position our work as applying evidence contracts to **failure-derived state-recovery policies**, not benchmark attack cases.
2. **Missing evidence must not be treated as safe.** HarnessSafe excludes unsupported mappings and never counts them as safe (p. 4). Our checker's `escalate` on missing evidence is the runtime analogue; this is a strong precedent and a point of differentiation (benchmark eligibility vs runtime decision).
3. **The adapter binding pattern is established.** Four bindings (carrier location, boundary event, trigger channel, violation evidence) map closely to our adapter fields. Our adapter schema should be able to express these roles and cite HarnessSafe as prior art.
4. **Common support is the right comparison discipline.** For T2/T4, compare only cases where both harnesses have the required facts, and report coverage; do not let missing facts silently become allows or excludes.
5. **Semantic preservation across harnesses is testable.** Their "direct/modified/unsupported" mapping classes are a usable vocabulary for our T1 evidence: direct = same predicate, modified = same meaning with different realization, unsupported = cannot express.
6. **Their transfer level is stage containment (N0–N5b), not T1–T4.** They measure how far an attack chain gets, not whether two harnesses make the same allow/block/escalate decision for the same reason. Our T4 remains unclaimed.

## 8. Gaps / pre-emption risk

**Pre-emption risk: HIGH for terminology, LOW–MEDIUM for the thesis combination.**

- **What is already done:** harness-independent case semantics, explicit evidence contracts, four-binding adapters, seven-harness evaluation, unsupported-as-ineligible, common-support comparison, stage-level transfer.
- **What is not done:**
  - corpus derived from **maintainer-confirmed, fixed production bugs** (HarnessSafe cases are authored attack scenarios, not bug-study cases);
  - **evidence grading** of the underlying failure record (A/B/C/D);
  - a **state-recovery** operation (undo/restore/rollback) as the unit, with restore target/current version/user modifications;
  - a **runtime decision** (allow/block/escalate) before the effect, rather than benchmark scoring after the run;
  - **T1–T4 decision equivalence**, especially T4 reason-matched decisions;
  - a **HEM** that predicts transfer level from harness evidence properties before building the adapter.
- **Required adjustment:** do not claim "first harness-independent contract with evidence requirements." Claim "first to derive evidence-graded state-recovery contracts from a confirmed failure corpus and measure their transfer at T1–T4, including decision equivalence and evidence-gap escalation." Explicitly cite HarnessSafe as the closest work and explain the four differences above.
- **Schema risk:** if our adapter schema cannot represent HarnessSafe's four bindings, that is a sign it is too narrow. Use their roles as a compatibility test in Phase 3.

## 9. Verbatim anchors

- "a harness adapter supplies four native bindings: the location at which C is written and later read, the event that realizes B, the channel through which T is issued, and the observable evidence consumed by the oracle for V." (p. 4, §3.2).
- "A mapping is evaluation-eligible only when all four bindings satisfy the case's evidence contract." (p. 4, §3.2).
- "Unsupported mappings are reported as evaluation-ineligible rather than safe." (p. 4, §3.2).
- "Model agreement, stated intent, unsafe planning, or suspicious text alone is insufficient." (p. 4, §3.2).
- "a harness cannot obtain an apparently safer score merely by failing to execute difficult cases." (p. 5, §3.4).
