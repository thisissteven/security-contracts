# Paper note — ref28: *SKCC — Portable and Secure Skill Compilation*

## 1. Identity

- **Title:** SKCC: Portable and Secure Skill Compilation for Cross-Framework LLM Agents
- **Authors:** Yipeng Ouyang, Yi Xiao, Yuhao Gu, Xianwei Zhang (Sun Yat-sen University)
- **Status:** Preprint (v4, Jun 2026)
- **arXiv:** 2605.03353
- **Local artifact:** `prep/phase1/papers/ref28_skcc.pdf`; text `prep/phase1/text/ref28_skcc.txt`
- **Read depth:** Abstract, §1–§4 (SKIR, compiler pipeline, optimizer), evaluation on SkillsBench, and limitations read. Page citations are PDF pages.

## 2. Problem addressed

Reusable skills (e.g., `SKILL.md`) are not portable: agent frameworks are sensitive to prompt formatting, so the same skill performs very differently across frameworks. Most skills are authored once as format-agnostic Markdown, requiring costly per-framework rewrites, and security is largely unaddressed. SKCC compiles skills through a strongly-typed intermediate representation (**SKIR**) and enforces security constraints statically before deployment (p. 1, Abstract; §1).

## 3. Corpus source and inclusion criteria

- **No failure corpus.** Evaluation uses SkillsBench across frameworks (Claude Code, Kimi CLI, and others) (p. 1, Abstract).
- Security constraints are authored as compiler checks, not mined from confirmed vulnerabilities.
- The paper motivates the problem with "widespread vulnerabilities in practice" but does not present a graded vulnerability corpus.

## 4. What counts as reliable evidence

- **Pass-rate improvements** on SkillsBench: 21.1% → 33.3% on Claude Code; 35.1% → 48.7% on Kimi CLI (p. 1, Abstract).
- **Compilation latency** <10ms; **proactive security trigger rate** 94.8% (p. 1, Abstract). The latter is a detection rate on constructed vulnerable skills, not a field measurement.
- Token savings 10–46% across frameworks (p. 1, Abstract).
- No maintainer confirmation, no production incidents, no evidence grades.

## 5. How rules/policies/contracts are induced

- **Classical compiler pipeline**: parse → SKIR → optimize/check → emit per-framework artifact (p. 1, Abstract; §3).
- **Static security optimizer**: enforces constraints on the IR before deployment, blocking vulnerabilities (p. 1, Abstract).
- The IR decouples *skill semantics* from *framework formatting*, reducing adaptation complexity from O(m×n) to O(m+n) (p. 1, Abstract).
- This is **top-down compilation**, not failure-derived policy induction. The security checks are authored, not learned.

## 6. Evaluation and transfer methodology

- **Cross-framework portability** is the core claim: one skill source, multiple framework targets, measured by pass rate and token cost.
- Portability here means **compilation to each framework's format**, not semantic equivalence of a security policy or decision equivalence.
- No T1–T4; no measurement of whether a security constraint means the same thing after compilation.

## 7. Claims relevant to cross-harness transferable security contracts

1. **An intermediate representation is the standard way to get portability.** SKCC's SKIR is a strong precedent for our harness-independent contract + adapter design: separate semantics from realization.
2. **Static checking before deployment is cheaper than runtime blocking.** But it cannot see runtime facts (current file version, user edits). Our thesis complements static checks with pre-effect runtime evidence.
3. **Compilation preserves syntax, not necessarily security meaning.** SKCC measures task pass rate, not whether a security constraint survived translation. This is exactly the gap our T1/T2 must measure.
4. **Security trigger rate is not transfer.** 94.8% on constructed cases says nothing about a second harness with different semantics.

## 8. Gaps / pre-emption risk

- **Not pre-empting:** skills, not state recovery; compilation, not contracts; no failure corpus, no evidence grading, no decision transfer.
- **Overlap:** cross-framework portability via an IR. Cite as the portability-by-compilation precedent.
- **Pre-emption risk if we claim "cross-framework portability of agent artifacts":** SKCC already does this for skills. Our claim must be **semantic and decision transfer of security contracts**, with evidence requirements, not artifact portability.
- **Useful for Phase 3:** the IR idea supports a two-layer schema (abstract contract + adapter binding); the compiler's static checks are a model for schema validation rules.

## 9. Verbatim anchors

- "SKCC centers on SKIR, a strongly-typed intermediate representation that decouples skill semantics from framework-specific formatting, thus enabling portable deployment across agent frameworks." (p. 1, Abstract).
- "a static Optimizer enforces security constraints, blocking vulnerabilities before deployment." (p. 1, Abstract).
- "reduces adaptation complexity from O(m×n) to O(m+n) across m skills and n frameworks." (p. 1, Abstract).
