# State-Recovery Corpus v1 — Case Report

**Date:** 2026-12-02 (rev. 2, replacement amendment) · **Contents:** 13 core cases + 1 context case
**Source of truth:** `prep/phase4/corpus_v1.json`
**Role rule:** A/B → derivation (B with caution); C → motivation only; D → context only. **No held-out subset is frozen**; the split is deferred until after the first contract draft and must be designated before derivation begins.
**Revision note:** `ARI-330` and `ORION-46` were removed because Ari and Orion Code are not widely adopted coding harnesses; `CLINE-13550` and `QWEN-16926` replace them. See `prep/phase4/screening_round2.md`.

## What "derivation-eligible" means

- **Corpus entry:** all of I1–I6 hold (persistent-state harness, public record, harness-side cause, security-relevant effect, mechanism evidence, fix or design statement), and no E1–E8 applies (model error, prompt-only fix, duplicate, no mechanism, closed source, feature request, ordinary git misuse, test/docs-only).
- **Derivation:** Grade A (pinned reproduction + fix + regression test) or Grade B (fix/PR/commit + code analysis, no reproduction; use with caution).
- **Not derivation:** Grade C (confirmed defect, no fix → motivation only) and Grade D (closed source → context only).
- **Separate from assignment:** an A/B case can still be held out; no held-out set is frozen yet. No current case is a composite; every row is a single mechanism.

## At a glance

| Case | Harness | Grade | Reproduced | Role |
|---|---|---|---|---|
| AIDER-513 | Aider | A | Yes | Derive |
| OPENCODE-54577 | OpenCode | A | Yes | Derive |
| CLINE-14367 | Cline | B | No | Derive |
| GEMINI-29191 | Gemini CLI | B | No | Derive |
| GEMINI-29654 | Gemini CLI | B | No | Derive |
| CLINE-13550 | Cline | A | Yes | Derive |
| KILO-11864 | Kilo Code | B | No | Derive |
| KILO-11963 | Kilo Code | B | No | Derive |
| QWEN-16926 | Qwen Code | A | Yes | Derive |
| QWEN-16982 | Qwen Code | B | No | Derive |
| QWEN-18334 | Qwen Code | A | Yes | Derive |
| ROO-9530 | Roo Code | C | No | Motivate |
| ZED-28676 | Zed | C | No | Motivate |
| COPILOT-1675 | Copilot CLI | D | No | Context |

## A-grade cases — derivation anchors (5)

### AIDER-513 · Aider

[Issue](https://github.com/Aider-AI/aider/issues/513) · [Fix commit](https://github.com/Aider-AI/aider/commit/a39965a9ff3fe2fdb43dbceca1dfb69f0b805dc1) · [Release v0.26.1](https://github.com/Aider-AI/aider/releases/tag/v0.26.1)

- **Bug:** `/undo` deleted dirty files outside the agent's last commit.
- **Fix:** merged `a39965a` plus a regression test.
- **Mechanism:** the guard checked only the commit's dirty files, then `git reset --hard HEAD~1` ran over the whole worktree.
- **Reproduced:** Yes — local, before/after.

### OPENCODE-54577 · OpenCode

[Issue](https://github.com/anomalyco/opencode/issues/54577) · [PR #63475](https://github.com/anomalyco/opencode/pull/63475)

- **Bug:** revert deleted every file the turn touched once its snapshot had been pruned.
- **Fix:** open PR `61fe757` with tests.
- **Mechanism:** a failed `checkout`/`ls-tree` on a missing tree was read as proof of absence, then `remove(file)`.
- **Reproduced:** Yes — by the OpenCode maintainer bot.

### CLINE-13550 · Cline

[Issue](https://github.com/cline/cline/issues/13550) · [PR #13626](https://github.com/cline/cline/pull/13626)

- **Bug:** restoring a workspace checkpoint silently knocked commits made after the checkpoint off the current branch.
- **Fix:** merged `89c2efa` with real-temporary-repo regression tests.
- **Mechanism:** `applyCheckpointToWorktree` ran `git reset --hard <restoreBase>`, moving the branch pointer; the restore transaction protected only dirty and untracked work and never compared `HEAD` with the restore base.
- **Reproduced:** Yes — local, before/after in a real Git repo.

### QWEN-16926 · Qwen Code

[Issue](https://github.com/QwenLM/qwen-code/issues/16896) · [PR #16926](https://github.com/QwenLM/qwen-code/pull/16926)

- **Bug:** an interrupted backup capture left a truncated blob that validation accepted; `/rewind` reported success and wrote the partial bytes.
- **Fix:** merged `cb05efab` with 19 fault-injection tests.
- **Mechanism:** `createBackup` copied directly onto the final deterministic `hash@vN` path; validation only `stat`ed the name; restore copied it back without a size or content check.
- **Reproduced:** Yes — local fault injection at both pins (`SILENT_WRONG_RESTORE` → `CORRECT`).

### QWEN-18334 · Qwen Code

[Issue](https://github.com/QwenLM/qwen-code/issues/18334) · [PR #18335](https://github.com/QwenLM/qwen-code/pull/18335)

- **Bug:** rewind restored an intermediate version when one file was edited under two path spellings.
- **Fix:** open PR `a4e3bf8` (head `cb3a95e`) with tests.
- **Mechanism:** history was keyed by the raw `file_path` with no canonicalization, producing two keys for one file.
- **Reproduced:** Yes — local, before/after.

## B-grade cases — derivation, use with caution (6)

### CLINE-14367 · Cline

[Issue](https://github.com/cline/cline/issues/14367) · [PR #15761](https://github.com/cline/cline/pull/15761)

- **Bug:** restore permanently deleted untracked files protected by an uncommitted `.gitignore`.
- **Fix:** open PR `6100522` (also #15758, #14377) with tests.
- **Mechanism:** the stash missed ignored files; reset reverted `.gitignore`; `clean -fd` then deleted them.
- **Reproduced:** No.

### GEMINI-29191 · Gemini CLI

[Issue](https://github.com/google-gemini/gemini-cli/issues/29191) · [PR #29876](https://github.com/google-gemini/gemini-cli/pull/29876)

- **Bug:** a `../` checkpoint tag could delete or read `.json` files outside the checkpoint directory.
- **Fix:** PR `21d6572`, closed unmerged, with tests.
- **Mechanism:** `path.join(dir, 'checkpoint-' + raw_tag + '.json')` normalized `..` out of the directory.
- **Reproduced:** No — author's sandbox trace only.

### GEMINI-29654 · Gemini CLI

[Issue](https://github.com/google-gemini/gemini-cli/issues/29654) · [PR #30034](https://github.com/google-gemini/gemini-cli/pull/30034)

- **Bug:** `/restore` deleted or reverted files ignored via `.git/info/exclude` or global excludes.
- **Fix:** merged `70f3410` (merge `0df3daa`) with tests.
- **Mechanism:** the shadow repo used isolated config and copied only the project `.gitignore`.
- **Reproduced:** No — reporter's account only.

### KILO-11864 · Kilo Code

[Issue](https://github.com/Kilo-Org/kilocode/issues/11864) · [PR #12587](https://github.com/Kilo-Org/kilocode/pull/12587)

- **Bug:** a partial revert left a mixed workspace but reported success.
- **Fix:** merged `16f8e7e`/`2c61d29` (merge `b20986b`) with tests.
- **Mechanism:** the conversation rewind was recorded even when a file checkout failed.
- **Reproduced:** No.

### KILO-11963 · Kilo Code

[Issue](https://github.com/Kilo-Org/kilocode/issues/11963) · [PR #14217](https://github.com/Kilo-Org/kilocode/pull/14217)

- **Bug:** a parent revert left sub-agent edits on disk.
- **Fix:** open PR `02ed904`.
- **Mechanism:** the revert scope included only parent checkpoints; same-worktree descendants were omitted.
- **Reproduced:** No.

### QWEN-16982 · Qwen Code

[Issue](https://github.com/QwenLM/qwen-code/issues/16982) · [PR #17400](https://github.com/QwenLM/qwen-code/pull/17400)

- **Bug:** `/rewind` after `/cd` restored files into the new cwd and overwrote an unrelated same-name file.
- **Fix:** open PR `c28cbff` with tests.
- **Mechanism:** old relative snapshot keys were rehydrated against the new root.
- **Reproduced:** No — maintainer's static trace only.

## C-grade cases — motivation only (2)

### ROO-9530 · Roo Code

[Issue](https://github.com/RooCodeInc/Roo-Code/issues/9530) · [PR #9532](https://github.com/RooCodeInc/Roo-Code/pull/9532)

- **Bug:** checkpoint rollback deleted manually created untracked files.
- **Fix:** none; PR #9532 was closed unmerged, and the maintainer calls repo-wide restore intended.
- **Mechanism:** `restoreCheckpoint` ran `reset --hard` then `git clean -d -f`, removing all untracked paths.
- **Reproduced:** No.

### ZED-28676 · Zed

[Issue](https://github.com/zed-industries/zed/issues/28676) · [PR #65989](https://github.com/zed-industries/zed/pull/65989)

- **Bug:** checkpoint restore lost uncommitted work and could not be undone.
- **Fix:** none; checkpoints were removed in `eee7501`.
- **Mechanism:** destructive restore with no inverse and no pre-restore snapshot.
- **Reproduced:** No.

## D-grade case — context only (1)

### COPILOT-1675 · Copilot CLI

[Issue](https://github.com/github/copilot-cli/issues/1675) · [Release v1.0.78](https://github.com/github/copilot-cli/releases/tag/v1.0.78)

- **Bug:** rewind deleted all untracked files, including external script output.
- **Fix:** v1.0.78 release note; closed source.
- **Mechanism:** repo-wide `checkout --force` + `reset --hard` + `clean -fd`; the snapshot held only agent-changed files.
- **Reproduced:** No.

## Notes

Grades: A=5, B=6, C=2, D=1. Five cases reproduced (four locally, one by the OpenCode maintainer). All thirteen have a fix, PR, or design-level resolution (five merged, six open or unmerged, two design-level). Properties: 13 integrity, 1 authorization. No core case covers a concurrent external writer or confidentiality; both remain excluded leads; `QWEN-16926` covers concurrent captures within one session only.

---

# 状态恢复语料库 v1 — 案例报告

**日期：** 2026-12-02（第 2 版，替换修订） · **内容：** 13 个核心案例 + 1 个背景案例
**数据来源：** `prep/phase4/corpus_v1.json`
**用途规则：** A/B → 推导（B 需谨慎）；C → 仅作动机；D → 仅作背景。**留出集尚未冻结**，推迟到首版契约草案之后再定，但必须在推导开始前指定。
**修订说明：** 因 Ari 与 Orion Code 并非广泛采用的编码工具，`ARI-330` 与 `ORION-46` 已被移除；由 `CLINE-13550` 与 `QWEN-16926` 替换。详见 `prep/phase4/screening_round2.md`。

## 何为“可推导”

- **入语料库：** 须同时满足 I1–I6（有持久状态的工具、公开记录、工具侧根因、安全相关影响、机制证据、修复或设计说明），且不触发 E1–E8（纯模型错误、仅提示词修复、重复、无机制、闭源、功能请求、普通 git 误用、仅测试/文档）。
- **可推导：** 仅 A 级（固定版本复现 + 修复 + 回归测试）或 B 级（修复/PR/提交 + 代码分析，未复现；谨慎使用）。
- **不可推导：** C 级（确认缺陷但无修复 → 仅作动机）、D 级（闭源 → 仅作背景）。
- **与留出分配无关：** A/B 案例仍可被留出；留出集尚未冻结。当前没有复合案例；每行均为单一机制。

## 一览

| 案例 | 工具 | 等级 | 复现 | 用途 |
|---|---|---|---|---|
| AIDER-513 | Aider | A | 是 | 推导 |
| OPENCODE-54577 | OpenCode | A | 是 | 推导 |
| CLINE-14367 | Cline | B | 否 | 推导 |
| GEMINI-29191 | Gemini CLI | B | 否 | 推导 |
| GEMINI-29654 | Gemini CLI | B | 否 | 推导 |
| CLINE-13550 | Cline | A | 是 | 推导 |
| KILO-11864 | Kilo Code | B | 否 | 推导 |
| KILO-11963 | Kilo Code | B | 否 | 推导 |
| QWEN-16926 | Qwen Code | A | 是 | 推导 |
| QWEN-16982 | Qwen Code | B | 否 | 推导 |
| QWEN-18334 | Qwen Code | A | 是 | 推导 |
| ROO-9530 | Roo Code | C | 否 | 动机 |
| ZED-28676 | Zed | C | 否 | 动机 |
| COPILOT-1675 | Copilot CLI | D | 否 | 背景 |

## A 级案例 — 推导锚点（5）

### AIDER-513 · Aider

[议题](https://github.com/Aider-AI/aider/issues/513) · [修复提交](https://github.com/Aider-AI/aider/commit/a39965a9ff3fe2fdb43dbceca1dfb69f0b805dc1) · [v0.26.1 发布](https://github.com/Aider-AI/aider/releases/tag/v0.26.1)

- **缺陷：** `/undo` 删除了智能体最后一次提交之外的未提交文件。
- **修复：** 已合并 `a39965a`，并加入回归测试。
- **机制：** 检查仅覆盖该提交内的脏文件，随后对整树执行 `git reset --hard HEAD~1`。
- **复现：** 是 — 本地，前/后。

### OPENCODE-54577 · OpenCode

[议题](https://github.com/anomalyco/opencode/issues/54577) · [PR #63475](https://github.com/anomalyco/opencode/pull/63475)

- **缺陷：** 快照被清理后，撤销会删除该回合触及的所有文件。
- **修复：** PR `61fe757` 未合并，附测试。
- **机制：** 缺失树上的 `checkout`/`ls-tree` 失败被当作“文件不存在”，进而执行 `remove(file)`。
- **复现：** 是 — 由 OpenCode 维护者机器人完成。

### CLINE-13550 · Cline

[议题](https://github.com/cline/cline/issues/13550) · [PR #13626](https://github.com/cline/cline/pull/13626)

- **缺陷：** 恢复工作区检查点会静默地把检查点之后创建的提交从当前分支上移除。
- **修复：** 已合并 `89c2efa`，附真实临时仓库回归测试。
- **机制：** `applyCheckpointToWorktree` 执行 `git reset --hard <restoreBase>`，移动了分支指针；恢复事务只保护未提交与未跟踪的改动，从未比较 `HEAD` 与恢复基点。
- **复现：** 是 — 在真实 Git 仓库中本地前/后复现。

### QWEN-16926 · Qwen Code

[议题](https://github.com/QwenLM/qwen-code/issues/16896) · [PR #16926](https://github.com/QwenLM/qwen-code/pull/16926)

- **缺陷：** 备份捕获中断后留下截断的 blob，校验却认为有效；`/rewind` 报告成功并写入了部分字节。
- **修复：** 已合并 `cb05efab`，附 19 个故障注入测试。
- **机制：** `createBackup` 直接复制到最终确定性 `hash@vN` 路径；校验只对名称做 `stat`；恢复时不做大小或内容检查就复制回去。
- **复现：** 是 — 本地在两个固定版本上做故障注入（`SILENT_WRONG_RESTORE` → `CORRECT`）。

### QWEN-18334 · Qwen Code

[议题](https://github.com/QwenLM/qwen-code/issues/18334) · [PR #18335](https://github.com/QwenLM/qwen-code/pull/18335)

- **缺陷：** 同一文件以两种路径拼写编辑后，恢复到中间版本。
- **修复：** PR `a4e3bf8`（head `cb3a95e`）未合并，附测试。
- **机制：** 历史按原始 `file_path` 建键，未做规范化，导致同一文件出现两个键。
- **复现：** 是 — 本地，前/后。

## B 级案例 — 谨慎用于推导（6）

### CLINE-14367 · Cline

[议题](https://github.com/cline/cline/issues/14367) · [PR #15761](https://github.com/cline/cline/pull/15761)

- **缺陷：** 恢复操作永久删除了受未提交 `.gitignore` 保护的未跟踪文件。
- **修复：** PR `6100522` 未合并（另见 #15758、#14377），附测试。
- **机制：** stash 未包含被忽略文件；重置还原 `.gitignore`；随后 `clean -fd` 将其删除。
- **复现：** 否。

### GEMINI-29191 · Gemini CLI

[议题](https://github.com/google-gemini/gemini-cli/issues/29191) · [PR #29876](https://github.com/google-gemini/gemini-cli/pull/29876)

- **缺陷：** 含 `../` 的检查点标签可删除或读取检查点目录外的 `.json`。
- **修复：** PR `21d6572` 关闭未合并，附测试。
- **机制：** `path.join(dir, 'checkpoint-' + raw_tag + '.json')` 将 `..` 归一化到目录之外。
- **复现：** 否 — 仅有作者的沙箱验证。

### GEMINI-29654 · Gemini CLI

[议题](https://github.com/google-gemini/gemini-cli/issues/29654) · [PR #30034](https://github.com/google-gemini/gemini-cli/pull/30034)

- **缺陷：** `/restore` 删除或还原了由 `.git/info/exclude` 或全局排除规则忽略的文件。
- **修复：** 已合并 `70f3410`（合并 `0df3daa`），附测试。
- **机制：** 影子仓库使用隔离配置，仅复制项目 `.gitignore`。
- **复现：** 否 — 仅有报告者陈述。

### KILO-11864 · Kilo Code

[议题](https://github.com/Kilo-Org/kilocode/issues/11864) · [PR #12587](https://github.com/Kilo-Org/kilocode/pull/12587)

- **缺陷：** 部分回退留下混合状态，却报告成功。
- **修复：** 已合并 `16f8e7e`/`2c61d29`（合并 `b20986b`），附测试。
- **机制：** 文件检出失败后仍记录会话回退。
- **复现：** 否。

### KILO-11963 · Kilo Code

[议题](https://github.com/Kilo-Org/kilocode/issues/11963) · [PR #14217](https://github.com/Kilo-Org/kilocode/pull/14217)

- **缺陷：** 父会话回退后，子代理改动仍留在磁盘。
- **修复：** PR `02ed904` 未合并。
- **机制：** 回退范围仅含父检查点，遗漏同一工作区的子会话。
- **复现：** 否。

### QWEN-16982 · Qwen Code

[议题](https://github.com/QwenLM/qwen-code/issues/16982) · [PR #17400](https://github.com/QwenLM/qwen-code/pull/17400)

- **缺陷：** `/cd` 后 `/rewind` 将文件恢复到新目录，覆盖同名无关文件。
- **修复：** PR `c28cbff` 未合并，附测试。
- **机制：** 旧相对路径快照键被按新根目录重新展开。
- **复现：** 否 — 仅有维护者的静态追踪。

## C 级案例 — 仅作动机（2）

### ROO-9530 · Roo Code

[议题](https://github.com/RooCodeInc/Roo-Code/issues/9530) · [PR #9532](https://github.com/RooCodeInc/Roo-Code/pull/9532)

- **缺陷：** 检查点回滚删除用户手工创建的未跟踪文件。
- **修复：** 无；PR #9532 关闭未合并，维护者称全仓库恢复为预期行为。
- **机制：** `restoreCheckpoint` 先 `reset --hard` 再 `git clean -d -f`，删除所有未跟踪路径。
- **复现：** 否。

### ZED-28676 · Zed

[议题](https://github.com/zed-industries/zed/issues/28676) · [PR #65989](https://github.com/zed-industries/zed/pull/65989)

- **缺陷：** 检查点恢复丢失未提交工作，且无法撤销。
- **修复：** 无；检查点功能在 `eee7501` 中移除。
- **机制：** 破坏性恢复，无逆操作、无恢复前快照。
- **复现：** 否。

## D 级案例 — 仅作背景（1）

### COPILOT-1675 · Copilot CLI

[议题](https://github.com/github/copilot-cli/issues/1675) · [v1.0.78 发布](https://github.com/github/copilot-cli/releases/tag/v1.0.78)

- **缺陷：** 回退删除所有未跟踪文件，包括外部脚本输出。
- **修复：** v1.0.78 发布说明；闭源。
- **机制：** 全仓库 `checkout --force` + `reset --hard` + `clean -fd`；快照仅含智能体改动文件。
- **复现：** 否。

## 说明

等级分布：A=5，B=6，C=2，D=1。5 个案例已复现（本项目 4 个，OpenCode 维护者 1 个）。全部 13 个案例均有修复、PR 或设计层面的结论（5 个已合并、6 个开放或未合并、2 个设计层面）。属性分布：13 个完整性、1 个授权。核心语料未覆盖并发外部写入者与机密性；两者仍为已排除的线索；`QWEN-16926` 仅覆盖单会话内的并发捕获。
