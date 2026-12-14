# Agent Harness Contracts

Evidence and a checkable rule for coding-agent **undo and restore** operations.

Coding agents such as Aider and OpenCode keep snapshots so you can go back. When
they go back, they sometimes destroy work unrelated to the change being undone —
hand edits, staged changes, commits made after the snapshot. This repository
collects real failures of that kind, replays them against pinned pre-fix source
trees, and turns the recurring shapes into **contracts**: rules stated in facts
("what will be overwritten") rather than in one program's internals, with a
deterministic checker and a live adapter.

It is the artifact repository for a thesis project. The unit of analysis is a
recovery operation and its harness mechanism — `undo`, `revert`, rollback,
checkpoint restore, rewind, resume, discard — not "the model wrote bad code".

---

## Status at a glance

| Phase | Artifact | State |
|---|---|---|
| 1 | Literature pass, 24 paper notes, gap memo, AIDER-513 dossier | Gate PASS |
| 2 | Live AIDER-513 pre/post-fix reproduction and fact-availability probe | Gate PASS |
| 3 | Contract + adapter JSON Schemas, checker interface, examples | Gate PASS |
| 4 | Screening protocol, saved searches, corpus v1 (13 core + 1 context) | Gate PASS |
| 5 | Reproduction matrix, three Grade-A expansions, BILF matrix and split | Gate PASS |
| 6 | Boundary vertical slice: one contract, checker, live Aider adapter, demo | 8/8 cases matched |

The second and third Grade-A expansions contribute **40 strict Grade A cases**: the second expansion's 20 (10 Aider, 10 OpenCode) and a merged-only third expansion's 20 (10 Aider, 10 OpenCode), all locally replayed base-FAIL → fix-PASS. Together with `AIDER-513` and `OPENCODE-54577`, the corpus holds **42 strict-A Aider/OpenCode cases**. The BILF matrix and split still cover the first 22 and have not yet been extended to the merged-only batch.

A case is **strict Grade A** only when all of these hold:

1. the defect is in the harness's recovery logic, not in a model answer;
2. the test runs against the real harness source at a **pinned pre-fix commit**;
3. the regression test is the one the fix adds or updates;
4. on the pre-fix tree the test **fails for the reported reason**;
5. on the fix branch the same test **passes**.

A base run that fails only because a new API symbol is absent is not a behavioural
replay. Weak cases are dropped, not relabelled.

---

## Repository layout

```
agent-harness-contracts/
├─ REPLAY_GUIDE.md              how to re-run the 20 Grade-A replays (Windows + macOS/Linux)
├─ replay.ps1                   automated replay driver for Windows PowerShell
├─ replay.sh                    the same driver for macOS, Linux, WSL, Git Bash
├─ requirements.txt             dependencies for this repo's own scripts
├─ PROGRESS_REPORT_2026-12-09.md/.pdf   narrative report of Phases 1–5
├─ prep/
│  ├─ phase1/                   literature: papers, text, notes, gap memo, gate
│  ├─ phase2/                   AIDER-513 live replay, pinned Aider worktrees, venv
│  ├─ phase3/                   contract/adapter schemas, checker interface, examples
│  ├─ phase4/                   screening protocol, saved searches, corpus v1
│  ├─ phase5/                   reproduction matrix, Grade-A expansions, BILF matrix/split
│  │  └─ archive/               cross-harness working files not needed by Phase 5
│  └─ phase6/                   boundary contract, checker, Aider adapter, demo
└─ .venv/                       local analysis venv (gitignored)
```

Each phase directory has its own `README.md` (Phases 4–6) or gate decision that
records what it produced and what it does not prove. Vendored upstream checkouts
and virtual environments are gitignored; every pin needed to recreate them is in
the phase's `setup.sh` or `repro_combined.json`.

---

## Quick start (analysis environment)

The scripts that build and validate the research artifacts need only Python 3.9+
and `requirements.txt`.

Windows (PowerShell):

```powershell
cd "C:\Users\<you>\Desktop\thesis work\agent-harness-contracts"
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe prep\phase3\validate_schemas.py
```

macOS / Linux:

```bash
cd ~/thesis/agent-harness-contracts
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python prep/phase3/validate_schemas.py
```

`validate_schemas.py` checks both Draft 2020-12 schemas, the valid and
deliberately invalid examples, semantic preflight, and a reference evaluator; it
exits non-zero if any check fails.

---

## Useful commands

Phase 2 has its own virtualenv and two pinned Aider worktrees, because the live
replay imports the real Aider source. If `prep/phase2/.venv` is missing, recreate
it (network needed) with:

```bash
bash prep/phase2/setup.sh          # Git Bash, WSL or macOS/Linux; uses python3.9
```

| Task | Windows | macOS / Linux |
|---|---|---|
| Validate schemas | `.venv\Scripts\python.exe prep\phase3\validate_schemas.py` | `.venv/bin/python prep/phase3/validate_schemas.py` |
| AIDER-513 pre/post replay | `prep\phase2\.venv\Scripts\python.exe prep\phase2\run_repro.py` | `prep/phase2/.venv/bin/python prep/phase2/run_repro.py` |
| Phase 6 checker self-tests | `prep\phase2\.venv\Scripts\python.exe prep\phase6\checker\test_checker.py` | `prep/phase2/.venv/bin/python prep/phase6/checker/test_checker.py` |
| Phase 6 live demo | `prep\phase2\.venv\Scripts\python.exe prep\phase6\demo\run_demo.py` | `prep/phase2/.venv/bin/python prep/phase6/demo/run_demo.py` |
| Replay plan (20 cases) | `.\replay.ps1 -Plan` | `bash replay.sh --plan` |
| Replay all 20 | `.\replay.ps1` | `bash replay.sh` |
| One case | `.\replay.ps1 -Case OPENCODE-63282` | `bash replay.sh --case OPENCODE-63282` |
| One harness | `.\replay.ps1 -Harness Aider` | `bash replay.sh --harness Aider` |
| Fetch papers (optional, network) | `.venv\Scripts\python.exe prep\phase1\scripts\fetch_papers.py` | `.venv/bin/python prep/phase1/scripts/fetch_papers.py` |

`replay.ps1` and `replay.sh` implement the same case table and verdict rules.
They clone into `C:\replay` or `$HOME/replay` by default; use `-Root` /
`--root` to change that. Both accept `-Reinstall`, `-SkipFetch`,
`-SkipInstall` (POSIX: `--reinstall`, `--skip-fetch`, `--skip-install`).

The replay tests themselves make **no model call and no network access**. Network
is used only for the clone, PR fetch, `pip` and `bun install` steps.

`replay.ps1` and `replay.sh` cover the second expansion's 20 cases. The
merged-only 20 in `grade_a_expansion3.*` were replayed by standalone scripts kept
in the working folder (`C:\Users\Steven\replay2`); their per-case logs are copied
into `prep/phase5/logs_expansion3/`.

### What a replay does

For each case, in order:

1. `git reset --hard` the recorded pre-fix tree;
2. transplant the fix branch's regression test;
3. run it — expect **FAIL**;
4. `git reset --hard` the fix commit;
5. run the same command again — expect **PASS**.

Aider needs Python 3.10–3.14 (3.12/3.13 recommended). OpenCode needs Bun 1.4.5 or
newer. The drivers write per-case logs to `logs/` and a report to
`replay-results.md` / `.json` (scoped variants for filtered runs), and exit
non-zero unless every selected case is `REPRODUCED`.

Verdicts: `REPRODUCED` (base failed, fix passed, and for Aider the expected base
error marker was present), `DIRECTION-ONLY` (base failed and fix passed but the
Aider marker was absent), `FAIL`, `SETUP-ERROR`, `ERROR`. See
`REPLAY_GUIDE.md` §5.5 for the decision table.

---

## Where the evidence lives

| Question | Start here |
|---|---|
| Which 20 cases are in the second expansion, with pins, links and replay objects? | `prep/phase5/grade_a_expansion2.json` |
| Which 20 cases have officially merged fixes, with pins and replay objects? | `prep/phase5/grade_a_expansion3.json` |
| Chinese write-ups of the second-expansion 20 with issue/PR/commit links | `prep/phase5/grade_a_expansion2_cases_zh.md` |
| How the second-expansion 20 were replayed, with environment caveats | `prep/phase5/grade_a_expansion2_replay.md`, `REPLAY_GUIDE.md` |
| How the merged-only 20 were replayed | `prep/phase5/grade_a_expansion3_replay.md` |
| Merged-only English evidence report | `prep/phase5/replay_report_official.html` |
| How the corpus was screened and coded | `prep/phase4/screening_protocol.md`, `screening_decisions.md`, `corpus_v1.md` |
| Reproduction records and controls | `prep/phase2/repro_combined.json`, `prep/phase5/reproduction_matrix.md` |
| BILF tags and the derivation/held-out split | `prep/phase5/bilf_matrix.md`, `prep/phase5/bilf_split.md` |
| The contract, checker, adapter and demo | `prep/phase3/`, `prep/phase6/`, `prep/phase6/results/` |
| The narrative account of Phases 1–5 | `PROGRESS_REPORT_2026-12-09.md` |

---

## Conventions and known limits

- **Keep scratch checkouts outside the repo.** The default replay roots
  (`C:\replay`, `~/replay`) exist so multi-gigabyte clones and `node_modules`
  are never committed.
- **Do not install Aider from the clone's HEAD.** The editable install is pinned
  to `5dc9490bb35f9729ef2c95d00a19ccd30c26339c`; `AIDER-882`'s base predates
  `pyproject.toml`.
- **Windows-only adaptation.** `OPENCODE-56667` contains `echo accepted after
  undo`, which Windows shells split across lines. Both drivers rewrite the token
  to `accepted-after-undo` on both trees **on Windows only**; macOS/Linux leaves
  the test literal untouched.
- **`replay.sh` platform status.** It is syntax-checked, its `--plan` matches
  `replay.ps1 -Plan`, its case runners were exercised with stub toolchains, and a
  full two-case dry run produced the report, JSON and logs. A real 20/20 run
  against the upstream clones on macOS or native Linux has not been recorded yet;
  log the first one with the template in `REPLAY_GUIDE.md` §6.
- **Phase 6 demo paths.** `prep/phase6/demo/run_demo.py` pins the two Aider trees
  by absolute path for this checkout. If the repository moves, update `PREFIX`
  and `POSTFIX` (around lines 39–40) to the new `prep/phase2/aider-prefix` and
  `aider-postfix` locations.
- **Python versions differ by job.** Repo scripts run on 3.9+. The Aider replays
  need 3.10–3.14 and the OpenCode replays need Bun ≥ 1.4.5. Use 3.12/3.13 if one
  machine does both.
- **Merged means ancestry.** For the third expansion, a fix is called official
  only when its commit is an ancestor of the default branch
  (`git merge-base --is-ancestor`), checked on 2026-12-09. The fix and parent
  commits are recorded as the stable anchors, not the pull request state.
- **BILF coverage.** The matrix and split cover the first 22 strict-A cases; the
  merged-only 20 are not tagged yet, so any per-class count describes that first
  22, not the full 42.
- **Vendored trees are evidence pins, not working copies.** Phase 2's Aider
  worktrees and Phase 4's repro trees are gitignored; recreate them from the
  recorded commits rather than editing them in place.
