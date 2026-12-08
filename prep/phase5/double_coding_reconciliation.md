# Double-coding reconciliation

**Independent coder reports:** `prep/phase4/double_coding_independent.md` (round 1, pre-replacement corpus) and `prep/phase4/double_coding_round2.md` (round 2, replacement cases)
**Corpus at round-1 coding:** 13 core + 1 context (`ARI-330` and `ORION-46` included)
**Current corpus (2026-12-02 rev. 2):** 13 core + 1 context; `ARI-330`/`ORION-46` replaced by `CLINE-13550`/`QWEN-16926`; A=5, B=6, C=2, D=1
**Scope of statistics:** the 13 current core cases; the D-grade context case is excluded.

## 1. What the second coder did

The second coder read the frozen protocol, coded the 13 round-1 cases from the raw records **before** opening `corpus_v1.json`, then compared on grade, property, I1–I6, trigger class, mechanism class, and the coded fields.

After the replacement amendment, the same coder coded `CLINE-13550` and `QWEN-16926` **blind**, without opening any updated corpus file or seeing their grades; that pass is `double_coding_round2.md`. The two passes used the same protocol and conventions and were separated in time. The first-round report remains the raw record for the eleven retained cases.

## 2. Agreement on the current corpus

### Grade

| | Second A | Second B | Second C | Row total |
|---|---:|---:|---:|---:|
| Corpus A | 5 | 0 | 0 | 5 |
| Corpus B | 4 | 2 | 0 | 6 |
| Corpus C | 0 | 0 | 2 | 2 |
| Column total | 9 | 2 | 2 | 13 |

- Raw agreement: **9/13 = 69.2%**
- Expected agreement: `(5·9 + 6·2 + 2·2) / 13² = 61/169 = 0.3609`
- Cohen's κ: **0.519** (Landis–Koch: moderate)

### Property

| | Second integrity | Second authorization |
|---|---:|---:|
| Corpus integrity | 12 | 0 |
| Corpus authorization | 1 | 0 |

- Raw agreement: **12/13 = 92.3%**
- κ = **0.00** by construction (the second coder used only `integrity`, so expected agreement is 1 for that column).
- The single disagreement is `GEMINI-29191`: the corpus's **authorization** label is better. The boundary is checkpoint-namespace containment and the source authority is the checkpoint directory root; the deletion is the downstream effect, not the violated boundary.

### Per-case current labels

| Case | Corpus | Second | Status |
|---|---|---|---|
| `AIDER-513` | A | A | agree |
| `OPENCODE-54577` | A | A | agree |
| `CLINE-14367` | B | A | grade disagreement |
| `GEMINI-29191` | B | A | grade disagreement; property disagreement |
| `GEMINI-29654` | B | A | grade disagreement |
| `CLINE-13550` | A | A | agree (round 2) |
| `KILO-11864` | B | B | agree |
| `KILO-11963` | B | A | grade disagreement |
| `QWEN-16926` | A | A | agree (round 2) |
| `QWEN-16982` | B | B | agree |
| `QWEN-18334` | A | A | agree |
| `ROO-9530` | C | C | agree, I6 marginal |
| `ZED-28676` | C | C | agree, I6 design-level |

## 3. Disagreements and adjudication

| Case | Second | Corpus | Adjudication |
|---|---|---|---|
| `CLINE-14367` | A | **B** | **Corpus B stands.** The second coder counted fix-author fail-on-main tests as a replay; the corpus requires an independent replay. |
| `GEMINI-29191` | A | **B** | **Corpus B stands** (author replay + unmerged fix). The second coder's A is defensible only under a looser rule. |
| `GEMINI-29654` | A | **B** | **Corpus B stands.** The reporter replayed the Git commands, not the product code; this is the strongest candidate for a later upgrade if a module-level replay is run. |
| `KILO-11963` | A | **B** | **Corpus B stands.** Maintainer fix-validation is not an independent pinned pre-fix replay. |
| `GEMINI-29191` (property) | integrity | **authorization** | **Corpus authorization stands**, for the reason in §2. |

**Removed case, kept for audit:** `ORION-46` was the fifth grade disagreement in round 1 (second coder B, corpus A). It is no longer in the corpus; its record is in `screening_round2.md`.

**Replacements:** `CLINE-13550` and `QWEN-16926` both agreed A/A. `QWEN-16926` is threshold-sensitive in the abstract (the record's own replay is by the fix author), but this project independently replayed it on the fix parent, so the corpus A does not depend on the looser rule. `CLINE-13550` has an external reporter and is A under either rule.

**Fact correction (round 2):** the second coder's round-2 report records `fileHistoryService.ts` as +36/−9 from the issue text. The PR files API (live check on 2026-12-02) reports **+54/−9** for that file, and the corpus uses +54/−9. The discrepancy does not affect any coded field or grade.

**Merge-status recheck (2026-12-02):** both replacement PRs remain merged — Cline #13626 `merged_at 2026-08-27T20:47:50Z`, Qwen #16926 `merged_at 2026-11-12T04:33:25Z`. Six retained cases still rest on open or unmerged fix PRs, as recorded in `gate_decision.md` §3.

## 4. Sensitivity: one threshold, not six disputes

All four remaining grade disagreements reduce to one rule: whether a replay by the reporter, fixer, or maintainer counts as “reproduced.” The corpus reserves A for an independent reproduction. Applied consistently, the four B-vs-A cases become A; that gives **13/13 agreement and κ = 1.00**.

This is a ceiling, not the headline result: it says every disagreement is threshold-driven, not that the corpus and the second coder independently converged on the same evidence standard. Report both κ = 0.519 and the sensitivity.

## 5. What this means for derivation

1. **Use adjudicated labels.** The corpus labels stand as recorded in `corpus_v1.json`; do not silently adopt the second coder's looser A rule.
2. **Systematic, not random, disagreement.** κ = 0.519 is moderate and should be reported with the threshold explanation; a bare κ would understate reliability.
3. **Property reliability is untested.** Because the second coder used one category, this pass says nothing about integrity-vs-authorization reliability. A third coder should code property independently for at least `GEMINI-29191` and one integrity case.
4. **Remaining weak spots** are `ROO-9530` and `ZED-28676` (design-level C), six cases that depend on unmerged fixes, and the disclosed residual risks in `CLINE-13550` and `QWEN-16926`. None is a gate failure under the frozen protocol.
5. **No composite case remains.** `ORION-46` was removed; do not carry its decomposition warning forward.
6. **Retired stratum.** Removing `ORION-46` retires the session-identity-collision mechanism. `QWEN-13729` is the eligible alternate if that stratum becomes required.
7. **Do not cite the second coder's A grades as corpus grades.** They are evidence about the evidence threshold, not a relabeling of the corpus.

## 6. Historical round-1 statistics

Before the replacement amendment, on the 13-case corpus that included `ARI-330` and `ORION-46`, the figures were raw grade agreement **8/13 = 61.5%**, κ = **0.392**; property **12/13 = 92.3%**, κ = **0.00**. The improvement to 69.2% / κ = 0.519 comes from removing `ORION-46` (a B-vs-A disagreement) and adding two A/A replacements, not from re-coding the retained cases.
