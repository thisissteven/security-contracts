# Paper note — ref05: *When Errors Become Narratives*

## 1. Identity

- **Title:** When Errors Become Narratives: A Longitudinal Taxonomy of Silent Failures in a Production LLM Agent Runtime
- **Author:** Wei Wu (independent researcher)
- **Status:** Draft v0.3, June 2026
- **arXiv:** 2606.14589v1
- **Local artifact:** `prep/phase1/papers/ref05_silent_failures.pdf`; text `prep/phase1/text/ref05_silent_failures.txt`
- **Read depth:** Substantial. Abstract, §1–§3 (system, corpus, protocol), taxonomy definitions, and limitations read; incident narratives skimmed. Page citations are PDF pages.

## 2. Problem addressed

Long-running production LLM agent runtimes can fail while every automated indicator stays green. The paper studies **silent failures** — failures whose error signal never reaches a human in actionable form — and a new LLM-specific sub-class, **fail-plausible**, where the model turns a polluted error signal into fluent, confident narrative delivered to the user (pp. 1–2, Abstract and §1).

## 3. Corpus source and inclusion criteria

- **Setting:** one personal-assistant agent runtime in continuous production since March 2026: ~40 scheduled jobs, 8 LLM providers, a tool-governance proxy, a knowledge-base memory plane, 4,286 unit tests, 827 declarative governance checks (p. 1, Abstract; p. 5, §3.1).
- **Inclusion:** every incident between 2026-04-09 and 2026-06-02 that (a) reached production, (b) had a **silent phase** in which the system was failing while all automated indicators stayed green, and (c) was closed with a full postmortem. **22 incidents** qualify (p. 5, §3.2).
- **Unit:** the production incident, not a benchmark trace or task. A single incident may contain multiple distinct manifestations of the meta-pattern; the counter reached ≥28 across 22 incidents (p. 6, §3.4).
- **Selection bias acknowledged:** failures still silent today are absent; the corpus is not a random sample of all failures (p. 6, §3.3; p. 10 limitations).

## 4. What counts as reliable evidence

The paper's strongest contribution to our method is its **mandatory postmortem protocol**, required before any fix (p. 5, §3.2):

1. Full causal-chain diagram — timeline × layer × logic × architecture, with code-branch truth values annotated.
2. **Three-layer root cause:** trigger (external event), amplifier (architectural flaw that spread it), concealer (absence that hid it).
3. Timeline reconstruction with per-minute precision where logs allow.
4. Condition-combination analysis: why now and not before; which individually benign, long-latent conditions first co-occurred.
5. Feed the governance ontology: new invariants, meta-rule candidates, catalogue entry.

Reliability limits are stated explicitly: classification was done by the two system operators (human + AI collaborator) **without independent annotators**, so **no inter-annotator agreement is reported** (p. 6, §3.3). This is a lower evidence standard than ref04's double coding, but a richer causal standard (each case is a full causal chain, not a label).

## 5. How rules/taxonomies are induced

- Mechanism-oriented, not location-oriented: the location draft was discarded because the same mechanism recurred across unrelated jobs, while one mechanism-level defence immunized many locations (p. 6, §3.3).
- Iterative class derivation: each postmortem matched against existing "true root cause" column; two consecutive non-matches forced a class split or a new class; stable since mid-May 2026 over the last 9 incidents (p. 6, §3.3).
- Five classes: (A) environment/platform quirks, (B) design-assumption mismatches, (C) error swallowing/dilution, (D) chained hallucination/fabrication (fail-plausible), (E) operational omission/forensic blind spots (p. 1, Abstract; §4).
- Defences mature through a three-step path: point fix → meta-rule → mechanized scanner (p. 2, §1, contribution 4). This is a concrete model for turning one failure into a reusable rule, which is exactly our BU (bottom-up) contract construction.

## 6. Evaluation and transfer methodology

- **Longitudinal descriptive statistics:** incident latency (13 hours to 60 days), discovery channels (~70% human user-view; unit tests near 0%), and the trigger/amplifier/concealer structure (p. 1, Abstract; p. 2, §1).
- **Retrospective audit of 15 incidents:** declarative governance layer had **0% ex-ante prevention** but **87% ex-post regression blocking** — "audits are regression engines, not prediction engines" (p. 1, Abstract; p. 2, §1).
- **Sabotage validation:** deliberately break the system to prove each guard fires, because in a silent-failure regime an unvalidated detector is indistinguishable from a vacuous one (p. 3, §2.4; p. 2, §1).
- **No cross-harness transfer measurement.** It is a single-system case study; the author positions it as the longitudinal complement to horizontal multi-framework studies (p. 3, §1).

## 7. Claims relevant to cross-harness transferable security contracts

1. **Evidence can be present but not actionable.** The failure class is defined by the error signal not reaching a human in actionable form, even when logs exist somewhere (p. 6, §3.4). This directly motivates our HEM property *availability ≠ actionability*, and our "escalate on evidence gap" decision.
2. **The observer's view can be counterfeit, not merely blind.** Fail-plausible is worse than gray failure: the system feeds the human a confident false signal (pp. 1–2). A contract checker that trusts agent self-report would be vulnerable to exactly this; our thesis already forbids unverifiable self-report for core facts.
3. **Post-hoc audit is not prevention.** 0% ex-ante prevention vs 87% ex-post blocking is the strongest empirical argument for a **pre-effect** checker rather than a post-hoc audit/regression engine (p. 1, Abstract). This supports our hook-before-effect architecture and distinguishes us from ref23's audit-record approach.
4. **Seam failures dominate.** The longest-latency failures live between components (deployment topology, cross-script contracts, observer–observed coupling), where no test runs (p. 1, Abstract; §7). State-recovery contracts are precisely seam specifications.
5. **Rule maturation path** (point fix → meta-rule → mechanized scanner) is a usable coding dimension for our corpus: was the fix a local patch, a general rule, or an enforced check? This predicts whether a contract clause is likely to transfer.

## 8. Gaps / pre-emption risk

- **Not pre-empting:** single system, no public bug corpus across harnesses, no contract language, no adapter, no T1–T4. It is a reliability case study, not a transfer study.
- **Weak evidence standard for corpus construction:** no independent coding, no κ, selection on completed postmortems. We should borrow the protocol (causal chain, trigger/amplifier/conceiver, sabotage validation) but not the evidence grade; our corpus needs ref04-style double coding.
- **Pre-emption risk:** the phrase "audits are regression engines, not prediction engines" could be read as undermining our claim that a contract checker can prevent harm. We must distinguish: their governance layer was a set of declarative checks applied *after* incidents; our checker runs *before* the effect and can block. Their 0% is evidence for our architecture, not against it.
- **Terminology risk:** "silent failure" is used differently across communities. Define it operationally in the thesis and cite this paper for the fail-plausible sub-class only.

## 9. Verbatim anchors

- "Over an eight-week window we documented 22 incidents with full root-cause postmortems" (p. 1, Abstract).
- "a retrospective audit of 15 incidents found our declarative governance layer had a 0% ex-ante prevention rate but an 87% ex-post regression-blocking rate—audits are regression engines, not prediction engines." (p. 1, Abstract).
- "The corpus is every incident ... that (a) reached production, (b) had a silent phase ... and (c) was closed with a full postmortem. 22 incidents qualify." (p. 5, §3.2).
- "classification was performed by the two system operators (human + AI collaborator) without independent annotators, so we report no inter-annotator agreement" (p. 6, §3.3).
