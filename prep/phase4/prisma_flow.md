# PRISMA-style screening flow (Phase 4)

**Protocol:** `prep/phase4/screening_protocol.md` (frozen 2026-12-02)
**Screening date:** 2026-12-02
**Unit of analysis:** one public record describing one harness-side state-recovery failure. Linked fix PRs are evidence for the record, not separate cases.

## 1. Flow counts

| Stage | Count | Notes |
|---|---:|---|
| Records retrieved from saved searches | 764 | `search_*.json`, `repo_*.json`, `q_*.json`; GitHub issue/PR search API |
| Duplicates removed | 30 | same repository + number across queries |
| Unique records screened at title/abstract | 734 | recovery-term + harm-term filter and manual review of per-repo result sets |
| Issue-level candidates advanced to full record | 21 | body, all comments, timeline, linked PRs/commits |
| Linked PR/commit records also examined | 14 | fix evidence for the 21 candidates |
| Excluded at full record | 7 | reasons in §3 |
| Included in corpus v1 | 14 | 13 core (A/B/C) + 1 context-only (D) |
| — Grade A | 2 | reproduced + fix + regression test |
| — Grade B | 9 | fix/PR + code analysis, no reproduction |
| — Grade C | 2 | confirmed defect + design-level resolution, no fix commit in the core tree |
| — Grade D (context only) | 1 | closed-source; release-note confirmation, no source/commit |

**Check:** 734 − 713 title/abstract exclusions = 21 assessed; 21 − 7 full-record exclusions = 14 included.
The 26-record automated title shortlist in `search_tally.json` is a reproducibility aid, not the screen: 10 of the 21 assessed candidates came from it; the other 11 came from repo-scoped and snowball searches. See §4 for shortlist items deliberately not advanced.

## 2. Search sources

The saved query set covers:

- `Aider-AI/aider`, `anomalyco/opencode`, `cline/cline`, `google-gemini/gemini-cli`, `openai/codex`, `QwenLM/qwen-code`, `RooCodeInc/Roo-Code`, `zed-industries/zed`, `Kilo-Org/kilocode`, `orion-agents/orion-code`, `continuedev/continue`, `github/copilot-cli`, `OpenHands/OpenHands`, `charmbracelet/crush`, `aaif-goose/goose`;
- cross-repo GitHub issue/PR search for the protocol's seven core strings;
- targeted follow-ups for `git clean`, checkpoint delete, restore-files, rewind, and untracked-file deletion.

Raw records are in `prep/phase4/records/`; the compact digest is `prep/phase4/records_digest.md`.

## 3. Full-record exclusions

| Candidate | Reason | Detail |
|---|---|---|
| `anomalyco/opencode#54026` | **I6** | Maintainer bot reproduced the concurrent-writer attribution defect on 2.0.23 and `b5c43a44`, but no fix PR closes the issue and no maintainer statement labels it a design limitation. Kept as a lead; it is the strongest concurrent-writer case and should be re-screened if a fix lands. |
| `cline/cline#15023` | **E3** | Same harness, same mechanism (`git reset --hard` + `git clean` after an ignored path becomes untracked), same fix family as `cline/cline#14367`. Earliest/most mechanistically complete record kept (#14367). |
| `continuedev/continue#2245` | **I3, I4, I6** | Editor undo-stack exhaustion during inline edits, not a harness recovery operation on persisted workspace state; stale-closed with no fix or maintainer diagnosis. |
| `github/copilot-cli#5172` | **I6** | Confidentiality defect (rewind snapshots retain gitignored secrets), open with no fix or design-level statement. Kept as a disclosure lead. |
| `openai/codex#30214` | **I6** | Detailed corruption report, but open with no fix, maintainer diagnosis, or design-level statement. Kept as a lead. |
| `buchenberg/yaah#453` | **I6** | Closed 27 minutes after filing with no comment, fix, or maintainer mechanism statement. The report itself describes the mechanism, but I6 is not met. |
| `RooCodeInc/Roo-Code#9307` | **I4** | Reporter and maintainer describe a chat-history display failure ("it's only a visual one"), not loss or corruption of persisted workspace/session state. |

## 4. Shortlist items not advanced

These appeared in the automated recovery+harm title shortlist but were not advanced to full record. Reasons are from the title/abstract only; they are recorded so the count is auditable.

| Record | Title-stage reason |
|---|---|
| `QwenLM/qwen-code#16215` | Message deletion identity failure; no recovery-operation effect on workspace state. |
| `RooCodeInc/Roo-Code#10657` | Checkpoint-init warning/timeout display; no state consequence. |
| `RooCodeInc/Roo-Code#7765` | Nested-checkpoint init failure; potentially relevant but not retrieved before the 21-candidate freeze; left as a lead. |
| `RooCodeInc/Roo-Code#8710` | Missing pre-delete checkpoint; feature/design request, no demonstrated defect in the retrieved title. |
| `anomalyco/opencode#56667` | Shell commands ignored after `/undo`; functional UX, no state harm in title. |
| `anomalyco/opencode#61189` | History replay truncation; session-display defect. |
| `anomalyco/opencode#63282` | Stale revert pointer blocks sends; availability lead but no fix/mechanism at freeze. |
| `github/copilot-cli#2836` | Orphaned session-state scaffold folders; cleanup/hygiene. |
| `github/copilot-cli#4997` | Revert-commit provenance trailers; metadata, not recovery authority. |
| `github/copilot-cli#5331` | Missing undo keybinding; UX/feature request. |
| `google-gemini/gemini-cli#29028` | Abort-time transcript rollback no-op; session transcript only, no workspace effect, no fix identified. |
| `openai/codex#51749` | Rollback boundary chooses wrong equal-valued occurrence; transcript-only and outside the 21-candidate freeze. |
| `openai/codex#59156` | Checkpoint staging disk ballooning; availability lead, no fix. |

## 5. Duplicate resolution

- `cline/cline#14367` and `cline/cline#15023`: one mechanism (ignored/untracked paths become cleanable after restore). Kept #14367.
- `RooCodeInc/Roo-Code#9532` and `google-gemini/gemini-cli#29876` are linked fix PRs, not cases.
- `anomalyco/opencode#54578` and `#63475` are two fix attempts for `#54577`; `#63475` is the later, test-bearing PR and is the recorded fix reference.
- Kilo `#11864` (non-atomic partial revert) and `#11963` (sub-agent scope omission) are distinct mechanisms and are both kept despite sharing a harness.
- Qwen `#16982` (working-directory relocation) and `#18334` (path-alias keying) are distinct mechanisms and are both kept.

## 6. Freeze statement

The 21-candidate assessment set is frozen at 2026-12-02. No candidate was added after the freeze. The next phase may reproduce included cases, but may not re-open screening to raise the count without a protocol amendment.

## 7. Round 2 replacement amendment (2026-12-02)

**Trigger:** user direction to remove `ARI-330` and `ORION-46` because Ari and Orion Code are not widely adopted coding harnesses.

**Scope:** targeted re-screen, not a new full population. The same I1–I6/E1–E8 criteria applied. Five replacement candidates were assessed at full-record depth; two were included.

| Stage | Count | Notes |
|---|---:|---|
| Round-1 included | 14 | 13 core + 1 context |
| Removed | 2 | `ARI-330`, `ORION-46` |
| Round-2 candidates assessed | 5 | `CLINE-13550`, `QWEN-16926`, `QWEN-13729`, `CLINE-15067`, `CLINE-14415`/`#14496` |
| Round-2 included | 2 | `CLINE-13550`, `QWEN-16926` |
| Round-2 eligible alternate | 1 | `QWEN-13729` (not selected; see `screening_round2.md` §2.3) |
| Round-2 excluded | 2 | `CLINE-15067` (I6), `CLINE-14415` (I4 marginal) |
| Current included | 14 | 13 core (A=5, B=6, C=2) + 1 context (D) |

**Current reproduction count:** five (`AIDER-513`, `OPENCODE-54577` by the maintainer, `CLINE-13550`, `QWEN-16926`, `QWEN-18334`); four executed by this project. The 4–6 target is met.

The round-1 flow table in §1 remains the historical count. It is not rewritten because the round-2 amendment did not re-run the 734-record title screen. Full candidate rationale is in `screening_round2.md`.
