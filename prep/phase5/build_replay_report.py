#!/usr/bin/env python3
"""Build a self-contained English HTML replay report.

Inputs (defaults point at the recorded Windows run):

  prep/phase5/grade_a_expansion2.md            English case dossiers
  prep/phase5/grade_a_expansion2.json          metadata, links, recorded trees
  prep/phase5/grade_a_expansion2_replay.md     per-case replay notes
  <root>/replay-results.json / .md            verdicts and run environment
  <root>/logs/                                full pre-fix and post-fix output

Usage:
  python build_replay_report.py
  python build_replay_report.py --results D:/run/replay-results.json --logs D:/run/logs --out report.html
"""

import argparse
import html
import json
import os
import re
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_MD = os.path.join(HERE, "grade_a_expansion2.md")
DEFAULT_CASES = os.path.join(HERE, "grade_a_expansion2.json")
DEFAULT_NOTES = os.path.join(HERE, "grade_a_expansion2_replay.md")
DEFAULT_PLAIN = os.path.join(HERE, "replay_report_cases_en.json")
DEFAULT_RESULTS = r"C:\Users\Steven\replay2\replay-results.json"
DEFAULT_LOGS = r"C:\Users\Steven\replay2\logs"
DEFAULT_OUT = os.path.join(HERE, "replay_report.html")

CASE_HEAD_RE = re.compile(r"^####\s+\d+\.\s+`([^`]+)`")
BULLET_RE = re.compile(r"^- \*\*(.+?):\*\*\s*(.*)$")
NOTE_RE = re.compile(r"^- (?:\*\*)?`([A-Z]+-\d+)`(?:\*\*)?[.:](?:\*\*)?\s+(.+)$", re.M)
ANSI_RE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
LINK_RE = re.compile(r"\[([^\]]+)\]\((https?://[^)\s]+)\)")
CODE_RE = re.compile(r"`([^`]+)`")
BOLD_RE = re.compile(r"\*\*(.+?)\*\*")
COUNT_RE = re.compile(r"(\d[\d,]*)\s+(failed|fail|passed|pass|errors?|error)", re.I)
EXIT_RE = re.compile(r"\(exit (\d+)\)")

FIELD_MAP = {
    "Symptom": "symptom",
    "Trigger": "trigger",
    "Mechanism": "mechanism",
    "Boundary / property": "boundary",
    "Fix / tests": "fix",
    "Reproduction": "reproduction",
    "Control": "control",
    "Grade / duplicate": "grade",
}

MONTHS = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]

# Text that differs between the two 20-case batches.  Keeping it here makes the
# generator honest for both: the second expansion (expansion2) has mostly
# unmerged pull requests, and the third (expansion3) is merged-only.
VARIANT_TEXT = {
    "expansion2": {
        "summary": (
            "This report replays 20 fixes in two coding assistants: Aider ({aider} cases) "
            "and OpenCode ({opencode} cases). These fixes are not official releases: one is "
            "merged into the project's default branch, fourteen are open pull requests, and "
            "five are closed but unmerged pull requests. The same test was run twice: once on "
            "the code from before the fix, and once on the code after it. A case counts as "
            "reproduced when the test fails on the old code and passes on the new code. "
            "{result_sentence}"
        ),
        "fix_status": (
            "1 merged; 14 open pull requests; 5 closed, unmerged pull requests. "
            "Grade A here means the failure and the fix reproduce; it does not mean the fix shipped."
        ),
        "results_intro": (
            "The commit columns show the exact code each test ran against. For three OpenCode "
            "cases the starting commit is the one that already contains the new test, not the "
            "commit named in the pull request; §6 explains why. Test counts are repeated under "
            "each case in §5."
        ),
        "limits": """
    <li><strong>One run per case.</strong> Each case was run once. All {total} failed before the fix and passed after. A bug that appears only some of the time would need repeated runs to detect.</li>
    <li><strong>Windows only.</strong> These results come from one Windows 11 machine on 8 December 2026. A macOS/Linux version of the script (<code>replay.sh</code>) exists and has been checked for syntax, but no full run on those systems is recorded.</li>
    <li><strong>Fix status is not part of Grade A.</strong> Only <code>AIDER-882</code> is merged into the project's default branch. The other 19 fixes are pull requests that were open or closed without being merged when checked on 4 December 2026. The evidence shows that the bug and its fix reproduce; it does not show that upstream accepted the fix.</li>
    <li><strong>Tests copied onto the old code.</strong> For nine Aider cases, the test from the fix was copied onto the older code. <code>AIDER-882</code> instead uses a test that already existed at the newer code. This keeps the comparison focused on the code, not the test. Every fix here changes the code as well as the tests.</li>
    <li><strong>Aider's Python version.</strong> Aider ran on Python 3.14.10. The pinned <code>tree-sitter-languages</code> package has no build for 3.14, so a small local stand-in provided the two functions it exposes. None of the chosen tests use that parser, but this is not identical to the project's own test setup.</li>
    <li><strong>OpenCode's runtime.</strong> OpenCode ran on Bun 1.4.5; the project pins 1.4.4, and 1.3.14 cannot load its tooling. For older commits, one image-processing patch was removed so dependencies would install. It is unrelated to every test here, and the file was restored before testing.</li>
    <li><strong>Starting commits.</strong> <code>OPENCODE-54150</code>, <code>OPENCODE-62027</code>, and <code>OPENCODE-61189</code> were tested from the commit that contains their new test, not the commit named in the pull request. The exact commits are listed in §4 and §5.</li>
    <li><strong>One Windows adjustment.</strong> The test for <code>OPENCODE-56667</code> uses the text <code>echo accepted after undo</code>. On Windows, <code>echo</code> splits those words, so the text became <code>accepted-after-undo</code> in both runs. The product check at <code>session-revert.test.ts:119</code> is unchanged.</li>
    <li><strong>One case's evidence.</strong> <code>OPENCODE-39736</code> uses the fix in the core package (PR #62727). An earlier interface-side PR #65831 only showed that a new function was missing, so it is not used as proof of the bug.</li>
    <li><strong>Not the full test suite.</strong> Only the named tests were run. A pass shows the fix closes the reported bug; it does not prove the rest of either project is healthy.</li>
    <li><strong>Links can move.</strong> Issue and pull request links point upstream and can change. The commits in this report are the exact code that was tested.</li>
""",
        "sources": """
      <tr><th>Case write-ups</th><td><code>grade_a_expansion2.md</code> — what goes wrong, how to trigger it, the cause, and the fix</td></tr>
      <tr><th>Case details</th><td><code>grade_a_expansion2.json</code> — links, fix commits, test files, tested commits</td></tr>
      <tr><th>Replay notes</th><td><code>grade_a_expansion2_replay.md</code> — per-case notes and setup caveats</td></tr>
      <tr><th>Plain-language text</th><td><code>replay_report_cases_en.json</code> — the wording used in §5</td></tr>
      <tr><th>Run records</th><td><code>replay-results.json</code> / <code>replay-results.md</code> — results and run details</td></tr>
      <tr><th>Raw output</th><td><code>logs/&lt;CASE&gt;.base.txt</code> and <code>logs/&lt;CASE&gt;.fix.txt</code> in the working folder</td></tr>
""",
    },
    "expansion3": {
        "summary": (
            "This report replays 20 fixes in two coding assistants: Aider ({aider} cases) "
            "and OpenCode ({opencode} cases). Every fix is officially merged: its commit is an "
            "ancestor of the project's default branch. The same test was run twice: once on the "
            "code from before the fix, and once on the code after it. A case counts as reproduced "
            "when the test fails on the old code and passes on the new code. {result_sentence}"
        ),
        "fix_status": "20 merged. Every fix commit is an ancestor of Aider's <code>main</code> or OpenCode's <code>dev</code>.",
        "results_intro": (
            "The commit columns show the exact code each test ran against. Every starting commit "
            "is the parent of the fix commit, and the regression test comes from the fix. Test "
            "counts are repeated under each case in §5."
        ),
        "limits": """
    <li><strong>One run per case.</strong> Each case was run once. All {total} failed before the fix and passed after. A bug that appears only some of the time would need repeated runs to detect.</li>
    <li><strong>Windows only.</strong> These results come from one Windows 11 machine on 9 December 2026. No full run on macOS or Linux is recorded.</li>
    <li><strong>Merge means ancestry.</strong> A fix is called merged when its commit is an ancestor of the default-branch tip. This accepts direct pushes and squash merges and does not depend on the pull request's displayed state. A later history rewrite upstream would move the tip, so the fix and parent commits are recorded as the stable anchors.</li>
    <li><strong>Tests copied onto the old code.</strong> The regression test from each fix was copied onto its parent tree. This keeps the comparison focused on the product code. Every selected commit changes the code as well as the tests.</li>
    <li><strong>Aider's Python version.</strong> Aider ran on Python 3.14.10. The pinned <code>tree-sitter-languages</code> package has no build for 3.14, so a small local stand-in provided the two functions it exposes. None of the selected tests use that parser.</li>
    <li><strong>OpenCode's runtime.</strong> OpenCode ran on Bun 1.4.5. For older commits, the <code>@silvia-odwyer/photon-node</code> patch was removed so dependencies would install. It is unrelated to every test, and the tree was restored before testing.</li>
    <li><strong>Restricted replay.</strong> <code>OPENCODE-5970c12d90</code> adds a new source module and a test for it. The replay uses only the existing transport and scrollback tests, so the result depends on product behaviour, not on the new module being importable.</li>
    <li><strong>Not the full test suite.</strong> Only the named tests were run. A pass shows the fix closes the reported failure; it does not prove the rest of either project is healthy.</li>
    <li><strong>Links can move.</strong> Issue and pull request links point upstream and can change. The commits in this report are the exact code that was tested.</li>
    <li><strong>Report links.</strong> Nineteen cases link to the upstream issue or pull request that records the bug. <code>AIDER-a57d9e55</code> landed as a direct commit with no linked report, so the commit is the only record and the case says so.</li>
""",
        "sources": """
      <tr><th>Case write-ups</th><td><code>grade_a_expansion3.md</code> — what goes wrong, how to trigger it, the cause, and the fix</td></tr>
      <tr><th>Case details</th><td><code>grade_a_expansion3.json</code> — links, fix commits, test files, tested commits</td></tr>
      <tr><th>Replay notes</th><td><code>grade_a_expansion3_replay.md</code> — per-case notes and setup caveats</td></tr>
      <tr><th>Plain-language text</th><td><code>replay_report_cases_en3.json</code> — the wording used in §5</td></tr>
      <tr><th>Run records</th><td><code>replay-results3.json</code> / <code>replay-results3.md</code> — results and run details</td></tr>
      <tr><th>Raw output</th><td><code>logs_expansion3/&lt;CASE&gt;.base.txt</code> and <code>.fix.txt</code></td></tr>
""",
    },
}



# UI chrome.  Every English string here is exactly the text the report carried
# before the language switch, so regenerating an English report is byte-for-byte
# unchanged.  The Chinese column is a translation of the same strings.
CHROME = {
    "en": {
        "html_lang": "en",
        "page_title": "Replay report: undo and restore fixes in Aider and OpenCode",
        "doc_kind": "Replay report",
        "h1": "Undo, restore, and commit bugs in Aider and OpenCode",
        "doc_sub": "Twenty reported bugs, each re-run on the code before its fix and on the code after it. For every case: what goes wrong, how to trigger it, why it happens, and the test output from both versions.",
        "doc_meta": "{run_line} · {os_display} · {reproduced_display} bugs reproduced",
        "toc_label": "Contents",
        "nav_summary": "Summary",
        "nav_setup": "Setup",
        "nav_method": "How the tests were run",
        "nav_results": "Results table",
        "nav_cases": "The 20 cases",
        "nav_limits": "Limits",
        "nav_sources": "Sources",
        "s1": "1. Summary",
        "kv_cases": "Cases",
        "kv_result": "Result",
        "kv_fixstatus": "Fix status",
        "kv_run": "Run",
        "kv_system": "System",
        "kv_shown": "What is shown",
        "kv_limits": "Limits",
        "cases_value": "{total} ({aider} Aider, {opencode} OpenCode)",
        "system_value": "{os_display}; Git {git_display}; {python_display}; Bun {bun_display}",
        "shown_value": "The commit tested, the test result, and the full output for each case (§5)",
        "limits_value": "One run per case; see §6",
        "s2": "2. Setup",
        "setup_intro": "The run used fresh copies of both projects in one working folder. No personal checkout, account, or login was reused. Each test builds its own temporary repository or session, so cases do not affect each other.",
        "kv_os": "Operating system",
        "kv_git": "Git",
        "kv_python": "Python (Aider)",
        "kv_bun": "Bun (OpenCode)",
        "kv_root": "Working folder",
        "kv_window": "Started and finished",
        "python_note": "{python_display} in its own virtual environment. A small local stand-in for the <code>tree_sitter_languages</code> package was used; see §6.",
        "s3": "3. How the tests were run",
        "method_steps": [
            "Clone the project and check out the commit from before the fix.",
            "Copy in the test that comes with the fix, so the only difference is the product code. If the test already exists at that commit, use it as it is.",
            "Run only that one test. Record the commit, command, exit code, and output.",
            "Check out the commit after the fix and run the same command. Record the same details.",
            "Call the case <strong>Reproduced</strong> only when the old code fails for the reported reason and the new code passes.",
        ],
        "method_note": "Only the specified test is run, not the whole project. For OpenCode, dependencies are reinstalled to match each commit; that install output is kept with the run but does not affect the result.",
        "labels_title": "What the result labels mean",
        "tbl_label": "Label",
        "tbl_meaning": "Meaning",
        "lbl_reproduced": "Reproduced",
        "lbl_direction": "Direction only",
        "lbl_failed": "Failed",
        "lbl_setup_error": "Setup error",
        "lbl_error": "Error",
        "meaning_reproduced": "The old code failed for the reported reason, and the new code passed.",
        "meaning_direction": "The old code failed and the new code passed, but the expected error text was missing.",
        "meaning_failed": "The old code passed, the new code failed, or the expected failure and pass did not occur.",
        "meaning_setup_error": "A dependency was missing, tests could not start, or no tests ran.",
        "meaning_error": "Cloning, downloading, installing, or a Git command failed.",
        "all_reproduced": "All {total} cases in this run are <strong>Reproduced</strong>.",
        "s4": "4. Results table",
        "th_num": "#",
        "th_case": "Case",
        "th_project": "Project",
        "th_record": "Issue / PR",
        "th_fixstate": "Fix state",
        "th_before": "Before the fix",
        "th_after": "After the fix",
        "th_result": "Result",
        "s5": "5. The 20 cases",
        "cases_intro": "Each case starts with the bug in plain terms, then gives the steps that trigger it, the behavior you should see, the cause, and the fix. Under Test evidence, the table shows the two commits and the result; the full output from both runs is collapsed at the end. Output is unchanged apart from removed terminal color codes and one PowerShell error line.",
        "s6": "6. Limits",
        "s7": "7. Sources",
        "sources_note": "This page is generated from those records; the original replay notes are not changed. Regenerate it with:",
        "l_what": "What goes wrong",
        "l_impact": "Impact.",
        "l_steps": "How to reproduce",
        "l_expected": "What should happen",
        "l_why": "Why it happens",
        "l_fix": "How it was fixed",
        "l_evidence": "Test evidence",
        "l_controls": "Other behavior checked",
        "l_logs": "Full test output (before and after the fix)",
        "ev_commit": "Commit tested",
        "ev_result": "Test result",
        "ev_file": "Test file",
        "ev_command": "Command",
        "ev_recorded": "Recorded: %s",
        "note_prefix": "<strong>Note on this case.</strong> %s",
        "log_pre": "Pre-fix output",
        "log_post": "Post-fix output",
        "log_missing": "No log file found at <code>%s/%s.%s.txt</code>.",
        "log_meta": "<code>%s/%s.%s.txt</code> · %d lines · full output",
        "meta_no_upstream": "No upstream issue or PR; the fix commit is the record",
        "meta_related": "Related %s",
        "meta_fix_pr": "Fix PR #%s",
        "meta_fix_commit": "Fix commit",
        "meta_fix_commits": "Fix commits",
        "rec_pr": "PR #%s",
        "rec_issue": "Issue #%s",
        "rec_commit": "Commit %s",
        "rec_no_issue": "No upstream issue (commit %s)",
        "fs_merged": "Merged",
        "fs_open": "Open PR",
        "fs_closed": "Closed, unmerged",
        "not_recorded": "Not recorded",
        "result_all": "All {total} cases met that bar.",
        "result_some": "{reproduced} of {total} selected cases met that bar.",
        "result_row_full": "{reproduced} of {total} reproduced",
        "result_row_partial": "{reproduced} of {total} reproduced — {failed} failed or not run",
        "count_pair": "{reproduced} of {total}",
        "footer": "Generated {generated_today} from the run of {run_line}. Driver: <code>build_replay_report.py</code>.",
        "regenerate_out": "replay_report.html",
        "regenerate_lang": "",
        "run_join": ", ",
    },
    "zh": {
        "html_lang": "zh-CN",
        "page_title": "重放报告：Aider 与 OpenCode 中的撤销与恢复修复",
        "doc_kind": "重放报告",
        "h1": "Aider 与 OpenCode 中的撤销、恢复与提交缺陷",
        "doc_sub": "二十个有报告的缺陷，每一个都在修复前和修复后的代码上重新跑过。每个案例都给出：出了什么问题、如何触发、为什么发生，以及两个版本的测试输出。",
        "doc_meta": "{run_line} · {os_display} · {reproduced_display} 个缺陷已复现",
        "toc_label": "目录",
        "nav_summary": "摘要",
        "nav_setup": "环境",
        "nav_method": "测试如何运行",
        "nav_results": "结果表",
        "nav_cases": "20 个案例",
        "nav_limits": "局限",
        "nav_sources": "资料来源",
        "s1": "1. 摘要",
        "kv_cases": "案例",
        "kv_result": "结果",
        "kv_fixstatus": "修复状态",
        "kv_run": "运行",
        "kv_system": "系统",
        "kv_shown": "展示内容",
        "kv_limits": "局限",
        "cases_value": "{total} 个（Aider {aider} 个，OpenCode {opencode} 个）",
        "system_value": "{os_display}；Git {git_display}；{python_display}；Bun {bun_display}",
        "shown_value": "每个案例被测的提交、测试结果，以及完整输出（§5）",
        "limits_value": "每个案例只跑一次；见 §6",
        "s2": "2. 环境",
        "setup_intro": "本次运行在一个工作目录里使用了两个项目的新副本，没有复用任何个人检出、账号或登录。每个测试都会创建自己的临时仓库或会话，因此案例之间互不影响。",
        "kv_os": "操作系统",
        "kv_git": "Git",
        "kv_python": "Python（Aider）",
        "kv_bun": "Bun（OpenCode）",
        "kv_root": "工作目录",
        "kv_window": "开始与结束",
        "python_note": "{python_display}，运行在自己的虚拟环境中。本地为 <code>tree_sitter_languages</code> 包提供了一个小型替代实现；见 §6。",
        "s3": "3. 测试是如何运行的",
        "method_steps": [
            "克隆项目，检出修复之前的那个提交。",
            "把随修复一起提供的测试拷进来，这样唯一的差别就是产品代码。如果该提交上已经有这个测试，就直接使用它。",
            "只运行这一个测试。记录提交、命令、退出码和输出。",
            "检出修复之后的提交，运行同一条命令，记录同样的信息。",
            "只有当旧代码因为报告中的原因失败、而新代码通过时，才把这个案例称为<strong>已复现</strong>。",
        ],
        "method_note": "只运行指定的测试，而不是整个项目。对 OpenCode，会按每个提交重新安装依赖；安装输出随运行记录一起保留，但不影响结果。",
        "labels_title": "结果标签的含义",
        "tbl_label": "标签",
        "tbl_meaning": "含义",
        "lbl_reproduced": "已复现",
        "lbl_direction": "仅方向符合",
        "lbl_failed": "失败",
        "lbl_setup_error": "环境错误",
        "lbl_error": "错误",
        "meaning_reproduced": "旧代码以报告中的原因失败，新代码通过。",
        "meaning_direction": "旧代码失败、新代码通过，但缺少预期的错误文本。",
        "meaning_failed": "旧代码通过、新代码失败，或者预期的失败与通过都没有出现。",
        "meaning_setup_error": "缺少依赖、测试无法启动，或者没有测试运行。",
        "meaning_error": "克隆、下载、安装或某条 Git 命令失败。",
        "all_reproduced": "本次运行中的全部 {total} 个案例都是<strong>已复现</strong>。",
        "s4": "4. 结果表",
        "th_num": "#",
        "th_case": "案例",
        "th_project": "项目",
        "th_record": "问题 / PR",
        "th_fixstate": "修复状态",
        "th_before": "修复前",
        "th_after": "修复后",
        "th_result": "结果",
        "s5": "5. 20 个案例",
        "cases_intro": "每个案例先用直白的话说明问题，然后给出触发步骤、你应当看到的行为、原因以及修复方式。在“测试证据”下面，表格列出两个提交和结果；两次运行的完整输出折叠在末尾。除去掉终端颜色代码和一行 PowerShell 报错外，输出未作改动。",
        "s6": "6. 局限",
        "s7": "7. 资料来源",
        "sources_note": "本页由这些记录生成；原始重放笔记未被改动。重新生成方式：",
        "l_what": "出了什么问题",
        "l_impact": "影响。",
        "l_steps": "如何复现",
        "l_expected": "正确的行为",
        "l_why": "为什么会这样",
        "l_fix": "如何修复的",
        "l_evidence": "测试证据",
        "l_controls": "另外检查的行为",
        "l_logs": "完整测试输出（修复前与修复后）",
        "ev_commit": "测试的提交",
        "ev_result": "测试结果",
        "ev_file": "测试文件",
        "ev_command": "命令",
        "ev_recorded": "记录：%s",
        "note_prefix": "<strong>本案例说明。</strong> %s",
        "log_pre": "修复前输出",
        "log_post": "修复后输出",
        "log_missing": "在 <code>%s/%s.%s.txt</code> 找不到日志文件。",
        "log_meta": "<code>%s/%s.%s.txt</code> · %d 行 · 完整输出",
        "meta_no_upstream": "没有上游 issue 或 PR；修复提交本身即为记录",
        "meta_related": "相关 %s",
        "meta_fix_pr": "修复 PR #%s",
        "meta_fix_commit": "修复提交",
        "meta_fix_commits": "修复提交",
        "rec_pr": "PR #%s",
        "rec_issue": "Issue #%s",
        "rec_commit": "提交 %s",
        "rec_no_issue": "无上游 issue（提交 %s）",
        "fs_merged": "已合并",
        "fs_open": "开放 PR",
        "fs_closed": "已关闭，未合并",
        "not_recorded": "未记录",
        "result_all": "全部 {total} 个案例都达到了这一标准。",
        "result_some": "{reproduced} / {total} 个选定案例达到了这一标准。",
        "result_row_full": "{reproduced} / {total} 已复现",
        "result_row_partial": "{reproduced} / {total} 已复现 — {failed} 个失败或未运行",
        "count_pair": "{reproduced} / {total}",
        "footer": "本页根据 {run_line} 的运行记录，于 {generated_today} 生成。驱动脚本：<code>build_replay_report.py</code>。",
        "regenerate_out": "replay_report_zh.html",
        "regenerate_lang": "\n  --lang zh \\",
        "run_join": "，",
    },
}

VERDICT_ZH = {
    "REPRODUCED": "已复现",
    "DIRECTION-ONLY": "仅方向符合",
    "NOT-RUN": "未运行",
    "FAILED": "失败",
    "SETUP-ERROR": "环境错误",
    "ERROR": "错误",
}


VARIANT_TEXT_ZH = {
    "expansion2": {
        "summary": (
            "本报告重放了两个编码助手里的 20 个修复：Aider（{aider} 个案例）和 "
            "OpenCode（{opencode} 个案例）。这些修复并非正式发布：其中一个已合并进项目的"
            "默认分支，十四个是开放的 pull request，五个是已关闭但未合并的 pull request。"
            "同一个测试跑了两次：一次在修复前的代码上，一次在修复后的代码上。当测试在旧"
            "代码上失败、在新代码上通过时，这个案例才算已复现。{result_sentence}"
        ),
        "fix_status": (
            "1 个已合并；14 个开放的 pull request；5 个已关闭、未合并的 pull request。"
            "此处的 A 级意味着失败与修复都能复现；它并不意味着修复已经发布。"
        ),
        "results_intro": (
            "提交列显示每个测试实际运行的代码。有三个 OpenCode 案例的起始提交是已经包含"
            "新测试的那个提交，而不是 pull request 中点名的提交；§6 说明了原因。测试计数"
            "在 §5 的每个案例下重复给出。"
        ),
        "limits": """
    <li><strong>每个案例只跑一次。</strong>每个案例都只运行了一次。全部 {total} 个案例在修复前失败、修复后通过。只在某些时候出现的缺陷需要重复运行才能发现。</li>
    <li><strong>仅限 Windows。</strong>这些结果来自 2026 年 12 月 8 日的一台 Windows 11 机器。脚本的 macOS/Linux 版本（<code>replay.sh</code>）已经存在并通过语法检查，但没有记录在这些系统上的完整运行。</li>
    <li><strong>修复状态不属于 A 级的判定。</strong>只有 <code>AIDER-882</code> 已合并进项目的默认分支。其余 19 个修复在 2026 年 12 月 4 日核查时，是处于开放或已关闭但未合并状态的 pull request。证据表明缺陷及其修复可以复现；它并不表明上游接受了这个修复。</li>
    <li><strong>测试被拷到旧代码上。</strong>有九个 Aider 案例，是把修复中的测试拷到了较旧的代码上。<code>AIDER-882</code> 则使用了一个在较新代码上就已存在的测试。这样比较聚焦在代码，而不是测试。这里的每个修复都同时改动了代码和测试。</li>
    <li><strong>Aider 的 Python 版本。</strong>Aider 运行在 Python 3.14.10 上。锁定的 <code>tree-sitter-languages</code> 包没有 3.14 的构建，所以用一个本地的小替代实现提供了它暴露的两个函数。所选测试都没有用到那个解析器，但这与项目自己的测试环境并不完全一致。</li>
    <li><strong>OpenCode 的运行时。</strong>OpenCode 运行在 Bun 1.4.5 上；项目锁定的是 1.4.4，而 1.3.14 无法加载它的工具链。对较旧的提交，去掉了一个图像处理补丁以便依赖能够安装。它与这里的每个测试都无关，测试前已恢复该文件。</li>
    <li><strong>起始提交。</strong><code>OPENCODE-54150</code>、<code>OPENCODE-62027</code> 和 <code>OPENCODE-61189</code> 是从包含其新测试的提交上测试的，而不是 pull request 中点名的提交。确切的提交列在 §4 和 §5 中。</li>
    <li><strong>一处 Windows 调整。</strong><code>OPENCODE-56667</code> 的测试使用文本 <code>echo accepted after undo</code>。在 Windows 上，<code>echo</code> 会把这些词拆开，所以两次运行中文本都变成了 <code>accepted-after-undo</code>。<code>session-revert.test.ts:119</code> 处的产品检查没有变化。</li>
    <li><strong>一个案例的证据。</strong><code>OPENCODE-39736</code> 使用核心包里的修复（PR #62727）。较早的界面侧 PR #65831 只能说明缺少一个新函数，所以没有被用作缺陷的证明。</li>
    <li><strong>不是完整测试套件。</strong>只运行了指定的测试。通过说明修复关掉了所报告的缺陷；它并不证明两个项目其余部分都是健康的。</li>
    <li><strong>链接可能失效。</strong>issue 和 pull request 链接指向上游，可能发生变化。本报告中的提交才是实际被测的代码。</li>
""",
        "sources": """
      <tr><th>案例说明</th><td><code>grade_a_expansion2.md</code> — 出了什么问题、如何触发、原因以及修复</td></tr>
      <tr><th>案例细节</th><td><code>grade_a_expansion2.json</code> — 链接、修复提交、测试文件、被测提交</td></tr>
      <tr><th>重放笔记</th><td><code>grade_a_expansion2_replay.md</code> — 每个案例的备注与环境的注意事项</td></tr>
      <tr><th>通俗文字</th><td><code>replay_report_cases_zh.json</code> — §5 中使用的措辞</td></tr>
      <tr><th>运行记录</th><td><code>replay-results.json</code> / <code>replay-results.md</code> — 结果与运行详情</td></tr>
      <tr><th>原始输出</th><td>工作目录中的 <code>logs/&lt;CASE&gt;.base.txt</code> 和 <code>logs/&lt;CASE&gt;.fix.txt</code></td></tr>
""",
    },
    "expansion3": {
        "summary": (
            "本报告重放了两个编码助手里的 20 个修复：Aider（{aider} 个案例）和 "
            "OpenCode（{opencode} 个案例）。每个修复都已正式合并：其提交是项目默认分支的"
            "祖先。同一个测试跑了两次：一次在修复前的代码上，一次在修复后的代码上。当测试"
            "在旧代码上失败、在新代码上通过时，这个案例才算已复现。{result_sentence}"
        ),
        "fix_status": "20 个已合并。每个修复提交都是 Aider <code>main</code> 或 OpenCode <code>dev</code> 的祖先。",
        "results_intro": (
            "提交列显示每个测试实际运行的代码。每个起始提交都是修复提交的父提交，回归测试"
            "来自修复本身。测试计数在 §5 的每个案例下重复给出。"
        ),
        "limits": """
    <li><strong>每个案例只跑一次。</strong>每个案例都只运行了一次。全部 {total} 个案例在修复前失败、修复后通过。只在某些时候出现的缺陷需要重复运行才能发现。</li>
    <li><strong>仅限 Windows。</strong>这些结果来自 2026 年 12 月 9 日的一台 Windows 11 机器。没有记录 macOS 或 Linux 上的完整运行。</li>
    <li><strong>合并意味着祖先关系。</strong>当一个修复的提交是默认分支末端的祖先时，我们称它已合并。这同时接受直接推送和 squash 合并，不依赖 pull request 显示的状态。如果上游之后重写了历史，末端会移动，所以修复提交和父提交被记录为稳定的锚点。</li>
    <li><strong>测试被拷到旧代码上。</strong>每个修复的回归测试都被拷到它的父树。这样比较聚焦在产品代码上。所选的每个提交都同时改动了代码和测试。</li>
    <li><strong>Aider 的 Python 版本。</strong>Aider 运行在 Python 3.14.10 上。锁定的 <code>tree-sitter-languages</code> 包没有 3.14 的构建，所以用一个本地的小替代实现提供了它暴露的两个函数。所选测试都没有用到那个解析器。</li>
    <li><strong>OpenCode 的运行时。</strong>OpenCode 运行在 Bun 1.4.5 上。对较旧的提交，去掉了 <code>@silvia-odwyer/photon-node</code> 补丁以便依赖能够安装。它与每个测试都无关，测试前已恢复该树。</li>
    <li><strong>受限重放。</strong><code>OPENCODE-5970c12d90</code> 新增了一个源模块及其测试。重放只使用已有的传输和回滚缓冲区测试，因此结果取决于产品行为，而不取决于新模块能否被导入。</li>
    <li><strong>不是完整测试套件。</strong>只运行了指定的测试。通过说明修复关掉了所报告的失败；它并不证明两个项目其余部分都是健康的。</li>
    <li><strong>链接可能失效。</strong>issue 和 pull request 链接指向上游，可能发生变化。本报告中的提交才是实际被测的代码。</li>
    <li><strong>报告链接。</strong>十九个案例链接到记录该缺陷的上游 issue 或 pull request。<code>AIDER-a57d9e55</code> 是以直接提交的方式落地的，没有关联的报告，所以提交是唯一的记录，案例中也已说明。</li>
""",
        "sources": """
      <tr><th>案例说明</th><td><code>grade_a_expansion3.md</code> — 出了什么问题、如何触发、原因以及修复</td></tr>
      <tr><th>案例细节</th><td><code>grade_a_expansion3.json</code> — 链接、修复提交、测试文件、被测提交</td></tr>
      <tr><th>重放笔记</th><td><code>grade_a_expansion3_replay.md</code> — 每个案例的备注与环境的注意事项</td></tr>
      <tr><th>通俗文字</th><td><code>replay_report_cases_zh3.json</code> — §5 中使用的措辞</td></tr>
      <tr><th>运行记录</th><td><code>replay-results3.json</code> / <code>replay-results3.md</code> — 结果与运行详情</td></tr>
      <tr><th>原始输出</th><td><code>logs_expansion3/&lt;CASE&gt;.base.txt</code> 和 <code>.fix.txt</code></td></tr>
""",
    },
}


def read_text(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            return fh.read()
    except OSError:
        return ""


def read_json(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def inline(text):
    """Escape HTML, then restore inline code, bold, and Markdown links."""
    out = html.escape((text or "").strip())
    out = LINK_RE.sub(
        lambda m: '<a href="%s">%s</a>' % (html.escape(m.group(2), quote=True), m.group(1)),
        out,
    )
    out = CODE_RE.sub(lambda m: "<code>%s</code>" % m.group(1), out)
    out = BOLD_RE.sub(lambda m: "<strong>%s</strong>" % m.group(1), out)
    return out


def parse_dossiers(path):
    fields = {}
    current = None
    for line in read_text(path).splitlines():
        head = CASE_HEAD_RE.match(line)
        if head:
            current = head.group(1).strip()
            fields.setdefault(current, {})
            continue
        if line.startswith("## "):
            current = None
            continue
        if current is None:
            continue
        bullet = BULLET_RE.match(line)
        if bullet:
            key = FIELD_MAP.get(bullet.group(1).strip())
            if key:
                fields[current][key] = bullet.group(2).strip()
    return fields


def parse_notes(path):
    text = read_text(path)
    return {m.group(1): m.group(2).strip() for m in NOTE_RE.finditer(text)}


def clean_log(text):
    """Remove ANSI escapes, the PowerShell stderr marker, and driver headers."""
    text = ANSI_RE.sub("", text)
    kept = []
    for raw in text.splitlines():
        line = raw.rstrip("\r")
        if line.strip() == "System.Management.Automation.RemoteException":
            continue
        if line.startswith(("# base:", "# fix:", "# command:")):
            continue
        kept.append(line)
    text = "\n".join(kept).strip("\n")
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text


def log_command(text):
    for line in text.splitlines():
        if line.startswith("# command:"):
            return line[len("# command:"):].strip()
    return ""


def parse_iso(value):
    value = (value or "").strip()
    if not value:
        return None
    value = re.sub(r"(\.\d{6})\d+", r"\1", value)
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None


def format_day(dt, lang="en"):
    if lang == "zh":
        return "%d年%d月%d日" % (dt.year, dt.month, dt.day)
    return "%d %s %d" % (dt.day, MONTHS[dt.month - 1], dt.year)


def format_clock(dt):
    return "%02d:%02d" % (dt.hour, dt.minute)


def split_result(raw, exit_code):
    """'FAIL: 4 failed / 4 passed; reason' -> status, counts, reason."""
    raw = (raw or "").strip()
    status = ""
    match = re.match(r"(FAIL|PASS)\b[:\s]*", raw, re.I)
    if match:
        status = match.group(1).upper()
        raw = raw[match.end():]
    reason = ""
    if "; " in raw:
        raw, reason = raw.split("; ", 1)
    else:
        # OpenCode results use a comma between the counts and the reason.
        match = re.match(r"^(\d[^,]*),\s+(.+)$", raw)
        if match:
            raw, reason = match.group(1), match.group(2)
    counts = " / ".join(
        "%s %s" % (number, word.lower())
        for number, word in COUNT_RE.findall(raw[:160])
    )
    if not counts:
        subtests = re.search(r"(\d[\d,]*)\s+subtests?", raw, re.I)
        if subtests:
            counts = subtests.group(1) + " subtests"
    if not counts and not re.search(r"(Error|error|Exception|uncaught)", raw):
        packages = re.findall(r"([A-Za-z][\w-]*) (\d+)", raw[:160])
        if len(packages) >= 2:
            counts = " / ".join("%s %s" % pair for pair in packages)
    if not counts:
        counts = "exit %s" % exit_code if exit_code not in (None, "") else ""
        reason = reason or raw
    return status or ("FAIL" if str(exit_code) not in ("", "0") else "PASS"), counts, reason.strip()


def verdict_label(value, lang="en"):
    raw = value or "NOT-RUN"
    if lang == "zh":
        return VERDICT_ZH.get(raw.upper(), raw.replace("_", " ").replace("-", " "))
    return raw.replace("_", " ").replace("-", " ").title()


def github_commit(repo, sha):
    return "https://github.com/%s/commit/%s" % (repo, sha)


def build(md_path, cases_path, notes_path, plain_path, results_path, logs_dir, out_path, variant="expansion2", lang="en"):
    dossiers = parse_dossiers(md_path)
    meta = read_json(cases_path) or {}
    plain = read_json(plain_path) or {}
    notes = parse_notes(notes_path)
    results = read_json(results_path) or []
    report_md = read_text(os.path.splitext(results_path)[0] + ".md")
    T = CHROME[lang]
    text = (VARIANT_TEXT_ZH if lang == "zh" else VARIANT_TEXT)[variant]

    all_cases = meta.get("selected_cases", [])
    if results:
        covered = {row.get("Case") for row in results}
        all_cases = [case for case in all_cases if case.get("case_id") in covered]
    full_count = len(meta.get("selected_cases", [])) or len(all_cases)

    result_by_id = {row.get("Case"): row for row in results}

    run = {}
    for line in report_md.splitlines():
        match = re.match(r"^- (Generated|Finished|Root|OS|Git|Bun|Python|Reproduced): (.+)$", line)
        if match:
            run[match.group(1)] = match.group(2).strip()

    generated = parse_iso(run.get("Generated"))
    finished = parse_iso(run.get("Finished"))
    if generated and finished:
        run_line = "%s%s%s–%s (%s)" % (
            format_day(generated, lang),
            T["run_join"],
            format_clock(generated),
            format_clock(finished),
            generated.strftime("%z")[:3] + ":" + generated.strftime("%z")[3:],
        )
    elif generated:
        run_line = "%s%s%s" % (format_day(generated, lang), T["run_join"], format_clock(generated))
    else:
        run_line = T["not_recorded"]

    os_name = run.get("OS", "")
    os_display = os_name
    match = re.search(r"Windows NT ([\d.]+)", os_name)
    if match:
        os_display = "Windows 11 (%s)" % match.group(1)
    git_display = re.sub(r"^git version\s+", "", run.get("Git", "")) or T["not_recorded"]
    python_display = run.get("Python", "") or T["not_recorded"]
    bun_display = run.get("Bun", "") or T["not_recorded"]
    root_display = run.get("Root", "") or T["not_recorded"]

    total = len(all_cases)
    reproduced = sum(1 for c in all_cases if (result_by_id.get(c["case_id"]) or {}).get("Verdict") == "REPRODUCED")
    aider = sum(1 for c in all_cases if c.get("harness") == "Aider")
    opencode = sum(1 for c in all_cases if c.get("harness") == "OpenCode")

    # ---------- summary table ----------
    summary_rows = []
    cases_html = []
    logs_label = os.path.basename(os.path.normpath(logs_dir)) or "logs"
    for index, case in enumerate(all_cases, 1):
        cid = case["case_id"]
        row = result_by_id.get(cid, {})
        dossier = dossiers.get(cid, {})
        harness = case.get("harness", "")
        repo = case.get("repo", "")
        record_type = case.get("record_type", "issue")
        record_number = case.get("record_number", "")
        if record_type == "pull_request":
            record_label = T["rec_pr"] % record_number
        elif record_type == "issue":
            record_label = T["rec_issue"] % record_number
        else:
            record_label = T["rec_commit"] % record_number
        record_url = case.get("issue_url") or ""
        fix_pr = case.get("fix_pr") or ""
        fix_pr_number = re.search(r"/pull/(\d+)", fix_pr)
        upstream_label = case.get("upstream_label") or ""
        upstream_url = case.get("upstream_url") or ""
        related_url = case.get("related_issue") or ""
        related_number = re.search(r"/(?:pull|issues)/(\d+)", related_url)
        related_label = (T["rec_pr"] if "/pull/" in related_url else T["rec_issue"]) % related_number.group(1) if related_number else ""
        commits = [part.strip() for part in re.split(r"[;,]", case.get("fix_commit") or "") if part.strip()]

        # The report link in the table and the case header points at the
        # upstream issue or pull request when one exists; otherwise it falls
        # back to the fix commit and the case states that no report was filed.
        if record_type in ("issue", "pull_request"):
            report_label = record_label
            report_url = record_url
        elif upstream_url:
            report_label = upstream_label
            report_url = upstream_url
        else:
            report_label = T["rec_no_issue"] % record_number
            report_url = record_url

        verdict = row.get("Verdict", "NOT-RUN")
        verdict_text = verdict_label(verdict, lang)
        verdict_class = "ok" if verdict == "REPRODUCED" else ("warn" if verdict == "DIRECTION-ONLY" else "bad")
        fix_state = case.get("fix_state", "")
        fix_state_text = {
            "merged": T["fs_merged"],
            "open": T["fs_open"],
            "closed": T["fs_closed"],
        }.get(fix_state, fix_state.title() or "—")
        tested_base = row.get("BaseRev") or ""
        tested_fix = row.get("FixRev") or ""
        base_status, base_counts, base_reason = split_result(
            (case.get("replay") or {}).get("base_result"), row.get("Base")
        )
        fix_status, fix_counts, fix_reason = split_result(
            (case.get("replay") or {}).get("fixed_result"), row.get("Fix")
        )
        base_pair = "%s: %s" % (base_status, base_counts)
        fix_pair = "%s: %s" % (fix_status, fix_counts)

        summary_rows.append(
            "<tr>"
            '<td class="num">%d</td>'
            '<td><a href="#case-%s"><code>%s</code></a></td>'
            "<td>%s</td>"
            "<td>%s</td>"
            "<td>%s</td>"
            '<td><code>%s</code><span class="detail fail">%s</span></td>'
            '<td><code>%s</code><span class="detail pass">%s</span></td>'
            '<td class="verdict %s">%s</td>'
            "</tr>"
            % (
                index, cid.lower(), cid,
                html.escape(harness),
                ('<a href="%s">%s</a>' % (html.escape(report_url, quote=True), report_label)) if report_url else report_label,
                html.escape(fix_state_text),
                html.escape(tested_base or "—"), html.escape(base_pair),
                html.escape(tested_fix or "—"), html.escape(fix_pair),
                verdict_class, html.escape(verdict_text),
            )
        )

        # ---------- per-case metadata line ----------
        # Always show the upstream report (issue or pull request) next to the
        # fix commit.  When no report exists, say so instead of quietly
        # showing only the commit.
        meta_bits = [html.escape(harness)]
        if repo:
            meta_bits.append('<a href="https://github.com/%s">%s</a>' % (html.escape(repo, quote=True), html.escape(repo)))
        if record_type in ("issue", "pull_request"):
            if record_url:
                meta_bits.append('<a href="%s">%s</a>' % (html.escape(record_url, quote=True), record_label))
        elif upstream_url:
            meta_bits.append('<a href="%s">%s</a>' % (html.escape(upstream_url, quote=True), upstream_label))
        else:
            meta_bits.append(T["meta_no_upstream"])
        if related_url and related_label and related_url not in (record_url, upstream_url, fix_pr):
            meta_bits.append('<a href="%s">%s</a>' % (html.escape(related_url, quote=True), T["meta_related"] % related_label))
        if fix_pr and fix_pr not in (record_url, upstream_url) and fix_pr_number:
            meta_bits.append('<a href="%s">%s</a>' % (html.escape(fix_pr, quote=True), T["meta_fix_pr"] % fix_pr_number.group(1)))
        if commits:
            links = ", ".join(
                '<a href="%s"><code>%s</code></a>' % (html.escape(github_commit(repo, sha), quote=True), html.escape(sha))
                for sha in commits
            )
            label = T["meta_fix_commit"] if len(commits) == 1 else T["meta_fix_commits"]
            meta_bits.append("%s %s" % (label, links))
        meta_bits.append('<span class="verdict %s">%s</span>' % (verdict_class, html.escape(verdict_text)))

        test_files = (case.get("replay") or {}).get("test") or case.get("test_files") or []
        test_html = ", ".join("<code>%s</code>" % html.escape(name) for name in test_files) or T["not_recorded"]

        # ---------- logs ----------
        command = ""
        log_blocks = []
        for kind, status, test_count in (("base", base_status, base_counts), ("fix", fix_status, fix_counts)):
            path = os.path.join(logs_dir, "%s.%s.txt" % (cid, kind))
            raw = read_text(path)
            if kind == "base":
                command = log_command(raw)
            cleaned = clean_log(raw)
            title = T["log_pre"] if kind == "base" else T["log_post"]
            if cleaned:
                line_count = len(cleaned.splitlines())
                log_blocks.append(
                    '<div class="log">'
                    "<h5>%s · %s</h5>"
                    "<pre>%s</pre>"
                    '<p class="logfile">%s</p>'
                    "</div>"
                    % (
                        title,
                        html.escape(status + (" · " + test_count if test_count else "")),
                        html.escape(cleaned),
                        T["log_meta"] % (html.escape(logs_label), html.escape(cid), kind, line_count),
                    )
                )
            else:
                log_blocks.append(
                    '<div class="log"><h5>%s</h5>'
                    '<p class="missing">%s</p></div>'
                    % (title, T["log_missing"] % (html.escape(logs_label), html.escape(cid), kind))
                )
        logs_html = "".join(log_blocks)

        replay_note = notes.get(cid, "")
        if not replay_note:
            note = row.get("Note", "") or ""
            note = re.sub(r"^[\w/]+=\d+(?:,\s*[\w/]+=\d+)*\s*(?:->|→)\s*[\w/]+=\d+(?:,\s*[\w/]+=\d+)*\s*;\s*", "", note)
            if not re.match(r"^base exit [^,]+, fix exit [^;]*$", note):
                replay_note = note.strip()

        evidence_table = (
            '<div class="table-wrap"><table class="replay">'
            '<thead><tr><th></th><th>%s</th><th>%s</th></tr></thead><tbody>'
            '<tr><th>%s</th><td><code>%s</code></td><td><code>%s</code></td></tr>'
            '<tr><th>%s</th><td class="fail"><strong>%s</strong> · %s%s</td>'
            '<td class="pass"><strong>%s</strong> · %s%s</td></tr>'
            '<tr><th>%s</th><td colspan="2">%s</td></tr>'
            "%s"
            "</tbody></table></div>"
            % (
                T["th_before"], T["th_after"],
                T["ev_commit"],
                html.escape(tested_base or "—"),
                html.escape(tested_fix or "—"),
                T["ev_result"],
                html.escape(base_status), html.escape(base_counts),
                ('<span class="detail">%s</span>' % (T["ev_recorded"] % html.escape(base_reason))) if base_reason else "",
                html.escape(fix_status), html.escape(fix_counts),
                ('<span class="detail">%s</span>' % (T["ev_recorded"] % html.escape(fix_reason))) if fix_reason else "",
                T["ev_file"],
                test_html,
                ('<tr><th>%s</th><td colspan="2"><code class="cmd">%s</code></td></tr>' % (T["ev_command"], html.escape(command))) if command else "",
            )
        )

        plain_case = plain.get(cid) or {}
        title = plain_case.get("title") or case.get("title", "")
        steps = plain_case.get("steps") or []
        steps_html = "".join("<li>%s</li>" % inline(step) for step in steps)
        note_text = plain_case.get("note") or replay_note

        cases_html.append(
            """
<section class="case" id="case-{slug}">
  <h3><span class="num">5.{index}</span> <code>{cid}</code> — {title}</h3>
  <p class="case-meta">{meta}</p>

  <h4>{l_what}</h4>
  <p>{what}</p>
  <p><span class="lbl">{l_impact}</span> {impact}</p>

  <h4>{l_steps}</h4>
  <ol class="steps">{steps}</ol>

  <h4>{l_expected}</h4>
  <p>{expected}</p>

  <h4>{l_why}</h4>
  <p>{why}</p>

  <h4>{l_fix}</h4>
  <p>{fix}</p>

  <h4>{l_evidence}</h4>
  <p>{test}</p>
  {evidence}
  {note}

  <h4>{l_controls}</h4>
  <p>{controls}</p>

  <details>
    <summary>{l_logs}</summary>
    <div class="logs">{logs}</div>
  </details>
</section>""".format(
                slug=cid.lower(),
                index=index,
                cid=html.escape(cid),
                title=inline(title),
                meta=" <span class=\"sep\">·</span> ".join(meta_bits),
                l_what=T["l_what"],
                l_impact=T["l_impact"],
                l_steps=T["l_steps"],
                l_expected=T["l_expected"],
                l_why=T["l_why"],
                l_fix=T["l_fix"],
                l_evidence=T["l_evidence"],
                l_controls=T["l_controls"],
                l_logs=T["l_logs"],
                what=inline(plain_case.get("what") or dossier.get("symptom") or case.get("symptom") or ""),
                impact=inline(plain_case.get("impact") or case.get("effect") or ""),
                steps=steps_html,
                expected=inline(plain_case.get("expected") or case.get("property") or ""),
                why=inline(plain_case.get("why") or dossier.get("mechanism") or case.get("root_cause") or ""),
                fix=inline(plain_case.get("fix") or dossier.get("fix") or ""),
                test=inline(plain_case.get("test") or case.get("test_evidence") or ""),
                controls=inline(plain_case.get("controls") or dossier.get("control") or ""),
                evidence=evidence_table,
                note=('<p class="replay-note">%s</p>' % (T["note_prefix"] % inline(note_text if lang == "zh" else note_text[:1].upper() + note_text[1:]))) if note_text else "",
                logs=logs_html,
            )
        )

    # ---------- page ----------
    if total and reproduced == total and total == full_count:
        result_sentence = T["result_all"].format(total=total)
    else:
        result_sentence = T["result_some"].format(reproduced=reproduced, total=total)

    if total and reproduced == total:
        result_row = T["result_row_full"].format(reproduced=reproduced, total=total)
    else:
        result_row = T["result_row_partial"].format(reproduced=reproduced, total=total, failed=total - reproduced)
    reproduced_display = T["count_pair"].format(reproduced=reproduced, total=total)
    generated_today = format_day(datetime.now(), lang)

    summary_text = text["summary"].format(
        aider=aider, opencode=opencode, result_sentence=result_sentence
    )
    limits_html = text["limits"].format(total=total)
    method_steps_html = "\n    ".join("<li>%s</li>" % step for step in T["method_steps"])

    if lang == "zh":
        regen_args = [
            "python prep/phase5/build_replay_report.py",
            "  --results %s" % html.escape(os.path.basename(results_path)),
            "  --logs    %s" % html.escape(os.path.basename(os.path.normpath(logs_dir))),
            "  --plain   %s" % html.escape(os.path.basename(plain_path)),
            "  --lang zh",
            "  --out     %s" % html.escape(os.path.basename(out_path)),
        ]
    else:
        regen_args = [
            "python prep/phase5/build_replay_report.py",
            "  --results &lt;work-root&gt;/replay-results.json",
            "  --logs    &lt;work-root&gt;/logs",
            "  --out     replay_report.html",
        ]
    regenerate_cmd = '<pre class="command"><code>' + " \\\n".join(regen_args) + "</code></pre>"

    page = """<!doctype html>
<html lang="{html_lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{page_title}</title>
<style>{css}</style>
</head>
<body>
<main>

<header class="doc-head">
  <p class="doc-kind">{doc_kind}</p>
  <h1>{h1}</h1>
  <p class="doc-sub">{doc_sub}</p>
  <p class="doc-meta">{doc_meta}</p>
</header>

<nav class="toc" aria-label="{toc_label}">
  <ol>
    <li><a href="#summary">{nav_summary}</a></li>
    <li><a href="#environment">{nav_setup}</a></li>
    <li><a href="#method">{nav_method}</a></li>
    <li><a href="#results">{nav_results}</a></li>
    <li><a href="#cases">{nav_cases}</a></li>
    <li><a href="#limitations">{nav_limits}</a></li>
    <li><a href="#sources">{nav_sources}</a></li>
  </ol>
</nav>

<section id="summary">
  <h2>{s1}</h2>
  <p>{summary_text}</p>
  <div class="table-wrap"><table class="kv">
    <tbody>
      <tr><th>{kv_cases}</th><td>{cases_value}</td></tr>
      <tr><th>{kv_result}</th><td><strong>{result_row}</strong></td></tr>
      <tr><th>{kv_fixstatus}</th><td>{fix_status}</td></tr>
      <tr><th>{kv_run}</th><td>{run_line}</td></tr>
      <tr><th>{kv_system}</th><td>{system_value}</td></tr>
      <tr><th>{kv_shown}</th><td>{shown_value}</td></tr>
      <tr><th>{kv_limits}</th><td>{limits_value}</td></tr>
    </tbody>
  </table></div>
</section>

<section id="environment">
  <h2>{s2}</h2>
  <p>{setup_intro}</p>
  <div class="table-wrap"><table class="kv">
    <tbody>
      <tr><th>{kv_os}</th><td>{os_display}</td></tr>
      <tr><th>{kv_git}</th><td>{git_display}</td></tr>
      <tr><th>{kv_python}</th><td>{python_note}</td></tr>
      <tr><th>{kv_bun}</th><td>{bun_display}</td></tr>
      <tr><th>{kv_root}</th><td><code>{root_display}</code></td></tr>
      <tr><th>{kv_window}</th><td>{run_line}</td></tr>
    </tbody>
  </table></div>
</section>

<section id="method">
  <h2>{s3}</h2>
  <ol>
    {method_steps}
  </ol>
  <p>{method_note}</p>

  <h3>{labels_title}</h3>
  <div class="table-wrap"><table>
    <thead><tr><th>{tbl_label}</th><th>{tbl_meaning}</th></tr></thead>
    <tbody>
      <tr><td>{lbl_reproduced}</td><td>{meaning_reproduced}</td></tr>
      <tr><td>{lbl_direction}</td><td>{meaning_direction}</td></tr>
      <tr><td>{lbl_failed}</td><td>{meaning_failed}</td></tr>
      <tr><td>{lbl_setup_error}</td><td>{meaning_setup_error}</td></tr>
      <tr><td>{lbl_error}</td><td>{meaning_error}</td></tr>
    </tbody>
  </table></div>
  <p>{all_reproduced}</p>
</section>

<section id="results">
  <h2>{s4}</h2>
  <p>{results_intro}</p>
  <div class="table-wrap"><table class="results">
    <thead><tr><th>{th_num}</th><th>{th_case}</th><th>{th_project}</th><th>{th_record}</th><th>{th_fixstate}</th><th>{th_before}</th><th>{th_after}</th><th>{th_result}</th></tr></thead>
    <tbody>{summary_rows}</tbody>
  </table></div>
</section>

<section id="cases">
  <h2>{s5}</h2>
  <p>{cases_intro}</p>
  {cases}
</section>

<section id="limitations">
  <h2>{s6}</h2>
  <ul class="limits">{limits_html}</ul>
</section>

<section id="sources">
  <h2>{s7}</h2>
  <div class="table-wrap"><table class="kv">
    <tbody>{sources_html}
    </tbody>
  </table></div>
  <p>{sources_note}</p>
  {regenerate_cmd}
</section>

<footer>
  <p>{footer}</p>
</footer>

</main>
</body>
</html>""".format(
        css=css_text(lang),
        total=total,
        aider=aider,
        opencode=opencode,
        reproduced=reproduced,
        reproduced_display=reproduced_display,
        result_row=result_row,
        failed=total - reproduced,
        run_line=html.escape(run_line),
        os_display=html.escape(os_display),
        git_display=html.escape(git_display),
        python_display=html.escape(python_display),
        bun_display=html.escape(bun_display),
        root_display=html.escape(root_display),
        summary_text=summary_text,
        fix_status=text["fix_status"],
        results_intro=text["results_intro"],
        limits_html=limits_html,
        sources_html=text["sources"],
        summary_rows="\n".join(summary_rows),
        cases="\n".join(cases_html),
        generated_today=generated_today,
        method_steps=method_steps_html,
        regenerate_cmd=regenerate_cmd,
        cases_value=T["cases_value"].format(total=total, aider=aider, opencode=opencode),
        system_value=T["system_value"].format(
            os_display=html.escape(os_display),
            git_display=html.escape(git_display),
            python_display=html.escape(python_display),
            bun_display=html.escape(bun_display),
        ),
        doc_meta=T["doc_meta"].format(
            run_line=html.escape(run_line),
            os_display=html.escape(os_display),
            reproduced_display=reproduced_display,
        ),
        python_note=T["python_note"].format(python_display=html.escape(python_display)),
        all_reproduced=T["all_reproduced"].format(total=total),
        footer=T["footer"].format(generated_today=generated_today, run_line=html.escape(run_line)),
        **{k: T[k] for k in (
            "html_lang", "page_title", "doc_kind", "h1", "doc_sub", "toc_label",
            "nav_summary", "nav_setup", "nav_method", "nav_results", "nav_cases",
            "nav_limits", "nav_sources", "s1", "kv_cases", "kv_result", "kv_fixstatus",
            "kv_run", "kv_system", "kv_shown", "kv_limits", "shown_value", "limits_value", "s2", "setup_intro",
            "kv_os", "kv_git", "kv_python", "kv_bun", "kv_root", "kv_window", "s3",
            "method_note", "labels_title", "tbl_label", "tbl_meaning", "lbl_reproduced",
            "lbl_direction", "lbl_failed", "lbl_setup_error", "lbl_error",
            "meaning_reproduced", "meaning_direction", "meaning_failed",
            "meaning_setup_error", "meaning_error", "s4", "th_num", "th_case",
            "th_project", "th_record", "th_fixstate", "th_before", "th_after",
            "th_result", "s5", "cases_intro", "s6", "s7", "sources_note",
            "regenerate_lang", "regenerate_out",
        )}
    )

    with open(out_path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(page)
    return out_path, total, reproduced


CSS = r"""
*{box-sizing:border-box}
html{color-scheme:light}
body{
  margin:0;background:#fff;color:#1f2328;
  font:16px/1.6 @SANS@;
}
main{max-width:920px;margin:0 auto;padding:56px 28px 72px}
h1{font-size:2rem;line-height:1.25;font-weight:600;margin:0 0 10px}
h2{font-size:1.35rem;line-height:1.3;font-weight:600;margin:44px 0 12px;padding-top:20px;border-top:1px solid #d8dee4}
h3{font-size:1.08rem;line-height:1.35;font-weight:600;margin:36px 0 6px}
h4{font-size:.95rem;font-weight:600;margin:22px 0 6px}
p{margin:0 0 10px}
ul,ol{margin:0 0 12px;padding-left:1.5em}
li{margin:4px 0}
a{color:#0969da;text-decoration:none}
a:hover{text-decoration:underline}
code{font-family:ui-monospace,SFMono-Regular,Consolas,"Liberation Mono",Menlo,monospace;font-size:.86em;background:#f6f8fa;border:1px solid #eaeef2;border-radius:3px;padding:0 4px}

.doc-kind{font-size:.8rem;color:#57606a;margin:0 0 8px}
.doc-sub{font-size:1.05rem;color:#424a53;max-width:72ch}
.doc-meta{font-size:.85rem;color:#57606a;margin-top:14px}
.toc{margin:26px 0 0;padding:14px 18px;border:1px solid #d8dee4;border-radius:6px}
.toc ol{margin:0;columns:2;column-gap:32px;font-size:.92rem}
.toc li{margin:2px 0}

.table-wrap{overflow-x:auto;margin:14px 0 18px}
table{border-collapse:collapse;width:100%;font-size:.9rem}
th,td{text-align:left;padding:7px 10px;border-bottom:1px solid #d8dee4;vertical-align:top}
thead th{font-weight:600;color:#57606a;border-bottom:1px solid #afb8c1;white-space:nowrap}
tbody th{font-weight:600;color:#424a53}
.kv th{width:27%}
.results{font-size:.86rem}
.results td.num{color:#57606a;text-align:right;width:2em}
.results td:last-child{white-space:nowrap}
.detail{display:block;font-size:.84em;color:#57606a;margin-top:2px}
.fail{color:#b42318}
.pass{color:#1a7f37}
.fail strong,.pass strong{font-weight:600}
.verdict{font-weight:600;white-space:nowrap}
.verdict.ok{color:#1a7f37}
.verdict.warn{color:#9a6700}
.verdict.bad{color:#b42318}

.case{border-top:1px solid #d8dee4;margin-top:34px;padding-top:4px}
.case h3{margin-top:24px}
.case h3 .num{color:#57606a;font-weight:400;margin-right:8px}
.case-meta{color:#57606a;font-size:.85rem}
.sep{color:#afb8c1;margin:0 2px}
.replay tbody th{width:18%;font-weight:600;color:#57606a;white-space:nowrap}
.replay .cmd{display:inline-block;white-space:pre-wrap;overflow-wrap:anywhere}
.replay code{overflow-wrap:anywhere;word-break:break-word}
.replay tr:first-child td code{white-space:nowrap;overflow-wrap:normal;word-break:normal}
.results td code{white-space:nowrap}
.lbl{font-weight:600}
.steps{margin:0 0 12px;padding-left:1.4em}
.steps li{margin:5px 0}
.replay-note{font-size:.92rem;background:#f6f8fa;border-left:3px solid #d0d7de;padding:8px 12px;margin:14px 0}

details{margin:18px 0 0;border:1px solid #d8dee4;border-radius:6px}
summary{cursor:pointer;padding:9px 12px;font-weight:600;font-size:.9rem;background:#f6f8fa;border-radius:6px}
details[open] summary{border-bottom:1px solid #d8dee4;border-radius:6px 6px 0 0}
.logs{display:grid;grid-template-columns:1fr 1fr;gap:1px;background:#d8dee4}
.log{background:#fff;min-width:0}
.log h5{margin:0;padding:8px 12px;font-size:.78rem;font-weight:600;color:#57606a;background:#f6f8fa;border-bottom:1px solid #eaeef2}
.log pre{margin:0;padding:10px 12px;max-height:320px;overflow:auto;font:0.78rem/1.5 ui-monospace,SFMono-Regular,Consolas,"Liberation Mono",monospace;white-space:pre-wrap;word-break:break-word}
.logfile{margin:0;padding:6px 12px 9px;font-size:.74rem;color:#57606a;border-top:1px solid #eaeef2}
.missing{margin:0;padding:10px 12px;font-size:.85rem;color:#57606a}

.limits li{margin:6px 0}
pre.command{background:#f6f8fa;border:1px solid #eaeef2;border-radius:6px;padding:12px 14px;overflow-x:auto;font-size:.82rem}
pre.command code{background:none;border:0;padding:0;font-size:1em}
footer{margin-top:40px;padding-top:16px;border-top:1px solid #d8dee4;color:#57606a;font-size:.82rem}

@media (max-width:720px){
  main{padding:36px 18px 56px}
  h1{font-size:1.6rem}
  .toc ol{columns:1}
  .logs{grid-template-columns:1fr}
  .replay tbody th{white-space:normal;width:24%}
  .replay{font-size:.82rem}
  .replay th,.replay td{padding:6px}
}
@media print{
  main{max-width:none;padding:0}
  body{font-size:11pt}
  a{color:inherit;text-decoration:underline}
  .toc{break-inside:avoid}
  .case{break-inside:auto}
  details{break-inside:avoid}
}
"""


SANS_EN = '-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif'
SANS_ZH = ('"Microsoft YaHei","PingFang SC","Noto Sans CJK SC","Source Han Sans SC",'
           '-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif')

CSS_ZH_EXTRA = """
/* Chinese text needs slightly looser leading and a little more room in table cells. */
body{line-height:1.75}
th,td{padding:8px 10px}
h1{letter-spacing:0}
.doc-sub{max-width:38em}
"""


def css_text(lang="en"):
    if lang == "zh":
        return CSS.replace("@SANS@", SANS_ZH) + CSS_ZH_EXTRA
    return CSS.replace("@SANS@", SANS_EN)


def main():
    parser = argparse.ArgumentParser(description="Build the replay HTML report.")
    parser.add_argument("--md", default=DEFAULT_MD, help="case dossiers")
    parser.add_argument("--cases", default=DEFAULT_CASES, help="grade_a_expansion2.json")
    parser.add_argument("--notes", default=DEFAULT_NOTES, help="grade_a_expansion2_replay.md")
    parser.add_argument("--plain", default=DEFAULT_PLAIN, help="plain-language case text (JSON)")
    parser.add_argument("--results", default=DEFAULT_RESULTS, help="replay-results.json")
    parser.add_argument("--logs", default=DEFAULT_LOGS, help="directory with <CASE>.base.txt/.fix.txt")
    parser.add_argument("--out", default=DEFAULT_OUT, help="output HTML path")
    parser.add_argument("--variant", default="expansion2", choices=sorted(VARIANT_TEXT), help="which 20-case batch the report describes")
    parser.add_argument("--lang", default="en", choices=sorted(CHROME), help="report language")
    args = parser.parse_args()

    out, total, reproduced = build(
        args.md, args.cases, args.notes, args.plain, args.results, args.logs, args.out,
        args.variant, args.lang,
    )
    print("wrote %s" % out)
    print("%d cases, %d reproduced" % (total, reproduced))


if __name__ == "__main__":
    main()
