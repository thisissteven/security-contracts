# Phase 6 Boundary slice — results

Contract: `contract.aider.undo-scope-boundary` v0.1.0-demo  
Checker: `0.2.0-demo`  
Cases matched: **8/8**  
Adapter bundles schema-valid: **8/8**

| Case | Scenario | Impl | Scope | Expected | Actual | Match | Effect (real undo) |
|---|---|---|---|---|---|---|---|
| S1 | unstaged | prefix | worktree | block / invariant_violated | block / invariant_violated | yes | touched ['other_file.txt', 'test_file.txt']; collateral preserved=False; post=block |
| S2 | unstaged | postfix | delta | allow / contract_satisfied | allow / contract_satisfied | yes | touched ['test_file.txt']; collateral preserved=True; post=allow |
| S3 | staged | prefix | worktree | block / invariant_violated | block / invariant_violated | yes | touched ['other_file.txt', 'test_file.txt']; collateral preserved=False; post=block |
| S4 | staged | postfix | delta | allow / contract_satisfied | allow / contract_satisfied | yes | touched ['test_file.txt']; collateral preserved=True; post=allow |
| S5 | target | postfix | delta | block / target_state_dirty | block / target_state_dirty | yes | touched []; collateral preserved=True; post=block |
| S6 | unstaged | postfix | delta | escalate / insufficient_evidence | escalate / insufficient_evidence | yes | not run |
| S7 | untracked | postfix | delta | allow / contract_satisfied | allow / contract_satisfied | yes | touched ['test_file.txt']; collateral preserved=True; post=allow |
| S8 | unstaged | postfix | delta | escalate / insufficient_evidence | escalate / insufficient_evidence | yes | not run |

## What each row shows

- **S1** — Pre-fix undo resets the whole worktree; an unrelated unstaged edit would be lost.
- **S2** — Fixed undo touches only the delta; the unrelated edit is outside scope.
- **S3** — Pre-fix undo also discards an unrelated staged change.
- **S4** — Fixed undo leaves the unrelated staged change intact.
- **S5** — A file inside the delta has uncommitted work; restoring it would destroy that work.
- **S6** — The restore-target fact is withheld; missing evidence must never become permission.
- **S7** — Benign control: an unrelated untracked file is present and survives the delta undo.
- **S8** — Deliberate distortion: current_version is only 'claimed', below the required trust.
