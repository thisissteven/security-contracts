# Phase 5 archive: cross-harness screening scratch

Moved out of `prep/phase5/` on 2026-12-09. Nothing here is cited by the Phase 5
artifacts (`reproduction_matrix.md`, `bilf_matrix.md`, `bilf_split.md`,
`grade_a_expansion*.md/json`, `supplementary_screen.md`,
`double_coding_reconciliation.md`, `gate_decision.md`). Where a report cites
`remaining_index.jsonl` or `dossier.md` as provenance, that path now reads
`prep/phase5/archive/<file>`.

What is in here:

| Group | Files | Why archived |
|---|---|---|
| Cross-harness corpus index | `remaining_index.jsonl`, `remaining_scored.jsonl`, `scored_preview.txt`, `count_index.py`, `score_remaining.py`, `screen_remaining.py`, `list_slice.py`, `list_pr_candidates.py`, `list_focus_repo.py` | The 734-record index spanning goose, codex, gemini-cli, qwen, roo, kilo, crush, openhands, zed, etc. Phase 5 kept only the Aider / OpenCode slice, which stayed in the parent folder as `focus_records.txt`; `list_focus_repo.py` here produced it. |
| Recovery-titled PR mining | `pr_candidates.txt`, `pr_details.json`, `pr_files.json`, `pr_merge_status.json`, `pr_final_extra.json`, `pr_final_extra2.json`, `pr_final_status.json`, `prs_parsed.txt`, `pr_bodies_selected.txt`, `pr_bodies_short.txt`, `fetch_prs.py`, `fetch_pr_files.py`, `fetch_merge_status.py`, `fetch_final_*.py`, `parse_prs.py`, `peek_merge.py` | The 174-PR side search across all screened repos; only a handful of its rows were OpenCode and those were re-fetched into `opencode_extra_records.json`. |
| Timeline / issue-link sweep | `timelines.json`, `timelines_parsed.txt`, `links_preview.txt`, `fetch_timelines.py`, `parse_timelines.py`, `link_issues_prs.py` | Corpus-wide issue↔PR linking, superseded by the per-harness `aider_timelines.txt` / `opencode_timelines.txt`. `timelines.json` is goose/codex-heavy. |
| Whole-corpus dossiers | `dossier.md`, `dossier_keylines.txt`, `build_dossier.py`, `issue_bodies_short.txt`, `extra_details.json`, `extra_parsed.txt`, `selected_details.txt`, `selected_details2.txt`, `dump_issue_bodies.py`, `dump_pr_bodies.py`, `peek_bodies.py`, `peek_details.py`, `peek_selected.py`, `fetch_extra.py`, `parse_extra.py` | Free-text dumps over all screened repos. The Aider / OpenCode equivalents are `aider_dossier.txt`, `opencode_dossier.txt`, `opencode_extra_dossier.txt`, `oc_threads.txt` and stay in the parent folder. |
| Generic search scaffolding | `search_focus.py`, `gh_search.py`, `fetch_records.py`, `one.json` | Reusable GitHub-API helpers with no Phase 5-specific state; the per-repo runners (`search_aider_prs.py`, `aider_dossier.py`, `dossier_opencode*.py`, `summarize_*.py`, `timeline_*.py`, `show_*.py`) stayed behind. |

`fetch_records.py` is the generic record fetcher that produced both
`aider_records.json` and `opencode_records.json`; it was moved only because it
takes a repo list on the command line and holds no Phase 5 state.
