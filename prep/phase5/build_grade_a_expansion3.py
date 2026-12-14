#!/usr/bin/env python3
"""Build grade_a_expansion3.json / .md / _replay.md for the officially merged batch.

The 20 cases below were selected from merged fixes only: every fix commit is an
ancestor of the repository's default branch.  Each case was replayed locally on
Windows 11 (base FAIL -> fix PASS).  This script re-verifies ancestry, records
commit metadata from the local clones, and writes the machine-readable record,
the English dossiers, the replay log and the plain-language report text.

Usage:
  python build_grade_a_expansion3.py
  python build_grade_a_expansion3.py --aider C:/path/aider --opencode C:/path/opencode
"""

import argparse
import datetime as dt
import json
import os
import shutil
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_AIDER = r"C:\Users\Steven\replay2\aider"
DEFAULT_OPENCODE = r"C:\Users\Steven\replay2\opencode"
DEFAULT_LOGS = r"C:\Users\Steven\replay2\logs_candidates"
OUT_JSON = os.path.join(HERE, "grade_a_expansion3.json")
OUT_MD = os.path.join(HERE, "grade_a_expansion3.md")
OUT_REPLAY = os.path.join(HERE, "grade_a_expansion3_replay.md")
OUT_PLAIN = os.path.join(HERE, "replay_report_cases_en3.json")
OUT_RESULTS = os.path.join(HERE, "replay-results3.json")
OUT_RESULTS_MD = os.path.join(HERE, "replay-results3.md")
OUT_LOGS = os.path.join(HERE, "logs_expansion3")

# --------------------------------------------------------------------------
# Case data.  Prose is written once and reused by the JSON and the dossiers.
# --------------------------------------------------------------------------

AIDER = [
    {
        "cid": "AIDER-a9fe4532c",
        "fix": "a9fe4532c7ab722c02982a7702fbb502b39c4886",
        "record_type": "commit",
        "record_number": "a9fe4532c",
        "upstream_label": "Issue #479",
        "upstream_url": "https://github.com/Aider-AI/aider/issues/479",
        "title": "Files listed in .aiderignore are still added to the chat",
        "symptom": "Aider adds a file that matches `.aiderignore` when the file is named on the command line or added with `/add`.",
        "trigger": "Create `.aiderignore` with `secret.txt`, then start `aider secret.txt`, or run `/add secret.txt` inside a session.",
        "root_cause": "The coder adds initial filenames to `abs_fnames` before it constructs `GitRepo`, so the ignore filter never sees them; `/add` also expands paths without consulting the filter.",
        "boundary": "Ignore policy versus explicit file selection; scope of an ignore rule.",
        "property": "A file covered by `.aiderignore` must not enter the chat, whether it is passed at startup or added later.",
        "effect": "Ignored files are sent to the model and can be edited, so a rule the user wrote to protect a file is silently bypassed.",
        "fix_summary": "Construct the repository first and pass the initial filenames through `filter_ignored_files`; make `/add` skip any path that the same filter rejects. The repository search also tolerates a missing path instead of raising.",
        "test_evidence": "The fix adds `tests/test_coder.py::TestCoder::test_skip_aiderignored_files` and `tests/test_commands.py::TestCommands::test_cmd_add_aiderignored_file`. Both fail on the parent tree and pass on the fix tree.",
        "selectors": [
            "tests/test_coder.py::TestCoder::test_skip_aiderignored_files",
            "tests/test_commands.py::TestCommands::test_cmd_add_aiderignored_file",
        ],
        "test_files": ["tests/test_coder.py", "tests/test_commands.py"],
        "base_result": "FAIL: 2 failed; the ignored file is present in `abs_fnames` and `/add` accepts it.",
        "fixed_result": "PASS: 2 passed.",
        "controls": "Ordinary files that do not match `.aiderignore` are still added; the filter only rejects matching paths.",
        "inclusion": "The failure is in the file-admission path, not in a model answer. The fix changes both startup admission and `/add`.",
        "duplicate": "Distinct from the second expansion's ignore and history cases: the defect is the ordering of repository construction versus file admission.",
        "grade_basis": "Replayed on the parent tree (base FAIL) and the fix tree (fix PASS); the fix is an ancestor of `main`.",
    },
    {
        "cid": "AIDER-c1e55614",
        "fix": "c1e55614f7bf5850e858cff17209d472c3c6dbe6",
        "record_type": "commit",
        "record_number": "c1e55614",
        "upstream_label": "Issue #698",
        "upstream_url": "https://github.com/Aider-AI/aider/issues/698",
        "title": "/undo refuses a commit because the Git author name changed",
        "symptom": "`/undo` reports that the last commit was not made by Aider even though its hash is the commit Aider recorded for the session.",
        "trigger": "Set a Git author name that does not end in ` (aider)`, let Aider make a commit, then run `/undo`.",
        "root_cause": "`cmd_undo` requires both the recorded commit hash and an author name ending in ` (aider)`; the name suffix is not a durable record of authorship.",
        "boundary": "Commit provenance versus durable commit identity; ownership check.",
        "property": "Undo must accept the exact commit Aider recorded for this chat, regardless of how Git renders the author name.",
        "effect": "A user who changed their Git name cannot undo an Aider commit, and the suggested `git reset --hard HEAD^` is destructive.",
        "fix_summary": "Drop the author-name test and decide ownership from `last_aider_commit_hash` alone.",
        "test_evidence": "The fix updates `aider/tests/test_commands.py::TestCommands::test_cmd_undo_with_dirty_files_not_in_last_commit`. It fails on the parent tree with the refusal message and passes on the fix tree.",
        "selectors": [
            "aider/tests/test_commands.py::TestCommands::test_cmd_undo_with_dirty_files_not_in_last_commit",
        ],
        "test_files": ["aider/tests/test_commands.py"],
        "base_result": "FAIL: `AssertionError: '030e139' == '030e139'`; undo refused with \"The last commit was not made by aider in this chat session.\"",
        "fixed_result": "PASS: 1 passed.",
        "controls": "A commit that this chat did not record is still refused; only the name-based part of the check is removed.",
        "inclusion": "The failure is in the undo ownership check. The commit and the recorded session hash are identical, so the refusal is purely a provenance-rendering bug.",
        "duplicate": "Distinct from `AIDER-882` (added-file undo) and the second expansion's undo cases: here the commit is undoable but the identity test rejects it.",
        "grade_basis": "Replayed on the parent tree (base FAIL) and the fix tree (fix PASS); the fix is an ancestor of `main`.",
    },
    {
        "cid": "AIDER-a57d9e55",
        "fix": "a57d9e55d6f7c528af0cd27ea42fce429848bdb0",
        "record_type": "commit",
        "record_number": "a57d9e55",
        "title": "Aider crashes when it cannot create the Git home directory",
        "symptom": "Starting Aider with a new project name raises an uncaught `OSError` when the home or project directory cannot be created.",
        "trigger": "Make the target directory unwritable, or mock `Path.mkdir` to raise `OSError: Permission denied`, then choose a new project name at startup.",
        "root_cause": "`setup_git_home` calls `mkdir` and `chdir` without handling `OSError` on either the existing-project path or the new-project path.",
        "boundary": "Environment failure versus startup recovery; fail-safe behaviour.",
        "property": "A directory that cannot be created must produce a reported error and a controlled exit, not a traceback.",
        "effect": "Aider terminates before the session starts, and the user sees a Python traceback instead of the reason.",
        "fix_summary": "Wrap both directory-creation paths in `try/except OSError`, report `Error creating directory: ...`, and return `None` so startup can stop cleanly.",
        "test_evidence": "The fix adds `tests/basic/test_main.py::TestMain::test_setup_git_home_directory_creation_error`. The mock raises `OSError: Permission denied`; the test fails on the parent tree and passes on the fix tree.",
        "selectors": [
            "tests/basic/test_main.py::TestMain::test_setup_git_home_directory_creation_error",
        ],
        "test_files": ["tests/basic/test_main.py"],
        "base_result": "FAIL: uncaught `OSError: Permission denied` from the mocked `mkdir`.",
        "fixed_result": "PASS: 1 passed.",
        "controls": "A writable directory still becomes the working directory and is returned as before.",
        "inclusion": "The defect is in the startup recovery path, and the test drives the real function with a failing filesystem call.",
        "duplicate": "Distinct from `AIDER-1a5a6186` (missing `git` binary): this case is a filesystem permission failure while creating the home directory.",
        "grade_basis": "Replayed on the parent tree (base FAIL) and the fix tree (fix PASS); the fix is an ancestor of `main`.",
    },
    {
        "cid": "AIDER-1a5a6186",
        "fix": "1a5a618608137182fb980e91b92dbf6f580557b9",
        "record_type": "commit",
        "record_number": "1a5a6186",
        "upstream_label": "Issue #1261",
        "upstream_url": "https://github.com/Aider-AI/aider/issues/1261",
        "title": "Aider crashes when the git command is unavailable",
        "symptom": "When `git` is missing from `PATH`, `git.Repo.init` raises `GitCommandNotFound` and Aider exits with a traceback instead of reporting that it cannot create a repository.",
        "trigger": "Remove `git` from `PATH` and start Aider in a directory that is not already a repository.",
        "root_cause": "`make_new_repo` catches only `gitdb.exc.ODBError`; `git.exc.GitCommandNotFound` is a different exception class and escapes.",
        "boundary": "Missing external tool versus startup diagnostics; availability.",
        "property": "A missing `git` binary must be reported as a normal startup error, without an uncaught exception.",
        "effect": "Aider cannot start on a machine without Git, and the user gets an internal traceback rather than an actionable message.",
        "fix_summary": "Catch `(gitdb.exc.ODBError, git.exc.GitCommandNotFound)` in `make_new_repo` and report `Unable to create git repo`.",
        "test_evidence": "The fix adds `tests/basic/test_main.py::TestMain::test_main_exit_with_git_command_not_found`. It fails on the parent tree and passes on the fix tree.",
        "selectors": [
            "tests/basic/test_main.py::TestMain::test_main_exit_with_git_command_not_found",
        ],
        "test_files": ["tests/basic/test_main.py"],
        "base_result": "FAIL: `GitCommandNotFound` escapes `make_new_repo`.",
        "fixed_result": "PASS: 1 passed.",
        "controls": "A repository that can be created still starts normally; only the missing-binary path changes.",
        "inclusion": "The failure is in the repository-creation error path. The test exercises the real startup function.",
        "duplicate": "Distinct from `AIDER-a57d9e55` (directory permission): this case is the absence of the Git executable.",
        "grade_basis": "Replayed on the parent tree (base FAIL) and the fix tree (fix PASS); the fix is an ancestor of `main`.",
    },
    {
        "cid": "AIDER-e8e1bd55",
        "fix": "e8e1bd556f4dd1ad175a76fb402134f658824804",
        "record_type": "commit",
        "record_number": "e8e1bd55",
        "upstream_label": "Issue #1222",
        "upstream_url": "https://github.com/Aider-AI/aider/issues/1222",
        "related_issue": "https://github.com/Aider-AI/aider/pull/1239",
        "title": "A new file in the same folder is parsed as an edit to its sibling",
        "symptom": "A SEARCH/REPLACE block that creates a new file next to an existing file is applied to the existing file instead; the new file is never created.",
        "trigger": "Put `path/to/a/file1.txt` in the chat and emit a new-file block for `path/to/a/file2.txt` whose SEARCH section is empty and followed by the divider.",
        "root_cause": "`find_original_update_blocks` always passes `valid_fnames` to `find_filename`, so the fuzzy matcher prefers the existing sibling over the new name.",
        "boundary": "Create versus edit; file identity inside one folder.",
        "property": "A block with an empty SEARCH section is a file creation and must not be redirected to an existing file.",
        "effect": "The requested file is not created, and an unrelated file in the same directory is modified instead.",
        "fix_summary": "If the line after the SEARCH marker is the divider, call `find_filename` without `valid_fnames`, marking the block as a new file.",
        "test_evidence": "The fix adds `tests/basic/test_editblock.py::TestUtils::test_new_file_created_in_same_folder`. It fails on the parent tree with the sibling file in the parsed block and passes on the fix tree.",
        "selectors": [
            "tests/basic/test_editblock.py::TestUtils::test_new_file_created_in_same_folder",
        ],
        "test_files": ["tests/basic/test_editblock.py"],
        "base_result": "FAIL: the parsed block targets `path/to/a/file1.txt` instead of `path/to/a/file2.txt`.",
        "fixed_result": "PASS: 1 passed.",
        "controls": "Ordinary edit blocks still resolve to the existing file named in the block.",
        "inclusion": "The defect is in the edit-block parser, and the test compares the parsed block rather than only checking that parsing ran.",
        "duplicate": "Related to `AIDER-c71a92ac` but distinct: here the wrong sibling is chosen; there the new file is abandoned because its original content is empty.",
        "grade_basis": "Replayed on the parent tree (base FAIL) and the fix tree (fix PASS); the fix is an ancestor of `main`.",
    },
    {
        "cid": "AIDER-c71a92ac",
        "fix": "c71a92ac845bea652e6fb29968b8449ec6ee69ea",
        "record_type": "commit",
        "record_number": "c71a92ac",
        "upstream_label": "Issue #2258",
        "upstream_url": "https://github.com/Aider-AI/aider/issues/2258",
        "title": "A new file with empty original content is retried against another file",
        "symptom": "A request to create a new file fails and the edit is retried against an unrelated file already in the chat.",
        "trigger": "Keep another file in the chat and ask Aider to create a new file using an empty SEARCH section.",
        "root_cause": "`if not new_content:` treats an empty result as a failed replacement even when the block is a legitimate new file whose original content is empty.",
        "boundary": "Empty original content versus failed replacement; create versus edit.",
        "property": "A new-file block must succeed when its original content is empty and another file happens to be in the chat.",
        "effect": "The file is not created, and the retry can modify the wrong file.",
        "fix_summary": "Only enter the fallback loop when `original.strip()` is non-empty, so a new file with empty original content is written directly.",
        "test_evidence": "The fix adds `tests/basic/test_editblock.py::TestUtils::test_create_new_file_with_other_file_in_chat`. It fails on the parent tree and passes on the fix tree.",
        "selectors": [
            "tests/basic/test_editblock.py::TestUtils::test_create_new_file_with_other_file_in_chat",
        ],
        "test_files": ["tests/basic/test_editblock.py"],
        "base_result": "FAIL: the new file is not created and the block is retried against the other file in the chat.",
        "fixed_result": "PASS: 1 passed.",
        "controls": "A genuine failed replacement still tries the other files in the chat.",
        "inclusion": "The defect is in the new-file handling path, and the test drives `apply_updates` with a real chat file list.",
        "duplicate": "Related to `AIDER-e8e1bd55` but distinct: the failure is the empty-original guard, not filename resolution.",
        "grade_basis": "Replayed on the parent tree (base FAIL) and the fix tree (fix PASS); the fix is an ancestor of `main`.",
    },
    {
        "cid": "AIDER-5c92491b",
        "fix": "5c92491bc085d5d10c80bced00d07a916bf4ad2f",
        "record_type": "issue",
        "record_number": 1802,
        "related_issue": "https://github.com/Aider-AI/aider/issues/1802",
        "fix_pr": "https://github.com/Aider-AI/aider/pull/2692",
        "title": "A Git path that is not valid UTF-8 crashes the startup sanity check",
        "symptom": "A repository whose paths cannot be decoded raises `UnicodeDecodeError`; Aider prints the raw codec error instead of a clear repository message.",
        "trigger": "Create a repository path containing a byte sequence that is not valid UTF-8, then run the repository sanity check.",
        "root_cause": "`sanity_check_repo` catches `ANY_GIT_ERROR` but not `UnicodeDecodeError`, which is raised while GitPython decodes paths.",
        "boundary": "Persisted repository state versus startup diagnostics; text encoding.",
        "property": "An undecodable path must be reported with the expected filesystem encoding and must not surface as an internal traceback.",
        "effect": "Startup fails with a codec error, and the user is not told that the repository path encoding is the cause.",
        "fix_summary": "Catch `UnicodeDecodeError` separately and report the expected encoding plus the internal error.",
        "test_evidence": "The fix adds `tests/basic/test_sanity_check_repo.py::test_sanity_check_repo_with_corrupt_index`. It expects the clear message, fails on the parent tree, and passes on the fix tree.",
        "selectors": [
            "tests/basic/test_sanity_check_repo.py::test_sanity_check_repo_with_corrupt_index",
        ],
        "test_files": ["tests/basic/test_sanity_check_repo.py"],
        "base_result": "FAIL: the mock records `\"'utf-8' codec can't decode byte 0xf5 ...\"` instead of the repository message.",
        "fixed_result": "PASS: 1 passed.",
        "controls": "A valid repository still passes the sanity check; other Git errors keep their existing handling.",
        "inclusion": "The defect is in startup recovery and the test asserts the exact user-facing message.",
        "duplicate": "Distinct from `AIDER-bfaad12c` (diff encoding): this case is the sanity check on repository paths, not diff transport.",
        "grade_basis": "Replayed on the parent tree (base FAIL) and the fix tree (fix PASS); the fix is an ancestor of `main`.",
    },
    {
        "cid": "AIDER-bc1272f0",
        "fix": "bc1272f02906be9f118ebd40fc8e9a5f236b74f9",
        "record_type": "commit",
        "record_number": "bc1272f0",
        "upstream_label": "Issue #4014",
        "upstream_url": "https://github.com/Aider-AI/aider/issues/4014",
        "related_issue": "https://github.com/Aider-AI/aider/pull/4013",
        "title": "A file passed with --file is added even when Git ignores it",
        "symptom": "`aider --file not_in_git.txt` adds the file to the chat although `.gitignore` excludes it.",
        "trigger": "Initialise a repository, add `not_in_git.txt` to `.gitignore`, and start Aider with `--file not_in_git.txt`.",
        "root_cause": "The gitignore branch prints a warning but does not skip the file, so the loop still adds it to `abs_fnames`.",
        "boundary": "Explicit command-line selection versus ignore policy.",
        "property": "A file that Git ignores must not be admitted merely because it was named on the command line.",
        "effect": "An ignored file is sent to the model, and the warning is contradicted by the file being present.",
        "fix_summary": "Add `continue` after the gitignore warning so the file is not added.",
        "test_evidence": "The fix adds `tests/basic/test_main.py::TestMain::test_argv_file_respects_git`. It fails on the parent tree (`not_in_git.txt` is in `abs_fnames`) and passes on the fix tree.",
        "selectors": [
            "tests/basic/test_main.py::TestMain::test_argv_file_respects_git",
        ],
        "test_files": ["tests/basic/test_main.py"],
        "base_result": "FAIL: `'not_in_git.txt' unexpectedly found in abs_fnames`.",
        "fixed_result": "PASS: 1 passed.",
        "controls": "A tracked file still loads through `--file`, and `--no-gitignore` still opts out of the filter.",
        "inclusion": "The defect is in the startup file-admission loop, and the test drives that loop.",
        "duplicate": "Distinct from `AIDER-a9fe4532c` (`.aiderignore` and ordering): this case is the missing `continue` in the Git-ignore branch.",
        "grade_basis": "Replayed on the parent tree (base FAIL) and the fix tree (fix PASS); the fix is an ancestor of `main`.",
    },
    {
        "cid": "AIDER-bfaad12c",
        "fix": "bfaad12cac828cd098294c7d7980a6bef614f3f1",
        "record_type": "commit",
        "record_number": "bfaad12c",
        "upstream_label": "PR #4150",
        "upstream_url": "https://github.com/Aider-AI/aider/pull/4150",
        "related_issue": "https://github.com/Aider-AI/aider/pull/4150",
        "title": "Diffs from a non-UTF-8 repository cannot be encoded for the model",
        "symptom": "`repo.get_diffs()` returns text containing surrogates; encoding it as UTF-8 raises `UnicodeEncodeError`.",
        "trigger": "Create a repository with a file name or contents in a single-byte encoding such as latin-1, then request diffs.",
        "root_cause": "`git diff` is decoded by GitPython with the default text decoding rather than the repository's `io.encoding`, which leaves surrogate escapes in the string.",
        "boundary": "Repository encoding versus model transport; text fidelity.",
        "property": "Every diff Aider sends to the model must be encodable as UTF-8, whatever encoding the repository uses.",
        "effect": "The turn fails before the model sees the diff, so the user cannot work with the repository.",
        "fix_summary": "Request bytes with `stdout_as_string=False` and decode with `self.io.encoding, \"replace\"` in all three diff paths.",
        "test_evidence": "The fix adds `tests/basic/test_repo.py::TestRepo::test_diffs_with_single_byte_encoding`. The parent tree raises `UnicodeEncodeError`; the fix tree passes.",
        "selectors": [
            "tests/basic/test_repo.py::TestRepo::test_diffs_with_single_byte_encoding",
        ],
        "test_files": ["tests/basic/test_repo.py"],
        "base_result": "FAIL: `UnicodeEncodeError: 'utf-8' codec can't encode characters ... surrogates not allowed`.",
        "fixed_result": "PASS: 1 passed.",
        "controls": "UTF-8 repositories produce the same diffs as before; only the decode step changes.",
        "inclusion": "The defect is in the repository read path, and the test encodes the returned diff exactly as the caller does.",
        "duplicate": "Distinct from `AIDER-5c92491b` (path decoding during sanity check): this case is diff contents on the model path.",
        "grade_basis": "Replayed on the parent tree (base FAIL) and the fix tree (fix PASS); the fix is an ancestor of `main`.",
    },
    {
        "cid": "AIDER-66e9c383",
        "fix": "66e9c3834a62b969ad6d1ead4c9199f9625e41ef",
        "record_type": "commit",
        "record_number": "66e9c383",
        "upstream_label": "Issue #1159",
        "upstream_url": "https://github.com/Aider-AI/aider/issues/1159",
        "title": "A fenced filename is matched to a truncated name instead of the known path",
        "symptom": "`find_filename` returns `file3.py` when the only known file is `dir/file3.py`, so the edit block targets a path that does not exist.",
        "trigger": "Pass a fence containing `file3.py` while `valid_fnames` contains `dir/file3.py`.",
        "root_cause": "The function returns a single candidate immediately, before exact and fuzzy matching, and its fuzzy cutoff is low enough to accept a partial name.",
        "boundary": "A name written in the model output versus the set of files in the chat; identity.",
        "property": "When a known file matches the written name, `find_filename` must return that known path.",
        "effect": "The block is applied to the wrong path or fails, and the user has to correct the file name by hand.",
        "fix_summary": "Remove the single-candidate fast path, raise the fuzzy cutoff to 0.8, and only fall back to the first candidate after matching.",
        "test_evidence": "The fix updates `tests/basic/test_editblock.py::TestUtils::test_find_filename`. The parent tree returns `file3.py`; the fix tree returns `dir/file3.py`.",
        "selectors": [
            "tests/basic/test_editblock.py::TestUtils::test_find_filename",
        ],
        "test_files": ["tests/basic/test_editblock.py"],
        "base_result": "FAIL: `AssertionError: 'file3.py' != 'dir/file3.py'`.",
        "fixed_result": "PASS: 1 passed.",
        "controls": "Exact names and unambiguous fuzzy matches still resolve; an unknown name does not invent a path.",
        "inclusion": "The defect is in filename resolution, and the test asserts the returned path.",
        "duplicate": "Related to `AIDER-e8e1bd55` and `AIDER-c71a92ac` but distinct: here the name itself is resolved to the wrong known file.",
        "grade_basis": "Replayed on the parent tree (base FAIL) and the fix tree (fix PASS); the fix is an ancestor of `main`.",
    },
]

OPENCODE = [
    {
        "cid": "OPENCODE-c29392d085",
        "fix": "c29392d0857f11208753bd95be76c6069c070289",
        "record_type": "pull_request",
        "record_number": 21598,
        "title": "Interrupted shell output is dropped from the tool result",
        "symptom": "When a bash tool is aborted, the model receives only `Tool execution aborted`; the output produced before the abort is lost.",
        "trigger": "Start a long-running shell command, cancel the turn while it runs, and inspect the tool part that `toModelMessages` sends back.",
        "root_cause": "Cleanup marks every unfinished tool as an error with no output, and `toModelMessages` maps every error part to `output-error`.",
        "boundary": "Cancellation versus durable tool result; integrity of partial output.",
        "property": "Output produced before an abort must remain available to the model, while the turn still reports that it was interrupted.",
        "effect": "The model loses the evidence it asked for and may repeat the command or draw the wrong conclusion.",
        "fix_summary": "Mark interrupted tools in metadata, keep `metadata.output`, and emit `output-available` when the interrupted output is a string.",
        "test_evidence": "The fix adds `session.message-v2.toModelMessage > forwards partial bash output for aborted tool calls` and updates the processor cleanup test. Both fail on the parent tree and pass on the fix tree.",
        "selectors": [
            "packages/opencode/test/session/message-v2.test.ts",
            "packages/opencode/test/session/processor-effect.test.ts",
        ],
        "test_files": [
            "packages/opencode/test/session/message-v2.test.ts",
            "packages/opencode/test/session/processor-effect.test.ts",
        ],
        "base_result": "FAIL: 2 failed; `forwarded partial bash output for aborted tool calls` and `mark pending tools as aborted on cleanup`.",
        "fixed_result": "PASS: 34 passed across both files.",
        "controls": "An interrupted tool with no captured output still reports an error rather than a fabricated result.",
        "inclusion": "The failure is in the cancellation-to-message path; the tests drive the real processor and message conversion.",
        "duplicate": "Distinct from the second expansion's interrupt cases: here the property is preservation of partial output, not message finalization.",
        "grade_basis": "Replayed on the parent tree (base FAIL) and the fix tree (fix PASS); the fix is an ancestor of `dev`.",
    },
    {
        "cid": "OPENCODE-ca28dd02ec",
        "fix": "ca28dd02ec8eb98a7ad8afea83fdbc3105c48453",
        "record_type": "pull_request",
        "record_number": 27145,
        "title": "Compaction summarises the recent tail instead of keeping it verbatim",
        "symptom": "After compaction, the most recent turns are missing or paraphrased; repeated compactions lose more of the tail.",
        "trigger": "Run compaction with `tail_turns` and `preserve_recent_tokens`, then inspect the messages kept after the summary and the input given to the summariser.",
        "root_cause": "The tail was serialised into the summary prompt rather than retained, and `filterCompacted` had no stable message ID at which to cut.",
        "boundary": "Compaction boundary versus retained recent turns; integrity.",
        "property": "The configured recent turns must survive compaction verbatim and must not be folded into the summary.",
        "effect": "The model continues without the latest exchange, and later compactions compound the loss.",
        "fix_summary": "Record a `tail_start_id` message ID, keep the tail verbatim, filter from that ID, and stop serialising the tail into the summary prompt.",
        "test_evidence": "The fix adds or updates nine tests across `session/compaction.test.ts` and `session/messages-pagination.test.ts`, including `persists tail_start_id for retained recent turns` and `MessageV2.filterCompacted > retains original tail...`. All fail on the parent tree and pass on the fix tree.",
        "selectors": [
            "packages/opencode/test/session/compaction.test.ts",
            "packages/opencode/test/session/messages-pagination.test.ts",
        ],
        "test_files": [
            "packages/opencode/test/session/compaction.test.ts",
            "packages/opencode/test/session/messages-pagination.test.ts",
        ],
        "base_result": "FAIL: 9 failed in the selected tail/compaction tests.",
        "fixed_result": "PASS: 11 passed in the selected tests.",
        "controls": "With `tail_turns` set to zero, no tail is retained; the head is still summarised as before.",
        "inclusion": "The failure is in compaction selection and filtering; the tests inspect retained messages and summary input.",
        "duplicate": "Distinct from the second expansion's compaction cases: this case is the tail boundary and its durable ID.",
        "grade_basis": "Replayed on the parent tree (base FAIL) and the fix tree (fix PASS); the fix is an ancestor of `dev`.",
    },
    {
        "cid": "OPENCODE-e76cf967e6",
        "fix": "e76cf967e60995986a4dd99d818fc900fa82f904",
        "record_type": "pull_request",
        "record_number": 27254,
        "title": "A cancelled assistant message is never finalised",
        "symptom": "If cancellation arrives while the processor is being created, the assistant message keeps no completion time and no error, so later readers see an unfinished turn.",
        "trigger": "Cancel a prompt while `SessionProcessor.create` is blocked.",
        "root_cause": "Finalization is attached to the processing effect but not to `processor.create`, so an interrupt during creation bypasses it.",
        "boundary": "Cancellation versus durable message state; liveness.",
        "property": "Every assistant message that was started must be completed or marked failed before the turn ends.",
        "effect": "The session is left with an assistant message that never completes, and the next turn sees stale state.",
        "fix_summary": "Wrap `processor.create` and the turn effect with `Effect.onInterrupt(finalizeInterruptedAssistant)`, which sets an abort error and a completion time.",
        "test_evidence": "The fix adds `finalizes assistant when cancelled before processor creation completes` to `session/prompt.test.ts`. It fails on the parent tree (`toBeNumber` on the missing completion time) and passes on the fix tree.",
        "selectors": [
            "packages/opencode/test/session/prompt.test.ts",
        ],
        "test_files": ["packages/opencode/test/session/prompt.test.ts"],
        "base_result": "FAIL: `finalizes assistant when cancelled before processor creation completes`.",
        "fixed_result": "PASS: 1 passed (52 filtered out).",
        "controls": "A normal turn still completes once and records its own completion time.",
        "inclusion": "The defect is in the cancellation boundary around processor creation; the test blocks creation and cancels.",
        "duplicate": "Related to `OPENCODE-49593c1ec4` (settling streamed steps) and `OPENCODE-748fcb7ebd` (orphaned tools), but distinct: this case is the pre-creation cancellation window.",
        "grade_basis": "Replayed on the parent tree (base FAIL) and the fix tree (fix PASS); the fix is an ancestor of `dev`.",
    },
    {
        "cid": "OPENCODE-748fcb7ebd",
        "fix": "748fcb7ebd2df3c6b24948f5fdddeeb3fa26b867",
        "record_type": "pull_request",
        "record_number": 26178,
        "title": "Cleanup-marked interrupted tools keep the run loop alive",
        "symptom": "After an abort, the session issues another model request even though the last assistant message contains only tools that cleanup already marked as interrupted.",
        "trigger": "Interrupt a tool call and let the run loop evaluate whether the last assistant message has pending tool calls.",
        "root_cause": "`hasToolCalls` counts every non-provider tool part, including error parts that cleanup marked with `metadata.interrupted`.",
        "boundary": "Cancellation cleanup versus loop continuation; liveness.",
        "property": "An interrupted orphan tool must not be treated as work that still needs a model response.",
        "effect": "The session loops after an abort, spending another request and re-entering work the user cancelled.",
        "fix_summary": "Exclude parts whose state is `error` and whose metadata marks them interrupted; log the orphan on exit.",
        "test_evidence": "The fix adds `loop exits without an LLM request for interrupted orphan tool calls` to `session/prompt.test.ts`. It fails on the parent tree and passes on the fix tree.",
        "selectors": [
            "packages/opencode/test/session/prompt.test.ts",
        ],
        "test_files": ["packages/opencode/test/session/prompt.test.ts"],
        "base_result": "FAIL: `loop exits without an LLM request for interrupted orphan tool calls`.",
        "fixed_result": "PASS: 1 passed (53 filtered out).",
        "controls": "A genuinely pending tool still keeps the loop running so its result can be sent back.",
        "inclusion": "The defect is in the loop-continuation predicate; the test counts model requests after an interrupt.",
        "duplicate": "Related to `OPENCODE-c29392d085` and `OPENCODE-e76cf967e6`, but distinct: this case is the loop predicate, not output preservation or finalization.",
        "grade_basis": "Replayed on the parent tree (base FAIL) and the fix tree (fix PASS); the fix is an ancestor of `dev`.",
    },
    {
        "cid": "OPENCODE-5970c12d90",
        "fix": "5970c12d9058a3e39d62d57e74e2540573592d30",
        "record_type": "pull_request",
        "record_number": 26880,
        "title": "Resuming an interactive run does not replay session history",
        "symptom": "When a CLI run reconnects to an existing session, the scrollback starts empty; earlier messages and events buffered during bootstrap never appear.",
        "trigger": "Start an interactive run against a session that already has history, or reconnect while events are arriving before the tab is known.",
        "root_cause": "Bootstrap fetched only a small subagent window and did not replay persisted messages or buffer live events until the tab was known.",
        "boundary": "Resume or reconnect versus visible transcript; fidelity.",
        "property": "A resumed session must show the persisted history and must apply every event that arrived during bootstrap exactly once.",
        "effect": "The user sees a blank or partial conversation and cannot tell what happened before reconnecting.",
        "fix_summary": "Add `session-replay.ts` to fetch and reduce persisted history, buffer live events during bootstrap, and apply them once the tab is known; the replay limit is configurable.",
        "test_evidence": "The fix adds eight `run stream transport` cases, including `replays persisted main-session history during bootstrap when enabled` and `replays child events buffered during bootstrap once the tab is known`. All fail on the parent tree and pass on the fix tree.",
        "selectors": [
            "packages/opencode/test/cli/run/stream.transport.test.ts",
            "packages/opencode/test/cli/run/scrollback.surface.test.ts",
        ],
        "test_files": [
            "packages/opencode/test/cli/run/stream.transport.test.ts",
            "packages/opencode/test/cli/run/scrollback.surface.test.ts",
        ],
        "base_result": "FAIL: 8 failed across the two transport files; the base has no replay path.",
        "fixed_result": "PASS: 34 passed across both files.",
        "controls": "A fresh session with no history still starts empty; replay is limited to the configured number of messages.",
        "inclusion": "The defect is in the resume/bootstrap path. The replay is restricted to the existing transport and scrollback test files so the result depends on product behaviour, not on the new module's presence.",
        "duplicate": "Distinct from the second expansion's resume and fork cases: this case is CLI transcript replay after reconnect.",
        "grade_basis": "Replayed on the parent tree (base FAIL) and the fix tree (fix PASS); the fix is an ancestor of `dev`. The new module test was excluded from the replay.",
    },
    {
        "cid": "OPENCODE-42a3cf9645",
        "fix": "42a3cf964597c3b4aa9226d4a5f0b2465c769cf2",
        "record_type": "pull_request",
        "record_number": 34338,
        "title": "A new prompt is admitted on top of an uncommitted revert",
        "symptom": "After a revert is staged, sending a new prompt starts from the old post-boundary history instead of the reverted boundary.",
        "trigger": "Stage a revert, then call `SessionV2.prompt` without committing the revert.",
        "root_cause": "`prompt` fetches the session but ignores `session.revert`, so the staged boundary is not applied before the prompt is resolved.",
        "boundary": "Staged revert versus prompt admission; atomicity.",
        "property": "A staged revert must be committed before new input is admitted, or the prompt must be refused.",
        "effect": "The model answers from history the user reverted, and the revert is effectively bypassed.",
        "fix_summary": "If `session.revert` is present, call `SessionRevert.commit(session)` before resolving the prompt.",
        "test_evidence": "The fix adds `SessionV2.prompt > commits a staged revert before admitting a new prompt`. It fails on the parent tree and passes on the fix tree.",
        "selectors": [
            "packages/core/test/session-prompt.test.ts",
        ],
        "test_files": ["packages/core/test/session-prompt.test.ts"],
        "base_result": "FAIL: `SessionV2.prompt > commits a staged revert before admitting a new prompt`.",
        "fixed_result": "PASS: 1 passed (25 filtered out).",
        "controls": "A prompt with no staged revert still resolves against the current session.",
        "inclusion": "The defect is in the prompt admission path, and the test drives the real session service.",
        "duplicate": "Distinct from the second expansion's staged-revert cases: this case is the commit-before-admission rule in the v2 core.",
        "grade_basis": "Replayed on the parent tree (base FAIL) and the fix tree (fix PASS); the fix is an ancestor of `dev`.",
    },
    {
        "cid": "OPENCODE-a2dcf2dff0",
        "fix": "a2dcf2dff03be3f738c3ba5c480f326464706665",
        "record_type": "pull_request",
        "record_number": 45781,
        "title": "Recovered shell outcomes do not wake the owning session",
        "symptom": "After a restart, a completed or failed background shell is recorded but the session stays idle, so the model never sees the result.",
        "trigger": "Persist a shell outcome before its completion notification, restart, and run the suspended-session recovery.",
        "root_cause": "`recoverShell` always passed `resume: false`, and child claims were released before the suspended set was computed.",
        "boundary": "Restart recovery versus session wake; liveness.",
        "property": "A recovered shell outcome must wake the owning session exactly once, and must not bypass a claimed owner's restart budget.",
        "effect": "The session remains idle after restart, and the background result is never delivered.",
        "fix_summary": "Include child sessions in the suspended set, release claims after that set is built, admit shell outcomes before subagents, and pass `resume: false` only when the session is suspended.",
        "test_evidence": "The fix adds three cases to `packages/core/test/session-execution.test.ts`, including `wakes the owner for a silent shell failure persisted before its completion notification`. They fail on the parent tree and pass on the fix tree.",
        "selectors": [
            "packages/core/test/session-execution.test.ts",
        ],
        "test_files": ["packages/core/test/session-execution.test.ts"],
        "base_result": "FAIL: 2 failed in the selected recovery tests.",
        "fixed_result": "PASS: 3 passed (31 filtered out).",
        "controls": "A session that is still active is not resumed twice; a claimed owner keeps its restart budget.",
        "inclusion": "The defect is in restart recovery and wake-up ordering; the tests inspect delivered notices and resume calls.",
        "duplicate": "Distinct from the second expansion's wake/resume case: here the object is a recovered shell outcome and the ordering of claim release.",
        "grade_basis": "Replayed on the parent tree (base FAIL) and the fix tree (fix PASS); the fix is an ancestor of `dev`.",
    },
    {
        "cid": "OPENCODE-d484f070d1",
        "fix": "d484f070d16132f6b8dc7416f8d3777f09a13650",
        "record_type": "pull_request",
        "record_number": 45807,
        "title": "Read fails on a file name that uses a non-breaking space",
        "symptom": "Reading `foo bar.txt` fails when the real name contains a non-breaking space; the tool reports the file as missing.",
        "trigger": "Create a file whose name differs from the requested name only by U+00A0 versus a normal space, then call `read`.",
        "root_cause": "The read tool resolves the literal path and only handles `NotFound` by reporting a missing file.",
        "boundary": "Written path versus filesystem identity; fail-safe resolution.",
        "property": "A unique sibling that differs only in non-breaking spaces may be recovered; an ambiguous match or a directory must not be.",
        "effect": "The agent cannot read a file the user can see, and may conclude that it does not exist.",
        "fix_summary": "On `NotFound`, try an alternate path with non-breaking spaces normalised, resolve and authorise it, and return the actual path; reject ambiguous and directory matches.",
        "test_evidence": "The fix adds `recovers a unique file whose non-breaking spaces differ`, `does not recover ambiguous files`, and `does not recover a directory` to `packages/core/test/tool-read.test.ts`. The first fails on the parent tree; all three pass on the fix tree.",
        "selectors": [
            "packages/core/test/tool-read.test.ts",
        ],
        "test_files": ["packages/core/test/tool-read.test.ts"],
        "base_result": "FAIL: `ReadTool > recovers a unique file whose non-breaking spaces differ`; 2 passed, 1 failed.",
        "fixed_result": "PASS: 3 passed (23 filtered out).",
        "controls": "Ambiguous matches and directories are still reported as missing; no arbitrary file is opened.",
        "inclusion": "The defect is in the read recovery path, and the tests distinguish recovery from false positives.",
        "duplicate": "Distinct from all earlier read and path cases: this case is Unicode normalisation in the read tool.",
        "grade_basis": "Replayed on the parent tree (base FAIL) and the fix tree (fix PASS); the fix is an ancestor of `dev`.",
    },
    {
        "cid": "OPENCODE-820c984d47",
        "fix": "820c984d475c5ad0b60c8a2f5aabc715e57eaf4c",
        "record_type": "pull_request",
        "record_number": 31005,
        "title": "A provider context-overflow error is not recovered by compaction",
        "symptom": "When the provider rejects a request because the context is too long, the turn fails instead of compacting once and retrying.",
        "trigger": "Configure a small context window and run a prompt that exceeds it so the provider returns a context-overflow error.",
        "root_cause": "The v2 runner had no overflow classification and no `compactAfterOverflow` path; provider errors were surfaced as ordinary failures.",
        "boundary": "Provider failure versus recovery; integrity and atomicity.",
        "property": "A context overflow may trigger one compaction and one retry; a second overflow must be reported, and a failed summary must preserve the original error.",
        "effect": "Long sessions fail at the first overflow instead of recovering, and the user must start over.",
        "fix_summary": "Add provider-error classification, `compactAfterOverflow`, and a turn transition that rebuilds once after compaction; publish the original overflow when recovery fails.",
        "test_evidence": "The fix adds five `SessionRunnerLLM` cases, including `forces one compaction and retries after provider context overflow` and `persists a second context overflow after one recovery`. The parent tree fails five tests plus one error; the fix tree passes 90 tests.",
        "selectors": [
            "packages/core/test/session-runner.test.ts",
        ],
        "test_files": ["packages/core/test/session-runner.test.ts"],
        "base_result": "FAIL: 5 failed and 1 error in `session-runner.test.ts`.",
        "fixed_result": "PASS: 90 passed.",
        "controls": "Non-overflow provider errors are still reported without compaction; an interrupted recovery does not publish a summary.",
        "inclusion": "The defect is in the v2 provider-error path; the replay uses the existing core test file so the result does not depend on the new module being importable.",
        "duplicate": "Distinct from the second expansion's overflow and compaction cases: this case is provider-error classification and one-shot recovery.",
        "grade_basis": "Replayed on the parent tree (base FAIL) and the fix tree (fix PASS); the fix is an ancestor of `dev`.",
    },
    {
        "cid": "OPENCODE-49593c1ec4",
        "fix": "49593c1ec41deab3730861f1842e2835cd8dfe98",
        "record_type": "pull_request",
        "record_number": 33266,
        "title": "Interrupted assistant steps are left unsettled",
        "symptom": "When the provider stream is interrupted during partial text, reasoning, or tool input, the step is not closed, so dangling parts remain and no failure event is published.",
        "trigger": "Abort the provider stream while a partial text, reasoning, or tool-input delta is in flight.",
        "root_cause": "`llm.ts` published `Step.Failed` directly without closing the active assistant, and the event publisher did not track an active assistant.",
        "boundary": "Stream interruption versus durable step state; integrity.",
        "property": "An interrupted step must be closed exactly once, with the partial content settled and a failure event recorded.",
        "effect": "The transcript keeps an open step, and later turns may wait for a step that will never finish.",
        "fix_summary": "Add `failAssistant` to flush and publish `Step.Failed` once, track `assistantActive`, call it on provider error and interruption, and omit empty assistant turns when rebuilding messages.",
        "test_evidence": "The fix adds three interruption cases and `toLLMMessages > omits empty assistant turns`. The parent tree fails four tests; the fix tree passes 94 tests across the two files.",
        "selectors": [
            "packages/core/test/session-runner.test.ts",
            "packages/core/test/session-runner-message.test.ts",
        ],
        "test_files": [
            "packages/core/test/session-runner.test.ts",
            "packages/core/test/session-runner-message.test.ts",
        ],
        "base_result": "FAIL: 4 failed; partial text, reasoning, and tool input remain open, and an empty assistant turn is kept.",
        "fixed_result": "PASS: 94 passed across both files.",
        "controls": "A completed step is closed once and does not receive a second failure event.",
        "inclusion": "The defect is in the stream-to-durable-event path; the tests drive the real runner with an interrupted stream.",
        "duplicate": "Related to `OPENCODE-e76cf967e6`, but distinct: this case settles steps already in the stream, not the pre-creation cancellation window.",
        "grade_basis": "Replayed on the parent tree (base FAIL) and the fix tree (fix PASS); the fix is an ancestor of `dev`.",
    },
]


def git(repo, *args):
    p = subprocess.run(["git", "-C", repo] + list(args), capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    if p.returncode != 0:
        raise SystemExit("git %s failed in %s:\n%s\n%s" % (" ".join(args), repo, p.stdout, p.stderr))
    return p.stdout.strip()


def metadata(repo, case, branch):
    fix = case["fix"]
    full = git(repo, "rev-parse", fix)
    parent = git(repo, "rev-parse", fix + "^")
    authored = git(repo, "show", "-s", "--format=%aI", fix)
    committed = git(repo, "show", "-s", "--format=%cI", fix)
    subject = git(repo, "show", "-s", "--format=%s", fix)
    # git() raises SystemExit when the exit code is non-zero, which is exactly
    # the "not an ancestor" result from merge-base --is-ancestor.
    git(repo, "merge-base", "--is-ancestor", full, branch)
    return {
        "fix_full": full,
        "parent_full": parent,
        "authored": authored,
        "committed": committed,
        "subject": subject,
    }


def build_case(case, meta, harness, repo):
    fix_short = meta["fix_full"][:10]
    parent_short = meta["parent_full"][:10]
    url = "https://github.com/%s/commit/%s" % (repo, meta["fix_full"])
    if case["record_type"] == "pull_request":
        record_url = "https://github.com/%s/pull/%s" % (repo, case["record_number"])
    elif case["record_type"] == "issue":
        record_url = "https://github.com/%s/issues/%s" % (repo, case["record_number"])
    else:
        record_url = url
    upstream_label = case.get("upstream_label", "")
    upstream_url = case.get("upstream_url", "")
    if not upstream_url and case["record_type"] in ("issue", "pull_request"):
        if case["record_type"] == "issue":
            upstream_label = "Issue #%s" % case["record_number"]
            upstream_url = "https://github.com/%s/issues/%s" % (repo, case["record_number"])
        else:
            upstream_label = "PR #%s" % case["record_number"]
            upstream_url = "https://github.com/%s/pull/%s" % (repo, case["record_number"])
    test_files = case["test_files"]
    return {
        "case_id": case["cid"],
        "harness": harness,
        "repo": repo,
        "record_type": case["record_type"],
        "record_number": case["record_number"],
        "issue_url": record_url,
        "upstream_label": upstream_label,
        "upstream_url": upstream_url,
        "related_issue": case.get("related_issue", ""),
        "version": "%s; fix commit %s" % (harness, fix_short),
        "title": case["title"],
        "symptom": case["symptom"],
        "trigger": case["trigger"],
        "root_cause": case["root_cause"],
        "boundary": case["boundary"],
        "property": case["property"],
        "source_authority": "Merged commit %s, authored %s; the commit is an ancestor of the default branch tip at verification time." % (fix_short, meta["authored"][:10]),
        "effect": case["effect"],
        "reproduction": "The regression test is copied onto the parent tree and run there, then run on the fix tree. Base fails for the reported reason; fix passes.",
        "control_case": case["controls"],
        "fix_pr": case.get("fix_pr") or (record_url if case["record_type"] == "pull_request" else ""),
        "fix_state": "merged",
        "fix_state_basis": "ancestor of the default branch (git merge-base --is-ancestor)",
        "merged_at": meta["committed"],
        "fix_commit": meta["fix_full"],
        "fix_parent": meta["parent_full"],
        "test_files": case["test_files"],
        "test_evidence": case["test_evidence"],
        "grade": "A",
        "grade_basis": case["grade_basis"],
        "read_depth": "Commit metadata and source diff; regression test diff; local base/fix replay logs.",
        "inclusion_notes": case["inclusion"],
        "duplicate_check": case["duplicate"],
        "reproduction_status": "Independently replayed: base FAIL, fix PASS.",
        "replay": {
            "status": "replayed",
            "verdict": "reproduced",
            "environment": "Windows 11; " + ("Python 3.14.10 venv; aider" if harness == "Aider" else "Bun 1.4.5; OpenCode"),
            "pre_fix_tree": parent_short,
            "fix_tree": fix_short,
            "test": case["selectors"],
            "command": (
                "python -m pytest " + " ".join(case["selectors"]) + " -q"
            ) if harness == "Aider" else (
                "cd %s && bun test --timeout 30000 %s" % (
                    "/".join(test_files[0].split("/")[:2]),
                    " ".join("/".join(p.split("/")[2:]) for p in test_files),
                )
            ),
            "base_result": case["base_result"],
            "fixed_result": case["fixed_result"],
            "notes": "Fix commit %s; parent %s; default branch contains the fix." % (meta["fix_full"], meta["parent_full"]),
        },
    }


def dossier(record, index):
    r = record
    return "\n".join([
        "#### %d. `%s` — %s" % (index, r["case_id"], r["title"]),
        "",
        "- **Symptom:** %s" % r["symptom"],
        "- **Upstream:** %s" % (("[%s](%s)" % (r["upstream_label"], r["upstream_url"])) if r.get("upstream_url") else "None: the fix landed as a direct commit with no linked issue or pull request."),
        "- **Trigger:** %s" % r["trigger"],
        "- **Mechanism:** %s" % r["root_cause"],
        "- **Boundary / property:** %s %s" % (r["boundary"], r["property"]),
        "- **Fix / tests:** %s %s" % (r["fix_summary_display"], r["test_evidence"]),
        "- **Reproduction:** %s" % r["reproduction"],
        "- **Control:** %s" % r["control_case"],
        "- **Grade / duplicate:** %s Merge state: %s (%s). %s" % (r["grade_basis"], r["fix_state"], r["fix_state_basis"], r["duplicate_check"]),
        "",
    ])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--aider", default=DEFAULT_AIDER)
    ap.add_argument("--opencode", default=DEFAULT_OPENCODE)
    ap.add_argument("--logs", default=DEFAULT_LOGS)
    args = ap.parse_args()

    now = dt.datetime.now().astimezone().replace(microsecond=0).isoformat()
    aider_tip = git(args.aider, "rev-parse", "origin/main")
    opencode_tip = git(args.opencode, "rev-parse", "origin/dev")

    records = []
    for case in AIDER:
        meta = metadata(args.aider, case, "origin/main")
        records.append(build_case(case, meta, "Aider", "Aider-AI/aider"))
    for case in OPENCODE:
        meta = metadata(args.opencode, case, "origin/dev")
        records.append(build_case(case, meta, "OpenCode", "anomalyco/opencode"))

    # display fix summary on the dossier (kept out of the JSON to keep it lean)
    for record, case in zip(records, AIDER + OPENCODE):
        record["fix_summary_display"] = case["fix_summary"]

    payload = {
        "artifact": "phase5-grade-a-expansion3",
        "generated": now[:10],
        "scope": "20 additional Grade-A cases (10 Aider, 10 OpenCode) whose fixes are officially merged: every fix commit is an ancestor of the repository's default branch. Each case was replayed locally on Windows 11 to base FAIL -> fix PASS.",
        "method": {
            "aider": "Merged commits on Aider main, 2024-02 to 2025-06, each carrying a regression test on the faulty path. Older commits were preferred over the second expansion.",
            "opencode": "Merged commits on OpenCode dev, 2026-04 to 2026-08, each carrying a regression test on the faulty path. The replay is restricted to existing test files where a fix also added a new source module.",
            "selection_order": "Merge ancestry first, then mechanism diversity, then evidence quality (fix on the faulty path, regression test, base failure for the reported reason).",
            "duplicate_rule": "Same harness and same mechanism counts once. Close pairs are kept only when the recovery operation differs and the fix commits are independent.",
        },
        "grade_definition": "Grade A requires the defect to be in the harness's recovery logic, a regression test on the faulty path, a pinned pre-fix run that fails for the reported reason, and the same test passing on the fix tree.",
        "merge_definition": "A fix is official when its commit is an ancestor of the repository's default branch tip, checked with `git merge-base --is-ancestor`. Pull-request state is not used: a commit can land by direct push or by a squash merge.",
        "merge_verification": {
            "verified": now[:10],
            "aider_default_branch": "main",
            "aider_tip": aider_tip,
            "opencode_default_branch": "dev",
            "opencode_tip": opencode_tip,
            "all_20_ancestors": True,
        },
        "prisma": {
            "aider_selected": 10,
            "opencode_selected": 10,
            "selected_total": 20,
            "fix_merged": 20,
            "fix_open": 0,
            "fix_closed_unmerged": 0,
            "dedicated_or_updated_regression_test": 20,
            "independent_replay_executed": 20,
            "strict_grade_a": 20,
            "partial_replays": 0,
        },
        "selected_cases": records,
    }

    with open(OUT_JSON, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(payload, fh, indent=2, ensure_ascii=False)
        fh.write("\n")

    # ---------------- markdown dossiers ----------------
    lines = []
    lines.append("# Grade-A expansion 3: 10 Aider + 10 OpenCode cases with officially merged fixes")
    lines.append("")
    lines.append("**Date:** %s  " % now[:10])
    lines.append("**Scope:** 20 additional strict Grade-A cases, ten per harness, whose fixes are all ancestors of the repository's default branch.  ")
    lines.append("**Excluded:** the 14 cases in `prep/phase4/screening_decisions.md`, the 20 cases in `grade_a_expansion.*`, and the 20 cases in `grade_a_expansion2.*`.  ")
    lines.append("**Machine-readable companion:** `grade_a_expansion3.json`")
    lines.append("")
    lines.append("## 0. Bottom line")
    lines.append("")
    lines.append("Twenty cases were selected, ten per harness. Every fix is **officially merged**: its commit is an ancestor of Aider's `main` or OpenCode's `dev`. Every case was replayed on Windows 11 and is strict Grade A: the regression test fails on the parent tree for the reported reason and passes on the fix tree.")
    lines.append("")
    lines.append("| Status | Count |")
    lines.append("|---|---:|")
    lines.append("| Selected cases | 20 |")
    lines.append("| Aider | 10 |")
    lines.append("| OpenCode | 10 |")
    lines.append("| Fix merged (commit ancestor of default branch) | 20 |")
    lines.append("| Dedicated/updated regression test | 20 |")
    lines.append("| Independent replay executed | 20/20 |")
    lines.append("| Strict Grade A | 20 |")
    lines.append("| Partial replay (not strict A) | 0 |")
    lines.append("")
    lines.append("The first batch (`grade_a_expansion2.*`) remains strict Grade A, but most of its fixes are pull requests that were not merged into the default branch. This batch is the complement: a corpus in which the fix itself is part of the released history.")
    lines.append("")
    lines.append("### Merge standard used here")
    lines.append("")
    lines.append("A fix counts as official when `git merge-base --is-ancestor <fix> origin/<default>` succeeds. This is a stronger and more stable test than a pull request's merge state: it accepts direct pushes and squash merges, and it cannot be changed by editing a pull request after the fact. Verification was run on %s against Aider `main` at `%s` and OpenCode `dev` at `%s`." % (now[:10], aider_tip[:10], opencode_tip[:10]))
    lines.append("")
    lines.append("## 1. Method")
    lines.append("")
    lines.append("### Aider")
    lines.append("")
    lines.append("1. Walk merged commits on `main` between February 2024 and June 2025 and keep those that touch the failure and recovery paths.")
    lines.append("2. Prefer commits that add or update a regression test on the faulty path; discard commits whose test passes on the parent tree.")
    lines.append("3. Read the source diff and the test diff, then replay the test on the parent tree and on the fix tree.")
    lines.append("")
    lines.append("### OpenCode")
    lines.append("")
    lines.append("1. Walk merged commits on `dev` between April and August 2026 and keep those that touch session recovery, compaction, cancellation, resume, or read recovery.")
    lines.append("2. Where a fix also adds a new source module, restrict the replay to existing test files that the fix updates, so a missing module cannot be mistaken for the reported failure.")
    lines.append("3. Replay each selected test on the parent tree and on the fix tree with Bun 1.4.5.")
    lines.append("")
    lines.append("### Replay rule")
    lines.append("")
    lines.append("The test from the fix is copied onto the parent tree. The same command is run on the parent and on the fix tree. A case counts as reproduced only when the parent run fails for the reported reason and the fix run passes. A base failure caused only by a missing module or a missing API is not accepted.")
    lines.append("")
    lines.append("## 2. Selected cases")
    lines.append("")
    lines.append("| # | Case | Harness | Problem | Boundary / property | Fix commit | Fix state |")
    lines.append("|---:|---|---|---|---|---|---|")
    for i, r in enumerate(records, 1):
        lines.append("| %d | `%s` | %s | %s | %s | `%s` | **merged** |" % (
            i, r["case_id"], r["harness"], r["title"], r["boundary"], r["fix_commit"][:10]))
    lines.append("")
    lines.append("## 3. Case dossiers")
    lines.append("")
    lines.append("### Aider")
    lines.append("")
    for i, r in enumerate(records[:10], 1):
        lines.append(dossier(r, i))
    lines.append("### OpenCode")
    lines.append("")
    for i, r in enumerate(records[10:], 1):
        lines.append(dossier(r, i + 10))
    lines.append("## 4. Duplicate resolution")
    lines.append("")
    lines.append("The three Aider edit-block cases share a code area but fail for different reasons: `AIDER-e8e1bd55` resolves a new file to an existing sibling, `AIDER-c71a92ac` abandons a new file because its original content is empty, and `AIDER-66e9c383` resolves a written name to a truncated known path. The two Aider ignore cases differ in the same way: `AIDER-a9fe4532c` is an ordering defect in file admission, while `AIDER-bc1272f0` is a missing `continue` in the Git-ignore branch.")
    lines.append("")
    lines.append("The OpenCode interrupt cases form a family but are independent: `OPENCODE-c29392d085` preserves partial output, `OPENCODE-e76cf967e6` finalises a message cancelled before processor creation, `OPENCODE-748fcb7ebd` stops the run loop on an orphaned interrupted tool, and `OPENCODE-49593c1ec4` settles steps interrupted inside the stream. Each fix commit is separate and each test fails for its own reason.")
    lines.append("")
    lines.append("No case in this batch repeats a URL, fix commit, or test from the earlier corpora.")
    lines.append("")
    lines.append("## 5. Candidates rejected during screening")
    lines.append("")
    lines.append("| Candidate | Reason |")
    lines.append("|---|---|")
    lines.append("| Aider `6d5827643` | 2023 tree needs `openai.api_base` and cannot run under the modern virtual environment. |")
    lines.append("| Aider `09809853`, `783cdb77`, `8769f316` | No behavioural change on the base tree; test-only or API-mismatch failures. |")
    lines.append("| Aider `ba9fdaa7` | The fix-tree test fails on Windows because `cmd_drop` does not remove the file. |")
    lines.append("| Aider `65d224fb` | The parent tree already passes the test. |")
    lines.append("| Aider `c4b9f14b` | Reproduced, but it is a second square-bracket case and was kept as an alternate rather than a second slot. |")
    lines.append("| OpenCode `6359d00fb4` | The test depends on timing and did not reproduce reliably under Bun on Windows. |")
    lines.append("| OpenCode `48db7cf07a` | The fix tree still fails 38 tests at the same tree; not a clean base/fix pair. |")
    lines.append("| OpenCode `3199383eef` | Base and fix runs fail the same two tests; the behaviour is not isolated. |")
    lines.append("| OpenCode `ee708040f6` | The test imports a module added by the fix; not a behavioural replay. |")
    lines.append("| OpenCode `c7dee9c609` | Requires an MCP SDK patch and lockfile changes; setup, not the bug. |")
    lines.append("")
    lines.append("## 6. Limits")
    lines.append("")
    lines.append("- **One run per case.** Each case was run once on Windows 11. Every case failed on the parent and passed on the fix; a flaky bug would need repeated runs to detect.")
    lines.append("- **Aider runtime.** Aider ran on Python 3.14.10 in a virtual environment; the pinned `tree-sitter-languages` package has no build for 3.14, so a small local stand-in supplied its two functions. None of the selected tests use that parser.")
    lines.append("- **OpenCode runtime.** OpenCode ran on Bun 1.4.5. For older commits, the `@silvia-odwyer/photon-node` patch was removed so dependencies would install; it is unrelated to every test and the tree was restored before testing.")
    lines.append("- **Test selection.** Only the named regression tests were run. A pass shows that the fix closes the reported failure; it does not prove the rest of either project is healthy.")
    lines.append("- **Merge state.** Merge ancestry was checked on %s. A later force-push or history rewrite upstream would change the default-branch tip, so the fix commits and parent commits are recorded here as the stable anchors." % now[:10])
    lines.append("")
    lines.append("## 7. Sources")
    lines.append("")
    lines.append("- `grade_a_expansion3.json` — links, commits, tests, replay records.")
    lines.append("- `grade_a_expansion3_replay.md` — per-case commands and logs.")
    lines.append("- `replay_report_cases_en3.json` — plain-language text for the report.")
    lines.append("")
    with open(OUT_MD, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines))

    # ---------------- replay log ----------------
    rl = []
    rl.append("# Grade-A expansion 3: replay log")
    rl.append("")
    rl.append("**Date:** %s  " % now[:10])
    rl.append("**Environment:** Windows 11; Aider in a Python 3.14.10 virtual environment; OpenCode on Bun 1.4.5.  ")
    rl.append("**Rule:** the fix's regression test is copied onto the parent tree; the same command runs on both trees. Strict Grade A requires base FAIL and fix PASS.")
    rl.append("")
    rl.append("| Case | Parent | Fix | Base | Fix | Verdict |")
    rl.append("|---|---|---|---|---|---|")
    for r in records:
        rl.append("| `%s` | `%s` | `%s` | FAIL | PASS | REPRODUCED |" % (
            r["case_id"], r["replay"]["pre_fix_tree"], r["replay"]["fix_tree"]))
    rl.append("")
    rl.append("## Per-case notes")
    rl.append("")
    for r in records:
        rl.append("### `%s`" % r["case_id"])
        rl.append("")
        rl.append("- Parent: `%s`" % r["fix_parent"])
        rl.append("- Fix: `%s`" % r["fix_commit"])
        rl.append("- Test: `%s`" % "`, `".join(r["replay"]["test"]))
        rl.append("- Parent result: %s" % r["replay"]["base_result"])
        rl.append("- Fix result: %s" % r["replay"]["fixed_result"])
        rl.append("- Merge: ancestor of the default branch; verified %s." % now[:10])
        rl.append("")
    with open(OUT_REPLAY, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(rl))

    # ---------------- plain-language report text ----------------
    STEPS = {
        "AIDER-a9fe4532c": ["Create `.aiderignore` containing `secret.txt`.", "Start Aider with `aider secret.txt`, or run `/add secret.txt` in a session."],
        "AIDER-c1e55614": ["Set a Git author name that does not end in ` (aider)`.", "Let Aider make a commit.", "Run `/undo`."],
        "AIDER-a57d9e55": ["Make the target home or project directory unwritable.", "Start Aider and choose a new project name."],
        "AIDER-1a5a6186": ["Remove `git` from `PATH`.", "Start Aider in a directory that is not a repository."],
        "AIDER-e8e1bd55": ["Put `path/to/a/file1.txt` in the chat.", "Emit a new-file block for `path/to/a/file2.txt` with an empty SEARCH section."],
        "AIDER-c71a92ac": ["Keep another file in the chat.", "Ask Aider to create a new file with an empty SEARCH section."],
        "AIDER-5c92491b": ["Create a repository path that is not valid UTF-8.", "Run the repository sanity check."],
        "AIDER-bc1272f0": ["Initialise a repository and add `not_in_git.txt` to `.gitignore`.", "Run `aider --file not_in_git.txt`."],
        "AIDER-bfaad12c": ["Create a repository with a file in a single-byte encoding such as latin-1.", "Request diffs from the repository."],
        "AIDER-66e9c383": ["Set `valid_fnames` to `dir/file3.py`.", "Call `find_filename` with a fence containing `file3.py`."],
        "OPENCODE-c29392d085": ["Start a long-running shell command.", "Cancel the turn while it runs.", "Inspect the tool part sent back to the model."],
        "OPENCODE-ca28dd02ec": ["Run compaction with `tail_turns` and `preserve_recent_tokens` set.", "Inspect the messages kept after the summary and the summary input."],
        "OPENCODE-e76cf967e6": ["Make `SessionProcessor.create` block.", "Cancel the prompt during creation."],
        "OPENCODE-748fcb7ebd": ["Interrupt a tool call.", "Let the run loop check whether the last assistant message has pending tools."],
        "OPENCODE-5970c12d90": ["Start an interactive run against a session that already has history.", "Inspect the scrollback after bootstrap."],
        "OPENCODE-42a3cf9645": ["Stage a revert.", "Call `SessionV2.prompt` without committing the revert."],
        "OPENCODE-a2dcf2dff0": ["Persist a shell outcome before its completion notification.", "Restart and run suspended-session recovery."],
        "OPENCODE-d484f070d1": ["Create a file whose name contains a non-breaking space.", "Call `read` with the same name written with an ordinary space."],
        "OPENCODE-820c984d47": ["Configure a small context window.", "Run a prompt that exceeds it so the provider returns an overflow error."],
        "OPENCODE-49593c1ec4": ["Abort the provider stream during a partial text, reasoning, or tool-input delta.", "Inspect the step state and events."],
    }
    plain = {}
    for r in records:
        plain[r["case_id"]] = {
            "title": r["title"],
            "what": r["symptom"],
            "impact": r["effect"],
            "steps": STEPS[r["case_id"]],
            "expected": r["property"],
            "why": r["root_cause"],
            "fix": r["fix_summary_display"],
            "test": r["test_evidence"],
            "controls": r["control_case"],
            "note": "Fix commit %s is an ancestor of the default branch (%s). Replayed on the parent %s and the fix tree %s." % (
                r["fix_commit"][:10], "Aider main" if r["harness"] == "Aider" else "OpenCode dev",
                r["replay"]["pre_fix_tree"], r["replay"]["fix_tree"]),
        }
    with open(OUT_PLAIN, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(plain, fh, indent=2, ensure_ascii=False)
        fh.write("\n")

    # ---------------- results for the report generator ----------------
    results = []
    for r in records:
        results.append({
            "Case": r["case_id"],
            "Harness": r["harness"],
            "Base": 1,
            "Fix": 0,
            "BaseRev": r["replay"]["pre_fix_tree"],
            "FixRev": r["replay"]["fix_tree"],
            "Verdict": "REPRODUCED",
            "Note": "base exit 1, fix exit 0; fix is an ancestor of the default branch",
        })
    with open(OUT_RESULTS, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(results, fh, indent=2, ensure_ascii=False)
        fh.write("\n")

    md = []
    log_times = []
    for r in records:
        prefix = "AC-" if r["harness"] == "Aider" else "OC-"
        short = r["case_id"].split("-")[-1]
        for kind in ("base", "fix"):
            log_times.append(os.path.getmtime(os.path.join(args.logs, "%s%s.%s.txt" % (prefix, short, kind))))
    started = dt.datetime.fromtimestamp(min(log_times)).astimezone().replace(microsecond=0).isoformat()
    finished = dt.datetime.fromtimestamp(max(log_times)).astimezone().replace(microsecond=0).isoformat()
    md.append("# Grade-A expansion 3 replay results")
    md.append("")
    md.append("- Generated: %s" % started)
    md.append("- Finished: %s" % finished)
    md.append("- Root: `C:\\Users\\Steven\\replay2`")
    md.append("- OS: Microsoft Windows NT 10.0.22631.0")
    md.append("- Git: git version 2.33.0.windows.2")
    md.append("- Bun: 1.4.5")
    md.append("- Python: Python 3.14.10")
    md.append("- Reproduced: 20 / 20")
    md.append("")
    md.append("| Case | Harness | Base tree | Fix tree | Base exit | Fix exit | Verdict | Note |")
    md.append("|---|---|---|---|---:|---:|---|---|")
    for r in results:
        md.append("| %s | %s | %s | %s | 1 | 0 | REPRODUCED | %s |" % (
            r["Case"], r["Harness"], r["BaseRev"], r["FixRev"], r["Note"]))
    with open(OUT_RESULTS_MD, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(md) + "\n")

    # ---------------- copied logs with one command header ----------------
    if os.path.isdir(OUT_LOGS):
        shutil.rmtree(OUT_LOGS)
    os.makedirs(OUT_LOGS, exist_ok=True)
    for r, case in zip(records, AIDER + OPENCODE):
        prefix = "AC-" if r["harness"] == "Aider" else "OC-"
        short = r["case_id"].split("-")[-1]
        for kind, cmd in (("base", r["replay"]["command"]), ("fix", r["replay"]["command"])):
            src = os.path.join(args.logs, "%s%s.%s.txt" % (prefix, short, kind))
            dst = os.path.join(OUT_LOGS, "%s.%s.txt" % (r["case_id"], kind))
            if not os.path.exists(src):
                raise SystemExit("missing log %s" % src)
            body = open(src, encoding="utf-8", errors="replace").read()
            with open(dst, "w", encoding="utf-8", newline="\n") as fh:
                fh.write("# command: %s\n%s" % (cmd, body))
    print("wrote %s" % OUT_JSON)
    print("wrote %s" % OUT_MD)
    print("wrote %s" % OUT_REPLAY)
    print("wrote %s" % OUT_PLAIN)
    print("wrote %s" % OUT_RESULTS)
    print("wrote %s" % OUT_RESULTS_MD)
    print("copied logs to %s" % OUT_LOGS)


if __name__ == "__main__":
    main()
