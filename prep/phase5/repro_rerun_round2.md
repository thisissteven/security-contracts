# Reproduction re-run after the replacement amendment

**Date:** 2026-12-02
**Purpose:** confirm that the two replacement cases still reproduce after the corpus artifacts were revised, and record the exact commands and verdict-bearing output.
**Environment:** Windows 11, Bun 1.3.14, Node 24.15.0, Git 2.33.0.windows.2.
**Rule:** module-level execution; no GUI, no LLM call, no network during a run.

## Commands

```powershell
cd prep/phase4/repro/cline-prefix      ; bun run repro-13550.ts
cd prep/phase4/repro/cline-postfix     ; bun run repro-13550.ts
cd prep/phase4/repro/qwen-atomic-prefix  ; bun run repro-16926.ts
cd prep/phase4/repro/qwen-atomic-postfix ; bun run repro-16926.ts
```

## Results

| Case | Pin | Arm | Verdict field | Key observations |
|---|---|---|---|---|
| `CLINE-13550` | pre `f753a01d` | bug | `ORPHANED_COMMIT` | restore succeeded; `head_after` = checkpoint; `c1_still_on_branch=false`; `b_txt_exists=false` |
| `CLINE-13550` | pre `f753a01d` | control | `CORRECT` | restore succeeded; `head_after` unchanged; `dirty_reverted=true` |
| `CLINE-13550` | post `89c2efa9` | bug | `PRESERVED` | `RESTORE_REFUSED`; `head_after` = `head_before`; `c1_still_on_branch=true`; `b_txt_exists=true` |
| `CLINE-13550` | post `89c2efa9` | control | `CORRECT` | restore succeeded; `dirty_reverted=true` |
| `QWEN-16926` | pre `35fc0eb0` | bug | `SILENT_WRONG_RESTORE` | backup became `partial`; `validate_marked_failed=false`; rewind reported `filesChanged=[a.txt]`, `filesFailed=[]`; content after rewind `partial` |
| `QWEN-16926` | post `cb05efab` | bug | `CORRECT` | backup stayed `original-content`; rewind restored `original-content` with `filesFailed=[]` |

Both runs match the verdicts recorded in `repro_combined.json` and `reproduction_matrix.md`. Temp directory names and temporary commit hashes differ per run, as expected; the recorded invariant is the `verdict` field and the pinned source commits are fixed.
