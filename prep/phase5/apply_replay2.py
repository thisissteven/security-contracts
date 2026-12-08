import json, os

base_dir = os.path.dirname(os.path.abspath(__file__))
path = os.path.join(base_dir, "grade_a_expansion2.json")
d = json.load(open(path, encoding="utf-8"))

AIDER_ENV = "Windows 11; Python 3.14.10 venv; aider 0.86.3.dev53+g5dc9490bb"
OC_ENV = "Windows 11; Bun 1.4.5; per-tree bun install; git 2.33.0"

aider = {
 "AIDER-882": dict(
   pre_fix_tree="e7f29c2d (test commit; fix commits 3ce3799f8d and 6fdb4f8214 absent)",
   fix_tree="5dc9490bb3 (HEAD with both fix commits)",
   test=["tests/basic/test_commands.py::TestCommands::test_cmd_undo_with_newly_committed_file"],
   base_result="FAIL: GitCommandError, git checkout HEAD~1 new_file.txt, pathspec did not match any file(s)",
   fixed_result="PASS (1 passed)",
   notes="Test-only commit e7f29c2d is the parent of the first fix commit; HEAD carries the merged fix.",
 ),
 "AIDER-5874": dict(
   pre_fix_tree="5dc9490bb3 + test file from pr5881",
   fix_tree="pr5881 (02b8799e9797)",
   test=["tests/basic/test_commands.py::TestCommands::test_cmd_undo_returns_model_reply"],
   base_result="FAIL: AssertionError, cmd_undo returned None instead of prompts.undo_command_reply",
   fixed_result="PASS (1 passed)",
 ),
 "AIDER-5878": dict(
   pre_fix_tree="5dc9490bb3 + test file from pr5892",
   fix_tree="pr5892 (5307a3a0d7b4)",
   test=["tests/basic/test_commands.py::TestCommands::test_cmd_code_without_prompt_preserves_history",
         "tests/basic/test_commands.py::TestCommands::test_cmd_code_with_prompt_uses_model_edit_format"],
   base_result="FAIL: 6 subtests (whole/diff/udiff x empty/whitespace); history replaced by [{'content': 'Summary'}]",
   fixed_result="PASS (2 passed, 9 subtests passed)",
 ),
 "AIDER-5689": dict(
   pre_fix_tree="5dc9490bb3 + test file from pr5689",
   fix_tree="pr5689 (98ea8baed0ac)",
   test=["tests/basic/test_coder.py::TestCoder::test_summarization_failure_preserves_history"],
   base_result="FAIL: AssertionError, done_messages == [] after summarizer raised",
   fixed_result="PASS (1 passed)",
 ),
 "AIDER-6048": dict(
   pre_fix_tree="5dc9490bb3 + test file from pr6048",
   fix_tree="pr6048 (df90ed9db60b)",
   test=["tests/basic/test_utils.py::test_restore_chat_history_preserves_assistant_hash_lines"],
   base_result="FAIL: restored assistant content lost '# Summary' and '# Keep this comment'",
   fixed_result="PASS (1 passed)",
 ),
 "AIDER-5410": dict(
   pre_fix_tree="5dc9490bb3 + test file from pr5410",
   fix_tree="pr5410 (f95bffe7a4aa)",
   test=["tests/basic/test_utils.py::test_split_chat_history_keeps_trailing_tool"],
   base_result="FAIL: [] != [{'role': 'tool', 'content': 'trailing tool output\\n'}]",
   fixed_result="PASS (1 passed)",
 ),
 "AIDER-6017": dict(
   pre_fix_tree="5dc9490bb3 + test file from pr6017",
   fix_tree="pr6017 (9c554ac72bce)",
   test=["tests/basic/test_repo_detached_diff.py"],
   base_result="FAIL: 4 failed / 4 passed; detached-HEAD diff still contained intermediate content",
   fixed_result="PASS (8 passed)",
 ),
 "AIDER-5845": dict(
   pre_fix_tree="5dc9490bb3 + test file from pr5845",
   fix_tree="pr5845 (da9821cb7847)",
   test=["tests/basic/test_repo_dirty_paths.py::test_dirty_files_preserve_unicode_paths"],
   base_result="FAIL: returned quoted paths '\"caf\\\\303\\\\251.py\"' and '\"\\\\344\\\\275\\\\240...\"' instead of real Unicode paths",
   fixed_result="PASS (2 passed)",
 ),
 "AIDER-5085": dict(
   pre_fix_tree="3ec8ec5a7d69 + test file from pr5085",
   fix_tree="pr5085 (a38747a7e778)",
   test=["tests/basic/test_sanity_check_repo.py::test_sanity_check_repo_with_corrupt_git_index"],
   base_result="FAIL: struct.error, unpack requires a buffer of 8 bytes, escaping sanity_check_repo",
   fixed_result="PASS (1 passed)",
 ),
 "AIDER-5987": dict(
   pre_fix_tree="5dc9490bb3 + test file from pr5987",
   fix_tree="pr5987 (4d5f67f20ac4)",
   test=["tests/basic/test_repo.py::TestRepo::test_commit_without_git_user_name"],
   base_result="FAIL: uncaught GitCommandError from git config --get user.name",
   fixed_result="PASS (1 passed)",
 ),
}

opencode = {
 "OPENCODE-56667": dict(
   pre_fix_tree="63c1a27af5 (fix parent)",
   fix_tree="pr56691 (829405fac24e)",
   test=["packages/core/test/session-revert.test.ts", "packages/core/test/session-shell.test.ts"],
   base_result="FAIL: 2 fail / 11 pass; staged revert still present after shell (session-revert.test.ts:119)",
   fixed_result="PASS: 13 pass / 0 fail",
   notes="Replay changed the echoed token from 'accepted after undo' to 'accepted-after-undo' on both trees because Windows echo splits words onto separate lines; the line-119 product assertion is unchanged.",
 ),
 "OPENCODE-61550": dict(
   pre_fix_tree="fe04656465 (fix parent)",
   fix_tree="pr61551 (192ba5d83cd9)",
   test=["packages/core/test/session-projector.test.ts", "packages/core/test/session-runner.test.ts"],
   base_result="FAIL: 6 fail / 273 pass (projector fork case plus five runner fork/instruction cases)",
   fixed_result="PASS: 279 pass / 0 fail",
 ),
 "OPENCODE-62027": dict(
   pre_fix_tree="3698a9b43f (fix parent; recorded PR base was 1c3decd37026)",
   fix_tree="pr62028 (b42e774ad970)",
   test=["packages/core/test/session-projector.test.ts", "packages/core/test/session-runner.test.ts"],
   base_result="FAIL: 5 fail / 289 pass (revert resync leaves superseded notices and stale API context)",
   fixed_result="PASS: 294 pass / 0 fail",
 ),
 "OPENCODE-62138": dict(
   pre_fix_tree="8bad789e11 (fix parent)",
   fix_tree="pr62504 (a9693b0b1d5b)",
   test=["packages/core/test/plugin/goal.test.ts"],
   base_result="FAIL: 2 fail / 17 pass (goal after staged undo; resume past staged revert)",
   fixed_result="PASS: 19 pass / 0 fail",
 ),
 "OPENCODE-63282": dict(
   pre_fix_tree="e0bf30832b (fix parent)",
   fix_tree="pr66405 (ea97dd3f609b)",
   test=["packages/core/test/session-projector.test.ts"],
   base_result="FAIL: 2 fail / 4 pass; late Staged resurrects a deleted boundary; Revert boundary message not found",
   fixed_result="PASS: 6 pass / 0 fail",
 ),
 "OPENCODE-61189": dict(
   pre_fix_tree="70c69f06f9 (fix parent; recorded PR base was 450e7b92412c)",
   fix_tree="pr57581 (c33a824a5dd5)",
   test=["packages/client/test/solid-data.test.ts",
         "packages/app/src/session/session-domain.test.ts",
         "packages/app/src/session/timeline/controller-projection.test.ts",
         "packages/tui/test/cli/tui/session-rows.test.ts"],
   base_result="FAIL: client 4 fail / 32 pass (forked and mixed-case ID order, first-loaded boundary, unloaded older page); app 1 behavioural fail plus missing messagesBefore export; TUI missing messagesBefore export",
   fixed_result="PASS: client 36, app 20, TUI 28; 0 fail",
   notes="Primary evidence is behavioural on the client; app and TUI files import the fix's new messagesBefore export and therefore cannot load on base.",
 ),
 "OPENCODE-37751": dict(
   pre_fix_tree="8c173a8f38 (fix parent)",
   fix_tree="pr55394 (e29dc6a0ff75)",
   test=["packages/core/test/session-owned.test.ts", "packages/core/test/session-runner.test.ts"],
   base_result="FAIL: 7 fail / 251 pass (four staged wake/resume and public-stage races, plus snapshot capture, replacement-prepared and queued-restage cases)",
   fixed_result="PASS: 258 pass / 0 fail",
 ),
 "OPENCODE-44357": dict(
   pre_fix_tree="8c173a8f38 (fix parent)",
   fix_tree="pr55403 (da4198cd2efb)",
   test=["packages/client/test/solid-data.test.ts"],
   base_result="FAIL: 11 fail / 31 pass (revert selection by ID order, stale pending rows, surviving input, superseded reads and cursors)",
   fixed_result="PASS: 42 pass / 0 fail",
 ),
 "OPENCODE-54150": dict(
   pre_fix_tree="5cfe3b4271 (fix parent; recorded PR base was 7b3d4ce3a7db)",
   fix_tree="pr54163 (29bdd1f558c7)",
   test=["packages/tui/test/session-undo.test.tsx"],
   base_result="FAIL: 0 pass / 4 fail (admission race, delivered-before-client, rejected admission, queued undo)",
   fixed_result="PASS: 4 pass / 0 fail",
   notes="The fixed TUI run prints 'Refusing to release: lock is compromised (metadata missing)' during teardown but all four tests pass.",
 ),
 "OPENCODE-39736": dict(
   pre_fix_tree="caf8d6a554 (fix parent)",
   fix_tree="pr62727 (d96c28465b)",
   test=["packages/core/test/session-revert.test.ts", "packages/core/test/session-prompt.test.ts"],
   base_result="FAIL: 4 fail / 55 pass, all Session.MessageNotFoundError (busy-session gate plus three admitted-boundary cases)",
   fixed_result="PASS: 59 pass / 0 fail",
   notes="Core-side fix for the same issue. The earlier client-side PR #65831 failed on base only because its test called the new data.session.undo API; this replay exercises the reported boundary failure.",
 ),
}

# Case metadata that changed when OPENCODE-39736 was re-grounded on the core-side
# fix (PR #62727) instead of the client-side PR #65831.
case_updates = {
 "OPENCODE-39736": {
   "version": "OpenCode next-16542 and current v2; fix PR #62727 (core)",
   "source_authority": "Issue gives a durable event timeline, file/line trace and session IDs; core fix PR #62727 resolves the boundary from admitted input and adds six regressions.",
   "reproduction": "Issue gives the admitted -> step.failed -> interrupted -> revert.stage -> promoted event sequence. The fix tests drive SessionRevert and Session.prompt; four fail on the pre-fix parent with Session.MessageNotFoundError.",
   "fix_pr": "https://github.com/anomalyco/opencode/pull/62727",
   "fix_commit": "d96c28465b",
   "fix_parent": "caf8d6a554",
   "test_files": ["packages/core/test/session-revert.test.ts",
                  "packages/core/test/session-prompt.test.ts"],
   "test_evidence": "Six new core tests (five in session-revert, one busy-session gate in session-prompt). The PR reports 3 of 6 failing on base; replay observed 4 fail / 55 pass with Session.MessageNotFoundError, and 59 pass on the fix.",
   "control_case": "An already delivered message still stages a normal revert; a queued message is withdrawn; committing the revert leaves another session's inbox entries untouched.",
   "grade": "A",
   "grade_basis": "I1-I6 hold and the reported Session.MessageNotFoundError reproduces on the pre-fix parent; all 59 tests pass on PR #62727. Strict Grade A.",
   "read_depth": "Full issue body, all comments and durable timeline; PR #65831 and core PR #62727 bodies, file lists, base/head.",
   "reproduction_status": "Independently replayed: base FAIL, fix PASS (see grade_a_expansion2_replay.md).",
   "inclusion_notes": "Core-side fix for #39736. The client-side PR #65831 selected the boundary in the TUI, but its base run only proved the new API was absent, so the case is grounded on the core fix. Distinct from OPENCODE-54150 (undo of a just-sent prompt) and OPENCODE-56667 (shell path after undo).",
 },
}

replayed = 0
partial_count = 0
for c in d["selected_cases"]:
    cid = c["case_id"]
    table = aider if cid in aider else opencode if cid in opencode else None
    if table:
        entry = dict(table[cid])
        partial = entry.pop("partial", False)
        c["replay"] = dict(status="partial" if partial else "replayed",
                           verdict="base-fails-but-api-absent" if partial else "reproduced",
                           environment=AIDER_ENV if cid in aider else OC_ENV,
                           **entry)
        if partial:
            c["reproduction_status"] = ("Partially replayed: base FAIL and fix PASS, but the base failure is API absence "
                                        "rather than the user-visible failure.")
            c["grade"] = "A-eligible"
            c["grade_basis"] = ("I1-I6 hold and the fix passes, but the base run only shows that the new API is missing. "
                                "Strict Grade A needs a behavioural pre-fix replay of the original TUI path.")
            partial_count += 1
        else:
            c["reproduction_status"] = "Independently replayed: base FAIL, fix PASS (see grade_a_expansion2_replay.md)."
            c["grade"] = "A"
            c["grade_basis"] = ("I1-I6 hold and the failure was independently replayed on the pre-fix tree; "
                                "the same regression passes on the fix branch. Strict Grade A.")
        replayed += 1
        for key, value in case_updates.get(cid, {}).items():
            c[key] = value
    else:
        c.setdefault("replay", dict(status="pending", verdict=None,
                                     notes="OpenCode replay not yet executed."))

d["prisma"]["independent_replay_executed"] = replayed
d["prisma"]["strict_grade_a"] = replayed - partial_count
d["prisma"]["partial_replays"] = partial_count
d["replay_log"] = "grade_a_expansion2_replay.md"
d["limitations"] = [
    "Selection is targeted, not a full crawl of either repository; Aider used 450 search records and OpenCode used the 50 local candidates plus linked fix PRs.",
    "All 20 cases were independently replayed. One case (OPENCODE-39736) was re-grounded on the core-side fix PR #62727 after its client-side test failed on base only because the new API was absent; the core tests fail with the reported Session.MessageNotFoundError.",
    "Fourteen fixes are open PRs, five are closed unmerged but test-bearing, and one is merged; merge status is recorded but not used to lower the evidence grade.",
    "OPENCODE-44357's linked issue is a v1 report; the v2 evidence is the PR's client regressions and the 11-of-12 base failures confirmed in replay.",
    "Open PR heads move; base/head SHAs were read on 2026-12-04 and force-pushes can invalidate a head.",
]
d["next_step"] = ("Proceed to the derived + held-out split: derive the recovery contract from the replayed Grade A cases, "
                  "then partition them into derived and held-out sets before transfer experiments.")
d["replay_environment"] = {
    "os": "Windows 11",
    "git": "2.33.0.windows.2",
    "python": "3.14.10 (clean venv; tree_sitter_languages stub for Python 3.14 wheel gap)",
    "bun": "1.4.5 (upgraded from 1.3.14; 1.3.14 cannot load the psychoscript dependency)",
    "aider_base": "5dc9490bb35f9729ef2c95d00a19ccd30c26339c",
}

json.dump(d, open(path, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print("replayed", replayed, "of", len(d["selected_cases"]))
