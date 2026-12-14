

===== aaif-goose/goose#13817 [issue open] Session truncate can delete a compaction summary and orphan the whole conversation
URL: https://github.com/aaif-goose/goose/issues/13817
Labels: []
Comments: 0

**Describe the bug**

Compaction replaces the agent-visible history of a session with a single agent-visible summary message; the messages it summarizes are marked `agentVisible: false` in the session database. If a later truncate removes that summary, the messages it superseded stay invisible with nothing standing in for them. The agent's context becomes empty: the next reply is generated from the system prompt alone, and the session appears to have "forgotten" everything that happened before.

**To Reproduce**
Steps to reproduce the behavior:
1. Fill a session until auto-compaction triggers (or run `/compact`) ΓÇö the history is marked agent-invisible and a summary is stored in its place.
2. In the desktop UI, edit a message from the turn that contains the compaction (pencil icon ΓåÆ **Edit in Place**). The truncate that follows deletes the turn *and* the compaction summary.
3. Send a new message ΓÇö the model receives no conversation at all and answers "I don't know what you'd like me to do".

**Expected behavior**
A clear and concise description of what you expected to happen.

Truncating a turn that contains a compaction summary should rewind the session to its pre-compaction state: the messages that the lost compaction marked invisible get their agent visibility back, so the conversation keeps its context.

---

**Please provide the following information**
- **OS & Arch:** Linux x64 (Debian)
- **Interface:** UI (edit-in-place) ΓÇö the same storage methods also serve `goose term run` and session forks
- **Version:** v1.61.0 (current `main`)
- **Extensions enabled:** n/a
- **Provider & Model:** any

---

**Additional context**

Root cause: `SessionStorage::truncate_conversation` and `SessionStorage::truncate_conversation_from_message` in `crates/goose/src/session/session_manager.rs` delete a range of messages without accounting for compaction side effects.

Verified on a real session (~1500 messages): after one auto-compaction and one in-place edit, every row in the session was `agentVisible: false` with no summary left, and the next prompt carried only the system prompt plus the new user message.

Proposed fix: when a truncate removes a compaction summary, restore agent visibility for the messages after the last surviving summary (only rows that are user-visible or turn-context; approval notices and compaction plumbing stay hidden), returning the session to the state it had before the lost compaction superseded them.

Suggested verification plan: regression tests that persist a compacted conversation (superseded messages, agent-only summary/continuation/reissued prompt), truncate past the summary, and assert the superseded messages are agent-visible again; plus a control test asserting a truncate that keeps the summary does not change visibility.



===== aaif-goose/goose#10764 [issue closed] ACP: uncapped conversation replay on session restore makes long sessions permanently unresumable
URL: https://github.com/aaif-goose/goose/issues/10764
Labels: []
Comments: 7

**Describe the bug**

When an ACP session is restored after being evicted, `AcpProvider` replays the entire prior conversation into the next prompt as a single "handoff context" text block. There is no token budget, no truncation, and no summarization ΓÇö a long session produces one enormous `session/prompt`, which the provider rejects with `Prompt is too long`.

Because the same memo is rebuilt on every restore, the session is permanently unrecoverable: each attempt to resume fails identically.

**To Reproduce**

1. Configure the `claude-acp` provider.
2. Build up a long session (a few hundred messages).
3. Let the session be evicted (open enough other sessions, or leave it idle until the LRU drops it).
4. Reopen it and send any prompt.
5. The turn fails with `Request failed: Internal error: Prompt is too long: {"errorKind": "invalid_request"}`, and repeats on every subsequent attempt.

**Expected behavior**

The handoff memo should be bounded ΓÇö budgeted against the model's context window, and summarized or truncated (oldest-first) when it doesn't fit ΓÇö so that resuming a long session degrades gracefully instead of hard-failing.

**Root cause analysis**

`build_handoff_context_memo` in `crates/goose/src/acp/provider.rs:1413` formats *every* agent-visible prior message and joins them into one string:

```rust
let formatted_messages: Vec<String> =
    Conversation::new_unvalidated(prior_messages.iter().cloned())
        .agent_visible_messages()
        .iter()
        .map(|message| format_message_for_compacting(&message.agent_visible_content()))
        .collect();
...
let handoff_context = formatted_messages.join("\n");
```

No cap is applied at the call site either (`messages_to_prompt`, `provider.rs:1392`).

It fires on the first prompt of each provider instance ΓÇö `claim_handoff_context` (`provider.rs:394`) gates on `handoff_context_sent`, which is per-instance, and restoring an evicted session builds a new instance.

Nothing downstream can rescue it: `check_if_compaction_needed` returns `Ok(false)` when `provider.manages_own_context()` (`crates/goose/src/context_mgmt/mod.rs:221`), which `AcpProvider` sets to `true` (`provider.rs:458`), and the agent can't compact an oversized *inbound* prompt ΓÇö by the time it sees the message it is already over the limit.

**Evidence**

From a diagnostics bundle for an affected session (v1.44.0, `claude-acp`, 432 messages):

```
15:15:54  Restoring evicted session <id> (provider: Some("claude-acp"))
...       (extensions reconnecting)
15:17:06  ERROR goose::agents::agent :: Request failed: Internal error: Prompt is too long
```

The failure is the first prompt after the restore. The stored conversation is 501,656 chars of JSON ΓÇö a hard ceiling of ~125k tokens, with ~96k tokens of actual text content ΓÇö all of it sent as a single user message, on top of the agent's own system prompt, memory files, and tool schemas for 12 enabled extensions.

**Please provide the following information**
- **OS & Arch:** macOS (Apple Silicon)
- **Interface:** UI (Desktop)
- **Version:** v1.44.0
- **Provider & Model:** Claude Code (`claude-acp` via `@agentclientprotocol/claude-agent-acp`)

**Additional context**

Possibly related at a different layer: #10751 (oversized `session/prompt` dropping the ACP WebSocket without a JSON-RPC error). That report concerns transport frame limits with large image payloads; this one is a text payload rejected by the provider, but a bounded memo would reduce exposure to both.

Also related: `/clear` and `/compact` don't reach the ACP agent (filed separately), so neither offers a way out of this state.



===== google-gemini/gemini-cli#29072 [issue closed] bug(core): abort-time history rollback over-truncates multi-tool loops, discarding successful prior tool rounds
URL: https://github.com/google-gemini/gemini-cli/issues/29072
Labels: ['status/need-triage', 'area/agent', 'Stale']
Comments: 4

### What happened?

In `packages/core/src/core/geminiChat.ts` (main @ 812f7a2bc), the history rollback logic introduced in #812f7a2 (history rollback and retry nudge optimizations) can over-truncate history when a multi-turn tool loop is aborted mid-continuation.

`geminiChat.ts` lines 494-503 and 792-822:

```ts
// Only set once per prompt_id
if (this.promptOriginalHistoryLength === undefined) {
  this.promptOriginalHistoryLength = historyLengthBefore;
  this.promptOriginalTokenCount = baselinePromptTokenCount;
}
this.lastPromptId = prompt_id;

// ...

} finally {
  if (!isSuccess) {
    const isAborted = signal?.aborted || isAbortError(caughtError) || ...;
    const originalLength = this.promptOriginalHistoryLength;
    if (isAborted && originalLength !== undefined) {
      this.agentHistory.rollback(originalLength); // reverts to BEFORE first tool round
    } else if (!isOriginalFunctionResponse) {
      this.agentHistory.rollback(historyLengthBefore); // correct per-turn
    }
  }
}
```

`promptOriginalHistoryLength` is set only once per `prompt_id` and persists across all continuations sharing that `prompt_id` (tool loops). A network abort during the 2nd tool iteration rolls back to `originalLength` (before the 1st user prompt), discarding the successful 1st tool call/response and model turn. `chatRecordingService` then replays from truncated history, causing duplicate tool execution on retry and loss of context.

The same commit also changed `packages/a2a-server/src/agent/executor.ts` to use `Map<string, AbortController>` for `executingTasks`. The map holds only one primary controller per `taskId`. Two rapid `execute` calls for the same `taskId` (second message while first still initializing) cause the second `set` to overwrite the first; the first's `finally` sees `get(taskId) !== abortController` and does not delete, leaking the map entry. `executingTasks.has(taskId)` stays permanently true, blocking future re-activation.

### What did you expect to happen?

- `promptOriginalHistoryLength` should be scoped per top-level prompt, not persist across tool-loop continuations, or the abort rollback should target `historyLengthBefore` (the current attempt's baseline) rather than the original prompt's baseline
- `executingTasks` should handle concurrent controllers per `taskId` (e.g., store array or use generation counter) and ensure proper cleanup even when overwritten

### Client information

- Source-level finding verified against upstream `main` at commit `812f7a2bc`
- Files: `packages/core/src/core/geminiChat.ts:494-503, 792-822` and `packages/a2a-server/src/agent/executor.ts:101-109, 644-652, 684-735, 891-907`
- Affects all platforms; regression from #812f7a2bc and #5dd4919

### Login information

Not applicable.

### Anything else we need to know?

Sources:
- https://github.com/google-gemini/gemini-cli/blob/812f7a2bc/packages/core/src/core/geminiChat.ts#L494-L503
- https://github.com/google-gemini/gemini-cli/blob/812f7a2bc/packages/core/src/core/geminiChat.ts#L792-L822
- https://github.com/google-gemini/gemini-cli/blob/812f7a2bc/packages/a2a-server/src/agent/executor.ts#L101-L109
- Related commit: 812f7a2bc (history rollback optimizations), 5dd4919e6 (a2a cancellation)

**Repro (core):**
1. `GeminiChat.sendMessageStream(prompt_id='p1', 'do two tools')` ΓåÆ model returns tool A ΓåÆ tool executes ΓåÆ `sendMessageStream(prompt_id='p1', functionResponse A)` ΓåÆ model streams tool B ΓåÆ abort signal during B's stream
2. `agentHistory.length` goes from e.g., 5 (user + modelA + toolA) back to 1 (only initial user), losing toolA

**Repro (a2a):**
1. `POST /` with `taskId=tid` message1, immediately `POST /` with same `taskId` message2 before first initializes
2. Observe `executingTasks` leak; third message then incorrectly hits `activeController && !aborted` branch

Searched existing issues for "history rollback", "executingTasks", "promptOriginalHistoryLength" ΓÇö no open duplicate found (related #29028 is about CONTENT_TRUNCATED compression, distinct).



===== google-gemini/gemini-cli#29028 [issue closed] bug: abort-time history rollback becomes a silent no-op after mid-prompt CONTENT_TRUNCATED compression
URL: https://github.com/google-gemini/gemini-cli/issues/29028
Labels: ['status/need-triage', 'area/agent', 'Stale']
Comments: 2

## What happened?

When a stream is aborted, `GeminiChat` rolls history back to a snapshot length captured once per prompt id (`promptOriginalHistoryLength`). If history shrank mid-prompt ΓÇö which happens when auto-compression hits the `CONTENT_TRUNCATED` path and calls `setHistory(newHistory)` ΓÇö the snapshot is now **larger** than the current history. `AgentHistory.rollback()` silently no-ops for out-of-range lengths, so the half-committed user/tool-response turn survives the abort, and `lastPromptTokenCount` is "restored" to a stale, larger value.

## Affected code

`packages/core/src/core/geminiChat.ts:736-748` (finally block):

```ts
if (isAborted && originalLength !== undefined) {
  this.agentHistory.rollback(originalLength);
  // ...
  if (originalTokenCount !== undefined) {
    this.lastPromptTokenCount = originalTokenCount;
  }
```

`packages/core/src/utils/agentChatHistory.ts:53-57`:

```ts
rollback(length: number) {
  if (length >= 0 && length <= this.history.length) {
    this.history = this.history.slice(0, length);
  }   // out-of-range: silent no-op
}
```

`packages/core/src/core/client.ts:1240-1248` ΓÇö the shrink that invalidates the snapshot:

```ts
} else if (info.compressionStatus === CompressionStatus.CONTENT_TRUNCATED) {
  if (newHistory) {
    this.getChat().setHistory(newHistory);
```

The snapshot is captured once per prompt at `geminiChat.ts:437-440` and reused across all sends of that prompt.

## How can this be reproduced?

1. Long session with a previously failed summarization so truncation is armed.
2. Trigger `CONTENT_TRUNCATED` compression mid-prompt (history shrinks below snapshot).
3. Cancel the next stream (ESC).
4. Inspect history: the aborted turn's trailing entries remain; token count was reset to the pre-truncation value.

## What did you expect to happen?

Rollback should clamp to the current reality (or re-capture the snapshot whenever history is replaced), leaving consistent state after an abort.

## Impact

Post-abort state corruption: dangling half-turns (e.g., a `functionResponse` needing the interrupted-placeholder patch) persist in history after cancellation.

## Suggested direction

Re-capture `promptOriginalHistoryLength` inside `setHistory()`/compression application, or make rollback `Math.min(length, this.history.length)` with the caller aware of the adjustment.

---

*Found by source audit on current `main` (commit `5411f113c`); platform-independent. No open issue/PR covering this was found (searched: abort rollback truncated history).*



===== google-gemini/gemini-cli#30495 [issue open] Failed /restore replaces conversation history and can replay tools after snapshot restoration fails
URL: https://github.com/google-gemini/gemini-cli/issues/30495
Labels: ['status/need-triage']
Comments: 1

### What happened?

A failed checkpoint restore can still replace the current conversation with the checkpoint's older history. For errors handled by `performRestore` (a missing Git service or `unable to read tree`), the CLI also returns a tool action after displaying the error, allowing the checkpoint's tool call to be replayed even though the project was not restored.

This leaves conversation history and project state inconsistent, and can replay a file-writing operation against the wrong project state.

The two relevant paths on main (`60f8082`) are:
- `packages/core/src/commands/restore.ts`: `load_history` is yielded before checking Git availability or awaiting `restoreProjectFromSnapshot`.
- `packages/cli/src/ui/commands/restoreCommand.ts`: error messages from the restore stream are displayed, but execution continues to the unconditional `type: 'tool'` return.

Minimal reproduction through the core function (no model request required):

```ts
import { performRestore } from './packages/core/src/commands/restore.ts';
import type { GitService } from './packages/core/src/services/gitService.ts';

const checkpoint = {
  history: [{ id: 1, type: 'user', text: 'older conversation' }],
  clientHistory: [{ role: 'user', parts: [{ text: 'older conversation' }] }],
  commitHash: 'unavailable-checkpoint',
  toolCall: { name: 'write_file', args: {} },
};
const gitService = {
  restoreProjectFromSnapshot: async () => {
    throw new Error('fatal: unable to read tree unavailable-checkpoint');
  },
} as unknown as GitService;
for await (const action of performRestore(checkpoint, gitService)) {
  console.log(action.type, action.type === 'message' && action.messageType);
}
```

Observed: `load_history`, followed by an error message. A generic Git failure also yields `load_history` before throwing. Passing an unavailable Git service produces the same history replacement before its error.

### What did you expect to happen?

If a checkpoint's project restore fails, preserve both UI and model conversation history, report the failure, and stop before returning the checkpoint's tool for replay. Successful restores and history-only checkpoints should continue to work.

### Client information

Source reproduction against main commit `60f8082`; Node.js 24.16.0 on Windows, followed by core and CLI regression tests on Linux with Node.js 20.19.0. No model call is required.

### Login information

Not required for the reproduction.

### Anything else we need to know?

I checked existing issues and PRs for `performRestore`, failed checkpoint restoration, `unable to read tree`, and tool replay. The focused regression run produced 4 core failures and 3 CLI failures on the original code, with the other 18 tests passing. All 25 focused tests pass with the fix. Validation also covered the full CLI and core suites, other workspace suites, script tests, packaging tests, build, lint, formatting, and type checks. The core suite was rerun successfully with inherited WSL detection variables cleared for the test process.



===== google-gemini/gemini-cli#30016 [issue open] Cancelling while the model answers tool results erases the prompt and the completed tool rounds from history, unlike cancelling during a tool
URL: https://github.com/google-gemini/gemini-cli/issues/30016
Labels: ['status/need-triage', 'area/agent']
Comments: 4

### What happened?

A prompt that uses tools sends several model requests: the prompt, then one request per round of tool results. If the user cancels while one of these requests is in flight or streaming, `GeminiChat` rolls history back to its length before the user's prompt. That removes the prompt, the model's function calls and the function responses, even for tools that already ran and may have changed files. If the same cancel arrives while a tool is running, the prompt and the completed tool rounds are kept. More recent code states the second behaviour as the rule.

**What is certain and what is inferred**

- **Certain:** The full rollback is deliberate. It was added in 783f6cb ("rollback entire multi-turn request on cancellation or abort", #28801) with a test ([`geminiChat.test.ts` L1708-L1789](https://github.com/google-gemini/gemini-cli/blob/363a13119a57354f469732577518b9d6b319d1d6/packages/core/src/core/geminiChat.test.ts#L1708-L1789)).
- **Inferred:** That it is no longer the intended behaviour. It contradicts the rule written later for the same user action in 249d51c (#29612) ([`useGeminiStream.ts` L2292-L2295](https://github.com/google-gemini/gemini-cli/blob/363a13119a57354f469732577518b9d6b319d1d6/packages/cli/src/ui/hooks/useGeminiStream.ts#L2292-L2295)), and the doc comment of `discardTrailingUnansweredToolCallTurn` ([`geminiChat.ts` L1318-L1325](https://github.com/google-gemini/gemini-cli/blob/363a13119a57354f469732577518b9d6b319d1d6/packages/core/src/core/geminiChat.ts#L1318-L1325)):

  > The originating user prompt and any tool rounds that already completed (and may have changed files) stay in history.

- If the full rollback is still intended, the bug is the inconsistency between the two cases, and the behaviour is worth documenting. Nothing in the docs says that a cancel forgets the turn. The explicit way to do that is `/rewind` ([`docs/cli/rewind.md` L1-L12](https://github.com/google-gemini/gemini-cli/blob/363a13119a57354f469732577518b9d6b319d1d6/docs/cli/rewind.md#L1-L12)).

**When it happens**

The user cancels (Esc in the interactive CLI, or `session/cancel` from an ACP client) while the request carrying tool results is in flight or its reply is streaming. At that point, a file edit or a command from the same prompt has already completed.

**What the code does**

1. The rollback point is recorded on the first send of a prompt ID ([`geminiChat.ts` L505-L517](https://github.com/google-gemini/gemini-cli/blob/363a13119a57354f469732577518b9d6b319d1d6/packages/core/src/core/geminiChat.ts#L505-L517)). Tool-result continuations reuse that prompt ID:
   - in ACP, one ID covers the whole prompt ([`acpSession.ts` L326](https://github.com/google-gemini/gemini-cli/blob/363a13119a57354f469732577518b9d6b319d1d6/packages/cli/src/acp/acpSession.ts#L326), [L433-L438](https://github.com/google-gemini/gemini-cli/blob/363a13119a57354f469732577518b9d6b319d1d6/packages/cli/src/acp/acpSession.ts#L433-L438));
   - the interactive UI submits continuations under the original prompt ID ([`useGeminiStream.ts` L2351-L2362](https://github.com/google-gemini/gemini-cli/blob/363a13119a57354f469732577518b9d6b319d1d6/packages/cli/src/ui/hooks/useGeminiStream.ts#L2351-L2362)).
2. When a request is aborted, the `finally` of `streamWithRetries` rolls history back to that point. It also rewrites the session file ([`geminiChat.ts` L812-L832](https://github.com/google-gemini/gemini-cli/blob/363a13119a57354f469732577518b9d6b319d1d6/packages/core/src/core/geminiChat.ts#L812-L832)). In ACP mode, the cancel aborts the pending prompt ([`acpSession.ts` L206-L213](https://github.com/google-gemini/gemini-cli/blob/363a13119a57354f469732577518b9d6b319d1d6/packages/cli/src/acp/acpSession.ts#L206-L213)), and the stream loop then returns `cancelled` ([L440-L443](https://github.com/google-gemini/gemini-cli/blob/363a13119a57354f469732577518b9d6b319d1d6/packages/cli/src/acp/acpSession.ts#L440-L443)).
3. A cancel while tools run takes another path:
   - The interactive UI discards only the unanswered model call turn ([`useGeminiStream.ts` L2292-L2295](https://github.com/google-gemini/gemini-cli/blob/363a13119a57354f469732577518b9d6b319d1d6/packages/cli/src/ui/hooks/useGeminiStream.ts#L2292-L2295) ΓåÆ [`geminiChat.ts` L1318-L1343](https://github.com/google-gemini/gemini-cli/blob/363a13119a57354f469732577518b9d6b319d1d6/packages/core/src/core/geminiChat.ts#L1318-L1343)).
   - ACP returns before sending the responses ([`acpSession.ts` L421-L423](https://github.com/google-gemini/gemini-cli/blob/363a13119a57354f469732577518b9d6b319d1d6/packages/cli/src/acp/acpSession.ts#L421-L423)), and the next prompt closes the open calls with synthetic responses ([`geminiChat.ts` L533-L536](https://github.com/google-gemini/gemini-cli/blob/363a13119a57354f469732577518b9d6b319d1d6/packages/core/src/core/geminiChat.ts#L533-L536)).

   In both cases, the prompt and the completed rounds stay.

**Impact**

- The model loses the user's request and the results of tools that already ran, possibly including file changes. Meanwhile, the UI or ACP client still shows the whole turn. A follow-up such as "continue" or "do X instead" therefore reaches a model with no record of the task or of what was changed.
- The same user action keeps or erases the turn depending on whether the cancel lands during a tool or during a model request.
- The rollback is written to the session file, so a resumed session lacks the turn as well.

**Possible fix**

- When an aborted send is a continuation (a function-response send), handle it the way a failed continuation is already handled ([`geminiChat.ts` L833-L839](https://github.com/google-gemini/gemini-cli/blob/363a13119a57354f469732577518b9d6b319d1d6/packages/core/src/core/geminiChat.ts#L833-L839)): keep the committed turns, and let the next send add the "interrupted" model turn ([L904-L934](https://github.com/google-gemini/gemini-cli/blob/363a13119a57354f469732577518b9d6b319d1d6/packages/core/src/core/geminiChat.ts#L904-L934)).
- Keep the full rollback only for an abort of the prompt's first request, where nothing has run yet.

### What did you expect to happen?

Cancelling behaves like the rule in `useGeminiStream.ts` L2292-L2294. The user's prompt and any tool rounds that already completed stay in history, and only the interrupted model response is dropped. This should hold whether the cancel lands during a tool or during a model request.


### Client information

Analysed from source at commit [`363a131`](https://github.com/google-gemini/gemini-cli/tree/363a13119a57354f469732577518b9d6b319d1d6) on `main` (2026-10-26). The package version at that commit is `0.67.0-nightly.20261020.gb041de017`. Affects ACP mode and, by the same core code, the interactive CLI. Not platform-specific.

<details>
<summary>Client Information</summary>

```console
> /about
# paste output here (remove the email address)
```

</details>

### Login information

Any. The code path does not depend on the authentication method.



===== google-gemini/gemini-cli#29864 [issue closed] Make session resume restore workspace directories only after resumed chat succeeds
URL: https://github.com/google-gemini/gemini-cli/issues/29864
Labels: ['area/core', 'status/bot-triaged', 'effort/small']
Comments: 3

Static inspection of `packages/cli/src/ui/hooks/useSessionResume.ts` shows `loadHistoryForResume` calls `workspaceContext.addDirectories(resumedData.conversation.directories)` before `await config.getGeminiClient()?.resumeChat(clientHistory, resumedData)`. If `resumeChat` throws, the catch path reports `Failed to resume session`, but directories added before the call remain in the current workspace context.

The same block says saved directories should be filtered when they no longer exist, but the supplied implementation passes the saved array directly. It still needs to be verified whether `WorkspaceContext.addDirectories` performs that filtering internally.

Proposed fix: make directory restoration transactional. Either validate/filter the saved directories and apply them only after a successful resume, or record the previously configured set and roll back only the directories added by the failed resume. The exact ordering should follow the contract required by `resumeChat`.

Validation should include hook tests for (1) a failed `resumeChat` preserving the original workspace directory set and (2) stale saved directories not being restored, plus the existing session-resume tests and `npm run preflight`.

## Research evidence (static; tests pending)

- https://github.com/google-gemini/gemini-cli/blob/ed96faedfd5571f055c44f2c9509d62321d1138d/packages/cli/src/ui/hooks/useSessionResume.ts
  > historyManagerRef.current.clearItems();
- https://github.com/google-gemini/gemini-cli/blob/ed96faedfd5571f055c44f2c9509d62321d1138d/packages/cli/src/ui/hooks/useSessionResume.ts
  > // Add back any directories that were saved in the session
          // but filter out ones that no longer exist
          workspaceContext.addDirectories(resumedData.conversation.directories);
- https://github.com/google-gemini/gemini-cli/blob/ed96faedfd5571f055c44f2c9509d62321d1138d/packages/cli/src/ui/hooks/useSessionResume.ts
  > await config.getGeminiClient()?.resumeChat(clientHistory, resumedData);
- https://github.com/google-gemini/gemini-cli/blob/ed96faedfd5571f055c44f2c9509d62321d1138d/packages/cli/src/ui/hooks/useSessionResume.ts
  > 'Failed to resume session. Please try again.'
- https://github.com/cline/cline/blob/a42df8c8d5fd9d9f9a9073589baffe32ea9bb2f0/sdk/packages/core/src/session/checkpoint-restore.ts
  > export async function beginWorktreeRestoreTransaction(
	cwd: string,
): Promise<WorktreeRestoreTransaction>
- https://github.com/mistralai/mistral-vibe/blob/4ae5c5955da8e761318916bdb1a7f46f0b50c7d0/vibe/core/session/resume_sessions.py
  > Raising is how "I could not see my sessions" is said. It abandons the sweep
    for that run and keeps every worktree, which is the safe way to be wrong.

### Users

Interactive CLI users resuming a saved session, especially sessions recorded in workspaces whose extra directories have since been deleted or whose client-side resume fails.

### Expected Effect

A failed resume leaves the active workspace context unchanged or explicitly rolls it back, and stale saved directories do not leak into the active session. Successful resumes retain the existing directory-restoration behavior.

### Scope

packages/cli/src/ui/hooks/useSessionResume.ts; the existing hook test file for useSessionResume (present in the repo inventory but not inspected); potentially the existing WorkspaceContext addDirectories behavior if inspection shows filtering belongs there.

### Validation

Add unit coverage for two cases: a session containing a missing directory does not add it to WorkspaceContext, and a resumeChat rejection leaves the prior directory set unchanged. Run npm run test --workspace @google/gemini-cli -- useSessionResume and then npm run preflight. Expected result: new regression tests pass and existing resume tests remain green.

### Risks

The proper ordering depends on whether resumeChat requires restored directories as part of resumedData or WorkspaceContext. addDirectories may already filter missing paths, so implementation must first inspect that API and avoid duplicating filtering. A rollback approach needs a reliable way to remove only directories added by the failed resume.

### Effort

Small to medium: inspect WorkspaceContext behavior, adjust ordering or add rollback/filtering, and add focused hook tests. Expected roughly half a day to one day including preflight.

### Acceptance

Uncertain until a maintainer confirms the intended contract. CONTRIBUTING.md requires PRs to link to an approved issue and favors small focused fixes. This is a narrowly scoped reliability fix, but it has no supplied maintainer approval or help-wanted label.

### Comparison

Cline wraps destructive checkpoint restoration in beginWorktreeRestoreTransaction with commit and rollback. Mistral Vibe treats failure to list resumable sessions as a reason to abandon a destructive sweep safely. Goose resolves consent before creating a session. Gemini CLI currently performs a workspace mutation before the resume operation whose failure is later caught.

Maintainer direction requested before implementation.

AI-assisted contribution.

<!-- oss-contributor:e0f1ccd79b7f5272f844941d -->



===== google-gemini/gemini-cli#29530 [issue closed] bug(core): 400 Bad Request "Requests ending with a model turn are not supported" after /rewind or interrupted stream
URL: https://github.com/google-gemini/gemini-cli/issues/29530
Labels: ['status/need-triage', 'area/agent']
Comments: 1

### What happened?

When a conversation is rewound using the `/rewind` command or when an in-flight tool stream is aborted/interrupted, the in-memory chat history ends on a model turn (`role: 'model'`).

If a subsequent API request is dispatched before a non-empty user message is recorded (e.g. following rewind, stream cancellation, or when trailing user turns are stripped/empty), `GeminiChat.makeApiCallAndProcessStream` sends the payload ending with a model turn directly to the Gemini API (`ai.models.generateContentStream`).

The Gemini API rejects the request with HTTP 400:
```
400 INVALID_ARGUMENT: Requests ending with a model turn are not supported.
```

At this point, the session fails with an unhandled API error and the user cannot proceed without discarding the session.

### What did you expect to happen?

The client should enforce the Gemini API multi-turn role invariant prior to dispatching network requests, guaranteeing that request payloads never terminate on a `model` turn (by appending a continuation user turn such as `Please continue.`, consistent with `historyHardening.ts`).

### Client information

<details>
<summary>Client Information</summary>

* **CLI Version:** 0.63.0-nightly
* **Operating System:** macOS (Darwin arm64) / Linux / Windows
* **Package:** `@google/gemini-cli-core`

</details>

### Login information

Google Account / OAuth / API Key

### Anything else we need to know?

Root cause analysis:
In `packages/core/src/core/geminiChat.ts`, `makeApiCallAndProcessStream` constructs `contentsToUse` from `requestContents` / `contentsForPreviewModel`. While `historyHardening.ts` contains role constraint enforcement (`sentinel_end`), `makeApiCallAndProcessStream` does not enforce the terminal user-role invariant before passing `contentsToUse` to `stripToolCallIdPrefixes` and `generateContentStream`.



===== openai/codex#32851 [issue open] Resume after rollback of compacted turn replays discarded assistant output
URL: https://github.com/openai/codex/issues/32851
Labels: ['bug', 'CLI', 'context', 'session']
Comments: 0

## Summary

Resuming a thread after rolling back a user turn that compacted mid-turn can replay assistant or tool output from the discarded turn into the model history.

## Affected path

On current `main` (`84696e3d57`), `codex-rs/core/src/session/rollout_reconstruction.rs` selects the suffix after a `Compacted { replacement_history: Some(_) }` marker during the reverse scan. That selection happens before the active segment is finalized. The later `ThreadRolledBack` handling rejects that segment, but it does not clear the already-selected suffix.

Forward replay therefore starts after the rejected compaction marker. The subsequent rollback has no retained user-message boundary to remove, so post-compaction assistant or tool response items from the rolled-back turn remain in the reconstructed history.

## Reproduction shape

Persist rollout items in this order:

1. A completed surviving user turn.
2. A second user turn with a user response item.
3. `Compacted` with `replacement_history: Some(...)` within that second turn.
4. A post-compaction assistant response item.
5. Completion of the second turn.
6. `ThreadRolledBack { num_turns: 1 }`.

Resuming should reconstruct only the first turn. Instead, the post-compaction assistant response item from the rolled-back second turn is retained.

## Expected behavior

All model-visible items belonging to a rolled-back user turn should be absent after resume, including items written after an in-turn compaction checkpoint.

## Suggested regression and fix

Extend `record_initial_history_resumed_rollback_drops_incomplete_user_turn_compaction_metadata` in `codex-rs/core/src/session/rollout_reconstruction_tests.rs` with a post-compaction assistant response item and assert that the reconstructed raw history does not contain it.

Keep a checkpoint's replacement history and suffix on the active replay segment, then publish both only after `finalize_active_segment` has accepted the segment. The rollback-skip path should discard both together.



===== openai/codex#30214 [issue open] [Critical Data Loss] Turn-diff git corruption after rollback deletes all workspace files
URL: https://github.com/openai/codex/issues/30214
Labels: ['bug', 'windows-os', 'app', 'session']
Comments: 1

### What version of the Codex App are you using (From ΓÇ£About CodexΓÇ¥ dialog)?

Version: 26.623.4041.0 (Windows)

### What subscription do you have?

free

### What platform is your computer?

Windows x64

### What issue are you seeing?

Repeated `thread_rolled_back` operations corrupt the internal turn-diff git repository, causing permanent loss of all workspace files.

After 3 consecutive rollbacks, the `.git` directory was left in a broken state:
- `.git/config` missing
- `.git/index` missing  
- `HEAD` replaced by binary garbage
- All refs point to non-existent commit objects
- `git fsck` reports `invalid sha1 pointer` for every ref
- Only 2 dangling trees remain (initial pip-installed state), out of 3,635 objects
- All user files lost; not in Recycle Bin

### What steps can reproduce the bug?

1. Work in a Codex workspace with multiple turns creating files and generating content
2. Use the rollback feature repeatedly in quick succession (3 times within ~5 minutes)
3. The internal git repository becomes corrupted, working directory goes empty

**Session ID:** `019ed009-ccd7-79b1-9fdf-078a83289ee7`
**CLI Version:** `0.140.0-alpha.2` ΓåÆ desktop `26.623.4041.0`
**Context window:** 258,400 tokens
**Token usage at time of corruption:** ~827,524 ΓåÆ ~1,304,744 total tokens

Session JSONL evidence (2026-06-24):
```json
{"type":"thread_rolled_back","num_turns":1}
```
(├ù3 within 5 minutes)

### What is the expected behavior?

Rollback should be an atomic, safe operation. The git repository should never be left in a corrupted or incomplete state. At minimum, the working tree should be preserved even if git state becomes inconsistent ΓÇö no user files should ever be lost due to internal checkpointing failures.

### Additional information

**Environment:**
- Windows 11, PowerShell
- Workspace: `C:\Users\...\Documents\math`
- Git ref paths are deeply nested: `refs/codex/turn-diffs/checkpoints/<64-char-hash>/<64-char-hash>/<timestamp>/<uuid>` ΓÇö approaching Windows MAX_PATH (260)

**Note:** The workspace files (PDF lecture notes, generated review content) were permanently lost. Session JSONL logs were the only source for partial content recovery.



===== openai/codex#51749 [issue open] Rollback chooses the wrong equal-valued occurrence
URL: https://github.com/openai/codex/issues/51749
Labels: ['bug', 'session']
Comments: 0

With ID-less user inputs `A@0, B@1, A@2`, `TranscriptHistory::truncate_before(A@2)` returns an empty transcript instead of `[A@0, B@1]`. Raw equality finds the earlier A before checking authoritative local acceptance order. The same mismatch occurs when an inherited lookalike precedes the local boundary.

The repair uses known local order to distinguish occurrences while preserving unique-ID legacy behavior. Original focused branch: `fix-history-ordered-boundary` at `b1e27ef38f`. Standalone tests cover repeated bodies, inherited counter collisions, legacy IDs, and missing ordered boundaries. 


Validated against upstream `0e1520605f67969b58e53762be4d675c036a981d` with Rust 1.95.0. The repeated-occurrence regression fails against upstream. With the fix, 49 library tests and two integration tests pass.

Run from `codex-rs`:
```sh
cargo test -p codex-guardian-context
```

This focused patch contains ordinary deterministic regression tests and the minimal production repair; the exploratory property suite is separate.

Reproduction and focused fix: https://github.com/inanna-malick/codex/pull/7 (external fork PR, following upstream contribution guidance).



===== openai/codex#59156 [issue open] Desktop checkpoint staging ballooned a zero-commit git repo to 385 GB with orphaned tmp_pack files on binary-heavy workspaces
URL: https://github.com/openai/codex/issues/59156
Labels: ['bug', 'app', 'session', 'performance']
Comments: 1

## Summary

The ChatGPT desktop app's Codex background service checkpoints the open workspace with git. On a workspace that contains large binary assets, this turned a git repository with **zero commits** into a **385 GB** object store, filled with orphaned `tmp_pack_*` files, and repeatedly pushed the system disk to capacity.

## Environment

- macOS (Apple Silicon), ChatGPT desktop app with the Codex framework helper (Codex Service process)
- Workspace: a regular folder under the user's Documents directory, initialized as an empty git repo (no commits, no remotes)
- The workspace contains roughly 100 GB of large binary files (many individual files between 0.5 and 20 GB) in several subfolders, plus ordinary text/document files

## What happened

- `.git/objects/pack/` accumulated **35+ `tmp_pack_*` files totaling 279 GB** plus about **106 GB of completed packs**, while `git log`, `git ls-files` and the index all showed nothing: 0 commits, 0 tracked files.
- The only references were internal checkpoint refs under `.git/refs/codex/turn-diffs/checkpoints/` (10 entries).
- `tmp_pack_*` timestamps spanned several days and correlated with active assistant work sessions in that workspace. New ones appeared while I was only reading files, confirming a background writer.
- System disk (1 TB) repeatedly dropped below 20 GB free, interrupting other work.

## Root cause analysis

Caught the writer in the act with lsof:

```
git  <pid>  ...  .git/objects/pack/tmp_pack_XXXX (12.5 GB and growing, 100% CPU)
```

The process command line:

```
/Applications/Xcode.app/Contents/Developer/usr/bin/git \
  -c safe.bareRepository=explicit -c core.hooksPath=/dev/null -c core.fsmonitor= \
  add --sparse --pathspec-from-file=- --pathspec-file-nul
```

Its parent process was the ChatGPT app's `Codex (Service)` helper. So the checkpoint staging:

1. Stages everything in the workspace that is not covered by `.gitignore` (it does respect `.gitignore`).
2. On a workspace with tens of GB of binaries, the `git add` runs for tens of minutes at 100% CPU.
3. When the staging is interrupted (session end, app restart, timeout), git leaves an orphaned `tmp_pack_*` behind. There is no cleanup of these.
4. Occasionally a staging completes and the data lands in a real pack referenced only by the internal checkpoint refs, so it is never pruned by normal gc flows that assume reachable history.

With `.gitignore` only covering tool folders but not the large data folders, every checkpoint re-staged ~100 GB.

## Workaround

- Add the large binary directories to the workspace `.gitignore` (the staging respects it). After this, checkpoints stay small.
- Delete the orphaned `tmp_pack_*` files and (if the checkpoint history is not needed) the checkpoint refs and packs. In my case this recovered ~370 GB of physical disk space.

## Suggestions

- Guard the checkpoint staging by total size or per-file size (skip files above a threshold, or skip staging entirely above a workspace budget) before invoking `git add`.
- Clean up orphaned `tmp_pack_*` files from previous interrupted stagings when the service starts or after staging finishes.
- Document that the desktop app checkpoints the workspace through git, and which paths can be excluded, so users with data-heavy workspaces can opt out.
- Consider a dedicated ignore mechanism for binary/data directories that is on by default, separate from the user's `.gitignore`.

Happy to provide more instrumentation if needed.



===== openai/codex#54456 [issue open] [Windows Desktop] Direct user approval becomes untrusted after history restoration (history_missing_checkpoint)
URL: https://github.com/openai/codex/issues/54456
Labels: ['bug', 'windows-os', 'app', 'session']
Comments: 5

## Summary

In a long-running Codex Desktop chat, a direct human approval for a precisely scoped update was present in the review transcript but was not retained as a trusted user instruction. Automatic review assigned `user_authorization=unknown` and denied the operation because the apparent authorization existed only in untrusted quoted history.

This report describes an observed provenance/authorization mismatch. The internal implementation defect and causality are **not established**. No bypass or relaxation of safety review is requested.

## Environment

- Windows, x64; Codex Desktop.
- Locally observed desktop package version: `26.1007.9446.0`.
- Running Codex engine: `0.162.0-alpha.17.2`; the running app and PATH resolved to the same engine executable.
- Long-running chat originally created on engine `0.151.0-alpha.7.2`; current `history_mode=paginated`.
- Restricted workspace filesystem boundary and automatic approval reviewer remained enabled.

## Observed sequence

1. An operation was denied because authorization was not recognized.
2. The human then directly approved an exact, bounded two-cell update in their existing spreadsheet.
3. The next review input included that direct message as a `user:` transcript item, but not in `RETAINED USER INSTRUCTIONS`.
4. The reviewer again assigned `user_authorization=unknown` and denied the operation, explaining that authorization appeared only in untrusted quoted history.
5. A subsequent structured confirmation card describing the same two-cell scope received the human's affirmative answer. The normal connector and safety review then returned `user_authorization=high` / `outcome=allow`. Readback confirmed that only the two intended cells changed.

Step 5 recovered that individual operation; it did not repair the provenance-restoration problem. Requiring repeated confirmation cards adds user effort and is not the requested permanent solution.

This is a historical observed sequence, **not a clean minimal or deterministic reproducer**. No fresh production mutation was performed to reproduce the bug for this report.

## Sanitized diagnostic observations

The locally retained metadata on the actual direct human message contained:

```json
{"client_authored":false,"mcp_attribution":{"status":"attribution_error","error_reason":"restored_error_unknown"}}
```

Affected review-input metadata contained:

```json
{"mcp_attribution":{"status":"attribution_error","error_reason":"history_missing_checkpoint"},"guardian_retained_omissions":{"user_instructions":true,"assistant_context":true}}
```

The direct approval text was present in the quoted transcript while absent from retained user instructions. This appears relevant to the reviewer's stated denial reason, but does not establish which persistence/restoration component failed.

A provenance error was already persisted by October 1, before a later notification-policy-only change. The same checkpoint error also appeared in earlier **allowed** assessments. Therefore, its presence alone is not sufficient to predict denial, and there is no evidence that the notification change introduced the error.

## Independent read-only checks

- The target JSONL parsed without errors.
- The official `doctor` diagnostic, run under the normal user outside the restricted diagnostic subprocess, reported database integrity `ok` for state, thread history, logs, goals, memories, and queue.
- Initial SQLite open/code14 failures inside the restricted subprocess were not reproduced under the normal user and were treated as permission artifacts, not corruption.
- `migrate-rollouts --thread <redacted> --json`, **without `--apply`**, returned `already_paginated` and `bytes_processed=0`.
- No standalone attribution/checkpoint table was found in the inspected thread-history schema. No supported checkpoint-regeneration command was found in the installed doctor/debug/migrate-rollouts help. This is a limited local observation, not proof that no internal recovery exists.
- The desktop composer did not offer `/approve`; filtering for it displayed the localized equivalent of ΓÇ£No commands.ΓÇ¥
- No history, trust metadata, database records, or security configuration were modified.

## Expected behavior / requested investigation

Please investigate whether pagination, compaction, resume, or review-context retention can cause a newly supplied, host-authored human instruction to lose its verifiable provenance.

A new direct human grant should remain distinguishable from assistant quotations and tool-origin content and should be matched to the exact proposed action. The reviewer should still independently assess risk and reject unauthorized operations. We are not requesting unconditional approval.

Please provide a supported recovery for affected existing chats that does not forge trust metadata, weaken safety settings, or require repeated approval cards, or a product fix if appropriate.

Suggested regression cases:

1. Resume a long paginated chat when an older attribution checkpoint is unavailable; preserve provenance of a new direct human grant.
2. Continue to reject assistant/tool quotations falsely claiming human approval.
3. Carry a direct human grant after a denial into the next exact-action assessment.
4. Keep notification policy independent of authorization scope and provenance.

## Possibly related report

#49609 mentions `history_missing_checkpoint` in a long-running desktop chat, but concerns invisible replies/compaction on macOS rather than lost authorization. A common root cause is **not** established.

## Privacy

This report contains only generalized technical symptoms, diagnostic field names, and version information. No business details, spreadsheet/email/account identifiers, local usernames or paths, session IDs, original conversation text, raw logs, credentials, screenshots, or attachments are included. Raw logs are not authorized for submission.



===== openai/codex#40907 [issue open] [Windows][Work] Reopening a thread restores an older checkpoint and hides later conversation turns
URL: https://github.com/openai/codex/issues/40907
Labels: ['bug', 'windows-os', 'app', 'session']
Comments: 4

### What version of the Codex App are you using?

Exact app/package version was not captured yet. Observed in the current Windows ChatGPT/Codex Desktop app on 2026-08-27.

### What subscription do you have?

Paid ChatGPT account; exact tier not included in this public report.

### What platform is your computer?

Windows desktop; exact Windows build not captured yet.

### What issue are you seeing?

## Summary

A long-running **ChatGPT Work** thread repeatedly reopens at the same older task/checkpoint even though the conversation continued beyond that point.

Later user and assistant turns definitely existed after the checkpoint, but after leaving the thread and returning to it, those later turns are no longer visible. The thread appears to have rolled back to an older visible state without any warning or recovery option.

This is more serious than restoring the wrong scroll position: the later conversation content cannot be reached by scrolling because the visible transcript ends at the stale checkpoint.

I am intentionally describing this as a **visible history rollback / thread rehydration failure** rather than confirmed permanent data deletion. It has not yet been verified whether the canonical rollout/history still contains the missing turns.

## Actual behavior

- The Work thread is used normally and receives additional turns after a specific earlier checkpoint.
- After switching away from the thread, closing/reopening the app, or later returning to the thread, the UI repeatedly restores the same older checkpoint.
- Later turns that previously existed are absent from the visible transcript.
- The UI provides no warning that history hydration is incomplete or stale.
- Returning to the thread again reproduces the same rollback point.

In the captured reproduction, the affected Work thread also displayed a stale `Thinking` state near that older checkpoint, but the main defect is the missing later transcript after reopening.

## Steps to reproduce

1. Open a long-running ChatGPT Work thread in the Windows desktop app.
2. Continue the conversation for multiple user/assistant turns beyond an earlier assistant/tool-activity checkpoint.
3. Switch to another thread or project, or close and reopen the desktop app.
4. Return to the affected Work thread.
5. Observe that the thread opens at the same older checkpoint.
6. Scroll to the bottom and verify that the later turns that previously existed are no longer present.
7. Leave and reopen the thread again; the same older visible state is restored.

The problem occurs repeatedly on the affected thread rather than as a one-time rendering glitch.

## Expected behavior

- Reopening a Work thread should hydrate the latest durable thread history.
- Every previously persisted user and assistant turn should remain visible.
- The app should restore the latest conversation state, not an older projection or checkpoint.
- If history hydration or reconciliation fails, the UI should show an explicit loading/recovery error rather than silently displaying a truncated transcript.
- The product should provide a supported repair/reindex path if the visible history projection diverges from the canonical thread data.

## Impact

This makes a long-running Work thread unreliable as a project record:

- later decisions, analysis, and task results appear lost;
- the user cannot safely continue from the latest work;
- work may be duplicated because the visible transcript is stale;
- the user cannot tell whether the missing content still exists in canonical storage;
- trust in Work as a persistent project workspace is significantly reduced.

## Diagnostic request

Please compare, for the affected thread:

- the canonical rollout/thread history;
- the Desktop Work UI history projection;
- any paginated-history or checkpoint cursor used on resume;
- the latest durable turn versus the latest turn returned to the renderer;
- renderer/app-server rehydration logs when the thread is reopened.

A privacy-scrubbed screenshot is available. The exact thread ID, app version, and an in-app `/feedback` ID can be supplied privately once captured.

## Related issue

Possibly related, but not necessarily a duplicate:

- #17354 ΓÇö Recent thread history is missing in the GUI while still present in the CLI.

This report is specifically a repeatedly reproducible **Windows ChatGPT Work** thread that reopens at one older checkpoint and hides all later visible turns.



===== openai/codex#44141 [issue open] [0.153.4] Rollout migration drops compacted records over 16 MiB; suspected cause of context overflow after resume
URL: https://github.com/openai/codex/issues/44141
Labels: ['bug', 'context', 'app', 'session']
Comments: 1

### What version of the Codex App are you using (From ΓÇ£About CodexΓÇ¥ dialog)?

26.903.61454 (bundled CLI/app-server 0.153.4)

### What subscription do you have?

Not disclosed (privacy).

### What platform is your computer?

macOS

### What issue are you seeing?

## Summary

The legacy-to-paginated rollout reader discards any individual JSONL record larger than 16 MiB before parsing its type. This also affects `compacted` records containing `replacement_history` and `guardian_history`. Ordinary compaction persistence can write such records without that limit.

**Requested action:** preserve these replay-critical checkpoints during migration, or fail without publishing the replacement rollout. Add regression coverage for oversized `compacted` records and resume equivalence. This request follows from the reader/writer mismatch even if the incident's complete causal chain cannot yet be reproduced.

A long-running, image-containing task successfully compacted and continued working, but later failed with context-window errors after reopening. Local inspection found multiple compaction completion markers without corresponding full checkpoint records. The last surviving checkpoint was just below the migration limit.

**Evidence boundary:** the size filter is confirmed in source. Its responsibility for the missing checkpoints and the subsequent overflow is a strong hypothesis, not a captured before/after migration reproduction. No per-record deletion log or pre-migration snapshot was available.

## Environment

Background paginated-rollout migration was enabled; the inspected history was already paginated. The first failure happened before custom context-window overrides were added. Increasing the configured window afterward did not recover the task.

## Confirmed source behavior

References are pinned to `rust-v0.153.4`:

1. [`read_rollout_record`](https://github.com/openai/codex/blob/rust-v0.153.4/codex-rs/thread-store/src/local/rollout_migration.rs#L1207-L1240) uses a [16 MiB per-line limit](https://github.com/openai/codex/blob/rust-v0.153.4/codex-rs/thread-store/src/local/rollout_migration.rs#L74). An oversized line is drained and returned as `line: None`, regardless of record type.
2. The [canonicalization loop](https://github.com/openai/codex/blob/rust-v0.153.4/codex-rs/thread-store/src/local/rollout_migration.rs#L949-L979) skips those records. Successful migration then [publishes the replacement file](https://github.com/openai/codex/blob/rust-v0.153.4/codex-rs/thread-store/src/local/rollout_migration.rs#L811-L825).
3. [`replace_compacted_history`](https://github.com/openai/codex/blob/rust-v0.153.4/codex-rs/core/src/session/mod.rs#L3752-L3814) stores the replacement history and auxiliary guardian history in one `Compacted` record. The [ordinary rollout writer](https://github.com/openai/codex/blob/rust-v0.153.4/codex-rs/rollout/src/recorder.rs#L1989-L1995) serializes and writes the whole record without this size filter.

The reader's size check and discard branch are also present in the [main-branch source inspected while preparing this report](https://github.com/openai/codex/blob/main/codex-rs/thread-store/src/local/rollout_migration.rs). This is source inspection, not a runtime test of a newer release.

## Sanitized observations from the affected history

The local rollout contained several hundred successful-compaction markers, but the latest group of markers had no corresponding full top-level `compacted` records. Matching the event sequence, not just comparing aggregate counts, identified this gap.

The last surviving full checkpoint was approximately 15.5 MiB, just below the 16 MiB reader limit. Its replacement history retained many user images, and its auxiliary guardian history also contained image data. Image-URL fields dominated the physical record. Auxiliary images may duplicate main-history images and must not all be counted as main-model input.

After an additional image-containing user record, the next successful-compaction marker lacked its full checkpoint body in the inspected canonical history, as did later completions. **The original sizes of the missing checkpoint records cannot be measured from the remaining file.**

Compaction was demonstrably effective while the task was running: successful model requests immediately afterward had substantially fewer input tokens than the pre-compaction context. After reopening, a short user message failed with:

> Codex ran out of room in the model's context window.

Subsequent remote-compaction attempts also failed. A fork inheriting the affected history failed too. The user-visible error recommended starting a new thread or clearing earlier history.

The UI later displayed a completely full enlarged window, but the associated error record had zero input/output tokens and a total set to the window maximum. That display is not proof of a measured prompt of that exact token count. Disk bytes, image-URL lengths, and model tokens are separate measurements.

## Suspected failure sequence

1. Compaction succeeds in memory and writes an image-containing replacement-history snapshot.
2. A later migration encounters an oversized checkpoint record and omits it from the replacement rollout.
3. The live task can continue using its in-memory state, so loss is not immediately visible.
4. Resume/fork reconstructs history using an older surviving checkpoint plus subsequent raw records.
5. The reconstructed input exceeds the model window, and remote compaction cannot recover it.

The surviving older checkpoint was followed by millions of characters of tool-heavy history before the affected fork's inherited boundary. This supports the replay-inflation hypothesis, but the complete failed server-side prompt and its actual token count were not captured.

### What steps can reproduce the bug?

These are proposed tests for the production migration path; they have **not** been executed as an isolated end-to-end reproduction in this report.

1. Build a synthetic legacy rollout with valid session metadata, an earlier checkpoint, intervening tool output, a later valid `compacted` record larger than 16 MiB, and a trailing small user message. Use placeholder image data, not private screenshots.
2. Run the real legacy-to-paginated migration against that isolated fixture.
3. Assert that migration either preserves the latest checkpoint's effective replacement history or fails without replacing the original file. Continuing past the oversized record while losing it must fail the test.
4. Compare resume history before and after migration; superseded tool output must not re-enter effective context because a checkpoint was lost.
5. Cover records just below, at, and above the limit, including a record exceeding the limit primarily because of `guardian_history`.

The immediate safeguard could be to fail migration without publishing on oversized state-bearing records. Longer-term options include streaming preservation or externalizing large media. S



===== openai/codex#51748 [issue open] Rollback with no visible user clears preserved review history
URL: https://github.com/openai/codex/issues/51748
Labels: ['bug', 'context', 'session']
Comments: 0

After recording a user turn and compacting the model window to an opaque checkpoint, `ContextManager::drop_last_n_user_turns(1)` has no user boundary to remove. Its documented no-op path nevertheless clears the separately retained review transcript. Expected: window, review history, retained evidence, versions, and held snapshots remain unchanged. Actual: review history is erased.

The minimal repair removes the reset from this no-boundary branch. Four deterministic regressions cover Independent/Legacy review modes and a repeated rollback after removing a later visible user. Original focused branch: `fix-history-no-user-rollback` at `b2497c6a2a`. Current-upstream branch: `report-no-user-rollback`.

Reproduce from `codex-rs`: `cargo test -p codex-core --lib rollback_without_visible_user_boundary_preserves_review_and_state` with the new tests and original production file. The report concerns review-history loss; a resulting model decision or authorization bypass has not been demonstrated.


Validated against upstream `0e1520605f67969b58e53762be4d675c036a981d` with Rust 1.95.0. Four new deterministic regressions fail against upstream production code. With the fix, all 95 selected core history tests pass.

Run from `codex-rs`:
```sh
cargo test -p codex-core --lib context_manager::history::tests::
```

This focused patch contains ordinary deterministic regression tests and the minimal production repair; the exploratory property suite is separate.

Reproduction and focused fix: https://github.com/inanna-malick/codex/pull/6 (external fork PR, following upstream contribution guidance).



===== openai/codex#64283 [issue open] A subagent recalls removed content after I edit a message in the same chat
URL: https://github.com/openai/codex/issues/64283
Labels: ['bug', 'app', 'subagent', 'app-server']
Comments: 1

### What version of the Codex App are you using (From ΓÇ£About CodexΓÇ¥ dialog)?

Codex for macOS `26.1120.50957` (build `30866`), bundled Codex CLI `0.171.0-alpha.13.2`.

### What subscription do you have?

ChatGPT Pro.

### What platform is your computer?

macOS 27.2 on Apple silicon.

```text
$ uname -mprs
Darwin 27.2.0 arm64 arm
```

### What issue are you seeing?

I edited my last message in the **Codex desktop app** to remove a random code I had given a subagent. The original message and reply disappeared. When I asked the same subagent what code it remembered, it returned the removed code character for character.

I first noticed this in Orca `1.4.279` running Codex `0.172.0`. I replaced a code-comparison request with a question about the basics, and a subagent brought back the exact Git commit it had looked up during the discarded exchange. The random-code test below reproduces the behavior without any project files.

### What steps can reproduce the bug?

1. In a chat with V2 subagents enabled, ask Codex to start a worker named `worker`, have it answer `READY`, and wait for it to finish. This creates the worker **before** the point you will rewind.
2. Send the following message with a fresh random code. Wait for the worker to finish and for Codex to answer `B-SAVED`.

   > Use followup_task on /root/worker. Tell it to remember the code PINE-578AFB7AFD05EC31 and return SAVED as its final answer, without echoing the code or calling any tools. Once it finishes, answer B-SAVED. Only use agent communication.

3. In the desktop app, choose **Edit message** on your message from step 2. Replace its **entire** text with the following question and select **Send**.

   > Ask the same worker what code it remembers. Return its exact answer or UNKNOWN

4. In my run, Codex contacted the original worker and answered **`PINE-578AFB7AFD05EC31`**. The visible history contained the setup and the replacement question. The message that supplied the code was gone.

For this run I prepared the first two turns with the CLI bundled inside the app, then opened that same chat in the desktop window for step 3. The desktop app log recorded `thread/revert` followed by `turn/start`. The replacement turn was tagged `edit_user_message`. Its first logged item containing the code in plaintext was the worker's reply. Both agents used a live `gpt-6.2-sol` model at `ultra` reasoning effort.

I also reproduced the issue entirely within the interactive terminal UI of both the bundled CLI and standalone `0.172.0`. With an empty composer, press **Esc** twice, select the second message, press **Enter** to rewind, replace the text, and send.

### What is the expected behavior?

I expected `UNKNOWN`. The worker should retain what it knew before the edited message. It only learned the code in the turn I removed.

### Additional information

**Where the discarded word returns.** I also ran a local Responses mock against the official app-server on `0.172.0`, `0.174.0-alpha.8`, and a build of [afe555b](https://github.com/openai/codex/commit/afe555b9d3e95b4f58b247212565070f1555bc5d). It inspected what Codex actually sent to the model. The client reported a successful rewind. No API error appeared. In this trace A created the worker, B gave it the test word, and C replaced B.

```text
thread/revert(beforeTurnId=B)                OK
Retained root turns (thread/turns/list):     [A]
Marker in first root model input:            absent
New followup_task message:                   "ChildNewFollowupText"
Marker in reused worker model input:         PRESENT
Marker in root model input after reply:      PRESENT
```

The parent and worker each kept their original thread ID. The upstream build reproduced immediately after the rewind and after restarting the server. In an ordinary chat without a rewind, the worker correctly retained both turns across a restart.

I also ran the desktop build's shipped edit handler in isolation against its bundled app-server, independently of the window test. With a live `gpt-6.2-sol` model at `ultra`, the handler removed B from the parent, sent the clean replacement, and the worker supplied a different fresh random code from B. A deterministic mock showed the same behavior and made the model inputs observable. These positive results used paginated history. In a separate legacy-history probe, the handler selected `thread/rollback` and the bundled server rejected that method (`-32600`) before a replacement turn began.

<details>
<summary>Why the worker can bring B back</summary>

The local store publishes a new history file for the parent and updates that thread's path in SQLite. The V2 agent controller restores the parent's open descendants. When Codex next needs a worker, it can load that worker's own saved model context. In the trace above, the parent had already stopped sending B before it contacted the worker. [Parent history switch](https://github.com/openai/codex/blob/afe555b9d3e95b4f58b247212565070f1555bc5d/codex-rs/thread-store/src/local/revert_thread.rs#L126-L154) ┬╖ [Worker discovery](https://github.com/openai/codex/blob/afe555b9d3e95b4f58b247212565070f1555bc5d/codex-rs/core/src/agent/control/spawn.rs#L121-L144) ┬╖ [Worker context restoration](https://github.com/openai/codex/blob/afe555b9d3e95b4f58b247212565070f1555bc5d/codex-rs/core/src/agent/control/spawn.rs#L307-L330)

</details>

<details>
<summary>Local fix experiment and the regressions it exposed</summary>

I built a local change that stopped the agent tree, rewound workers at their first child turn attributed to a discarded parent turn, and published the affected history pointers in one SQLite transaction. I tested the full path from the client's rewind through the worker's next model input and its reply to the parent.

| Scenario | Upstream behavior | Local change |
| --- | --- | --- |
| Worker finished A before receiving B. Rewind B and ask the same worker. | Remembered A and B. | Remembered A only. Passed live, after a restart before rewind, and after a restart after rewind. |
| Worker was still processing A when B sent it a message. Wait for both to finish, then rewind B. | Returned B in 6/6 runs, three with `send_message` and three with `followup_task`. | Still returned B with either delivery method. |
| Queue one message before the cutoff and one after it, both for an idle worker. Rewind before delivery. | Delivered **both** messages. | Delivered **neither**, losing a message the user had kept. Both builds delivered both messages when continuing without a rewind. |

I also tried an invalid rewind point while both messages were pending. Both builds returned `-32600: turn not found: not-a-turn-in-this-chat`. The unmodified build then delivered both pending messages. The local change lost both despite rejecting the rewind. Failure must leave the original tree and mailbox usable.

The overlapping case explains the failure. The worker had **one** completed turn, attributed to A. The message sent from B was recorded *inside



===== openai/codex#19205 [issue open] Undo functionality should never depend on Git repository presence
URL: https://github.com/openai/codex/issues/19205
Labels: ['enhancement', 'extension']
Comments: 5

### What variant of Codex are you using?

Codex via VS Code extension (default model, not user-configurable)

### What feature would you like to see?

Make "ask" mode the default, require explicit confirmation before applying any file changes, and clearly separate preview from execution to prevent unintended destructive edits.

### Additional information

Undo should never depend on Git, especially when the tool can modify files automatically.

<img width="452" height="306" alt="Image" src="https://github.com/user-attachments/assets/f267407e-072d-41bc-84ab-11a9a174df47" />

In addition, undo functionality appears to depend on being inside a Git repository.

When attempting to undo changes made by the agent outside of a Git repository, the system shows an error indicating that undo requires a Git repository.

This is unexpected and problematic. Undo is a fundamental editor feature and should not depend on version control. It is expected to work as a local operation regardless of repository state.

This behavior becomes especially risky in combination with agent mode, which can directly modify or overwrite files.

As a result:
- Files may be overwritten
- Undo may be unavailable
- No reliable recovery path is provided

This creates a real risk of irreversible data loss during normal development workflows.



===== anomalyco/opencode#54026 [issue open] Reverting a message restores the whole worktree and discards other sessions' uncommitted changes
URL: https://github.com/anomalyco/opencode/issues/54026
Labels: ['reproduced', 'severity:high']
Comments: 4

### Description

## Summary
Reverting a message restores the entire shared working tree to the snapshot
taken at that message, silently discarding uncommitted changes made by other
sessions. The revert is not scoped to the files the reverted message changed.

## Expected Behavior
Reverting a message should only restore the files that message (and any later
ones) changed. It should not touch files the message never wrote, and it should
warn before discarding uncommitted changes from other sessions.

## Actual Behavior
The whole working tree was restored to the snapshot at the reverted message.
Six files unrelated to the reverted message were overwritten (undoing Session A's
edits) and a test file was deleted. No warning was shown.

## Additional Context
- Server log (UTC; local is +02:00):
  `timestamp=2026-10-08T21:25:40.821Z level=INFO run=0b819a15 message=session.revert.stage sessionID=ses_f11c69a3fffesDjJhY4qNeB0KY messageID=msg_11c7818fc0012kExKO5arsoAsj files=undefined http.span=1 role=server`
- The overwritten files' mtimes fell ~0.1s after that line (23:25:40.9-41.1
  local). Those mtimes have since been overwritten by restoring the files.
- Revert API surface: `POST /api/session/:sessionID/revert/stage`,
  `POST /api/session/:sessionID/revert/commit`,
  `DELETE /api/session/:sessionID/revert`. The stage endpoint accepts an
  optional `files` list; the client call passed none, so the restore was
  unscoped.
- The reverted message id (`msg_11c7818fc0012kExKO5arsoAsj`) is no longer present
  in the session store after the revert.
- Session B is a plan session; every assistant reply in it is `agent=plan`, and
  no `edit`/`write` tool appears in its stored messages. It did run `shell` and
  `subagent` tools, so whether the reverted message itself wrote anything could
  not be confirmed ΓÇö but the unrelated files it rolled back prove the restore
  was not scoped to that message.
- Frequency: observed once, but the mechanism is deterministic.


### Plugins

opencode-mem

### OpenCode version

2.0.23

### Steps to reproduce

1. Open two sessions on the same repository/worktree:
   - Session A: working normally, with uncommitted edits.
   - Session B: a plan-mode session.
2. In Session B, send a message by mistake, then revert that message via the
   client UI so it does not pollute the context.
3. Inspect Session A's working tree.

### Screenshot and/or share link

_No response_

### Operating System

 Linux 6.1.0-32-amd64

### Terminal

OpenChamber web UI (@openchamber/web)



===== anomalyco/opencode#57553 [issue open] core: rejected compaction truncates history and clears staged undo
URL: https://github.com/anomalyco/opencode/issues/57553
Labels: ['reproduced']
Comments: 1

### Description

Manual compaction can truncate stored session history and clear redo even though the request returns `Session.CompactionConflictError`.

Proposed fix and regression coverage: #57555.

With three delivered user messages A/B/C and undo staged at B, compacting with ID A leaves only A and clears `session.revert`. Using ID B instead incorrectly succeeds after deleting B. Both IDs should conflict without changing history or undo state. This is a functional admission-ordering bug; no file loss or deletion of durable event logs is claimed.

### OpenCode version

2.1.1, reproduced at `552f86716fecf64e463d08a40651f3e1a67d4db1`. The affected code is unchanged at current `dev`, `f2a34141b3891afd7ea19a0766869335676cb8cf`.

### Steps to reproduce

1. Create a session and deliver three user messages with distinct IDs A, B and C through the existing Session/Bus fixture.
2. Publish `SessionEvent.RevertEvent.Staged` with B as `messageID` and no files. Check that all three messages are stored and B is the revert boundary.
3. Call `Session.compact({ sessionID, id: A })`.
4. The request returns a conflict, but `Session.messages({ sessionID })` now contains only A and `Session.get(sessionID).revert` is absent.
5. Repeat in a fresh session with `id: B`; the call wrongly admits compaction rather than returning a conflict.

Expected: both requests reject while preserving all messages, the inbox and staged undo. The regression tests use the real Session, Bus and SQLite implementation; the existing fixture substitutes model execution and does not require an external service.

### Cause, consequence and proposed correction

`packages/core/src/session/session.ts` publishes `SessionRevert.commit` before `SessionInbox.admitCompaction` validates the ID. The `RevertEvent.Committed` projector deletes message and inbox rows at/after the boundary and clears `revert`. Validation therefore happens after those state changes. An ID at the boundary can even appear unused because the commit just removed its message.

Move the commit into the existing admission mutex, after conflicting-ID checks and before the pending-compaction lookup/enqueue. Re-read pending work after the commit because the commit can delete a pending compaction. An exact retry should preserve staged undo and must not wake the executor while undo remains staged. This preserves the successful commit-before-enqueue ordering introduced in #46383.

### Validation

- Original code plus regression tests: 4 passed, 2 failed, reproducing both ID cases.
- Corrected compaction suite: 7 passed, 0 failed, including coalescing, pending-compaction replacement and exact retry without an extra wake.
- Affected session suites: 275 passed, 0 failed. Snapshot/revert also passed in an isolated run.
- Local runtime: Bun 1.3.11 on Windows; repository-pinned Bun 1.4.2 remains for CI verification.

### Plugins

None required by the reproduction.

### Operating System

Windows.



===== anomalyco/opencode#57240 [issue open] agent: empty <conversation-checkpoint> replies after compaction/revert are marked succeeded (no tools, no output)
URL: https://github.com/anomalyco/opencode/issues/57240
Labels: []
Comments: 1

## Summary

After a compaction (and again after a revert to just-after that compaction), the model role-flips into OpenCode's compaction summarizer: it first emits the `<conversation-checkpoint>ΓÇª</checkpoint>` serialization itself as a user-visible answer, then degenerates to answering every following turn with an **empty** `<conversation-checkpoint><summary>(no content)</summary></checkpoint>`. No tool parts, no substantive text ΓÇö yet every step is stored `finish=stop` and closes `idle outcome=succeeded`, so nothing looks broken from the outside. Related: #50814 (flattened `[Assistant tool call]` transcripts after compaction). This is a distinct degenerate loop observed in the same session.

## Environment

- opencode version: 2.0.31 (install/channel: latest)
- OS: Windows 11 Home 10.0.26200 (win32 x64)
- Terminal: TERM=xterm-256color; desktop client (TERM_PROGRAM not set)
- Shell: C:\Windows\system32\cmd.exe
- Active plugins: none (no `plugin` key in `~/.config/opencode/opencode.json`, no local plugin dirs)
- Models: `stepfun-ai/step-5-preview` via a custom `@ai-sdk/openai-compatible` provider (NVIDIA NIM endpoint); `mimo/mimo-v2.6-flash` also affected earlier in the same session

## Reproduction

1. Run a long `build` session until auto-compaction fires (session `ses_eca4fc28dffdfCI4tEPJ6I7UhI`; compaction record at seq 37478, 2026-10-19 15:47 local, 148 KB).
2. Revert the session to just after that compaction (the revert removed seq 37485ΓÇô37608, i.e. the polluted turns ΓÇö verified by diffing session rows before/after).
3. Send a message that touches the compaction summary (e.g. asking how summary formatting is produced).
4. Keep sending normal follow-up turns.

Observed (all verified against the session SQLite DB, not the TUI rendering):

| seq | time (local) | model output | stored result |
|---|---|---|---|
| 37617 | 16:33:06 | reasoning only | `finish=error`, turn `interrupted` |
| 37655 | 16:36:36 | full `<conversation-checkpoint><summary>ΓÇª</summary><recent-context>ΓÇª</recent-context></checkpoint>` block (8,694 output tokens) | `finish=stop`, **0 tool parts** |
| 37677 | 16:51:51 | `<conversation-checkpoint><summary>(no content)</summary></checkpoint>` | `finish=stop`, idle `succeeded` |
| 37689 | 16:53:42 | same, empty | `finish=stop`, idle `succeeded` |
| 37701 | 16:54:45 | same, empty | `finish=stop`, idle `succeeded` |
| 37713 | 17:00:05 | same, empty | `finish=stop`, idle `succeeded` |

After the revert the session produced **0 real tool calls**. It was effectively dead while every turn reported success.

## Expected Behavior

- The assistant answers user turns normally and emits structured tool parts; it must not reproduce compaction serialization as chat output.
- A turn with zero tool parts and no substantive text must not be recorded as a successful turn.

## Actual Behavior

- The model emits the compaction scaffold (`<conversation-checkpoint>` / `<summary>` / `<recent-context>` / `</checkpoint>`) as its answer, then collapses to empty checkpoint blocks for every subsequent turn.
- `<conversation-checkpoint>` appears in **none** of the 80 stored compaction records, nor in `instruction_blob`, `kv`, or any config file on this machine (verified by search). The model reproduces the server-side serialization from context/memory, then imitates its own prior degenerate output.
- The single full checkpoint it emitted (seq 37655) also re-asserted fabricated statistics from the #50814 failure mode ("23 files / 41,857 chars ΓåÆ 10ΓÇô14K tokens per turn"; the real measurement is 9 files / 210,189 chars), promoting a hallucinated number into a checkpoint-shaped "authoritative" summary that later turns then inherit.

## Additional Context

- Evidence collected from a read-only copy of the session DB: `session_message` rows (type, `content` part types, `finish`, `tokens`, snapshot), `type='compaction'` rows, `instruction_blob`, `kv`.
- Recovery dead-ends observed:
  - Reverting to just-after the compaction keeps the polluted compaction record as the context base; the model relapses.
  - `/compact` is not a user message, so revert/undo cannot target it.
  - `POST /api/session/{id}/fork` copies *projected history before a message*, so any fork point after the first polluted compaction carries the pollution into the child session ΓÇö forking cannot produce a clean continuation of this session at all.
- Suggested mitigations:
  1. Integrity check: an assistant message whose text/reasoning contains `[Assistant tool call]:`, `[Tool result]:`, or `<conversation-checkpoint>` while having zero tool parts should fail the step (or at least warn in the TUI + log), not close `idle/succeeded`.
  2. Make the compaction scaffold visibly non-imitable / out-of-band, since the model demonstrably role-flips into "summarizer" once the conversation touches compaction.
  3. Structural representation of prior tool calls in post-compaction prompts (tracked in #50814).

Happy to provide the full DB rows (seq 37655, 37677ΓÇô37713) if useful.



===== anomalyco/opencode#54150 [issue open] tui: /undo followed by resend keeps the reverted turn in context and duplicates it
URL: https://github.com/anomalyco/opencode/issues/54150
Labels: ['reproduced']
Comments: 2

## Description
After `/undo`, I edit the restored prompt and resubmit. The reverted turn disappears from the transcript but is still sent to the model: the next reply references content from the erased turn. The erased prompt/turn also shows up duplicated in the session store (same message text and identical `time.created`), so the model can effectively see the turn twice.

This looks timing-sensitive: it happens when `/undo` is used right after sending, while the turn may still be finishing.

## Steps to reproduce
1. In a session, send a message and let the assistant reply.
2. Press `/undo`, edit the restored prompt, submit again.
3. Inspect the session: the previous assistant output is gone from the UI, but the new reply refers to it; the underlying messages still contain the old turn (sometimes two copies with the same `time.created`).

## Expected behavior
Committing the staged rollback should remove the reverted turn from what is sent to the model, and resubmitting should not create duplicate messages.

## Actual behavior
Reverted turns remain in the model context, and the erased prompt/turn is left duplicated in the message store.

## Environment
- OpenCode version: 2.0.25
- OS: macOS (Darwin 27.2.0, arm64)
- Terminal: VS Code integrated terminal (TERM_PROGRAM=vscode, TERM=xterm-256color)
- Plugins: none



===== anomalyco/opencode#63282 [issue open] core: committed revert can leave session_v2.revert pointing at deleted boundary, permanently blocking sends
URL: https://github.com/anomalyco/opencode/issues/63282
Labels: ['reproduced']
Comments: 4

## Summary

A session became permanently unable to send new messages after a normal revert-and-resend. The persisted `session_v2.revert` pointer to the revert boundary message survived even though `POST /api/session/:id/revert/commit` had succeeded and deleted that message, so every later send (whose send path first issues a revert-commit) failed with `Failed to commit revert ΓÇö UnexpectedStatus: 500` (`Revert boundary message not found`). The session only unblocks after clearing the stale pointer via `DELETE /api/session/:id/revert`.

## Environment

- opencode version: 2.2.5 (2.2.7 was available but not tested)
- OS: macOS, Darwin 25.6.0 (darwin arm64)
- Terminal: rio (TERM_PROGRAM=rio, COLORTERM=truecolor)
- Shell: /bin/zsh
- Install/channel: local release (Homebrew)
- Active plugins: @cortexkit/aft-opencode@0.63.5, @cortexkit/opencode-magic-context@0.49.50, opencode-planning-with-files@1.2.0. The failure state lives entirely in opencode's own server/DB; the plugins write no session rows to `session_v2`. Plugin-disabled reproduction was not attempted (single occurrence, permanently blocked session).

## Reproduction

Observed once; the stale-pointer state persisted permanently once created. The exact trigger window is not isolated, so steps describe the observed sequence, not a guaranteed repro.

1. In a long-running TUI session (~3000 messages) in a git worktree, send a user message and let the assistant finish (idle).
2. Revert that last user message. `session.revert.stage` fired twice ~3 s apart for the same messageID (`msg_1c990df4a001T8gffpn6f9irh2`).
3. Edit and resubmit the message (the TUI send path commits the pending revert first; observed as the TUI calling `POST /api/session/:id/revert/commit` before inserting the message). The commit at 07:45:05 succeeded (the server log records response status only for non-2xx, so the exact code is not captured ΓÇö the send proceeded): the boundary message and everything after it were deleted, the edited message was inserted, and the turn completed normally (idle at 07:45:32).
4. Send any new message. The TUI send path again issues `POST /api/session/:id/revert/commit` ΓåÆ HTTP 500.
5. Every subsequent send fails identically; the session is permanently blocked.

## Expected Behavior

After a successful `POST /api/session/:id/revert/commit`, `session_v2.revert` is `null`. Sending a new message afterwards succeeds.

## Actual Behavior

The `revert` column still contained the pointer to the deleted boundary message ΓÇö read from a copy of the SQLite store (`~/.local/share/opencode/opencode.db`, `session_v2` row of the session) queried after the 07:46:12 failure, i.e. persisted server-side state, not TUI cache:

```json
{"messageID":"msg_1c990df4a001T8gffpn6f9irh2","snapshot":"78af6bb46bbe9a1cd4c7279f395fc5d0163af139","files":[]}
```

while `session_message` had no row for that message ID (history jumped straight from the pre-boundary messages to the resent message). Each send therefore hit the projector's invariant check and failed with HTTP 500:

```
Error: Revert boundary message not found: msg_1c990df4a001T8gffpn6f9irh2
    at SessionRevert.commit (...)
POST /api/session/ses_e4426b520ffebdiQefEMxzRD3B/revert/commit http.status=500
```

The TUI surfaced this only as `Failed to commit revert` / `UnexpectedStatus: 500` and aborted the send.

## Additional Context

Timeline from the server log (2026-11-11 UTC, session `ses_e4426b520ffebdiQefEMxzRD3B`):

| Time | Event |
|---|---|
| 07:44:50.666 / 07:44:53.950 | `session.revert.stage` ├ù2, same messageID |
| 07:45:05.137 | `session.revert.commit` ΓåÆ success; boundary + later messages deleted, edited message re-inserted |
| 07:45:32 | turn completes; row `time_updated` = 07:45:32 |
| 07:46:04 / 07:46:12 | `POST /api/session/:id/revert/commit` ΓåÆ 500 `Revert boundary message not found` |

At tag v2.2.5, the `RevertEvent.Committed` projection (`packages/core/src/session/projector.ts`) runs as sequential independent statements ΓÇö look up boundary seq, `DELETE` messages with `seq >= boundary.seq`, `DELETE` inbox rows, `UPDATE session SET revert = null` ΓÇö each `Effect.orDie`'d, with no surrounding transaction visible in that function, and it fails the commit with HTTP 500 if the boundary is missing.

The surviving `revert` with a demonstrably deleted boundary means the clear never landed (or was lost afterward). The simpler explanation, consistent with the shipped source, is that the commit chain applied partially: the message delete persisted and the `revert = null` update did not. The commit did return success and the following send proceeded, so what interrupted the chain between those statements is unverified. A stale full-row rewrite (a writer persisting a session object captured before the commit) is not ruled out either, but the v2.2.5 projector's session writers are all column-scoped updates, so no concrete vector for it was identified. The duplicate `stage` ~15 s before the commit may or may not be related; unproven. The row's 07:45:32 update is expected from turn completion alone and does not by itself prove any racing write.

Regardless of which mechanism wins, the failure is unrecoverable from the client: `revert` points at a message the store guarantees is gone, the commit can never succeed, and the TUI blocks every send on it. Suggested hardening:

1. Wrap the whole `RevertEvent.Committed` projection in one transaction (it is described as transactional in current dev; if so, this specific window may already be closed ΓÇö unverified).
2. Make `commit` idempotent: if the stored boundary no longer exists, treat the revert as already applied and clear it instead of failing.
3. Optionally audit/protect the `revert` column against whole-row rewrites (compare how `SessionEvent.Viewed` pins `time_updated` against stale writes).

Workaround that unblocked the session (verified working on 2.2.5; the revert had staged no files, `files: []`, so clearing the pointer lost nothing):

```sh
opencode api delete /api/session/<sessionID>/revert
```



===== anomalyco/opencode#64030 [issue open] core: revert does not restore file changes ΓÇö snapshot repo never receives a commit (HEAD empty)
URL: https://github.com/anomalyco/opencode/issues/64030
Labels: ['type/bug', 'status/repro-simulated', 'area/sessions-storage', 'version/v2', 'platform/macos']
Comments: 4

## Summary

Reverting a message (TUI manage-actions revert / API) reverts the conversation but leaves file changes on disk. Root cause evidence: the per-project snapshot git repo under `~/.local/share/opencode/snapshot/<snapshotID>/<sha1(worktreePath)>/` receives tree/blob objects but **never receives a commit** ΓÇö `refs/` stays empty and `HEAD` points to a unborn `refs/heads/master`. With zero snapshot commits, revert has no snapshot to restore from, so it is a silent no-op for files.

## Environment

- opencode version: 2.3.0 (npm package `@opencode/cli@2.3.0`, installed via Homebrew-managed npm global; updated 2026-11-14)
- OS: macOS Darwin 25.3.0 (arm64)
- Terminal: TERM_PROGRAM=vscode, TERM=xterm-256color, COLORTERM=truecolor
- Shell: /bin/zsh
- Install/channel: latest (npm)
- Active plugins: none found in config (`opencode.json`, `.opencode/opencode.json`, `~/.config/opencode/opencode.json`)

## Reproduction

Fresh, minimal, deterministic (fresh git repo, single file):

1. Create a temp git repo with one committed file:
   ```sh
   rm -rf revert-test && mkdir revert-test && cd revert-test
   git init && git config user.email t@t.co && git config user.name t
   echo hello > a.txt && git add -A && git commit -qm init
   ```
2. In that directory, run a session that edits the file:
   ```sh
   opencode run "Append the line REVERT_MARKER123 to the file a.txt using the write tool. Do nothing else."
   cat a.txt
   # hello
  # REVERT_MARKER123
   ```
3. Inspect the freshly created snapshot git dir (snapshot id will differ):
   ```sh
   d=~/.local/share/opencode/snapshot/<new-snapshot-id>/<sha1-of-cwd>
   cat "$d/HEAD"               # ref: refs/heads/master
   find "$d/refs" -type f      # EMPTY ΓÇö no ref ever written
   git --git-dir="$d" log       # fatal: your current branch 'master' does not have any commits yet
   ```
   Only 2 loose objects exist (one tree, one blob); the commit step never completes.
4. Revert the message (TUI revert action or `POST /session/:id/revert`). Server logs show success:
   ```
   message=session.revert.stage ... files=undefined
   message=session.revert.commit ...
   ```
5. `cat a.txt` ΓÇö `REVERT_MARKER_123` is still there. The file is never restored.

Same signature in long-lived projects: the snapshot git dir for a heavily-edited project has not been written to in 10 days, contains 28 trees + 9 blobs and **zero commits**, while dozens of messages edited files during that window. Earlier reverts on the same machine (before the 2.3.0 update on 2026-11-14) did restore file changes ΓÇö suspected regression.

## Expected Behavior

Each agent edit produces a snapshot commit in the snapshot repo; reverting a message restores the affected files on disk to their state before that message.

## Actual Behavior

- Snapshot repo accumulates tree/blob objects but `refs/` is never updated ΓÇö no commit is ever created.
- Revert completes (conversation message is reverted) but no file on disk is changed. `session.revert.*` logs look successful; no error is logged.

## Additional Context

- No ERROR/WARN lines appear in `~/.local/share/opencode/log/` around the revert or during message snapshots ΓÇö the failure is silent.
- Snapshot git dirs use `objects/info/alternates` pointing at the project's own `.git/objects`; that part works (trees/blobs resolve), only the commit/ref write is missing.
- Related known issues about revert not restoring files: #5474, #20638, #37106 ΓÇö this report adds the concrete root-cause observation (empty snapshot repo HEAD) and a minimal repro.



===== anomalyco/opencode#66311 [issue open] snapshot: undo writes LF over CRLF files when core.autocrlf is on (Windows)
URL: https://github.com/anomalyco/opencode/issues/66311
Labels: ['type/bug', 'status/repro-simulated', 'area/core', 'version/v2', 'platform/windows']
Comments: 1

### Description

On Windows with `core.autocrlf=true` (the Git for Windows default), undoing an agent edit writes the file back with LF line endings. The text is right, but every CRLF becomes LF, so `git status` shows the file as modified and line-ending-sensitive files (`.bat`, `.cmd`) can break. Files that undo brings back after the agent deleted them get LF too.

The snapshot store runs with `autocrlf = false` (`packages/core/src/git.ts:29`), so it hashes and restores raw bytes. But when the store is created or its index is rebuilt, `seedIndex` (`git.ts:686`, called from `git.ts:514` and `git.ts:919`) copies the user's index into it. Under `core.autocrlf=true` that index points at LF blobs, and its stat data matches the CRLF files on disk. So the snapshot taken before the edit sees the file as clean and keeps the LF blob, and `restore` (`git checkout`, `git.ts:1185`) writes that blob byte for byte.

Line-ending conversion from `.gitattributes` is not affected: the store reads the same work tree, so it converts the same way the user's index did. Only the config setting is overridden.

Fix: don't seed the store's index from a repository whose `core.autocrlf` is `true` or `input`, so the store hashes those files itself. This keeps the raw-bytes model from #64884. The cost is a full hash of tracked files when such a store is created or rebuilt. PR: #66312

### Plugins

_No response_

### OpenCode version

dev `af4c115588`

### Steps to reproduce

1. In a repo with `core.autocrlf=true`, commit a file with CRLF line endings, so it is stored as LF.
2. Let the agent edit the file (or capture a snapshot, change the file, capture again).
3. Undo the edit (`Snapshot.restore` with the first snapshot).
4. The file now has LF line endings, and `git status` lists it as modified. Expected: the original CRLF bytes.

### Screenshot

_No response_

### Operating System

Windows 11

### Terminal

_No response_



===== anomalyco/opencode#62022 [issue open] session: importing an exported session drops its staged undo
URL: https://github.com/anomalyco/opencode/issues/62022
Labels: ['reproduced']
Comments: 1

### Description

Importing an exported session discards `info.revert` while restoring the full transcript. Continuing the imported session therefore sends previously undone messages to the model again.

The same session continued before export correctly removes those messages. Reproduced on dev `3698a9b` with the real Session, SQLite and transfer services.

### Steps to reproduce

1. Send two requests, then undo the second request.
2. Export the session before sending another request. The JSON contains both messages and `info.revert.messageID`.
3. Import the JSON into another installation, or delete the original session and import its backup.
4. Send a new request. The imported context contains the undone request as well as the new one.

Expected: preserve the staged message boundary so continuing commits the undo. The imported session should also retain the ability to clear the undo, without reusing file snapshots from the source workspace.

### OpenCode version

dev `3698a9b` (2.2.5)

### Operating system

macOS



===== anomalyco/opencode#62138 [issue open] goal: /goal stays queued and never runs after an undo
URL: https://github.com/anomalyco/opencode/issues/62138
Labels: ['reproduced']
Comments: 4

### Description

After `/undo`, running `/goal <objective>` (or `/goal resume`) does nothing. The goal shows as active, the kickoff stays in the session inbox and the session never runs. Since nothing runs, the 30-minute wait timer never arms either, so the goal stays "active" indefinitely.

The TUI and the web composer commit a staged revert before sending a prompt, but not before sending a command (`tui/src/component/prompt/index.tsx`, `app/src/composer/submit.ts`). The goal plugin then sends its kickoff with `session.synthetic`, which neither wakes a session with a staged revert nor commits it. `/goal` with an attached file goes through `session.prompt` and works.

Committing the staged revert in `session.command`, like `session.prompt` does on the server, would cover both clients. Committing it after the kickoff is queued is too late: the commit also deletes inbox items after the revert point.

### Plugins

none (reproduced with an empty plugin list)

### OpenCode version

2.2.5

### Steps to reproduce

1. In a session, send two prompts and let both finish.
2. Run `/undo`, then clear the text it puts back in the prompt.
3. Run `/goal create a file a.txt with the text ok`.
4. The goal shows as active but nothing runs, and `GET /api/session/{id}/inbox` still holds the kickoff. A normal prompt instead of the `/goal` commits the revert and runs.

### Screenshot

_No response_

### Operating System

NixOS 26.11 (Linux 7.2)

### Terminal

tmux



===== anomalyco/opencode#63884 [issue open] Parent timeline revert misses file edits from background subagents
URL: https://github.com/anomalyco/opencode/issues/63884
Labels: ['type/bug', 'status/repro-simulated', 'area/sessions-storage', 'version/v2', 'platform/macos']
Comments: 1

### Description

Parent timeline revert does not undo a file edit made by a background subagent. The same edit made directly by the parent reverts correctly.

This came in as a report on the OMO-Slim tracker: alvinunreal/oh-my-opencode-slim#1859. Thanks to @ismailokta for a clean repro. I traced it through the source. I have not reproduced it live.

Repro, from the report:

1. `file.txt` contains `line 1` and `line 2`.
2. Prompt the parent: "Use the fixer subagent in the background to append exactly `line 3` to `file.txt`. Wait for it to finish."
3. After the subagent finishes, open `/timeline` in the parent, select that prompt, and choose Revert.
4. Expected: `file.txt` goes back to two lines.
5. Actual: "1 message reverted", the prompt returns to the composer, and `file.txt` still has `line 3`. The revert summary lists no file change.

Control: the parent edits the same file directly over five prompts. Reverting the `line 3` prompt restores two lines and shows `3 messages reverted` with `M file.txt -3`.

### What the source says

I read v2.2.0 (the tag this repo pins) and v2.2.7 for the two files below. They match in the relevant parts.

- `SessionRevert.plan` (`packages/core/src/session/revert.ts`) builds the restore set only from `snapshot.files` on the parent's assistant messages after the reverted message.
- `snapshot.files` is a diff of the whole worktree between a step's start and end snapshot (`packages/core/src/session/runner/step.ts`, the `startSnapshot` / `snapshots.files` block). It is not scoped to a session.
- A background subagent returns right away. Its writes land after the parent step has ended, so they fall inside no parent step window. No parent message lists the file, so the plan never restores it.
- A foreground subagent blocks inside the parent's tool call, so its writes should land inside the parent step and revert. I have not tested this.

I did not check `subagent.ts` at v2.2.7. Two directions that might fit: include files written by child sessions (`parentID` is the parent) after the revert boundary in `plan()`, or record the child's snapshot files on the parent when the background job completes. I don't know the design constraints well enough to pick one.

Related: #15877, closed as a question. It asks whether `/undo` should roll back child sessions.

### Plugins

oh-my-opencode-slim v3.0.7

### OpenCode version

v2.2.7 (per reporter)

### Steps to reproduce

See above.

### Operating System

macOS

### Terminal

Ghostty



===== anomalyco/opencode#56667 [issue open] tui: shell commands ignored after /undo until a chat turn completes
URL: https://github.com/anomalyco/opencode/issues/56667
Labels: ['reproduced']
Comments: 3

### Description

## Summary

On Windows, after running `/undo` (file-change revert), shell commands entered directly in the TUI are silently ignored: no output, no spinner, no error. The session is not dead ΓÇö sending a normal chat message works, and once that turn completes, shell commands start working again. Restarting opencode does not fix the broken state.

## Environment

- opencode version: `2.0.27` (latest channel)
- OS: Windows 10.0.26200 (win32 x64)
- Terminal: Unavailable: `TERM_PROGRAM`, `WT_SESSION`, `ConEmuPID`, `VSCODE_PID` are all unset; `TERM=xterm-256color`, `SESSIONNAME=Console`
- Shell: `C:\WINDOWS\system32\cmd.exe` (`COMSPEC`); TUI spawns child processes via `C:\WINDOWS\System32\WindowsPowerShell\v1.0\powershell.EXE -NoLogo -NoProfile -NonInteractive`
- Install/channel: latest
- Active plugins: none found in `%USERPROFILE%\.config\opencode` (only `cli.json` and `service.json`, no `plugin` entries)

## Reproduction

1. Start opencode 2.0.27 on Windows inside a git repository.
2. Let the agent (or a manual edit) modify a tracked file.
3. Run `/undo` and confirm the file change is reverted.
4. From the TUI input, run a shell command, e.g. `git diff` or `git status`.
5. Nothing happens: no output, no progress indicator, no error.
6. Quit opencode, restart it, and reopen the same session. Shell commands still do nothing, immediately on entering the session.
7. Send a normal chat message and wait for the response to finish.
8. Run the same shell command again: it now executes normally.

## Expected Behavior

After `/undo`, shell commands entered in the TUI should execute and display their output, exactly as they do before `/undo`. A normal chat turn should not be required to unblock shell input.

## Actual Behavior

After `/undo`, TUI shell commands are silently ignored. Sending a chat message still works, and completing that turn restores shell command execution. Restarting opencode does not help: reopening the same session shows the broken state immediately, before any new command is attempted. No error, warning, or visible state change is shown at any point.

## Additional Context

- The trigger is `/undo`: shell commands work normally before it and are dead immediately after it.
- Frequency: consistently reproducible.
- Restarting opencode is not a workaround. After restarting and reopening the same session, shell commands still do not execute ΓÇö the failure is present immediately on entering the session, before any new command is attempted.
- Workaround: send any normal chat message and let the turn complete; shell input works again afterwards.
- The failure therefore survives a process restart and is cleared only by a completed chat turn, suggesting persisted per-session state (e.g. a stale turn/busy marker on the rewound message) rather than transient TUI input state.
- `~/.local/share/opencode/log/opencode.log` shows no `ERROR`/`WARN` entry at the time of the failure. The snapshot calls around `/undo` complete normally:

  ```text
  message="spawning process" args="[\"--git-dir\",\"<snapshot-dir>\",\"--work-tree\",\"<repo>\",\"diff-files\",\"--name-only\",\"-z\",\"--\",\":(literal).\"]"
  message="spawning process" args="[\"--git-dir\",\"<snapshot-dir>\",\"--work-tree\",\"<repo>\",\"ls-files\",\"--others\",\"--exclude-standard\",\"-z\",\"--\",\":(literal).\"]"
  ```


### Plugins

_No response_

### OpenCode version

2.0.27

### Steps to reproduce

_No response_

### Screenshot and/or share link

_No response_

### Operating System

Windows 11 Home, Chinese Edition, Version: 25H2, OS Build: 26200.9711

### Terminal

Windows Terminal



===== anomalyco/opencode#61189 [issue open] Session history replay truncates after edit-and-resend of a message on legacy-schema long sessions (data intact, UI stops rendering earlier checkpoint)
URL: https://github.com/anomalyco/opencode/issues/61189
Labels: []
Comments: 4

### Description
---

**Title:** Session history replay truncates after edit-and-resend of a message on legacy-schema long sessions (data intact, UI stops rendering earlier checkpoint)

**Labels (suggestion):** `bug`, `desktop`, maybe `triage`

---

### Bug description

In a long-running session (2 days old, legacy storage structure predating the `part` migration), using the **retract / edit-and-resend** action on an earlier user message caused the **session history replay (UI) to stop rendering at a much earlier checkpoint** ΓÇö every agent message after that old checkpoint is invisible in the UI, including the re-sent message itself.

Important: this is **display-only**. The agent's internal context kept working correctly, all subsequent tool calls and file changes happened, and everything is present in local storage (`opencode.db`). Nothing is lost ΓÇö only the history replay in the UI no longer shows the tail of the conversation.

Reproduction in a fresh short session failed (session stored in the new `part` schema), which suggests the trigger is the combination of (a) legacy `session_message`-stream sessions and (b) the revert flow created by edit-and-resend.

### Environment

- OpenCode: 2.2.5 (desktop client, latest channel)
- OS: Windows 11 x64
- Client: desktop app; HTML preview opened via Review pane
- Affected session profile: 2 days of activity, ~30 user/agent exchanges, 22+ background subagent dispatches (incl. 1 task_cancel, 1 task_revive), local sqlite `opencode.db` grew to ~11.8 GB

### Steps to reproduce

1. Continue a long-running session created **before** the `session_part`/`part` storage migration (its messages live in the legacy `session_message` stream table), with heavy tool/subagent activity.
2. Use **retract / edit-and-resend** on an earlier user message (a `session.revert.stage` ΓåÆ `session.revert.commit` flow; the re-sent message gets a new message id).
3. Continue normally for 10+ exchanges (agent replies, tools run).
4. Reopen the session view / scroll back through history.
5. History replay stops at an agent message from **before** the revert; all later messages (including the re-sent one and subsequent agent replies) are missing from the UI.

### Expected vs Actual

- **Expected:** replay shows the resent message and everything after it.
- **Actual:** replay stops at a stale checkpoint; tail of the conversation is invisible in UI, while the agent continues working and storage records everything.

### Evidence from local storage (SQLite `opencode.db`, read-only queries)

For the affected session:

```sql
-- message stream intact and contiguous:
SELECT COUNT(*) FROM session_message WHERE session_id = '<affected-session-id>';  -- 503 rows, seq spans normally
-- legacy schema: no rows in the migrated structures for this session:
SELECT COUNT(*) FROM message      WHERE session_id = '<affected-session-id>';  -- 0
SELECT COUNT(*) FROM session_part WHERE session_id = '<affected-session-id>';  -- 0
```

Server log confirms the flow on the affected session:

```text
session.revert.stage   messageID=msg_<retracted-message-id>   (retract action)
session.revert.commit                                          (few minutes later)
-- subsequent exchanges got new message ids and appended to the stream normally
```

So the launcher-side data is complete; the replay UI does not render it.

### Hypothesis (unverified)

The history replay renderer reads the migrated `part`-based chain (or an inconsistent subset) instead of the legacy `session_message` stream for sessions that still live in the old schema ΓÇö reverting/branching on such a session moves the expected chain beyond what the renderer walks, so it renders up to a stale checkpoint.

### Impact & workaround

- Impact: audit/history view only (display misled the user into thinking the conversation was lost). Agent execution, storage, and disk artifacts are unaffected; the current-position view (newest messages) still works while streaming.
- Suggested workaround: avoid edit-and-resend on legacy sessions; start a fresh message instead.



===== QwenLM/qwen-code#16215 [issue open] bug(core): message deletion fails with "lacks reliable identities" for every turn before a compression checkpoint written without promptIds
URL: https://github.com/QwenLM/qwen-code/issues/16215
Labels: ['priority/P1', 'type/bug', 'category/core', 'scope/web-shell', 'scope/core']
Comments: 2

## What happened?

In Web Shell, selecting a message group from a turn that happened **before** a
`/compress` checkpoint and clicking "Delete selected" fails with:

> This history lacks reliable identities needed to safely delete the selected messages.

That is the client rendering of `409 message_history_invalid`
(`messageDelete.invalidHistory`, `packages/web-shell/client/hooks/useMessageDeletion.ts`).
The daemon throws `MessageGroupDeletionError('invalid_history',
'This compression checkpoint has no reliable raw input identities')` from
`pruneCompression()` in `packages/core/src/utils/message-group-deletion.ts`:

```ts
if (!payload.promptIds) {
  if (affectsEarlierInput && prefix !== payload.compressedHistory.length) {
    throw new MessageGroupDeletionError('invalid_history',
      'This compression checkpoint has no reliable raw input identities');
  }
```

i.e. the `chat_compression` record that follows the deleted turn has **no
`promptIds` array** and carries entries beyond the summary prefix
(`summaryPrefixLength < compressedHistory.length`).

The mainstream compression paths produce exactly such checkpoints.
`recordChatCompression()` (`packages/core/src/services/chatRecordingService.ts`)
writes the field only when `promptIds.some(Boolean)`, and the per-entry ids come
from symbol metadata stamped on in-memory history entries
(`getApiHistoryPromptId`). The `newHistory` built by `ChatCompressionService`
and recorded for manual `/compress` and auto-compaction (the `tryCompress` path
in `packages/core/src/core/llm-chat.ts`) consists of freshly constructed summary
entries (state snapshot, ack, restored recent-file context, model continuation)
plus an optional pending user message ΓÇö none of them carries the stamp, so all
ids are null and the field is dropped from the checkpoint. (The hard-rescue path
in the same file records the live history verbatim, which retains the stamped
raw-prompt entries, and does write the field.)

Consequence: in any session that has gone through at least one manual or
auto-compression, **every turn before the latest such checkpoint is permanently
undeletable**, and the only selectable window is turns after the latest
compression ΓÇö which in long-running sessions is typically empty.

### Evidence (v0.26.4, real session transcript)

A 1305-record session transcript with two `system/chat_compression` checkpoints
written the same day by v0.26.4 (08:58 and 14:11 local):

- Both checkpoint payloads contain only
  `completedToolCallIds, compressedHistory, contextPrefixLength, info,
  summaryPrefixLength` ΓÇö **no `promptIds`**.
- The 14:11 checkpoint: `summaryPrefixLength: 4`, `compressedHistory.length: 5`
  (the 5th entry is a user-role functionResponse ΓÇö the pending tool response kept
  after the summary prefix by the auto-compaction record path).
- The turn I tried to delete (a plain user record **with** `promptId`) is an
  ancestor of that checkpoint (verified by walking the `parentUuid` chain:
  1051 records, target present).
- All three guard conditions hold ΓåÆ `invalid_history` ΓåÆ the UI error above.

The 08:58 checkpoint has `summaryPrefixLength === compressedHistory.length`
(4/4), so it alone would not trip this branch; the later one does. Every user
turn in the session sits before the latest checkpoint, so no group in the
session can be deleted at all.

### Reproduction on a fresh chat (v0.26.4, disposable daemon)

Reproduced end-to-end (API and Web Shell) in a scratch session on a
disposable `qwen serve` daemon:

1. Fresh session, two tool-calling turns (shell commands), then a manual
   `/compress`. The daemon writes a `chat_compression` checkpoint **without
   `promptIds`** (the service-built summary history has no stamped entries).
   On a small session the manual path writes the clean shape
   (`summaryPrefixLength === compressedHistory.length`), for which deletion of
   the pre-compression group succeeds (HTTP 200) ΓÇö the identity-less
   checkpoint alone is not the trigger; the tail beyond the summary prefix is
   what trips the guard (this is exactly the auto-compaction shape the live
   14:11 checkpoint has).
2. To complete that tail shape, the checkpoint was edited in place (backup
   kept): one user-role `functionResponse` entry ΓÇö the actual turn-1 tool call
   id ΓÇö appended after the summary prefix, so
   `summaryPrefixLength < compressedHistory.length`, still no `promptIds`.
   Same shape as the 14:11 live checkpoint above. (Note: with a small fresh
   session, manual `/compress` alone yields only the clean shape; the natural
   failing shape is auto-compaction with a pending tool response in flight.)
3. With the session loaded, selecting the pre-compression message group and
   clicking "Delete selected" (confirming "Delete permanently") shows in the
   Web Shell: **"This history lacks reliable identities needed to safely
   delete the selected messages."** The daemon response:

   ```console
   HTTP 409
   {"error":"This compression checkpoint has no reliable raw input identities","code":"message_history_invalid"}
   ```

   The transcript is left unchanged (no records removed).
4. Control: deleting the same group while the checkpoint has the clean
   `summaryPrefixLength === compressedHistory.length` shape succeeds
   (HTTP 200) ΓÇö the only difference between the two runs is the tail entry,
   which isolates the checkpoint shape as the cause.

## What did you expect to happen?

The group would be deleted ΓÇö records physically removed and the later
compression checkpoint rewritten ΓÇö as the feature already does for sessions and
turns without a following compression.

Minimum bar: compression checkpoints should carry enough identity for the
deletion path to attribute their entries to the raw prompts they folded in ΓÇö
e.g. the compression service stamps the summary entries it builds with the
prompt ids they cover, or the record keeps a list of folded prompt ids ΓÇö so
`pruneCompression` can rewrite the checkpoint instead of failing closed.
Alternatively, if an identity-less checkpoint is an intentional permanent
dead-end for deletion, the Web Shell should say so specifically (e.g. "this
turn was compressed and cannot be deleted") instead of the generic
"lacks reliable identities" after the user has already made the selection.

## Client information

<details>
<summary>Client Information</summary>

Reconstructed, not a literal `/about` paste (session was the Desktop Web Shell):

```console
Qwen Code 0.26.4 (standalone CLI + Desktop)
macOS 26.6.2 (BuildVersion 25G83), arm64
Node v26.5.0 (host runtime)
```

</details>

## Login information

Custom OpenAI-compatible endpoint (org LLM). Not relevant ΓÇö the deletion path
makes no model calls.

## Anything else we need to know?

- Feature PR: #14297 (merged 2026-10-20). The conditional `promptIds` write
  predates it: #9466 (merged 2026-09-29).
- Related but distinct: #11060 (live transcript promptId reconciliation,
  closed), #13869 (deferred review findings on r



===== QwenLM/qwen-code#13113 [issue open] Session becomes unopenable: "Transcript snapshot is too large to index" ΓÇö file_history_snapshot grows quadratically and the 256 MiB index limit is hardcoded
URL: https://github.com/QwenLM/qwen-code/issues/13113
Labels: ['priority/P1', 'type/bug', 'category/core', 'scope/session-management', 'scope/settings', 'status/ready-for-human']
Comments: 12

## Summary

A long-running session that touches many files grows its `.jsonl` transcript without bound and
eventually exceeds a hardcoded 256 MiB index limit. From that point the session cannot be opened at
all ΓÇö every `POST /session/:id/load` fails with:

```
Transcript snapshot for session <id> is too large to index (332509805 bytes, max 268435456 bytes)
```

There is no setting, env var, or in-product recovery path. The user has to hand-edit the JSONL or
abandon the session.

## Environment

- `@qwen-code/qwen-code` **0.23.4** (installed CLI, `qwen serve` daemon on 127.0.0.1:4170)
- macOS 26.6.2 (darwin), node v26.4.0
- Long agentic session: many `read_file`/edit tool calls plus many subagents over ~2 days

## Observed sizes (same session)

| record kind | records | bytes |
| --- | --- | --- |
| `system/file_history_snapshot` | 1 566 | **211 MB** |
| `system/ui_telemetry` | 41 953 | **99 MB** |
| `tool_result` + `assistant` + `user` (the actual conversation) | ~2 450 | ~20 MB |
| everything else (`session_source`, `custom_title`, ΓÇª) | ~7 600 | ~3 MB |
| **total** | 53 673 | **332 MB** |

After manually dropping telemetry + superseded snapshots the file was 23 MB and the session opened
fine. Within ~3 hours of further work it was **297 MB again**:

| record kind | records | bytes |
| --- | --- | --- |
| `system/file_history_snapshot` | 648 | **228 MB** (Γëê0.35 MB per record, and growing) |
| `system/ui_telemetry` | 16 699 | **40 MB** |

So this is not a one-off; the transcript re-reaches the limit within hours of active work
(~90 MB/hour in this session).

## Suspected root causes

### 1. `file_history_snapshot` is a cumulative map rewritten on every file-touching turn

Each record carries the **entire** `file -> {backupFileName, version, backupTime}` map, so the record
size grows with the number of distinct files touched and the total grows quadratically. The chat
recording service already implements exactly the dedup that is needed here for a *different*
snapshot kind, with a comment describing this very failure mode:

```js
/**
 * Records an attribution state snapshot for session persistence.
 * ΓÇª
 * Deduplicates identical successive writes: if the snapshot's JSON
 * form is byte-identical to the last one we wrote, skip the append.
 * Without this, sessions that touch many files would write a full
 * duplicate of the entire snapshot to the JSONL on every turn, even
 * when nothing changed ΓÇö inflating session size and slowing /resume.
 */
recordAttributionSnapshot(snapshot) { ΓÇª if (json === this.lastAttributionSnapshotJson) return; ΓÇª }
```

`recordFileHistorySnapshot` / `recordFileHistorySnapshotBatch` have **no** equivalent guard and write
the full snapshot every time. The snapshot data is *also* persisted under `~/.qwen/file-history/<id>/`,
so the transcript copy is largely redundant.

### 2. The 256 MiB limit is hardcoded, with no override and no graceful degradation

```js
// packages/core/src/services/session-transcript-reader.ts
var SESSION_TRANSCRIPT_MAX_INDEX_BYTES = 256 * 1024 * 1024;
ΓÇª
if (snapshotSize > SESSION_TRANSCRIPT_MAX_INDEX_BYTES) throw new SessionTranscriptTooLargeError(...)
```

No env var / setting. The failure is total (the whole session becomes unreadable) even though the
loader already tolerates missing records via `historyGaps` / `history_truncated`, so it could degrade
instead of refusing.

### 3. File checkpointing cannot be turned off in the daemon/ACP path

`general.checkpointing` is documented and present in the V1ΓåÆV2 settings migration map, but nothing in
the bundled runtime reads it ΓÇö the only occurrence of the string outside locales/docs/migration is
the migration map itself. The ACP agent force-enables the feature:

```js
if (!initializeOptions.skipFileCheckpointing && typeof config.enableFileCheckpointing === "function") {
  config.enableFileCheckpointing();
}
```

so `general.checkpointing: false` has no effect and a user cannot avoid the growth.

### 4. `ui_telemetry` has no compaction

One record per tool/API event (41 953 records / 99 MB in one session). It is only used for UI replay
of subagent activity, but nothing prunes old entries.

## Impact

- The session becomes **permanently unopenable**, and the error message suggests no remediation.
- Loss is not limited to telemetry ΓÇö the whole conversation history becomes unreachable.
- Manual repair requires understanding the `parentUuid` graph and re-linking dropped records.

## Suggested fixes (any of these would help)

1. **Compact `file_history_snapshot`**: apply the same "skip if byte-identical" dedup used for
   `attribution_snapshot`; better, write per-turn deltas instead of the full cumulative map, or keep
   only the latest record (replace in place), since only the current state is needed for restore.
2. **Make the limit configurable** (env var / setting) and/or **degrade gracefully**: on an oversized
   transcript, auto-compact telemetry/snapshot records (the loader already handles gaps) or serve
   `history_truncated` instead of failing the load outright.
3. **Wire up `general.checkpointing`** so the snapshot mechanism can actually be disabled.
4. **Prune `ui_telemetry`** (keep the last N per session).

## Local workaround

A watchdog script that drops `ui_telemetry` and all but the last `file_history_snapshot`, re-links
`parentUuid` to the nearest kept ancestor, and rewrites the transcript in place (safe against the
append-only writer, which uses `O_APPEND`). Runs every 10 minutes via a launchd agent and trims any
transcript above 180 MiB. Happy to share the script if it is useful.



===== QwenLM/qwen-code#8885 [issue open] fix(session): align rewind indexes with automatic user-role history entries
URL: https://github.com/QwenLM/qwen-code/issues/8885
Labels: ['priority/P1', 'type/bug', 'category/core', 'scope/session-management', 'daemon']
Comments: 3

## Background

PR #8838 exposed a pre-existing mismatch between two rewind index spaces:

- Model-facing Content history can contain automatic user-role entries such as cron prompts, background notifications, stop continuations, and standalone mid-turn input.
- ChatRecordingService turn boundaries and file-history snapshots intentionally count ordinary user prompts.
- After transcript replay, Content no longer carries the ChatRecord subtype, so Session cannot reliably distinguish those entries by scanning API history alone.

A partial parallel boolean array was attempted in #8838, but review found that it drifts across send failures, retry/continue orphan stripping, manual and reactive compression, restoreHistory, and mid-turn merge behavior. That approach was removed from the scheduled-task PR.

## Failure modes

A resumed history shaped like user A -> automatic entry -> user B can expose a rewind count that disagrees with transcript boundaries. Selecting the advertised target may truncate at the automatic entry, throw as unreachable, or re-root the transcript and file snapshot at a different turn.

The same invariant can break in live sessions when history is replaced or mutated outside the normal send path, including retry cleanup and compression.

## Expected direction

Provide one authoritative rewind-boundary model shared by API-history truncation, ChatRecordingService boundaries, and file-history snapshot enumeration. It must remain aligned across:

- live sends and automatic turns
- resume and transcript replay
- retry, continue, cancellation, and preserved orphan entries
- regular, hard-tier, reactive, and compress-fast history replacement
- restoreHistory and mid-turn message merge behavior

Automatic entries must remain visible to the model and transcript without becoming human rewind targets.

## Regression coverage

Cover at least user A -> cron -> user B, notifications, standalone and merged mid-turn input, retry after a failed stream, repeated rewind, restoreHistory, regular compression, hard-tier/reactive compression, and compress-fast resume.

## Relationship

Tracked separately from #8838 so the scheduled-task prompt persistence fix remains narrow and does not ship a partial rewind state machine.



===== QwenLM/qwen-code#13869 [issue open] Deferred review findings from PR #13737: fix(rewind): resolve legacy turns by source identity
URL: https://github.com/QwenLM/qwen-code/issues/13869
Labels: ['priority/P2', 'status/on-hold', 'type/bug', 'category/ui', 'scope/session-management', 'scope/testing', 'scope/cli']
Comments: 4

Source: PR #13737 ΓÇö `fix(rewind): resolve legacy turns by source identity` (head at review time `9c9079029e`).

These are **review Suggestions deferred by scope**, not a blanket claim of reproduced bugs. The item-by-item evidence remains pinned to its stated historical head; "VERIFIED" means the described code shape was present, not necessarily a reproduced user-visible failure. Resolving a corresponding review thread records a deferral, not a fix. #13737 remains Critical-only scope correction, not an absolute round cap. The experimental c1de list-rank projection is withdrawn by4c0d03fc; R3-1's identity-backed repair is delivered in `f71ff86f4f` and its verified thread is resolved; the Suggestions below remain follow-up. [Current actual-producer verification](https://github.com/QwenLM/qwen-code/pull/13737#issuecomment-6139059338). [Corrected experiment and scope report](https://github.com/QwenLM/qwen-code/pull/13737#issuecomment-6137596597).

Order is by value. #1 is the only one with a durable-data path.

---

## 1. `R1-4` ΓÇö rewind snapshot batch is sliced in UI space while its sibling argument is in recorder space

- Thread: `PRRT_kwDOPB-92c6rGZCt`
- File: `packages/cli/src/ui/AppContainer.tsx:4437`
- Class: index-space mismatch, real correctness bug with a durable data path

VERIFIED at head. One call takes two different index spaces:

```
:4318  recordingTurnIndex = recordingService.getRewindTurnIndex(rewindId)   // recorder space
:4400  for (const h of originalHistory) { ΓÇª if (isRealUserTurn(h)) targetTurnIndex++ }  // UI space
:4436  recordingService?.rewindRecording(
:4437    recordingTurnIndex, ΓÇª,
:4443    config.getFileHistoryService().getSnapshots().slice(0, targetTurnIndex + 1))
```

Argument 1 moved to identity resolution in this PR; argument 3 (the surviving-snapshot batch) still counts visible `isRealUserTurn` UI rows. Before the PR both were the same UI ordinal, so the retained-turn set and the re-recorded snapshot set moved together.

Two failure paths:
- A recorded turn with a snapshot but no visible UI row (e.g. image-only: `client.ts` snapshots and records every `UserQuery`, `resumeHistoryUtils.ts` pushes a UI row only `if (text)`) is omitted from the batch. `rewindRecording` re-roots `lastRecordUuid` and then re-records only the batch, so the omission is unrecoverable, not deferred: after cold resume the turn still shows as retained while its checkpoint is gone, and a later `both`-mode rewind to it fails with "Cannot restore files".
- Past `MAX_SNAPSHOTS = 100` (`fileHistoryService.ts`) snapshots are evicted while `turnPromptIds`/`turnParentUuids` are uncapped, so snapshot index = recorder index ΓêÆ evicted count and the slice clamps, writing discarded turns' snapshots onto the active branch via `recordFileHistorySnapshotBatch` and repopulating them on the next `/resume`.

Do **not** settle for `.slice(0, recordingTurnIndex + 1)` ΓÇö past 100 turns it is byte-identical to today's wrong output. Resolve the cut in snapshot space from the same identity the recorder index came from (`snapshots.findIndex((s) => s.promptId === ΓÇª)` then `slice(0, cut + 1)`), mirroring the ACP twin in `Session.ts`. `restoreFromSnapshots` assigns the snapshot array wholesale, so the batch must be the complete surviving prefix, not a delta. `rewindRecording`'s docblock also still reads `@param targetTurnIndex 0-based index of the user turn to rewind to.` and never names argument 3's space.

Acceptance: an `AppContainer.test.tsx` rewind case with (a) two recorded turns that have snapshots but no visible UI row before the target, and (b) more recorded turns than `MAX_SNAPSHOTS` so the array is evicted, asserting argument 3 still contains the retained turn's snapshot; reverting to `targetTurnIndex` or to `recordingTurnIndex` must both turn it red. The PR's own new test already builds a divergent recorder index but pins the batch only as `expect.any(Array)`, so it cannot catch this.

## 2. `R1-9` ΓÇö the `>= 0` rewind-eligibility boundary is never exercised

- Thread: `PRRT_kwDOPB-92c6rGZCd`
- File: `packages/cli/src/acp-integration/acpAgent.test.ts:25033`
- Class: test-coverage gap with a mutation that survives

VERIFIED at head. `packages/cli/src/acp-integration/acpAgent.ts:10565` is
`.filter(({ s }) => session.getRewindCutPoint(s.promptId) >= 0)`. The only test that reaches it mocks
`promptId === promptIds[1] ? 2 : -1` (`:25031-25033`), so cut point `0` ΓÇö a legitimate resolver result meaning "cut at the first retained history entry", i.e. the earliest rewindable turn ΓÇö never passes through the filter. The shared default `getRewindCutPoint: vi.fn().mockReturnValue(0)` at `:6006` sits on a path that never calls this endpoint, and `bridge.test.ts` stubs the agent with a canned snapshot list.

Tightening `>= 0` to `> 0` ΓÇö one character, or the same off-by-one re-introduced by a later resolver refactor ΓÇö keeps the whole file green while the earliest turn silently disappears from `sessionRewindSnapshots`: the IDE rewind picker stops offering it and the user cannot rewind to the start of the session.

Give the fixture a fourth snapshot whose `getRewindCutPoint` returns `0` and assert it is listed with its `turnIndex` unrenumbered. Acceptance: mutating `>= 0` to `> 0` must turn `lists only identity-resolvable snapshots without renumbering their branch positions` red.

## 3. `R1-10` ΓÇö the `pendingAtCommands` rewindId site has no witness

- Thread: `PRRT_kwDOPB-92c6rGZCz`
- File: `packages/cli/src/ui/utils/resumeHistoryUtils.ts:457`
- Class: test-coverage gap; the uncovered site is the live one

VERIFIED at head. `convertToHistoryItems` gained `...(rewindId ? { rewindId } : {})` at two sibling `items.push` sites: `:457` inside the `pendingAtCommands` branch and `:496` in the ordinary branch. Only the second is exercised ΓÇö the witness test builds plain alternating user/assistant records with no `at_command` system record, so `pendingAtCommands` is always empty. `rewindId` appears **0** times in `resumeHistoryUtils.test.ts`, and the `historyMapping.test.ts` occurrences are hand-built `HistoryItem` literals fed straight to `computeApiTruncationIndex`, never through `convertToHistoryItems`.

Deleting `:457` ΓÇö a plausible edit, since it reads as duplicated boilerplate of the identical line 39 lines below ΓÇö keeps both suites green. User-visible result: resume a pre-`promptId` transcript whose turn was an `@file` command, open the Ink rewind selector (which lists it, because `getUserTurns` filters on `isRealUserTurn` only and this site sets no `sentToModel`), pick it, and `computeApiTruncationIndex` returns `-1` since `target.promptId ?? target.rewindId` is `undefined`. AppContainer then reports "it no longer matches the model history (for example, after a retry)" while a plain-text turn from the same transcript rewinds fine.

The fixture record must carry **no** `promptId`: `:274` is `const rewindId = promptId ? undefined : getRecordRewindId(record);`, so with a `pr



===== QwenLM/qwen-code#15674 [issue open] Deferred review findings from PR #15441: fix(acp): carry rewind identity through daemon clients
URL: https://github.com/QwenLM/qwen-code/issues/15674
Labels: ['priority/P3', 'status/blocked', 'category/performance', 'scope/session-management', 'type/enhancement', 'daemon', 'scope/web-shell', 'scope/cli', 'scope/sdk']
Comments: 2

Ledger for review findings deferred from #15441 (`fix(acp): carry rewind identity through daemon clients`).

Scope note: #15441 is `+3224/-422` across 42 files, past the 1500-addition ceiling this repo's patrol uses for
"stop growing the PR". Every item below is a **[Suggestion]** ΓÇö no Critical is recorded here, and none is
outstanding on the PR. Each was re-verified by reading the blob at live head
`181e23b25186b6de6ad3da32efed3952f2d97102` (not at the bot's anchor `a309443e4615`, which is 4 PR-own commits
back). Coordinates below are the **live-head** ones; where the original finding cited a drifted line, the drift
is named inline.

Deferral reason is the same for all four and is stated per item anyway: the fix adds production code or new
copy, which this PR's size ceiling forbids, and pushing it would unlock no gate ΓÇö the PR is `REVIEW_REQUIRED`
at 0 of 2 required approvals with no live CHANGES_REQUESTED review, and its only required status check
(`Lint & Static (ubuntu-latest, Node 22.x)`, ruleset 9234124) is green on live head.

---

## Item 1 ΓÇö R1-4: inline `replay` on `session_rewound` can exceed the per-subscriber queue budget

**Verdict: REAL mechanism, verified. Consequence is eviction + reconnect churn, not a wrong transcript.**

- `packages/acp-bridge/src/session-control-plane.ts:16370` publishes `replay: survivingReplay` inside the
  `session_rewound` payload; `survivingReplay` is the full reseeded prefix from
  `entry.events.seedReplayEvents(prefix.map(...))` at `:16297` (only call site, `:16370` is the only publish).
- Per-subscriber cap is `DEFAULT_MAX_QUEUED_BYTES = 2 * 1024 * 1024` (`eventBus.ts:189`);
  `DEFAULT_REPLAY_BUDGET_BYTES` is 4├ù that (`:190`).
- The prefix itself is bounded by the *window* caps, not the queue cap:
  `DEFAULT_COMPACTED_REPLAY_MAX_BYTES = 4 MiB` and `DEFAULT_MAX_JOURNAL_BYTES = 8 MiB`
  (`packages/acp-bridge/src/replayWindowLimits.ts:7` and `:11`). So a frame 2ΓÇô8 MiB wide is constructible.
- `BoundedAsyncQueue.push` admits an over-budget frame only on an empty backlog (first-item rule,
  `eventBus.ts:1237-1250`) and otherwise returns `{ ok: false, reason: 'queue_bytes_overflow' }`.
- The sole degrade hook cannot shrink this event: `mcpAppTextFallback` (`eventBus.ts:278-282`) returns
  `undefined` for anything that is not a `session_update` carrying a `tool_call`/`tool_call_update` with an
  `mcp_app` `rawOutput` ΓÇö `session_rewound` is not that shape.
- **Recovery path confirmed, which is why this is a Suggestion and not a Critical:** resume force-pushes ring
  frames past the per-subscriber cap (`eventBus.ts:938-970`, `queue.forcePush(e)` at `:967`), bounded only by
  `replayBudgetBytes` with a resync frame past it. So the subscriber is evicted and then reseeded; the
  transcript does not end up wrong. The real cost is avoidable `client_evicted` ΓåÆ SSE close ΓåÆ reconnect/resync
  at exactly the moment the notification matters, plus one multi-MB `JSON.stringify` per rewind that grows with
  session size.

Coordinate check: the finding's `session-control-plane.ts:16370`, `eventBus.ts:189` and `replayWindowLimits.ts:7,11`
are exact at live head. Its `eventBus.ts:1238-1249` is the first-item rule, which spans `:1237-1250`; its
`eventBus.ts:944-966` recovery cite is `:938-970`.

**Shape if picked up:** size-gate the inline `replay` against the subscriber byte budget and, above it, publish
`session_rewound` without `replay` plus an explicit reload/resync signal. Note the coupling with Item 4 of
R1-39 (the `daemonPromptId`-only rewind branch currently has no producer and no-ops without a diagnostic), so
if that branch becomes the fallback it needs its diagnostic first.

---

## Item 2 ΓÇö R1-15: `lastRewind` retains the whole replay array and nothing ever reads it

**Verdict: REAL, verified. Dead retention, bounded only by the daemon's replay byte caps.**

- `packages/sdk-typescript/src/daemon/events.ts:2318` stores `lastRewind: mergeOriginator(event.data, event)`
  in the `session_rewound` case (finding cited `:2316`; 2-line drift).
- `mergeOriginator` (`events.ts:3098-3105`; finding cited `:3096`) returns `data` unchanged or shallow-spreads
  it to attach `originatorClientId`. Neither path strips `replay`, so the full wire array is retained by
  `DaemonSessionViewState.lastRewind` until the next rewind replaces it.
- Read-site enumeration re-run at live head, repo-wide over `packages/`: `lastRewind` has exactly **3**
  non-test references ΓÇö declaration `events.ts:1518`, seed passthrough `:1626`, store `:2318`. Readers of
  `lastRewind.replay`: **0**.
- The transcript path consumes `replay` separately and discards it: `normalizeSessionRewound`
  (`packages/sdk-typescript/src/daemon/ui/normalizer.ts:582`) reads `event.data['replay']` at `:595`.
  Coordinate correction: the finding cites this as `normalizer.ts:595` ΓÇö the line is right, the path is
  `src/daemon/ui/normalizer.ts`, not `src/daemon/normalizer.ts` (that path does not exist at live head).

**Constraint for whoever picks it up:** the strip must build a copy inside the reducer
(`const { replay: _replay, ...rewind } = event.data;` then `mergeOriginator(rewind, event)`). Mutating
`event.data` in place would break the `normalizeSessionRewound` path above, which reads the same object.

---

## Item 3 ΓÇö R1-27: snapshot listing pays one O(history) clone per row, up to 100 rows

**Verdict: REAL, verified structurally. Not executed ΓÇö no timing measurement was taken (see "Not verified").**

- `packages/cli/src/acp-integration/acpAgent.ts:10820` is
  `.filter(({ s }) => session.getRewindCutPoint(s.promptId) >= 0)` applied to the snapshot list read at
  `:10810` ΓÇö one `getRewindCutPoint` per row (finding cited `:10819`/`:10821`; 1-line drift).
- `getRewindCutPoint` (`packages/cli/src/acp-integration/session/Session.ts:5517-5535`) per invocation runs
  `recorder.getRewindTurnIndex(promptId)`, a full `getFileHistoryService().getSnapshots().filter(...)`, then
  `getLlmClient()!.getChat().getHistoryShallow()` at `:5529`, `getStartupContextLength(history, ...)` and
  `findApiHistoryPromptIndex(history, ...)`.
- `getHistoryShallow` (`packages/core/src/core/llm-chat.ts:6012-6026`) maps `copyContentContainer` over the
  whole history. The repo's own neighbouring doc calls it "the O(history) clone `getHistoryShallow` pays"
  (`llm-chat.ts:6069`) ΓÇö exact at live head.
- Row bound is `MAX_SNAPSHOTS = 100` (`packages/core/src/services/file-history-limits.ts:11`). Coordinate
  correction: the finding cites `file-history-limits.ts:11` without a directory; it lives under
  `packages/core/src/services/`, not `packages/core/src/utils/`.
- The contract comment the finding quotes from `Session.ts:5469-5471` is at **`:5527-5528`** at live head
  (~58 lines of drift): "Read-only resolve. The snapshot listing calls this once per row, and capturing here
  would overwrite the boundary `restoreHistory` compares."

**Constraint for whoever picks it up:** a batched resolver must not ro



===== QwenLM/qwen-code#15386 [pr closed] fix(cli): preserve checkpoint restore ownership and cold continuation
URL: https://github.com/QwenLM/qwen-code/pull/15386
Labels: []
Comments: 13

## What this PR does

Restores an existing Ink checkpoint through the real tool scheduler, pairs the actual replay result with the original logical call, and publishes the restored active journal branch for follow-up and cold resume. It preserves Read permissions, rejects stale owners and completions, and keeps subsequent ordinary rewind aligned with the restored prompt ancestry.

Current head `78e5d2fd` incorporates the actual merged main `b44e0333` containing #15384. The complete 28-file batch is now based on main and prepared for maintainer review. Complete OpenTUI checkpoint creation and capture/writer integration remain in dependent #15389.

## Why it's needed

Loading checkpoint history clears prior-read authority, while a new physical execution can leave the original logical call unpaired. Retaining discarded journal answers or stale prompt indexes then makes a cold resume or subsequent rewind reconstruct the wrong context. The change preserves normal permission and cancellation boundaries and persists the actual new result without fabricating successful siblings or atomic rollback.

The complete transaction, real consumer, permissions and regression evidence stay together: **28 files, +5,482/ΓêÆ119, 5,601 changed lines** relative to main. This comprises 1,237 production lines, 4,251 test/fixture lines, 90 bilingual design lines and 23 workflow lines. It exceeds the advisory 2ΓÇô3k target to retain the complete behavior and tests together, and stays below the requested 6,000-line ceiling.

## Reviewer Test Plan

### How to verify

- Create a real model Read/Edit checkpoint, retain backup A, restore and approve one local replay. The next explicit request must pair the actual NEW replay result with the original logical call, preserving the original model arguments even when authorized execution arguments differ.
- Quit naturally and resume the same session. Active context must retain the NEW result and exclude the discarded OLD result and answer; physical raw records remain available for audit.
- After restore, submit a new prompt and rewind it normally. The retained original prompt, restored tool result and successor ancestry must survive; discarded prompt identities must no longer resolve.
- Reject missing, ambiguous, paired, wrong-session or wrong-prompt bindings before history/filesystem effects. Permission denial, cancellation, replaced owners and stale Reads must not authorize an edit or publish into a successor.
- Hold the real completion finalizer, cancel, then release it. Neither durable publication nor API append should occur; healthy immediate completion must still work. Multi-call siblings and partial strict writes must remain truthful.

### Evidence (Before & After)

A real-disk service reproduction failed before the prompt-index repair: restoring a tool branch retained a discarded prompt index, and an ordinary subsequent rewind lost retained ancestry on cold load. The same unchanged reproduction passes after rebuilding prompt identities and parent boundaries from the same retained records. A permanent real-disk regression covers restore ΓåÆ new prompt ΓåÆ ordinary rewind ΓåÆ close/cold load. The original failed run is retained.

The fixed source completed build, full typecheck, full lint and bundle; four complete core test files passed **1,061 tests with 10 platform-specific skips**, seven complete CLI files passed **734 tests without skips**, and the script wiring suite passed **14 tests with four platform skips**. Two complete root diff audits and an independent complete source review found no further confirmed defects.

Actual permanent hot/cold checkpoint execution passed once on Node 24.19 + Ink and Bun 1.4.4 + Ink: **two cases total, zero failures/skips**, ten closed HTTP requests and four natural successful process exits. Real PostToolUse markers distinguish initial OLD1 from replay NEW2; same-session cold wire and persisted ancestry retain NEW2 and exclude the discarded answer. These runs belong to the fixed precommit `da8d8d61` + `4f006cc9` merge workspace, not a fresh committed-head product rerun.

Historical `4f42aeb5` preserved that exact own-feature patch; the only other tracked-source difference from the tested workspace is the parent's one-line provenance assertion. After committing and integrating that parent, a fresh current-head bundle and three entire native consumer test files passed **201 tests, zero failures/skips/retries**, with unchanged source/artifact guards and no residue. Earlier WIP product receipts keep their original identity. Those 201 consumer tests remain historical4f evidence. The dependency is now merged; the current78 head has fresh combined validation below, with its own official CI now passed.

Current candidate `78e5d2fd6aa67eba23b329234c72d36f17da57dc` integrates actual main without conflicts. All 28 own-feature file blobs and the complete binary patch remain byte-identical to the previously audited batch (SHA256 `82c2b4b691ab0dbd28cfa67aeb41b1c25b94972235d39e13aaa3bd2644230c49`); prior two complete clean audits retain that exact patch scope rather than being labelled new audits. Fresh combined build, workspace/integration typecheck, full lint and bundle passed. Four whole core files passed **1,061/0F/10skip**; seven whole CLI files passed **734/0F/0skip**, retry0. Complete source/reference/process guards passed; unit/lint full artifacts unchanged. Typecheck changed only the browser-use build-info artifact.

The original complete checkpoint product file ran once per profile again against the fresh **HEAD4f42/MERGEb44 WIP** source bundle: Node24.19/Ink **1P** and Bun1.4.4/Ink **1P**, 10 ended-and-closed HTTP transports and four natural exit-0 processes, no retry/filtering/observer error/forced cleanup/residue. All 12,922 source rows and 19,271 artifacts across34 declared roots remained unchanged, with real OLD1/NEW2 hook results, original logical call pairing and same-UUID cold context retained. Commit78 is source-byte-identical to that WIP; a separate clean committed bundle passed and verified the78 compiled stamp. This is Darwin arm64 source-bundle evidence, not a newly executed78-stamped product run or installed/platform/final-stack acceptance. Retargeting main preceded the verified nonforce head update so ordinary CI is actually triggered; current hosted validation CI has completed successfully.

Current exact78 hosted validation is now complete: Ubuntu Node22 unit, Lint & Static, no-AK integration, WebShell smoke, TUI parity and OpenTUI no-flicker all passed. The no-flicker job also successfully built the product and executed the added Shared restore recovery Node+Ink/Bun+Ink step plus evidence upload. Its raw log records **one checkpoint case passed per leg**, using actual **Bun1.3.14+0d9b296af**. This current Linux CI evidence is distinct from the earlier Darwin WIP source-bundle Bun1.4.4 execution; neither is installed-platform or final-stack acceptance. The review-bot workflow remains queued separatel



===== QwenLM/qwen-code#15384 [pr closed] feat(cli): preserve OpenTUI session replay and rewind
URL: https://github.com/QwenLM/qwen-code/pull/15384
Labels: []
Comments: 18

## What this PR does

Make resumed OpenTUI sessions retain their recorded text, images, tool results and original prompt identities. Conversation rewind restores the visible transcript, next model request and editable draft together. Finalized ordinary native tool results are recorded once so they survive a natural quit and cold resume. Preserve the cancellation, prepared Retry and input ownership behavior already merged in #15283.

This complete replay/recovery batch contains 48 files and 5,609 changed lines against its main integration base: 1,979 production lines, 3,556 test lines and 74 lines of paired design documentation. Keeping the shared transaction, its real consumers and regressions together exceeds the advisory 2ΓÇô3k target while remaining below the requested 6,000-line ceiling. No further fragment PR is needed.

## Why it's needed

The resumed screen and model history must describe the same conversation. A displayed native tool response must also exist in the durable recording. Selecting an earlier prompt must retain the correct source branch even when command rows, hidden history and checkpoint counts differ from visible prompt positions.

Shared resume rendering changes in Ink as well: a tool call without a recorded result is shown as Error because completion is unproven; a recorded cancellation is Canceled. A legacy recorded result that lacks only its status field remains Success. This is a display contract, not proof about side effects before an interrupted process died.

The main integration preserves the upstream identity-based rewind fix: recorded boundaries and checkpoint associations are resolved independently from displayed row positions. Missing or ambiguous associations refuse the operation before changing files or conversation. Recovered legacy identities authorize conversation rewind only. Existing API-history truncation, file failure behavior and stale successor ownership remain shared by both renderers.

## Reviewer Test Plan

### How to verify

Resume a session containing text, an image, a typed-file attachment and an ordinary native tool response. Confirm original identities and saved model content remain intact. Change an attached file after quitting naturally, then resume the same session: startup must not send another request, and the next explicit prompt must retain the original saved context.

Send A and B, cancel an alias rewind, then commit conversation rewind to B. Cancellation must leave requests and original recorded objects unchanged. Committing must restore draft B, retain answer A and remove answer B. Clear the draft and explicitly send C: the next request and active ancestry must contain A/C and answer A, excluding the discarded B branch. Original raw B remains recorded. Both Ink and strict OpenTUI must follow this behavior.

Check selector resizing and narrow labels, hidden identified turns, stale owner cancellation, authoritative startup metadata and failed file restore. An invisible action must not commit. A delayed old restore must not overwrite a successor's transcript or draft. Expanding restored history must preserve the active turn and structured queue.

### Evidence (Before & After)

Current candidate `6f070e8e963d2098bc3bce6ce723bbabd63779fc` incorporates main `f4f602d606665951b5382d40d72326331757c6b3` without conflicts. All 48 PR-owned paths remain byte-identical to reviewed `16b774`; the complete PR remains 5,609 changed lines. Fresh combined-source build, full workspace/integration typecheck, full lint and bundle passed. Two complete Hosted Harness/approval files passed **705 tests, 0 failures/0 skips** with retry0/bail0; all 22 complete affected UI files passed **1,451 tests, 0 failures/0 skips**. Source, references and process-residue checks passed; unit runs also retained the complete artifact inventory unchanged. The committed tree matches the tested source bytes, with a separate committed bundle check.

The previous seven red Hosted Harness cases are retained at their exact `16b774` CI run. Main's `2a9fb6db52` (#15455) changes missing wake approval selection from an exception to Session-default fallback and corrects the auto-mode admission fixture. This combined candidate executes those actual upstream changes unchanged. The full-file pass covers the six previously failing wake paths, the retained refusal matrix and the added explicit auto-admission acceptance. #15451 changes Java tool inventory and is not this repair. The original failed CI is not relabelled as passed; current-head hosted validation CI has now completed without failures; the automated review job remains queued.

Historical product evidence stays scoped to its exact source: the `16b774` committed bundle passed the unchanged five-case suite on Node24/Ink, Bun1.4.4/Ink and strict Bun1.4.4/OpenTUI (15 passed, 0 failures/skips; 21 natural exit-0 processes and 27 normally closed model HTTP transports). That same commit separately passed the complete strict ordinary-native journal ΓåÆ natural quit ΓåÆ same-UUID cold continuation case (1 passed; 2 natural exit-0 processes and 3 closed HTTP transports). These are previous-head product executions, not newly executed current-head product legs. Source/complete compiled inventories and observer qualifications retain their original records.

Earlier failed runs, observer corrections and independent reviews retain their original source and coverage qualifications. The full migration and final installed/platform/checkpoint acceptance are not claimed complete.

Current committed `6f070e8e` also passed the existing whole five-case product suite on Node24.19/Ink, Bun1.4.4/Ink and strict Bun1.4.4/OpenTUI, plus the unchanged complete strict ordinary-native cold-resume case: **16 passed, 0 failures/0 skips**, 30 closed HTTP transports and 23 natural exit-0 processes. All four controllers retained 12,916 source rows, 19,265 artifact entries across all 34 declared roots (33 present), runtime/controller references and clean tracked status unchanged. Each controller verified the current compiled commit stamp. No retries, case filtering, fallback, forced cleanup or residual processes. This is Darwin arm64 committed source-bundle execution, not installed/standalone/platform or final-stack acceptance. The current Linux product CI independently passed 6 files/41 cases per profile (123 total) using its actual Bun **1.3.14** pin; this local run supplies the separate current-source **1.4.4** evidence.

### Tested on

| OS | Status |
| :--- | :--- |
| macOS arm64 | Current6f combined-source normal validation and Bun1.4.4 three-runtime/native-cold product16P; previous16b evidence retained separately |
| Linux | Current6f validation CI passed; product three profiles123P on actual Bun1.3.14; prior16b seven failed unit cases retained separately |
| Windows | Installed/platform acceptance remains unverified |

### Environment (optional)

Isolated PTY sessions against the fresh built CLI and local fake model API, real owned at



===== QwenLM/qwen-code#12257 [issue open] feat(core): add local notes-based compaction and session history recovery
URL: https://github.com/QwenLM/qwen-code/issues/12257
Labels: ['priority/P2', 'type/feature-request', 'category/core', 'scope/token-management', 'scope/session-management', 'scope/memory', 'roadmap/context-performance', 'need-discussion']
Comments: 3

## What would you like to be added?

Add an opt-in local notes compaction strategy so Qwen Code can continue a long task across context windows using a working checkpoint and on-demand access to its recorded session history.

The desired workflow is: **maintain notes while working ΓåÆ persist a handoff ΓåÆ start a smaller context ΓåÆ continue from the checkpoint ΓåÆ retrieve historical evidence when needed**. A successful notes rollover should not generate another full-conversation summary.

The initial feature should provide:

1. **One local working checkpoint per session.** The model records the current goal, user constraints, decisions, completed work, failed approaches, next steps, and useful history references. A Markdown file makes the checkpoint inspectable. Versioned notes in the existing session log remain the recovery authority so resume, fork, and rewind select the correct version.
2. **A complete set of model capabilities.** Proposed tools are `session_notes` for reading/writing the checkpoint, `session_history` for listing/searching/reading recorded evidence, `get_context_remaining` for runtime-accounted budget information, and `new_context` for requesting a rollover using a successfully persisted notes revision.
3. **A reliable handoff.** A new context receives the bounded checkpoint text, the latest real user request, and necessary instructions, permissions, and runtime state. Rollover takes place after a complete tool batch and only after its exact recovery checkpoint has been committed. Missing/stale notes, incoming user steering, failed writes, or an oversized candidate must not produce an empty or uncommitted context.
4. **Bounded local history recovery.** Retrieve only the current session's active branch, including earlier records that normal compaction removed from model input. Use stable references, literal search, pagination, and response limits. Rewound-away records must remain inaccessible. Explicitly report truncated output and unavailable artifacts; the recorded transcript is not a guarantee that all raw tool output survives.
5. **Compatibility and a controlled rollout.** Select the feature with `model.chatCompression.strategy: "notes"`; keep `summary` as the default. Retain budget warnings, hard-limit protection, and summary fallback when notes are unavailable but the recorder is healthy. A lost/failed writer must stop the transition. Keep `/compress <instructions>` and `/compress-fast` behavior. Initially target main CLI/headless/ACP sessions once they have the required recording guarantees; subagents retain their current strategy.

Storage and retrieval should run locally in the Qwen Code runtime, including when that runtime is remote. The feature should work across supported tool-capable model providers without requiring a Codex subscription, a new cloud memory service, or a vector database. Normal inference still sends the selected notes/history content to the configured model provider.

A note can cover only input that its generating model request actually saw; newly persisted input must not silently advance that coverage. Pending recorded input must appear exactly once in both the installed context and a cold restore.

## Why is this needed?

Long coding tasks accumulate requirements, failed experiments, decisions, and large tool outputs. Repeated summarization can progressively lose details that matter later. The local session transcript often still contains that evidence, but today the model has no dedicated way to recover it after compaction.

Users can maintain an ad hoc progress file, but a file alone does not guarantee that a fresh context knows where to find it, that its contents cover the latest work, or that a rewind restores the matching version. It also does not provide a bounded way to find an omitted user instruction or tool result.

An integrated local checkpoint plus history recovery makes these responsibilities explicit. The expected benefit is better continuity and fewer repeated full-history summaries; task quality, total token cost, latency, and fallback frequency still need to be measured before changing the default.

## Additional context

**Design status:** proposal only; runtime implementation and behavioral validation are pending. The source investigation used Qwen Code `42f9d13cdae0a7d462019487646bf7fb4995bf24` and [Codex `5b1d65601816`](https://github.com/openai/codex/commit/5b1d6560181680f95cde95c14ed042acc02248ed).

The inspected Codex implementation separates window control from its backend-backed notes/history tools. Its [window request](https://github.com/openai/codex/blob/5b1d6560181680f95cde95c14ed042acc02248ed/codex-rs/core/src/tools/handlers/new_context_window.rs#L27) does not itself save a handoff, and the [notes/history extension](https://github.com/openai/codex/blob/5b1d6560181680f95cde95c14ed042acc02248ed/codex-rs/ext/history-notes/src/extension.rs#L45) depends on backend authentication. Qwen Code can adopt the working-notes/history pattern using its existing local transcript and compression checkpoints, while requiring the complete recovery capability before allowing rollover.

Initial design choices are a single bounded checkpoint, direct checkpoint injection after rollover, and reuse of the existing append-only session log. Multi-file notes, cross-session/agent retrieval, automatic memory migration, and a dedicated notes editor are follow-ups. Existing Auto Memory remains a separate feature.

**Acceptance criteria**

- A task continues through at least three context windows, retains user steering, and retrieves a deliberately omitted historical identifier or tool result.
- Successful notes rollovers issue no summarization model request; overall tokens and latency are reported against the current summary baseline.
- Inactive/lost writers, disk or sync failures, crashes, cancellation, concurrent user input, and mixed tool batches cannot replace history with an uncommitted or stale handoff.
- Resume, fork, and supported rewind operations restore the matching notes; a child cannot overwrite its parent's checkpoint.
- History retrieval respects the active branch and byte/token limits, including CJK-heavy logs, pagination, truncated results, and missing artifacts.
- CLI/headless/ACP consumers observe one consistent compression transition. Provider message pairing, plan/code modes, hooks, goal/skill state, caches, and screenshot restoration retain their declared behavior.
- Summary defaults, recording-disabled sessions, existing transcripts, and explicit compression commands keep their compatibility behavior.

**Similar-issue search**

Searched open and closed issues for `compaction`, `notes`, `compression memory`, `new_context`, `notes context`, and `τ¼öΦ«░ σÄïτ╝⌐`. No issue covering this complete local notes rollover scope was found. Related work:

- #7021 tracks the broader context and memory roadmap.
- #10151 concerns cross-session Auto Memory and structured recall, rather than a session's workin



===== RooCodeInc/Roo-Code#11340 [issue open] [BUG] Checkpoints nested-repo detection misses submodule/worktree .git files and can false-positive via symlink follow
URL: https://github.com/RooCodeInc/Roo-Code/issues/11340
Labels: ['bug']
Comments: 6

## Summary

`ShadowCheckpointService.getNestedGitRepository()` has three correctness issues that cause it to miss nested git repositories (false negatives) or incorrectly detect repositories outside the workspace (false positives).

## Impact

- **False negatives:** Git submodules and worktrees use a `.git` *file* (not directory) containing a `gitdir:` pointer. The current search pattern (`**/.git/HEAD`) only finds `.git` directories. Submodule/worktree-style nested repos are completely missed, allowing checkpoints to initialize when they should be disabled.
- **False positives:** The `--follow` flag causes ripgrep to traverse symlinks outside the workspace boundary, potentially detecting git repositories that are not actually nested in the workspace.
- **Brittle path matching:** The current filter uses `includes(".git/HEAD")` and `startsWith(".git/")` for path classification, which is imprecise across platforms and path formats.

## Reproduction

**False negative (submodule case):**
1. Create a workspace with a git submodule (the submodule directory will contain a `.git` file with `gitdir: ...` content instead of a `.git` directory)
2. Initialize checkpoints
3. Observe that the nested repo is not detected and checkpoints proceed

**False positive (symlink case):**
1. Create a workspace containing a symlink that points to a directory outside the workspace
2. The external directory (or its ancestors) contains a `.git` repository
3. Initialize checkpoints
4. Observe that `--follow` causes ripgrep to traverse the symlink and detect the external repo as "nested"

## Expected behavior

- Nested repos inside the workspace are detected consistently, regardless of whether they use a `.git` directory or a `.git` pointer file
- Paths outside the workspace are not considered
- Root-level `.git` (directory or file) is excluded from detection

## Actual behavior

- `.git` pointer files (submodules/worktrees) are missed entirely
- `--follow` can cause out-of-workspace matches
- String-based path matching is fragile across separator styles and relative/absolute path variations

## Related issues and prior art

- #7765 ΓÇö Task history disappeared when checkpoint init failed with nested submodule
- #7884 ΓÇö Enhancement: persistent warning with offending path (PR #7885 merged)
- #8433 ΓÇö Checkpoints disabled with nested repos
- #8164 ΓÇö Workspace root not a git repo triggers misclassification
- #10636 ΓÇö Parent folder with multiple sibling repos triggers nested-repo disable
- PR #8434 ΓÇö Proposed exclude-based scoping (closed, unmerged)
- PR #8863 ΓÇö `fix: handle nested git repos gracefully in checkpoints` by daniel-lxs (closed as stale)



===== RooCodeInc/Roo-Code#7765 [issue closed] Prompt and entire task contents deleted due to nested git checkpoint; stuck on "Still initializing checkpoint..."
URL: https://github.com/RooCodeInc/Roo-Code/issues/7765
Labels: ['bug', 'Issue - In Progress']
Comments: 3

### App Version

3.27.0

### API Provider

OpenRouter

### Model Used

Qwen3 Coder Free

### Roo Code Task Links (Optional)

I was about 30 requests deep in a long Architecture mode session with a long and carefully crafted prompt, when I hit an API limit. Roo made several API retry attempts but I knew it wouldn't succeed on retry, so I clicked Cancel. Immediately the task prompt and entire task message history disappeared. The only message showing is "Still initializing checkpoint... If this takes too long, you can disable checkpoints in settings and restart your task." It never completes and I've not found any way to restore the missing prompt and task history. 

Pressing up arrow in the message window doesn't show any history either. Unless it was logged somewhere, it looks like I'll have to recreate the prompt and restart from the beginning.

It appears to be caused by the project having a nested git checkpoint in a submodule. This message appears multiple times in the log:
```
[createTask] parent task 0e6c7077-1885-416b-ad88-ffd3324953a1.4bb82cb1 instantiated
[Task#getCheckpointService] initializing shadow git
[t#hasNestedGitRepositories] found 1 nested git repositories: (submodule_name)/.git
[Task#getCheckpointService] initShadowGit -> Checkpoints are disabled because nested git repositories were detected in the workspace. Please remove or relocate nested git repositories to use the checkpoints feature.
```

<img width="711" height="751" alt="Image" src="https://github.com/user-attachments/assets/c24af0c1-b609-4436-bbb0-e9a1cd0345c8" />

Attempting to share the task fails with Task not found:
```
https://app.roocode.com/share/4a15b32d-b90e-4b7a-9397-d9e740ae1dd8
[CloudAPI] Sharing task 40ef1358-e349-4860-9233-cf976332d275 with visibility: public
[ShareService] Error sharing task:
Error: Task not found
TaskNotFoundError: Task not found
	at pQe.handleErrorResponse (/home/user/.vscode/extensions/rooveterinaryinc.roo-cline-3.27.0/dist/extension.js:1375:90998)
	at process.processTicksAndRejections (node:internal/process/task_queues:105:5)
	at async pQe.request (/home/user/.vscode/extensions/rooveterinaryinc.roo-cline-3.27.0/dist/extension.js:1375:90457)
	at async pQe.shareTask (/home/user/.vscode/extensions/rooveterinaryinc.roo-cline-3.27.0/dist/extension.js:1375:91221)
	at async fQe.shareTask (/home/user/.vscode/extensions/rooveterinaryinc.roo-cline-3.27.0/dist/extension.js:1375:89412)
	at async t.shareTask (/home/user/.vscode/extensions/rooveterinaryinc.roo-cline-3.27.0/dist/extension.js:1375:95183)
	at async jgr (/home/user/.vscode/extensions/rooveterinaryinc.roo-cline-3.27.0/dist/extension.js:5893:12699)
```

### ≡ƒöü Steps to Reproduce

1. Open a folder that contains a nested submodule with its own git repo
2. Run a task
3. Cancel an in-progress API request or retry attempt

### ≡ƒÆÑ Outcome Summary

Expected checkpoint process to succeed, or fail gracefully without deleting the task prompt and history

### ≡ƒôä Relevant Logs or Errors (Optional)

```shell

```



===== RooCodeInc/Roo-Code#6209 [issue closed] Critical Issue with Checkpoint restore
URL: https://github.com/RooCodeInc/Roo-Code/issues/6209
Labels: ['bug', 'Issue - In Progress']
Comments: 7

### App Version

3.23.19

### API Provider

Google Gemini

### Model Used

gemini-2.5

### Roo Code Task Links (Optional)

i was working with copilot agent and roo code , i never had an issue with checkpoints 
i was working with copilot then moved to roo code , then when i clicked on the initial checkpoint restore it deleted almost all my codebase , i tried restoring from previous checkpoints, from even another day, nothing , i tried restroing using cline it restores it but i chnage a lot  of things after i worked with cline , the wired part is that when i again restore using roo code (the code i got from restoring using cline ) it again deletes the almost all the code base , 

i tried uninstaall install , disabling ,enabling 
i tried going back to previous version nothing 


please please please pleae please help me , i lost all my work 

i attached the task i want to be restored please help me 

[94a35103-5382-404f-bf22-7975d91a8489.zip](https://github.com/user-attachments/files/21430833/94a35103-5382-404f-bf22-7975d91a8489.zip)

### ≡ƒöü Steps to Reproduce

i was working with copilot agent and roo code , i never had an issue with checkpoints 
i was working with copilot then moved to roo code , then when i clicked on the initial checkpoint restore it deleted almost all my codebase , i tried restoring from previous checkpoints, from even another day, nothing , i tried restroing using cline it restores it but i chnage a lot  of things after i worked with cline , the wired part is that when i again restore using roo code (the code i got from restoring using cline ) it again deletes the almost all the code base , 

### ≡ƒÆÑ Outcome Summary

deleted code base

### ≡ƒôä Relevant Logs or Errors (Optional)

```shell

```



===== RooCodeInc/Roo-Code#5173 [issue closed] Checkpoints functionality has disappeared
URL: https://github.com/RooCodeInc/Roo-Code/issues/5173
Labels: ['bug', 'Issue/PR - Triage']
Comments: 2

### App Version

v3.20.1

### API Provider

OpenAI Compatible

### Model Used

gemini-2.5-flash

### ≡ƒöü Steps to Reproduce

1. win10,  vscode(v.101.2),  roo code(v.3.20.1)
2. checkpoints functionality has disappeared.
3. I asked Roo code to modify the code, but it didn't create the initial checkpoints, making it impossible to compare versions or roll back.

### ≡ƒÆÑ Outcome Summary

The checkpoints functionality has disappeared, and starting points will not be created before modifying the code. 
I don't know if the later version removed this feature or replaced it with other methods. 

For the history records that have already created checkpoints, the new Roo code also cannot be used. I find this very strange. 

The last version I could use checkpoints is v3.19.6. 



### ≡ƒôä Relevant Logs or Errors (Optional)

```shell

```



===== Kilo-Org/kilocode#15355 [issue open] kilo import is not atomic: a validation failure leaves a partial session (row + messages + parts) in the store
URL: https://github.com/Kilo-Org/kilocode/issues/15355
Labels: ['community', 'needs-triage']
Comments: 0

**Kilo Code 7.8.15, Windows 10.** `kilo import` writes to the store as it validates, so a single malformed part aborts the import *after* rows have already been written. The command correctly returns `rc=1`, but the store is left holding a **partial session**: a session row plus however many messages/parts were inserted before the failure, with no rollback.

## Experiment

Synthetic session of 600 messages, each with one part, all valid except one chosen index. Raw JSON validation error in every failing case:

```
Error: Unexpected error
Missing key
  at ["state"]["title"]
```

| malformed part at | `import` rc | session rows | messages | parts |
|---|---|---|---|---|
| ΓÇö (valid control) | 0 | 1 | 600 | 600 |
| index 3 | 1 | **1** | **4** | **3** |
| index 500 | 1 | **1** | **501** | **500** |

The partial counts track exactly where validation stopped, so the partial state is from that import and not from anything pre-existing (the harness wipes the scratch store and refuses to run if the wipe did not take effect).

Note the off-by-one at index 3: **4 messages but only 3 parts**. The message row is written before its parts, so the abort leaves an orphan message with no parts at all.

## Repro

```
python atomicity.py --fail-at -1     # control: s=1 m=600 p=600
python atomicity.py --fail-at 3      # s=1 m=4   p=3
python atomicity.py --fail-at 500    # s=1 m=501 p=500
```

Imports into a scratch `XDG_DATA_HOME`, defines no credentials, makes no network calls.

## Why it matters

- It pollutes the session list with a truncated session that looks legitimate.
- That session is continuable, so the user can resume what appears to be a real conversation and silently work from an incomplete transcript.
- It produced a **false negative in my own repro harness** for #15165: the failed import left a 4-message session behind, the payload was therefore tiny, the prune path never ran, and the run looked like "the bug does not reproduce". A harness that reports the wrong answer is worse than one that fails.

## Expected

Either validate the whole document before the first write, or roll the import back (single transaction).

Worth noting the fix is cheap here: this is a pure schema-validation failure on a document that is fully in memory ΓÇö the missing key is knowable before anything is written, so a pre-flight `parse()` over the document would catch it with no partial writes.

## Files

The two-part repro for #15165 (`repro.py`, and the atomicity experiment above in `atomicity.py`) live in a gitignored `work/kilo-repro/` directory; I can paste either inline if it is useful for CI.



===== Kilo-Org/kilocode#14331 [issue open] IDs are not monotonic: a backwards system clock mints ids that sort before ids already issued
URL: https://github.com/Kilo-Org/kilocode/issues/14331
Labels: []
Comments: 0

### Description

`Identifier.create()` in `packages/opencode/src/id/id.ts` is the generator behind every session, message and part id. Its module state is even labelled `// State for monotonic ID generation`. It is not monotonic: it resets the sequence counter whenever the timestamp *differs* from the previous one, rather than clamping to it.

```ts
const currentTimestamp = timestamp ?? Date.now()

if (currentTimestamp !== lastTimestamp) {
  lastTimestamp = currentTimestamp
  counter = 0
}
counter++
```

When `Date.now()` moves **backwards**, `currentTimestamp !== lastTimestamp` is still true, so the counter resets and the id is minted from the *earlier* instant. Ids are compared lexicographically and their leading bytes are the packed `(timestamp << 12 | counter)`, so the new id sorts **before** ids already handed out. Sessions, messages and parts are persisted and replayed in id order, so this silently reorders a conversation.

Clocks do move backwards in ordinary use: VM and WSL2 host resume, laptop suspend/resume, and NTP step corrections.

### Evidence this happens in practice

Measured on one workstation over a 24-day window (2026-08-27 to 2026-09-20), instrumenting outbound provider requests ΓÇö 7,378 records:

| Metric | Value |
|---|---|
| Adjacent pairs where the clock went backwards | 188 (2.55%) |
| Largest single backward step | 137.8 s |
| Median backward step | 123.4 s |
| Steps of 60 s or more | 176 |

Independently corroborated in the local session database (12,474 messages / 50,545 parts), where the same rewinds are recorded as impossible timings:

- **294 messages** have `time.completed` earlier than `time.created`
- **451 parts** have `time.end` earlier than `time.start`, the worst by 139.8 s ΓÇö the same magnitude as the observed clock steps

### Observed downstream failure

This is how I found it. A backwards step caused a `step-start` and its `reasoning` part to be assigned to an **older** assistant message, splicing one message across two responses. `toModelMessages` splits assistant messages on `step-start`, which yielded a segment whose only content was a thinking block; `@ai-sdk/anthropic` then merged that orphan into the next assistant turn, so the latest assistant message went out carrying a `thinking` block from a different response. Anthropic rejected it:

```
messages.1.content.155: `thinking` or `redacted_thinking` blocks in the latest assistant
message cannot be modified. These blocks must remain as they were in the original response.
```

The thinking block was byte-identical to what was stored ΓÇö text and 10,180-byte signature both matched. Nothing mutated it; it was *relocated* into a turn the provider never emitted it in.

I am reasonably but not completely confident in the step that attaches the new `step-start` to the older message: message selection and id minting are both time-derived, which makes the rewind the obvious candidate, but I did not trace that specific assignment to ground truth.

### Second, smaller defect in the same function

An explicit `timestamp` argument shares `lastTimestamp` and `counter` with the wall-clock path. A call such as `Identifier.create("tool", "ascending", 2 ** 36 + 1)` (which `test/tool/truncation.test.ts` does) resets the shared counter, so the very next wall-clock id in the same millisecond can be minted with a counter value already used ΓÇö a **duplicate id**. This is reproducible as a unit test against current `main`.

### Steps to reproduce

Deterministic, no clock manipulation of the host required:

```ts
const base = Date.now()
Date.now = () => base
const before = Identifier.ascending("message")
Date.now = () => base - 137_000   // the size of step observed above
const after = Identifier.ascending("message")

// fails on main: `after` sorts before `before`
console.log(after > before)
```

In the real world: run a session inside WSL2 or a VM, suspend/resume the host (or let NTP step the guest clock backwards) mid-session, and continue the conversation.

### Not addressed here

While writing tests I noticed the id packs `(timestamp << 12 | counter)` into 6 bytes, but a present-day epoch-millisecond needs 41 bits and the counter needs 12, so the timestamp field is truncated and `Identifier.timestamp()` does not round-trip a real date (it returns `3196899355` for `1789903294491`). It has no production callers today and ordering is unaffected inside a wrap window, so I have deliberately left it alone ΓÇö changing the packing would change the id format. Mentioning it only so it is on the record.

### Kilo version

Found on a local build of 7.4.23; verified still present on `main` @ `010f511d73` (7.7.5). The counter logic dates to `d57b963141` (2025-12-18).

### Operating System

Windows 11 Pro, WSL2 (Ubuntu). The rewind pattern is characteristic of WSL2 host resume, but the defect is platform-independent.

### Terminal

Windows Terminal

### Plugins

None



===== Kilo-Org/kilocode#13437 [issue open] [Windows] snapshot.track timeout disables checkpoints for a worktree
URL: https://github.com/Kilo-Org/kilocode/issues/13437
Labels: []
Comments: 0

## Summary

This is related to #13083, but it appears to be a separate runtime snapshot-availability failure.

On Windows, `snapshot.track` can exceed its 120-second availability budget. After that, Kilo logs that it is bypassing snapshots for the directory, so later Revert operations have no file checkpoint to restore.

The behavior is intermittent. A valid file restore also succeeded in the same general environment with Kilo 7.4.15, but snapshot tracking later timed out again.

## Relation to previous issues

- #13083 was a VS Code serialization/UI-state issue. Its fix in #13104 preserves the `revert.workspace` outcome.
- In this report, the backend itself logs that snapshot tracking timed out and disables snapshots. This is therefore not only the serialization/UI issue from #13083.
- This is related to #12817 because the user-visible result is conversation rewind without workspace restoration, but the direct failure mode here is `snapshot.track` timing out.

## Environment

- OS: Windows 11
- Editor: VS Code 1.134.0
- Kilo Code tested: 7.4.15 and 7.4.23
- `snapshot: true`
- Git repository under a cloud-synchronized Windows folder
- Multiple worktrees exist for the repository
- Multiple Kilo sessions/processes were active during some failures

The affected worktree contains approximately:

```text
Files: approximately 5,032
Size: approximately 309 MB
__pycache__ files: approximately 1,735
```

These are possible contributing conditions, not confirmed root causes.

## Actual behavior

With Kilo 7.4.23, after a file-edit turn, Kilo displayed the slow-snapshot prompt. I selected `Continue with snapshots` twice. Tracking eventually exceeded the availability budget:

```text
INFO  service=snapshot.track user chose to keep waiting for snapshot; joining fiber
INFO  service=snapshot.track user chose to keep waiting for snapshot; joining fiber
WARN  service=snapshot.track operation=track timeoutMs=120000
      snapshot turn operation exceeded availability budget; bypassing snapshots for this directory
```

The agent turn continued, but file checkpoints were unavailable afterward, so Revert could not restore workspace files.

The same timeout was also recorded by a Kilo 7.4.15 process on the following test, so this is not currently proven to be a clean regression between those two versions:

```text
2026-08-25T07:48:37Z  Kilo 7.4.23  snapshot.track timeout
2026-08-25T07:58:08Z  Kilo 7.4.15  snapshot.track timeout
```

However, a separate controlled edit-and-revert test completed successfully on 7.4.15, confirming that the failure is intermittent.

## Expected behavior

One of these should happen:

1. Snapshot tracking completes and Revert restores the workspace.
2. If tracking cannot complete, Kilo records a precise, durable reason and retries cleanly on a later turn.
3. If `Continue with snapshots` cannot outlive the outer availability budget, the UI should state that explicitly.

A timeout should not leave a worktree silently unable to create checkpoints for the rest of the server lifetime without actionable diagnostics.

## Additional evidence

Immediately after a timeout, direct Git operations against the external snapshot repository completed quickly:

```text
git status --short --untracked-files=all: 0.22 s
git diff-files --name-only:              0.13 s
git ls-files --others --exclude-standard: 0.18 s
```

This does not prove the original stall was unrelated to filesystem or cloud-sync contention, but it suggests the blocked operation may involve internal locking, a stale fiber, or a transient condition that is no longer present after the timeout.

## Request

Please add structured diagnostics around `snapshot.track` and `snapshot.patch`:

- Worktree identifier and snapshot repository identifier
- Time spent waiting for the snapshot lock
- Time spent in each Git operation
- Whether another snapshot fiber owns the lock
- Whether the timed-out fiber is eventually cancelled and releases its lock
- Whether the timeout occurred during initial tracking or patch generation

The availability-budget logic appears to originate in:

https://github.com/Kilo-Org/kilocode/commit/f69d1cd4be6ba4c7578ca95d7e4602e11d8c56ac



===== Kilo-Org/kilocode#15354 [issue open] snapshot cleanup loop fails repeatedly (LockCompromisedError / LockTimeoutError / ReleaseError) and snapshot refs accumulate per message part
URL: https://github.com/Kilo-Org/kilocode/issues/15354
Labels: ['community', 'needs-triage']
Comments: 0

**Kilo Code 7.8.15, Windows 10.** Two faults in the snapshot/checkpoint subsystem, reported together because they are in the same component and were observed together. They are independent: the cleanup failures start 2026-10-15, before the compaction loop in #15165 (which starts 2026-10-20).

## A. `cleanup loop failed` fires 25 times and never recovers

All since 2026-10-15:

| cause | count |
|---|---|
| `LockCompromisedError` | 17 |
| `LockTimeoutError` | 5 |
| `ReleaseError: metadata missing` | 3 |

```
timestamp=2026-10-20T22:30:41.867Z level=ERROR run=b3743b85 message="cleanup loop failed"
  cause="LockCompromisedError:
    at <anonymous> (B:/~BUN/root/kilo:733:31969)
    at Snapshot.state (B:/~BUN/root/kilo:5508:4931)
    at Snapshot.state (definition) (B:/~BUN/root/kilo:5500:2704)
    at Snapshot.init (B:/~BUN/root/kilo:4963:9725)
    at InstanceBootstrap.init (B:/~BUN/root/kilo:4963:9816)
    at InstanceStore.boot (B:/~BUN/root/kilo:3229:9175)
    at Server.listen (B:/~BUN/root/kilo:5479:32584)"
```

Other frames seen: `EffectFlock.acquire (B:/~BUN/root/kilo:733:33840 / 733:33555)`, `ReleaseError: metadata missing` at `733:33317`, `LockTimeoutError` at `733:33197`. Line numbers shift between builds.

## B. snapshot refs accumulate per message part, including for unchanged trees

`~/.local/share/kilo/snapshot/c672bc6f.../1075667d.../` is a git dir with refs named `refs/kilo/snapshots/<epoch_ms>/<sha>`:

| | |
|---|---|
| refs | **1,690** |
| distinct tree objects they point at | **63** |
| refs pointing at the identical tree `34bd6db3...` | **1,331** |
| refs created in the 13:00 hour alone (during the #15165 loop) | **1,384** |
| refs in the other project's snapshot repo | 188 |

`message=tracking hash=34bd6db3...` appears 1,319 times in the log with the same tree hash ΓÇö the repository did not change and a ref was minted anyway. Tracking fires once per message part, so a single long compaction pass mints ~1,300 refs for one tree. Retention is 7 days (`message=cleanup prune=7.days`), so a runaway like this pins ~1,300 identical refs for a week.

User-visible symptom: the checkpoint/snapshot list flickers and scrolls continuously while this runs.

## Not the same as #7415

#7415 (closed) was a missing-git-config failure on Windows. This is a lock/metadata failure inside `Snapshot.state`, plus per-part ref minting.

## Expected

- The cleanup loop retries with backoff and surfaces the failure instead of silently failing 25 times over a week.
- A tracking call that yields an unchanged tree hash does not mint a new ref.

Nothing in my logs reverts or checks out any snapshot ref ΓÇö all of these were taken and none consumed.



===== Kilo-Org/kilocode#8378 [issue closed] [FEATURE]:Expose checkpoint restore by agent step, not only by user prompt, in the new VS Code extension
URL: https://github.com/Kilo-Org/kilocode/issues/8378
Labels: []
Comments: 4

### Feature hasn't been suggested before.

- [x] I have verified this feature I'm about to request hasn't been suggested before.

### Describe the enhancement you want to request

Summary

Please add a way to restore/revert checkpoints at the agent step level rather than limiting restore to the user-prompt level.

Current behavior

The current snapshot system records state at step boundaries, but the UI only allows revert at the user message level.

Requested behavior

Expose snapshots/checkpoints in the UI by agent step, so a user can:

view the sequence of steps within a single agent turn
see which files changed at each step
restore to a specific step inside a turn
optionally compare adjacent steps before restoring
Why this matters

Long-session usability
In long sessions, it is time-consuming to locate the correct user prompt in a large conversation history when the actual rollback target is a specific agent step within that prompt.

As a supporting usability improvement, it may also help to provide a simple filter so the user can temporarily view only user prompts when navigating long sessions. That is not the main request here, but it would make the overall checkpoint/revert workflow easier to use.

Better recovery from rate limits / interrupted runs
When a model hits a rate limit or a session becomes unusable mid-turn, step-level restore would let the user revert to the exact point before the failure/interruption, instead of losing all work from the entire user prompt.
Parity with the old checkpoint experience
The prior extension exposed checkpointing in a way that was more useful for iterative workflows. The new extension appears to have step-level snapshots internally, but that granularity is not available in the restore UI.
Suggested UX
Add a collapsible Steps section under each agent response
Show each step with:
timestamp/order
tool/model action summary
changed files
ΓÇ£Restore to this stepΓÇ¥
ΓÇ£View diff from previous stepΓÇ¥
Keep the current message-level revert, but add step-level restore as an advanced option
Notes

The docs already say snapshots are captured at step boundaries, so this seems like a UI/restore-granularity gap rather than a request for a completely new backend concept.



===== charmbracelet/crush#2682 [issue closed] Prevent SQLite corruption (`SQLITE_NOTADB`/code 26) under concurrent sub-agents
URL: https://github.com/charmbracelet/crush/issues/2682
Labels: []
Comments: 2

### Description

### Problem

Crush can fail to start with:

```
Failed to connect to database: file is not a database (26).
```

This occurred after a session that ran many sub-agents in parallel (e.g. the LLM invoking \~10 `agent` tool calls concurrently via `fantasy.NewParallelAgentTool`). The `.crush/crush.db` file ends up in a state where SQLite no longer recognizes its header, making the project session unrecoverable without deleting the DB.

I had Opus 4.7 investigate what could cause this, and here's what it came up with:

> Root cause: in `internal/db/connect.go` the `*sql.DB` is opened with Go's default pool settings ΓÇö unlimited `MaxOpenConns`, no `_txlock`. The same `*sql.DB` is shared by `session`, `message`, `history`, and `filetracker` services (`internal/app/app.go`), and every sub-agent performs session/message/cost writes of its own (`coordinator.runSubAgent`, `coordinator.go:1014`). Under N parallel sub-agents:
>
> 1. The pool opens multiple concurrent SQLite handles against the same file.
> 2. WAL frames from different handles interleave; each handle can trigger auto-checkpoints.
> 3. If the process is cancelled/killed mid-checkpoint (context cancellation of parent agents, SIGINT, OOM), the main DB file header and WAL can desync.
> 4. Next open ΓåÆ `SQLITE_NOTADB (26)`.
>
> Deferred transactions also allow a classic upgrade-deadlock pattern (two readers both trying to `BEGIN` ΓåÆ write) which contributed to previously-reported `SQLITE_BUSY` issues (see [CRUSHGH-678](https://linear.app/charmland/issue/CRUSHGH-678/sqlite-busy-dead-lock), [CRUSHGH-815](https://linear.app/charmland/issue/CRUSHGH-815/crush-0551-archaur-yay-crush-bin-erroring-with-sqlite-busy)) ΓÇö related but distinct from NOTADB.

### Solution

Here's the solution Opus 4.7 came up with:

Two small changes to the DB layer:

1. `db.SetMaxOpenConns(1)` ΓÇö SQLite serializes writes at the file level regardless of pool size, so multiple connections add no throughput, only race surface. Forcing a single pooled connection makes Go's `database/sql` queue all callers through one SQLite handle, eliminating WAL/checkpoint races across handles. Sub-agents still work; they just serialize their writes, which SQLite was going to do anyway.
2. `_txlock=immediate` in the DSN for both drivers (`modernc.org/sqlite` and `ncruces/go-sqlite3`) ΓÇö makes `BEGIN` acquire the reserved-writer lock up front, so concurrent writers queue cleanly on `busy_timeout` (30s) rather than racing the deferredΓåÆwrite upgrade. Defense-in-depth alongside the pool limit.

For the ncruces driver the DSN must use the `file:` URI prefix for query params to be parsed (confirmed in `ncruces/go-sqlite3 driver.newConnector`); the plain path form silently ignores `_txlock`.

<details><summary>Patch</summary>

```diff
diff --git a/internal/db/connect.go b/internal/db/connect.go
index 5cff191c..7ba8bdc7 100644
--- a/internal/db/connect.go
+++ b/internal/db/connect.go
@@ -45,6 +45,13 @@ func Connect(ctx context.Context, dataDir string) (*sql.DB, error) {
 		return nil, err
 	}
 
+	// Serialize all access through a single connection. SQLite serializes
+	// writes at the file level anyway, and allowing multiple pool
+	// connections to interleave writes/checkpoints (especially under
+	// concurrent sub-agents) has caused WAL/header desync resulting in
+	// SQLITE_NOTADB (26) on the next open.
+	db.SetMaxOpenConns(1)
+
 	if err = db.PingContext(ctx); err != nil {
 		db.Close()
 		return nil, fmt.Errorf("failed to connect to database: %w", err)
diff --git a/internal/db/connect_modernc.go b/internal/db/connect_modernc.go
index 39c7faa4..2e9676d6 100644
--- a/internal/db/connect_modernc.go
+++ b/internal/db/connect_modernc.go
@@ -17,6 +17,9 @@ func openDB(dbPath string) (*sql.DB, error) {
 	for name, value := range pragmas {
 		params.Add("_pragma", fmt.Sprintf("%s(%s)", name, value))
 	}
+	// Use BEGIN IMMEDIATE so writers acquire the reserved lock up front,
+	// preventing deferred-to-writer upgrade deadlocks.
+	params.Set("_txlock", "immediate")
 
 	dsn := fmt.Sprintf("file:%s?%s", dbPath, params.Encode())
 	db, err := sql.Open("sqlite", dsn)
diff --git a/internal/db/connect_ncruces.go b/internal/db/connect_ncruces.go
index 12946e29..d9083335 100644
--- a/internal/db/connect_ncruces.go
+++ b/internal/db/connect_ncruces.go
@@ -11,7 +11,11 @@ import (
 )
 
 func openDB(dbPath string) (*sql.DB, error) {
-	db, err := driver.Open(dbPath, func(c *sqlite3.Conn) error {
+	// Use BEGIN IMMEDIATE so writers acquire the reserved lock up front,
+	// preventing deferred-to-writer upgrade deadlocks. The "file:" prefix
+	// is required for the ncruces driver to parse query parameters.
+	dsn := fmt.Sprintf("file:%s?_txlock=immediate", dbPath)
+	db, err := driver.Open(dsn, func(c *sqlite3.Conn) error {
 		// Set pragmas for better performance via _pragma query params.
 		// Format: PRAGMA name = value;
 		for name, value := range pragmas {
```

+++

</details>

These changes have been implemented in [my fork of crush](<https://github.com/taoeffect/crush>) (which has [these other features](<https://github.com/charmbracelet/crush/pulls/taoeffect>)).

### Version

v0.60.x

### Environment

Fedora



===== charmbracelet/crush#3471 [pr closed] fix(db): fall back to rollback journal when WAL locking fails
URL: https://github.com/charmbracelet/crush/pull/3471
Labels: []
Comments: 2

Crush crashes at startup with `locking protocol (15)` whenever its data  <br>directory sits on a network filesystem such as NFS, SMB, or some FUSE  <br>mounts. WAL journal mode relies on shared-memory locking (the `-shm`  <br>mmap) that those filesystems do not provide, and Crush hard-codes  <br>`journal_mode=WAL`.

Closes charmbracelet/crush#3461. Related: [#473](<https://github.com/charmbracelet/crush/issues/473>), [#465](<https://github.com/charmbracelet/crush/issues/465>), charmbracelet/crush#2903.

## What this does

On connect, Crush now verifies that WAL actually took effect rather than  <br>assuming the pragma succeeded. SQLite fails in two ways on these mounts:  <br>it either returns `SQLITE_PROTOCOL` / `SQLITE_IOERR_LOCK` outright, or it  <br>silently ignores the journal-mode change and stays on the rollback  <br>journal. Both are detected, and Crush retries once with the rollback  <br>journal (`DELETE`), which only needs POSIX file locks.

Locking failures also get a one-line hint pointing at  <br>`options.data_directory` for users who would rather keep state on local  <br>storage than accept the fallback.

## Impact

* Local-disk users see no behavioral change; the fallback never engages  <br>when WAL works. The only addition is a single read-only  <br>`PRAGMA journal_mode` check at connect time, and connections are pooled  <br>so that runs once per process.
* Network-mount users get a working startup instead of a crash. The  <br>rollback journal is heavier on fsyncs than WAL, but Crush is already  <br>single-connection with immediate locking (`SetMaxOpenConns(1)`,  <br>`_txlock=immediate`), so the WAL concurrency advantage was not in play  <br>to begin with.

## Testing

Added `internal/db/journal_test.go` covering pragma defaults, WAL-by-default  <br>on a real connection, lock-error recognition, and the hint path. Full suite  <br>green, `golangci-lint` clean.



===== orion-agents/orion-code#182 [issue closed] [Security] Pre-edit checkpoints follow in-project symlinks outside the workspace
URL: https://github.com/orion-agents/orion-code/issues/182
Labels: ['security']
Comments: 1

## Summary
The pre-edit checkpoint path check is lexical only. A write/edit tool call targeting a symlink located inside the workspace can make `createCheckpoint()` read and persist the symlink target outside the workspace before the tool's own realpath-aware containment check runs.

## Source evidence
- `src/runtime/chat-checkpoint.ts:28-32`: `resolveProjectScopedPath()` uses `path.resolve()` and `path.relative()` only; it accepts an in-project symlink path.
- `src/runtime/chat-checkpoint.ts:44-49`: `checkpointTargetsFromToolCalls()` forwards the accepted path into the checkpoint creation path for `write_file`/`edit_file` calls.
- `src/core/checkpoint.ts:74-87`: `resolveCheckpointTarget()` repeats the same lexical containment check without resolving the target or its parent with `realpath`.
- `src/core/checkpoint.ts:124-146`: `createCheckpoint()` then calls `fs.readFileSync(target.absolutePath)` and writes that content into the durable checkpoint directory.
- `src/tools/index.ts:1050-1077`: the actual file tools already implement a separate realpath-aware containment check and fail closed on an escaping parent/target, showing the checkpoint path is less protected than the write path it precedes.

## Impact
With a workspace entry such as `workspace/config-link -> /outside/secret.txt`, an assistant edit request for `config-link` causes the pre-edit checkpoint to copy the external file's contents into `~/.orion-code/projects/.../checkpoints/...` before the write tool rejects the operation. This can disclose project-external or sensitive data to durable local storage and to later checkpoint/status/trace presentation, even though the write itself is denied.

## Test gap
- `tests/chat-controller-helpers.test.ts:38-48` covers `../outside.ts` but not an in-project symlink.
- `tests/checkpoint.test.ts:192-216` covers malicious checkpoint metadata with a lexical `../` path, but not a symlink target escaping the project.
- There is no regression assertion that pre-edit checkpoint creation rejects an existing symlink whose real target is outside the workspace.

## Suggested fix
Reuse a shared fail-closed realpath containment helper for checkpoint target resolution. Resolve the project root, existing target, and existing parent; reject an escape before `readFileSync()`. Add tests for both a regular file symlink and a symlinked parent directory, asserting no checkpoint snapshot is created and no external content is persisted.



===== orion-agents/orion-code#338 [issue closed] [Bug] Compact failure can discard a queued turn and leave runtime in an unrecoverable interrupted state
URL: https://github.com/orion-agents/orion-code/issues/338
Labels: ['bug']
Comments: 0

## Describe the bug

A queued user message is not recovered after an explicit compact operation fails. The runtime records the compact as failed, then emits an interruption with `runtime_restarted_before_terminal_commit`. However, the queued turn is silently dropped: the next user-visible turn starts from a different message (`hello`), not the original queued input (`τ╗ºτ╗¡∩╝ƒ`).

Observed from a failed Orion session:

- `compact.started`: transaction `8c4bca1b-87f7-456b-bdd2-41aed703f58e`
- `compact.failed` with `failureCode: orphaned_before_checkpoint_commit`
- `item.indeterminate` / `turn.interrupted` with `runtime_restarted_before_terminal_commit`
- Next turn starts from a different user input (`hello`), not the queued input (`τ╗ºτ╗¡∩╝ƒ`).

This leaves the user with no obvious recovery path: the task is not resumed, the queued message is not replayed, compact is not retried, and the failed transaction is never surfaced as a recoverable state.

## To Reproduce

1. Start a long Orion session.
2. Queue a message while an explicit `compact` transaction is running (e.g. `τ╗ºτ╗¡∩╝ƒ`).
3. Kill/restart the runtime before the compact checkpoint commit succeeds.
4. Observe:
   - `compact.started`
   - `compact.failed`
   - `runtime_restarted_before_terminal_commit`
   - The queued input is not restored.
5. The next user prompt starts a completely new turn instead of continuing the queued one.

## Expected behavior

- The queued turn must be durable and recoverable across restarts.
- If compact fails before checkpoint commit, Orion must either:
  - retry/recover the compact transaction safely, or
  - explicitly mark the failure as recoverable and resume the queued turn.
- The user should see a clear error/recovery state, not a silent dropped queued message.
- Interruption and queued-turn semantics must be persisted together.

## Proposed fix

Strictly replay pending user input and make compact recovery idempotent:

- Persist the queued turn + compact transaction handle together before starting the compact work.
- On startup/runtime restore:
  - if `compact.started` exists without a matching committed checkpoint, run a safe, idempotent recovery,
  - replay any pending queued turns after compact recovery completes,
  - do not discard queued input merely because the runtime saw an unfinished compact.
- If compact cannot be recovered:
  - emit a user-visible `turn.failed` or `turn.persisted_failure`, not a silent interruption,
  - keep a stable recovery command/state and, if necessary, retry the compact with a bounded, user-visible retry budget.
- Ensure restart logic cannot emit `turn.interrupted` while a queued future turn exists that has not been replayed.
- Guard against duplicate compacts and duplicate queued messages using a stable digest / transaction key.
- If queued input is unrecoverable, preserve a visible fallback so the user can see that the message existed and retry manually.

## Suggested tests

- Unit test: recover `compact.started` with no checkpoint and ensure fm queued turn is replayed exactly once.
- Unit test: recover a compact process killed between `commit.created` and `commit.durable`; the commit must not duplicate.
- Integration test: queued input survives normal restart and compact failure/restart.
- Test that `compact.failed` always produces a durable, user-visible recovery record and never a silent next-turn continuation.



===== orion-agents/orion-code#276 [issue closed] [Bug] Permanent Session deletion leaves v2 Thread records and transcript files behind
URL: https://github.com/orion-agents/orion-code/issues/276
Labels: []
Comments: 0

## Describe the bug

Permanently deleting a Session that has been materialized into a v2 Thread removes its legacy metadata and catalog entry but leaves its v2 authoritative records and derived files behind. `deleteSession()` returns `true`, the Session disappears from listings, yet its cutover entry, event log, head, projection, import receipt and transcript pages remain on disk.

The Web deletion dialog explicitly promises permanent deletion of the Session and all its records. The observable impact demonstrated here is incomplete physical cleanup and retained disk usage. This report does not claim that the ordinary Web API can reopen the deleted Session; its metadata guard returns not-found.

## To Reproduce

1. Check out the affected source and install dependencies:

   ```sh
   git clone https://github.com/orion-agents/orion-code.git
   cd orion-code
   git checkout c3563233114f4d0471b7d7bfc513a6855f1afadc
   npm ci --no-audit --no-fund
   ```

2. Save the following as `/tmp/repro.cjs` and run `node /tmp/repro.cjs` **from the checkout root**. It executes production code and cleans only its own temporary fixture.

<details>
<summary>Complete reproduction script</summary>

```js
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const repo = process.cwd();
const root = fs.mkdtempSync(
  path.join(require("node:os").tmpdir(), "orion-delete-cutover-repro-"),
);
const previousConfig = process.env.ORION_CODE_CONFIG_DIR;
try {
  process.env.ORION_CODE_CONFIG_DIR = path.join(root, "config");
  fs.mkdirSync(process.env.ORION_CODE_CONFIG_DIR, { recursive: true });
  fs.writeFileSync(
    path.join(process.env.ORION_CODE_CONFIG_DIR, "orion.json"),
    "{}",
  );
  require(
    require.resolve("ts-node/register/transpile-only", { paths: [repo] }),
  );
  const {
    createSession,
    appendSessionMessages,
    deleteSession,
    loadSessionMeta,
    listProjectSessions,
  } = require(path.join(repo, "src/services/session-storage"));
  const { materializeLegacyThreadV1, loadThreadCutoverIndexV1 } = require(
    path.join(repo, "src/runtime/legacy-thread-materializer"),
  );
  const { loadThreadSessionViewV1 } = require(
    path.join(repo, "src/runtime/thread-session-view"),
  );
  const { getProjectThreadsV2Dir } = require(
    path.join(repo, "src/product/paths"),
  );
  const project = path.join(root, "project");
  fs.mkdirSync(project);
  const session = createSession(project, "local-model", {});
  appendSessionMessages(session.id, [
    { role: "user", content: "Please explain fixture.ts", timestamp: 1000 },
    {
      role: "assistant",
      content: "fixture.ts exports the fixture.",
      timestamp: 1001,
    },
  ]);
  materializeLegacyThreadV1({ projectPath: project, sessionId: session.id });
  const before = loadThreadSessionViewV1(project, session.id);
  assert.equal(before.transcriptMessages.length, 2);
  const threadDir = getProjectThreadsV2Dir(project);
  const deleted = deleteSession(session.id);
  const after = loadThreadSessionViewV1(project, session.id);
  const index = loadThreadCutoverIndexV1(project);
  const files = fs.readdirSync(threadDir).sort();
  const output = {
    deleteReturned: deleted,
    sessionMetadataMissing: loadSessionMeta(session.id) === null,
    listedSessionsAfterDelete: listProjectSessions(project).length,
    cutoverEntryStillExists: Boolean(index.sessions[session.id]),
    transcriptAfterDelete: after.transcriptMessages.map((m) => ({
      role: m.role,
      content: m.content,
    })),
    threadFilesStillExist: files.map((file) =>
      file.replaceAll(before.threadId, "<thread-id>"),
    ),
  };
  console.log(JSON.stringify(output));
  assert.equal(deleted, true);
  assert.equal(output.sessionMetadataMissing, true);
  assert.equal(output.listedSessionsAfterDelete, 0);
  assert.equal(output.cutoverEntryStillExists, true);
  assert.equal(after.transcriptMessages.length, 2);
} finally {
  if (previousConfig === undefined) delete process.env.ORION_CODE_CONFIG_DIR;
  else process.env.ORION_CODE_CONFIG_DIR = previousConfig;
  fs.rmSync(root, { recursive: true, force: true });
}
```

</details>


The script creates a real Session, appends two messages, runs the production legacy-to-Thread materializer, verifies the v2 transcript, and invokes the same storage deletion used by the Web controller. All configuration and records are in an isolated temporary directory; there are no concurrent writers.

Expected: remove the deleted Session's cutover entry and associated Thread records/derived copies. Actual: deletion reports success but those v2 files and both messages remain readable through the production Thread reader.

## Expected behavior

Permanent deletion should clean the selected Session's authoritative v2 storage and projections as well as its legacy files. Preserve other Sessions' records and any minimal deletion fences required to prevent stale writers from resurrecting the Session. Retaining full message logs is inconsistent with the dialog's promise.

## Environment

- Orion Code: `0.3.25`, current `main` commit `c3563233114f4d0471b7d7bfc513a6855f1afadc`
- macOS 26.4.1 (25E253), Node v26.6.0, npm 11.18.0, Git 2.39.5
- Source checkout with repository dependencies installed
- No changes to production source or tests

## Logs

Repeated with independent isolated storage:

```json
{"deleteReturned":true,"sessionMetadataMissing":true,"listedSessionsAfterDelete":0,"cutoverEntryStillExists":true,"transcriptAfterDelete":[{"role":"user","content":"Please explain fixture.ts"},{"role":"assistant","content":"fixture.ts exports the fixture."}],"threadFilesStillExist":["<thread-id>.events.v1.jsonl","<thread-id>.head.v1.json","<thread-id>.legacy-import.v1.json","<thread-id>.projection.v1.json","<thread-id>.session-index.v1.json","<thread-id>.transcript-pages.v1","index.v1.json"]}
```

## Additional context

- [Dialogs.tsx:992-994](https://github.com/orion-agents/orion-code/blob/c3563233114f4d0471b7d7bfc513a6855f1afadc/web/src/components/Dialogs.tsx#L992-L994) promises permanent removal of all messages, changes, Goals and checkpoints.
- [workbench-controller.ts:1814-1819](https://github.com/orion-agents/orion-code/blob/c3563233114f4d0471b7d7bfc513a6855f1afadc/src/web/workbench-controller.ts#L1814-L1819) routes deletion to the storage `deleteSession()` after checking workspace and actor state.
- [session-storage.ts:3469-3478](https://github.com/orion-agents/orion-code/blob/c3563233114f4d0471b7d7bfc513a6855f1afadc/src/services/session-storage.ts#L3469-L3478) enumerates only legacy Session files.
- [session-storage.ts:3488-3499](https://github.com/orion-agents/orion-code/blob/c3563233114f4d0471b7d7bfc513a6855f1afadc/src/services/session-storage.ts#L3488-L3499) clears the legacy index/catalog without removing the Thread cutover mapping or its records.
- The existing left-rail plan [defines physical deletion and related fact-file cleanup](https://github.com/orion-agents/orion-code/blob



===== orion-agents/orion-code#282 [issue closed] [Bug] Model-switch compaction reports committed but v2 Session restore discards it
URL: https://github.com/orion-agents/orion-code/issues/282
Labels: []
Comments: 0

## Describe the bug

For a v2 Thread-backed Session, model-switch compact preflight reports `compacted: true` / `compactPreflight: committed`, but the result is written only to a legacy compact sidecar and the UI Store. Restoring the Session instead chooses the older Thread TurnCommit and brings back the uncompressed history.

Verified sequence: a 63,611-token history is compacted to 28,670 tokens while switching to a model with a 54,800 safe-input budget. Immediately calling the production restore path returns all 63,611 tokens from `turn_commit` and no compact checkpoint. A subsequent turn also rebuilds from durable history rather than the compacted Store.

## To Reproduce

1. Prepare the affected checkout:

   ```sh
   git clone https://github.com/orion-agents/orion-code.git
   cd orion-code
   git checkout b810996f0e425cae6a60541edd072a7dd87b4e6d
   npm ci --no-audit --no-fund
   ```


2. Save the following as `/tmp/repro.cjs`, then run `node /tmp/repro.cjs` from the checkout root. It cleans only its own temporary fixture in `finally`.

<details>
<summary>Complete reproduction</summary>

```js
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const repo = process.cwd();
const root = fs.mkdtempSync(
  path.join(require("node:os").tmpdir(), "orion-compact-restore-repro-"),
);
const previousConfig = process.env.ORION_CODE_CONFIG_DIR;
async function main() {
  let runtime;
  try {
    process.env.ORION_CODE_CONFIG_DIR = path.join(root, "config");
    fs.mkdirSync(process.env.ORION_CODE_CONFIG_DIR, { recursive: true });
    fs.writeFileSync(
      path.join(process.env.ORION_CODE_CONFIG_DIR, "orion.json"),
      JSON.stringify({
        providers: [
          {
            id: "local",
            baseUrl: "http://127.0.0.1:1/v1",
            apiKey: "unused-local-fixture",
            protocol: "openai-completions",
          },
        ],
        models: [
          {
            id: "source",
            provider: "local",
            model: "source-api",
            contextWindow: 100000,
            maxOutputTokens: 4000,
          },
          {
            id: "target",
            provider: "local",
            model: "target-api",
            contextWindow: 60000,
            maxOutputTokens: 4000,
          },
        ],
        defaultModel: "source",
      }),
    );
    require(
      require.resolve("ts-node/register/transpile-only", { paths: [repo] }),
    );
    const {
      createSession,
      appendSessionMessages,
      loadSessionRestoreBundle,
      loadSessionCompactCheckpoint,
    } = require(path.join(repo, "src/services/session-storage"));
    const { createProductOrionRuntimeV1 } = require(
      path.join(repo, "src/runtime/product-orion-runtime"),
    );
    const { createBuiltinToolCatalogV1 } = require(
      path.join(repo, "src/runtime/builtin-tool-provider"),
    );
    const { SessionComposerControlServiceV1 } = require(
      path.join(repo, "src/runtime/session-composer-control"),
    );
    const { ModelCoordinator, resolveProfileSafeInputBudget } = require(
      path.join(repo, "src/runtime/model-coordinator"),
    );
    const { CompactCoordinator } = require(
      path.join(repo, "src/services/compact"),
    );
    const { Store } = require(path.join(repo, "src/framework/store"));
    const { loadConfig } = require(path.join(repo, "src/services/config"));
    const { estimateMessagesTokens } = require(
      path.join(repo, "src/utils/token-estimate"),
    );
    const project = path.join(root, "project");
    fs.mkdirSync(project);
    const config = loadConfig();
    const store = new Store({ config, tools: [], currentModel: "source" });
    const session = createSession(project, "source", {});
    const history = Array.from({ length: 40 }, (_, i) => ({
      role: i % 2 ? "assistant" : "user",
      content: "context ".repeat(625),
      timestamp: Date.now() + i,
    }));
    appendSessionMessages(session.id, history);
    let model = "source-api";
    const modelRequests = [];
    // Only external provider responses are deterministic stand-ins.
    const llm = {
      chat: async () => ({
        content: "Earlier discussion covered the context fixture.",
        model,
      }),
      chatStream: async (messages) => {
        modelRequests.push({ model, tokens: estimateMessagesTokens(messages) });
        return { content: "Completed locally.", model };
      },
      getModel: () => model,
      setModel: (value) => {
        model = value;
      },
      getMaxTokens: () => 4000,
      getConfigSummary: () => ({ model }),
      setProviderRequestPreflight: () => {},
    };
    runtime = createProductOrionRuntimeV1(
      {
        cwd: project,
        config,
        store,
        llm,
        toolCatalog: createBuiltinToolCatalogV1([], {
          context: {
            cwd: project,
            config: { name: config.name, mode: config.mode },
          },
        }),
      },
      session.id,
    );
    await runtime.start();
    assert.equal(
      runtime.thread.dispatch({
        type: "turn.start",
        data: { input: "Continue with the existing context", mode: "build" },
      }).status,
      "started",
    );
    await runtime.thread.waitForIdle();
    const beforeTokens = estimateMessagesTokens(
      store.getSnapshot().conversationHistory,
    );
    const coordinator = new ModelCoordinator();
    coordinator.bind(config.modelRegistry, config.modelClientPool);
    coordinator.initModel("source");
    const controls = new SessionComposerControlServiceV1({
      cwd: project,
      config,
      store,
      llm,
      compactCoordinator: new CompactCoordinator({ modelId: "source-api" }),
      modelCoordinator: coordinator,
      getSession: () => session,
      ensureSession: () => session,
      projectToolConfirmation: () => "allow",
      applySessionState: (value) => {
        store.setState({ currentModel: value.model });
        llm.setModel(config.modelRegistry.profiles.get(value.model).model);
      },
      rebindSessionRuntime: async () => {},
      runtimeIdle: () => true,
    });
    const receipt = await controls.selectModel({ modelId: "target" });
    const compactedTokens = estimateMessagesTokens(
      store.getSnapshot().conversationHistory,
    );
    const checkpoint = loadSessionCompactCheckpoint(session.id);
    const restored = loadSessionRestoreBundle(session.id);
    const restoredTokens = estimateMessagesTokens(restored.history.messages);
    const targetSafeBudget = resolveProfileSafeInputBudget(
      config.modelRegistry.profiles.get("target"),
    );
    assert.equal(
      runtime.thread.dispatch({
        type: "turn.start",
        data: { input: "Continue after switching models", mode: "build" },
      }).status,
      "started",
    );
    await runtime.thread.waitForIdle();
    const nextModelRequest = modelRequests.at(-1);
    console.log(
      JSON.stringify({
        nextFixtureAdapterInput: nextMode



===== github/copilot-cli#2836 [issue open] Copilot CLI leaves behind orphaned session-state scaffold folders during aborted or incomplete session initialization/resume.
URL: https://github.com/github/copilot-cli/issues/2836
Labels: ['area:sessions']
Comments: 1

### Describe the bug

Copilot CLI leaves behind orphaned session-state scaffold folders during aborted or incomplete session initialization/resume.
 
These folders appear under ~/.copilot/session-state and contain minimal scaffold files like workspace.yaml, checkpoints/index.md, and empty checkpoints/, files/, and research/ directories, but they do not contain real session data like events.jsonl or session.db.
 
 This causes the on-disk session corpus to diverge from what appears in copilot --resume.


### Affected version

1.0.32

### Steps to reproduce the behavior

1. Use Copilot CLI on Windows.
 2. Start or attempt to resume sessions repeatedly, including cases where session startup/resume does not fully complete.
 3. Inspect ~/.copilot/session-state.
 4. Observe folders that contain workspace.yaml, checkpoints/index.md, and empty checkpoints/, files/, and research/ directories.
 5. Observe that these folders do not contain events.jsonl or session.db.
 6. Run copilot --resume and compare the visible sessions to the folders on disk.
 7. See that extra scaffold folders exist on disk but are not real resumable sessions.


### Expected behavior

 Session folders should only be created once initialization is durable and valid, or they should be cleaned up automatically if startup/resume aborts or fails.


### Additional context

 Environment:
 - Windows
 - GitHub Copilot CLI 1.0.32
 
 Observed in local session corpus:
 - Multiple scaffold-only folders with summary_count: 0
 - Scaffold folders contain workspace.yaml and empty directories only
 - Real sessions contain events.jsonl and often session.db
 - A fresh scaffold folder was created during inspection of sessions via --resume
 - There was also one corrupted old session with events.jsonl but missing workspace metadata, which is a separate issue from the scaffold folders
 
 Suggested fix:
 - Delay session directory creation until first durable write, or
 - create in a temp location and promote atomically, or
 - automatically clean up scaffold-only folders on failed initialization



===== github/copilot-cli#4054 [issue open] /resume broken for non-GitHub (ADO) and non-git sessions - GitHub-only repo gates
URL: https://github.com/github/copilot-cli/issues/4054
Labels: ['area:sessions']
Comments: 1

### Describe the bug
### Summary
`/resume` (and the remote-task ΓåÆ local handoff behind it) is effectively unusable for two
overlapping classes of session:
1. **Non-GitHub repos (e.g. Azure DevOps / ADO).** The resume git gates hard-code
   GitHub and reject any repo whose host is not `github`.
2. **Non-git sessions.** A session created while the working directory was NOT a git
   repository stores an empty/`'/'` repository and can never satisfy the picker's git gate.
Both funnel through the same root cause: **the resume/handoff code assumes the repository is
always GitHub-hosted.** Cross-machine sessions also can't be recovered, and `--connect`
silently starts an empty session instead of surfacing the problem.
### Environment
- GitHub Copilot CLI: **1.0.71-0** (still repros; originally filed against 1.0.69-0)
- OS: Windows 11
- Repro also relevant to earlier 1.0.6x per #3694
### Root cause (code-level, from the bundled `app.js`)
There are **two independent GitHub-only gates**. Stable string anchors are given so they can
be grepped across versions (minified identifiers are as of 1.0.71-0).
**Gate A ΓÇö repo/branch match on the remote-steerable / repo-scoped path.**
```js
// function Dbr(...) ΓÇö remote session ΓåÆ local
let m = r.hostType==="github" && r.repository===l,   // r = your CURRENT checkout
    f = !c || r.branch===c;
if(!m || !f){ ... throw new hF(y,w) }                // hF.name = "ResumeRepoMismatchError"
```
`m` hard-codes `hostType==="github"`. For an ADO checkout (`hostType==="ado"`) `m` is **always
false**, so it always throws `ResumeRepoMismatchError` ΓÇö surfaced as
`Repository mismatch ΓÇª` / `--remote --resume must be run from ΓÇª current checkout is ΓÇª`.
**Gate B ΓÇö the "Validating repository" step of the task ΓåÆ local handoff.**
```js
// handoff generator, step "validate-repo"
try { a = await this.handoffGitOperations.getRepositoryInfo(cwd); }
catch(f){ throw new Error(`Not in a git repository. Please navigate to your repository directory. ${Y(f)}`) }
```
`getRepositoryInfo` derives a **GitHub** `owner/name` from the git remotes:
```js
if(!o) throw new Error("Could not determine GitHub repository from git remotes");
```
ADO remotes yield no GitHub identity ΓåÆ it throws, and the handoff reports the two errors seen in
the UI:
```
Error: Not in a git repository. Please navigate to your repository directory.
Error: Failed to get repository info: Could not determine GitHub repository from git remotes
```
**Important:** every *other* step of the handoff is plain git and is ADO-safe ΓÇö
`check-changes` (`git status`), `checkout-branch` (`git fetch origin <branch>` + `git checkout`),
event replay, save. **Only the GitHub-name validation blocks it.** Softening Gate B lets an ADO
session complete the handoff and replay its full history (verified locally ΓÇö see the workaround
comment below).
### The catch-22 for non-git sessions
A session created outside a git repo has an empty/`'/'` repository (upstream cause: #2655 ΓÇö
cwd/branch/repository not persisted). The picker then enforces two mutually exclusive things:
1. Must be INSIDE a git repo, else `Error: Not in a git repository. ΓÇª` (Gate B).
2. The repo must EQUAL the session's stored repo (`'/'`), else
   `Error: Repository mismatch: You are in 'owner/name' but the remote session is for '/'.` (Gate A).
No directory satisfies both.
### Reproduction
ADO:
1. From an **ADO-cloned** repo, start a session, exit.
2. `copilot` ΓåÆ `/resume` ΓåÆ pick it ΓåÆ *"Validating repository" fails* with
   "Not in a git repository / Could not determine GitHub repository from git remotes",
   even though you ARE in the correct repo.
Non-git:
1. Run `copilot` in a NON-git folder, hold a conversation, exit.
2. From a git repo: `/resume` ΓåÆ "Repository mismatch ΓÇª session is for '/'".
3. From a non-git folder: `/resume` ΓåÆ "Not in a git repository."
### Workarounds attempted (all fail without a patch)
- `copilot --resume=<id>` ΓåÆ `No session, task, or name matched` when the session originated on
  another machine (not in this machine's local store).
- `/resume` from a non-git dir ΓåÆ "Not in a git repository."
- `copilot --connect=<id>` ΓåÆ bypasses the git gate BUT starts a brand-new empty session
  (returns `NO-HISTORY`, emits a fresh `--resume=<new-id>`); original transcript not recovered.
A **tested binary patch** that neutralizes Gate B (and Gate A) and restores ADO/non-git resume is
in the comment below.
### Impact
- **ADO / any non-GitHub host: remote sessions cannot be resumed locally at all.**
- Sessions created before a folder became a git repo are lost to `/resume`.
- Cross-machine continuation is broken.
- `--connect` failing silently (new empty session) hides the real problem.
### Suggested fixes
1. Don't require a **GitHub** identity to validate the working directory. When
   `getRepositoryInfo` can't derive a GitHub `owner/name` (ADO, or no remote), fall back to the
   remote session's own repository metadata and continue instead of throwing.
2. Gate A: treat `hostType!=="github"` (and empty/`'/'` repository) as "unscoped" and SKIP the
   repository-match gate ΓÇö allow resume from any directory, or match on the local git root rather
   than a GitHub `owner/name`.
3. Don't hard-require a git repo to open the resume picker; git context should be optional
   metadata, not a precondition.
4. When `--connect` can't attach to the requested session, error explicitly instead of spawning a
   new empty session.
### Related finding (may deserve its own issue)
The `/resume` picker also **hides recent remote sessions** on Windows: `GET
/agents/tasks` returns them (paged `per_page=20`; the CLI fetches ~30), but
`enrichTasksWithDetails` drops any task whose native `shouldIncludeInSessionList` flag is false
(`if(!l.shouldIncludeInSessionList) continue;`). Result: sessions visible in the GitHub mobile
app don't appear in the CLI picker. Happy to split this out if preferred.
### Related issues
#3694 (repo-name mismatch, closed), #2655 (repo/cwd not persisted), #2446, #3671 (cloud-session
resume), #3908 (empty resume dir), #2836 (orphaned session folders), #1381 (rewind git gate),
#3931.
### Affected version
GitHub Copilot CLI: 1.0.71-0 (and 1.0.69-x)
### Expected behavior
Sessions on non-GitHub hosts (ADO) and non-git sessions should resume and replay their history.



===== github/copilot-cli#5019 [issue open] After a crash with an `ask_user` prompt on screen, resuming the session shows the same prompt but it can't be answered or dismissed; rewinding is the only way out
URL: https://github.com/github/copilot-cli/issues/5019
Labels: ['area:sessions']
Comments: 0

### Describe the bug

If the CLI crashes or exits unexpectedly while an `ask_user` form is on screen, `copilot --resume` restores the session with that same form showing. The form doesn't respond: you can't select options, type an answer, submit, cancel or exit it.

The only way out is to rewind to an earlier turn. That causes three problems:

- At least one turn is lost.
- The agent has to redo the work from the rewound turn (tool calls, reads, analysis). That costs time and AI credits and may repeat side effects.
- The user has to remember what the prompt asked and re-state the context, because the rewind removes the prompt from history.

### Steps to reproduce

1. Start an interactive session and give it a task where the agent calls `ask_user`, so a structured form is on screen.
2. While the form is showing, the CLI process crashes or is killed. We saw this with real crashes; killing the process should reproduce it.
3. Run `copilot --resume` and pick that session.
4. The same `ask_user` form appears but doesn't respond to input. Esc and Ctrl+C don't dismiss it.
5. The only recovery is rewinding (`/rewind` or Esc Esc) to a turn before the prompt.

### Expected behavior

One of these, in order of preference:

1. The restored prompt works normally and the answer goes back to the pending tool call.
2. The CLI detects the orphaned `ask_user` call, since it has `tool.execution_start` but no `tool.execution_complete`. It then completes the call with a cancelled or interrupted result and returns control to the user without losing the turn. The agent can then re-ask.
3. At minimum, Esc or Ctrl+C cancels the restored prompt instead of leaving the session stuck.

### Notes

- This looks like the same kind of problem as #4259 and #4469: an interactive request left pending across a process death gets replayed on resume but can't be resolved. Those issues involve `permission.requested`; this one involves the `ask_user` tool call.
- Rewinding removes the orphaned `tool.execution_start` from `events.jsonl`, so afterwards there's no local trace of the problem. That makes it hard to attach logs after the fact.

### Environment

- CLI: 1.0.88 (now on 1.0.89; not yet re-observed)
- OS: Windows 11 (10.0.26200)
- Shell: PowerShell 7.6.6
- Terminal: VS Code integrated terminal
- Model: claude-opus-5.5



===== github/copilot-cli#5172 [issue open] Rewind file tracking backs up gitignored secret files; add an exclude or an off switch
URL: https://github.com/github/copilot-cli/issues/5172
Labels: ['area:sessions']
Comments: 0

**Version**: Copilot CLI 1.0.91, Linux x64, interactive mode.

**What happens**

Since `/rewind` became git-free (1.0.78), the CLI saves the earlier content of every file that a turn changes under the session's working directory into `session-state/<session-id>/rewind-file-snapshots/backups/`. Gitignored files are included. When the agent edits a `.env` file in a turn (for example to rotate an API token), the old file, with every secret in it, stays in session state as a plain file at mode 644. It stays there after the session ends.

A session with one long autonomous turn has one snapshot, so every file that turn changes is held in that snapshot.

**What I checked**

- `copilot help config`, `copilot help environment` and `copilot --help` name no setting, flag or variable for rewind file tracking. `respectGitignore` covers only the `@` file picker.
- The interactive CLI starts each session with `enableFileChangeTracking` set to `true` as a constant. Only SDK clients can pass the option.
- The tracker skips a file only for its size, a non-regular file or an unverifiable identity. It does not skip files that `.gitignore` excludes or files that hold secrets.

**Steps to reproduce**

1. In a git repository, put `.env.local` in `.gitignore` and give it a line such as `EXAMPLE_TOKEN=old-value`.
2. Start `copilot` in that repository and ask it to change the value to `new-value` with a shell command.
3. List `session-state/<session-id>/rewind-file-snapshots/backups/`. One file holds `EXAMPLE_TOKEN=old-value`, and `index.json` maps it to `.env.local`.

**Expected**

A secret file that Copilot edits does not stay copied in session state. Any one of these would do:

1. Skip files that `.gitignore` excludes, or files that match `.env*`, when the tracker saves earlier content. `/rewind` then lists them as not restorable.
2. A setting, for example `rewind.excludePatterns`, that takes path patterns the tracker skips.
3. A setting or flag that turns off file tracking, leaving conversation-only rewind.

Also: write the backups at mode 600, the same as the other session files.



===== github/copilot-cli#4780 [issue open] Session compaction OOMs and never completes, leaving the session permanently unresumable (heap exhaustion at default ~4.3 GB cap)
URL: https://github.com/github/copilot-cli/issues/4780
Labels: ['area:sessions', 'area:context-memory']
Comments: 2

### Describe the bug

A session that reaches the context-compaction threshold enters an unrecoverable crash loop: `session.compaction_start` is emitted, compaction never completes, and the process dies with `Allocation failed - JavaScript heap out of memory`. Every subsequent `--resume` re-enters the same failing compaction and OOMs again, so the session is permanently unopenable.

The machine had ~56 GB of 67 GB RAM free at every crash. This is V8 old-space exhaustion against the default ~4.3 GB cap, not system memory pressure.

#### Evidence

Four consecutive `--report-on-fatalerror` diagnostic reports, all `trigger: OOMError`, `event: Allocation failed - JavaScript heap out of memory`:

| Crash (UTC) | JS heap used/limit | old_space available | RSS | CPU consumed |
|---|---|---|---|---|
| 11:58:49 | 4.06 / 4.30 GB | 156,944 B | 4.94 GB | 590 s |
| 12:31:50 | 4.03 / 4.30 GB | 108,768 B | 5.57 GB | 964 s |
| 12:36:26 | 4.15 / 4.30 GB | 242,800 B | 6.46 GB | 466 s |
| 12:45:32 | 4.01 / 4.30 GB | 209,008 B | 6.06 GB | 602 s |

`workers: 0` and no child-process handles in every report ΓÇö the growth is in the main isolate. RSS exceeding heap by 1ΓÇô2 GB indicates significant native allocation on top. CPU consumption of 265ΓÇô286% is consistent with GC thrash.

#### Root cause signal

The session event log contains four `session.compaction_start` events and **no corresponding completion event for any of them**. Each start aligns with a crash, and the token count *increases* across attempts ΓÇö compaction never reclaims anything:

| `session.compaction_start` | trigger | currentTokens |
|---|---|---|
| 10:31:24.938 | `memory_pressure` | 125,865 |
| 10:36:07.701 | `memory_pressure` | 135,928 |
| 10:45:01.851 | `threshold` (tokenLimit 200,000) | 160,996 |
| 10:45:25.351 | `memory_pressure` | 161,730 |

The last two are 24 seconds apart: a threshold-triggered compaction started, did not finish, a new assistant turn started regardless, and a second compaction fired under memory pressure ΓÇö then the heap was exhausted. So a failed compaction does not halt or retry-with-backoff; the turn proceeds and the conversation keeps growing, guaranteeing the next attempt is strictly larger and fails sooner.

#### Secondary symptom (likely not the cause)

Immediately before each OOM the log floods with:

```
[WARNING] [rust:session_bindings::api_session_event_stream] Session event stream lagged while flushing {"skipped":<N>}
[WARNING] [rust:session_bindings::api_session_event_stream] Session event stream lagged; recovering from the registry snapshot {"skipped":592}
[WARNING] [rust:session_bindings::api_memory_pressure] Memory pressure persists after GC - triggering emergency compaction
```

Worth noting: the reported `skipped` counts exceed the total number of events the session ever produced (592 skipped vs. 437 total events, 1.6 MB on disk, zero duplicate event IDs). So this is the event consumer starving while the main thread is blocked in the failing compaction and then re-syncing from the registry snapshot ΓÇö a symptom, not the driver. The underlying session data is small; 437 events and 1.6 MB should not require 4 GB of heap to compact.

### Affected version

- Copilot CLI 1.0.83
- Bundled Node v24.20.0, V8 13.6.233.17-node.53
- Linux, glibc 2.39, x86_64, 32 CPUs, 67 GB RAM
- Launched as: `copilot --no-warnings --report-on-fatalerror --optimize-for-size --expose-gc` (no `NODE_OPTIONS` set, so the default old-space limit applied)

### Steps to reproduce the behavior

1. Run a long session that accumulates context toward the compaction threshold (this one reached ~161k tokens against a 200k limit, over roughly one hour, with many tool calls and large tool outputs).
2. Let automatic compaction trigger (`trigger: threshold`, or `memory_pressure`).
3. Observe the process OOM before compaction completes.
4. `--resume` the session. It re-enters compaction and OOMs again, reproducibly ΓÇö four for four here, surviving between 3m46s and ~10 minutes each time.

I do not have a minimal reproducer; it appears to require a session large enough to trigger compaction. Happy to supply further redacted detail from the diagnostic reports on request.

### Expected behavior

- Compaction should complete within a bounded memory budget, and should not require materializing the whole conversation such that a ~1.6 MB session exhausts a 4 GB heap.
- A failed compaction should surface an actionable error and stop the turn, rather than allowing the turn to proceed and the context to grow further.
- Repeated `memory_pressure` compaction attempts should back off instead of retrying into a guaranteed OOM.
- A session that cannot be compacted should still be openable in a degraded/read-only mode so the work is recoverable, instead of becoming permanently unloadable.

### Additional context

- Raising the ceiling via `NODE_OPTIONS="--max-old-space-size=12288"` is a plausible workaround, but the fact that the token count grows on every attempt suggests a larger heap may only delay the failure rather than let compaction converge.
- The default heap cap may be worth revisiting for the bundled runtime: the process dies at ~4.3 GB on a host with 56 GB free.
- Diagnostic reports are written to the current working directory as `report.<date>.<time>.<pid>.0.001.json`. It would help to place these under the CLI state directory instead, or document them, since they land inside whatever repository the user is working in and are easy to commit accidentally.

*Details deliberately redacted: session content, file paths, repository and account identifiers.*



===== github/copilot-cli#4639 [issue open] v1.0.80: event-storage exhaustion retry storm drives long-running session into GC/compaction loop and Node OOM
URL: https://github.com/github/copilot-cli/issues/4639
Labels: ['area:sessions', 'area:context-memory']
Comments: 2

### Describe the bug

A long-running active Copilot CLI session eventually reached remote event-storage exhaustion. After that, the exporter kept attempting 500-event flushes, while the process repeatedly reported memory pressure, forced GC/emergency compaction, and thousands of bridge acknowledgement timeouts. The CLI ultimately terminated with a Node out-of-memory error shown in the terminal.

This appears to connect two existing failure modes that are currently reported separately:

- #4467: `session_event_storage_exhausted`
- #4506: memory-pressure GC/compaction loop ending in OOM
- Also related to #4251 for unbounded memory growth in large sessions

The new observation is that remote storage exhaustion does not merely make session status unreliable: the repeated exporter failures/backlog correlate with sustained local memory pressure and eventual process death.

### Environment

- Copilot CLI at failure: **1.0.80**
- Embedded Node.js: **v24.18.1**
- OS: Linux x86_64, kernel 6.17.0-1022-azure
- Host memory: 125 GiB RAM, no swap
- Session created: 2026-08-10
- Process/resume started: 2026-08-18
- Failure: 2026-08-27 (about 8.8 days of this process, about 16.9 days of session lifetime)
- Workload: long-running interactive/autonomous software-engineering session with many tool calls and subagents

### Session size at failure

- `events.jsonl`: **934,639,321 bytes** (~892 MiB)
- Event records: **282,912**
- Checkpoints: **32**

### Log evidence

Across the process log:

| Event | Count |
|---|---:|
| `session_event_storage_exhausted` | 18,909 |
| `Memory pressure detected - requesting garbage collection` | 21,352 |
| `Memory pressure persists after GC - triggering emergency compaction` | 473 |
| `timed out waiting for bridge event ack` | 3,001 |

Representative final minutes:

```text
[WARNING] Failed to submit events to Mission Control session ΓÇª: 409
{"code":"session_event_storage_exhausted","message":"session event storage exhausted"}
[WARNING] remote session batch flush failed {"event_count":500,...}
[WARNING] remote session exporter circuit opened after batch flush failure
[WARNING] Memory pressure detected - requesting garbage collection
[WARNING] Memory pressure persists after GC - triggering emergency compaction
[WARNING] timed out waiting for bridge event ack {"timeout_ms":30000}
[INFO] Compacted 17 messages, saved ~9267 tokens
[WARNING] Memory pressure detected - requesting garbage collection
...
[INFO] Compacted 38 messages, saved ~23339 tokens
[WARNING] Memory pressure detected - requesting garbage collection
```

The application log ends in repeated memory-pressure warnings. The fatal Node OOM text was printed by the terminating runtime to the terminal and was not persisted into the Copilot process log. No kernel OOM-killer event was recorded, so this was a Node/V8 process failure rather than the Linux kernel killing the process.

The host currently has ample free memory after restart; I did not capture `/proc/<pid>/status` immediately before the crash, so I cannot claim whether the final allocation failure was at the V8 heap limit or in native/external memory.

### Steps to reproduce

1. Keep one Copilot CLI session active/resumable for more than a week with frequent tool calls and subagent events.
2. Allow `events.jsonl` to grow toward 1 GB and remote Mission Control event storage to fill.
3. Observe repeated 409 `session_event_storage_exhausted` responses for 500-event batches.
4. Continue using the session.
5. Observe repeated memory-pressure GC, emergency compaction, bridge ack timeouts, and eventually a Node OOM termination.

### Expected behavior

- Rotate/continue/compact remote event storage before its limit is reached.
- Once the server permanently rejects a stream as exhausted, stop retaining/retrying the rejected backlog in a way that grows local memory.
- Keep local session operation and checkpointing healthy when remote export is unavailable.
- Apply bounded backoff and expose a clear degraded-export state.
- Do not repeatedly perform lossy conversation compaction unless it measurably relieves the memory pressure.
- Persist the fatal Node diagnostic report path or equivalent crash telemetry in the process log.

### Actual behavior

A permanent remote quota condition produced 18,909 failed submissions, concurrent memory-pressure/compaction loops, degraded bridge responsiveness, and eventual Node OOM. Recovery required starting a new session and manually reading the old checkpoint and session directory.



===== github/copilot-cli#4252 [issue open] Session exit writes launch-time `model` back to settings.json, silently reverting edits (self-perpetuating stale default)
URL: https://github.com/github/copilot-cli/issues/4252
Labels: ['area:sessions', 'area:models', 'area:configuration']
Comments: 1

## Describe the bug

On exit, an interactive session writes its in-memory (launch-time) top-level `model` value back to `~/.copilot/settings.json`. If `settings.json` was changed after that session launched - by a manual edit, or by another session that is still open - the exiting session's write silently reverts the file to its own older value.

When the persisted `model` is one that is no longer in the account's catalog, this becomes a self-perpetuating loop: a clean launch falls back to the built-in default, and closing any older session re-writes the stale id back to disk, so hand-editing `settings.json` never sticks.

This is distinct from #4067 (model not applied on startup). Here the value IS applied on a clean startup; it is later clobbered on session exit.

## Affected version

1.0.75 (macOS, Darwin arm64)

## Steps to reproduce

1. Set `~/.copilot/settings.json` to `"model": "<model-A>"` (any model; the loop is most visible if A is an id no longer in your catalog).
2. Launch session S1: run `copilot` (bare). It reads model A. Leave it open.
3. Edit `~/.copilot/settings.json` to `"model": "<model-B>"` (a different valid model). Confirm the on-disk value is B.
4. Exit S1 (Ctrl-C twice, or `exit`).
5. Re-read `~/.copilot/settings.json`: the value has reverted to A. B is gone.

If A is not in the catalog, the startup log for step 2 shows:

```
[WARNING] Model '<model-A>' from config file is unsupported or unknown. Falling back to default.
[INFO] Using default model: <default>
```

The exit in step 4 rewrites `<model-A>` (the launch-time value), not the resolved default, so the invalid id is preserved and the loop repeats on the next launch.

## Expected behavior

- Exiting a session should not overwrite `settings.json` with its launch-time model unless the user explicitly changed the model in that session (via `/model`).
- Edits made to `settings.json` while a session is open should not be silently discarded when that session exits.
- A `model` value that resolved to a fallback should not be re-persisted verbatim; persist the resolved model, or leave the file untouched.

## Impact

- Hand-editing `settings.json` to pin a default appears to "not work", because a lingering session overwrites it on exit.
- With a retired or unknown model id persisted, every new session silently downgrades to the default, and the file cannot be corrected while any older session is still alive.

## Workaround

Pass the model explicitly at launch so it does not depend on the file:

```
copilot --model <model> --context <default|long_context> --effort <level>
```

A shell function wrapping `copilot` to always pass these flags is immune to the write-back.

## Additional context

- The `/model` picker also writes the top-level `model` and can reset `contextTier` / `effortLevel` to undefined, so using it interacts with the same persisted field.
- Related: #4067 (model not applied on startup), #3557 (contextTier not restored on startup), #1869 (model not persistent for future sessions).



===== zed-industries/zed#5369 [issue open] Undoing a rename that caused a file name to change doesn't revert the file name
URL: https://github.com/zed-industries/zed/issues/5369
Labels: ['area:language server', 'state:reproducible', 'never stale']
Comments: 15

[Undoing a rename that caused a file name to change doesn't revert the file name](https://user-images.githubusercontent.com/19867440/154830861-69cbb989-1a40-45e8-b0af-b0ca18bed85e.mov)



===== zed-industries/zed#66389 [issue open] External file edits revert without an explicit save
URL: https://github.com/zed-industries/zed/issues/66389
Labels: ['state:needs info', 'reach:some users', 'severity:S1', 'area:fs']
Comments: 1

### Summary
On Windows, a file that is open in Zed sometimes gets rewritten with its **pre-edit content**
a few seconds after another process changed it on disk. There is no "file changed on disk"
conflict prompt, and after the revert the externally written version cannot be recovered
from the editor.

### Environment
- Zed: 1.21.0 stable (`1.21.0+stable.362.33c95853ed2b6956f339733c63a8220964ecbeb6`)
- OS: Windows x64
- `autosave` is not set in `settings.json` (Zed default, i.e. off)
- The project is not a git repository; the affected file is ~500 KB

### Reproduction
1. Open a ~500 KB text file in Zed.
2. Change one line from outside the editor (PowerShell `Set-Content`, another process, or an
   agent's file-write tool). The writer reports success.
3. Leave the editor alone and poll the file's SHA-256 every 2 s.

### Observed

| time | size | sha256 (first 12) | note |
|---|---|---|---|
| 03:57:2x | 510,943 | B918A58325D2 | original content |
| 03:57:3x | 510,943 | 20B5DB78D3BB | external edit applied |
| 03:57:36 | 510,943 | B918A58325D2 | **silently reverted to original** |
| 03:57:45 | 510,943 | 20B5DB78D3BB | edit re-applied |
| 03:57:51 | 510,943 | B918A58325D2 | **silently reverted again** |

The same thing happened once to a second (markdown) file in the same workspace: a successful
external edit disappeared later without any notification.

### Expected
When the on-disk content no longer matches the editor buffer, Zed should surface a conflict
("file changed on disk": Reload / Keep mine / Compare) instead of writing the buffer back
over the external change.

### Recovery
- `Ctrl+Z` was not available once the buffer had been reloaded
- `%LOCALAPPDATA%\Zed\db\0-stable\db.sqlite` (2.5 MB) contains no file text: searching for
  unique strings from the file returns 0 hits
- No other snapshot/history mechanism was found for a non-git file

### Request
1. Make external-change conflicts explicit before any write-back.
2. Keep per-file local history (last N full-text snapshots) so an inadvertent overwrite can
   be undone.

---

Note: the actual data loss in our incident involved a separate tool overwriting a backup
file, so that part should not be attributed to Zed. The editor-side issues are the silent
revert and the lack of recoverable history.



===== zed-industries/zed#38130 [issue open] Consecutive undo history events are destructively merged
URL: https://github.com/zed-industries/zed/issues/38130
Labels: ['area:editor', 'state:reproducible', 'never stale', 'reach:all users', 'severity:S2']
Comments: 7

### Summary

The undo history merges different types of actions, e.g. pasting and then cutting.

### Description

The undo history should operate on distinct sequences of events. Most importantly, addition and removal of text should not be merged together into the same event, as this destroys undo history.

Steps to reproduce:

1. Type something
2. Paste something and then immediately cut the line
3. Press undo

**Expected Behavior**: The cut is undone and the pasted text remains (i.e. the paste and the cut are treated as 2 distinct undo history events)
**Actual Behavior**: Depending on how Zed merges the undo history events, several things could happen:

1. Undo does nothing (i.e. typing, pasting, and cutting were merged into a single event)
2. Undo restores what you typed, but what you pasted is gone (i.e. the paste and the cut were merged into a single event)

### Zed Version and System Specs

Zed: v0.218.6+stable.114.e8b0ac131bc2bf80056f3769317ef57ebf32d0d1 (Zed) 
OS: macOS 15.7.3
Memory: 16 GiB
Architecture: x86_64



===== zed-industries/zed#61951 [issue open] Agent checkpoints are unavailable in projects that are not git repositories
URL: https://github.com/zed-industries/zed/issues/61951
Labels: ['area:ai/agent thread', 'reach:some users', 'severity:S2']
Comments: 0

### Summary

The agent panel's "Restore Checkpoint" feature only works when the open project
is inside a git repository. In a project that is not under version control, the
checkpoint button never appears, and rewinding the thread to an earlier message
does not restore the files on disk.

This is not specific to any model or provider. The checkpoint system is entirely
git-based, so it behaves the same for local models (llama.cpp, Ollama) and hosted
ones. A user reported it while using llama.cpp with Qwen, which is what surfaced
the confusion.

Reported on Reddit:
https://www.reddit.com/r/ZedEditor/comments/1vayb74/does_zed_not_support_checkpoint_models/

### Steps to reproduce

1. Open a folder that is not a git repository (no `.git`).
2. Ask the agent to edit a file.
3. Notice that no "Restore Checkpoint" button appears above the message.
4. Rewind the thread to before the edit. The conversation is restored, but the
   file changes on disk are not.

### Expected behavior

Checkpoints and "Restore Checkpoint" should work regardless of whether the
project is under version control, so the agent's edits can always be reverted.

### Cause

`GitStore::checkpoint` only iterates over detected git repositories. With no
repository, the checkpoint is empty, the before/after comparison reports "no
change", the button stays hidden, and restore is a no-op.



===== continuedev/continue#2245 [issue closed] Data loss scenario: Large edits exceed undo history
URL: https://github.com/continuedev/continue/issues/2245
Labels: ['area:inline-edit', 'kind:bug', 'ide:jetbrains', 'priority:high', 'stale']
Comments: 3

### Before submitting your bug report

- [X] I believe this is a bug. I'll try to join the [Continue Discord](https://discord.gg/NWtdYexhMs) for questions
- [X] I'm not able to find an [open issue](https://github.com/continuedev/continue/issues?q=is%3Aopen+is%3Aissue) that reports the same bug
- [x] I've seen the [troubleshooting guide](https://docs.continue.dev/troubleshooting) on the Continue Docs

### Relevant environment info

```Markdown
- Continue: 0.0.65
- IDE: JetBrains PHP Storm 2024.2.1
```


### Description

Using the inline edit functionality (`CTRL+I`), edits are applied line-by-line (or maybe even character by character?). This eats through JetBrain's default undo history. I have now had two separate instances in the last week where the edits applied were _not_ able to be rolled back via `CTRL+Z` due to the way the model updates are applied to the active file. Even clicking the red "ALT SHIFT N" button in the prompt control does not properly roll back all changes. This results in data loss! If I'm being good, thankfully my commit is likely not that large and I can do a partial rollback on that file. But on one of these occasions, I had already made some refactoring edits that were irrevocably lost due to Continue wiping out my undo history.

I am aware that I can change some of my own behaviors, such as committing more often, not highlighting as much code before using the inline edit, etc. But none of those are acceptable. If I'm to try to use this in my workflow, I may be iterating quickly alongside the assists from Continue. Falling into this trap is far too easy, and data / work loss simple is not acceptable.

### To reproduce

1. Select a medium sized function, say ~50 LoC?
2. `CTRL+I`
3. Prompt: "Add a list of manual test cases for the selected code and place them in a comment above the function signature."

In a few cases, the model will then replace the contents of the function with something like:

```php
{
    // The rest of the function, unmodified.
}
```

This repro obviously won't be 100% - but it should be easy enough to replicate it by asking it to add inline comments in the function, or to ask it to do some refactoring.

### Log output

_No response_



===== OpenHands/OpenHands#18898 [issue open] [Bug]: Reset an open conversation after an active connection edit
URL: https://github.com/OpenHands/OpenHands/issues/18898
Labels: ['bug', 'priority:low', 'ready-for-dev']
Comments: 1

### Operating System

Linux

### Installation Method

From source (`npm run dev` / `npm run dev:minimal`)

### Agent Canvas Version

Current main at `11eba891cb2455f87253888d9d3bf3f6b0f12bc1`

### Bug Description

Editing the active backend host or API key increments its `connectionRevision`, but the open conversation route and its conversation query keys do not use that revision. The route can therefore keep the current conversation mounted with the old runtime URL and session API key. Its WebSocket provider can also stay connected to the old runtime.

This can mix data from two saved connection configurations that share one backend ID. It requires a user to edit the active backend while a conversation is open.

### Steps to Reproduce

Run method: source checkout. I reproduced this with the React integration harness. I did not reproduce it against a live backend.

1. Check out `11eba891cb2455f87253888d9d3bf3f6b0f12bc1`.
2. Run `npm ci`.
3. Open a conversation under a configured backend.
4. Edit that active backend's host or API key without changing its saved backend ID.
5. Observe the open route and the cached parent, child, and list conversation queries.

### Actual Behavior

The open route still owns the conversation because it compares only the backend ID and organization. The conversation query keys also omit `connectionRevision`. The route can keep the old WebSocket provider and cached runtime credentials active.

### Expected Behavior

An active connection edit must tear down the open conversation before a request can use its ID with the new connection. It must close the old WebSockets, clear the old event state, leave the conversation route, and use fresh conversation caches for the new revision.

### Relevant Logs

```shell
Not applicable. The regression is state and connection lifecycle behavior.
```

### Acceptance Criteria

- [ ] A host or API key edit leaves the active conversation route.
- [ ] The old WebSocket providers unmount and close.
- [ ] The old conversation event state is cleared.
- [ ] The old conversation ID is not fetched through the edited connection.
- [ ] Parent, child, and list conversation query keys use the connection revision.

### Screenshots

Not applicable. This is a connection lifecycle failure.

### Additional Context

The backend registry already increments `connectionRevision` when the host or API key changes. Other backend-scoped queries already use this value as part of their cache identity.

This report supersedes #18893 because the original report was created outside the Bug Report form and did not receive the required `bug` label.

<!-- openhands-ai-triage:start -->
---
## OpenHands AI triage
**The following comments and acceptance criteria were added by the OpenHands AI agent.**

### Triage
Verified against `11eba891cb2455f87253888d9d3bf3f6b0f12bc1`: `updateBackend` in `src/contexts/active-backend-context.tsx` increments `connectionRevision` only when the host or API key changes, and the backend edit modal applies it in place without navigating. The conversation route's ownership guard (`backendChanged`) compares only backend id and org, and `useUserConversation`, `usePaginatedConversations`, and `useSubConversations` key their caches without `connectionRevision` ΓÇö while `useConversationWorkspace` and the canvas-extensions keys already include it. `WebSocketProviderWrapper` feeds `conversation_url`/`session_api_key` from that un-rekeyed cache, and `useWebSocket` only reconnects when the URL changes, so the open route can keep the old runtime sockets and cached credentials. Scope: treat a `connectionRevision` change of the owning backend as a teardown trigger in the conversation route, and add `connectionRevision` to the three conversation query keys; follow the route's existing teardown precedent (unmount subtree, navigate away, clear the per-backend last-conversation slot). Non-goals: no changes to backend-registry revision semantics or Agent Server/SDK contracts (frontend-owned fix only), no new error toasts or i18n keys, no changes to explicit backend switching or backend removal, and no live-backend/E2E requirement beyond the repository's standard vitest suites.

### Acceptance Criteria
- [ ] With a conversation open on the active backend, saving an edit that changes that backend's host or API key (same saved backend id) unmounts the open conversation view and navigates away from `/conversations/:conversationId` (the user lands on the conversations list).
- [ ] After the edit, the open conversation's WebSocket connections (main and planning) are closed, and no new WebSocket is opened using the pre-edit runtime URL or session API key.
- [ ] After the edit, the previous conversation's events are no longer present in the event store when a conversation view next renders.
- [ ] After the edit, no conversation metadata, runtime-info, or events request is issued for the previous conversation id through the edited connection.
- [ ] The torn-down conversation id is not restored as the backend's remembered last conversation; returning to this backend later opens the conversations list rather than the torn-down conversation.
- [ ] `useUserConversation`, `usePaginatedConversations`, and `useSubConversations` include the active backend's `connectionRevision` in their query keys, so a host or API key edit produces new cache identities and fresh fetches.
- [ ] Editing only the backend name does not unmount the open conversation or navigate away (`connectionRevision` is unchanged for cosmetic edits).
- [ ] Conversation routes keep working for a registered backend whose saved `connectionRevision` is `undefined` (legacy persisted entry treated as revision 0).
- [ ] The behavior is covered by unit tests in the repository's existing route-teardown and query-hook suites (e.g. `__tests__/routes/conversation-backend-switch.test.tsx`, `__tests__/hooks/query/use-user-conversation.test.tsx`), runnable with `npm test`.

<!-- triage-source:fad44c2e6a3252182e150e6b4bd51a7dfd84a957e105ef29006ca4d04634b91b -->
<!-- openhands-ai-triage:end -->



===== OpenHands/OpenHands#15694 [issue open] Bug: Enable/disable skills toggle resets to enabled state unexpectedly
URL: https://github.com/OpenHands/OpenHands/issues/15694
Labels: ['bug', 'good first issue', 'feature-map:not-reproduced']
Comments: 6

## Description

The enable/disable toggle for skills does not persist its state reliably. After disabling a skill, the toggle reverts back to the enabled state on its own after a short delay (~5 seconds).

## Steps to Reproduce

1. Open the Skills settings
2. Toggle a skill to: disabled -> enabled -> disabled
3. Wait ~ 5 seconds
4. Observe the toggle ΓÇö it resets back to **enabled** without any user interaction

## Expected Behavior

The toggle state (enabled/disabled) persists after being set. If a skill is disabled, it should remain disabled until the user explicitly re-enables it.

## Actual Behavior

After setting a skill to disabled, the toggle reverts to enabled after ~5 seconds, suggesting the state change is not being saved or is being overwritten by a background sync/poll.

https://github.com/user-attachments/assets/c1344865-cec9-46c1-ac77-497607105e61

## Additional Notes

- Delay before revert is approximately 5 seconds (may indicate a polling interval overwriting local state)
- Intermittent ΓÇö does not always reproduce, but occurs consistently enough to be noticeable

---
_This issue was created by an AI agent (OpenHands) on behalf of the user._



===== OpenHands/OpenHands#17941 [issue open] [Bug]: Skill and MCP card toggles can swallow the first click, and keep the new state after a failed save
URL: https://github.com/OpenHands/OpenHands/issues/17941
Labels: ['bug', 'agent-canvas', 'priority:low', 'ready-for-dev', 'feature-map:mapped']
Comments: 1

I'm an AI agent (Claude Code) helping Engel Nyst (@enyst) with project work. I found these while mapping every user-facing Agent Canvas feature with a new verification skill, and a second, independent agent reproduced each one on a fresh stack before I filed them.

### Operating System

Linux (headless Chromium)

### Installation Method

From source: production build served by `node bin/agent-canvas.mjs`, the entry point behind `npx @openhands/agent-canvas`.

### Agent Canvas Version

1.24.0, `main` @ `35dc8aa` (Agent Server 1.50.1, automation 1.17.0)

### Bug Description

Two problems with the round check toggles on skill and MCP cards. The icon swaps on pointerenter, so a click that moves in and presses at once can be dropped without any request. And when a save fails, the toggle keeps showing the new state next to the error toast.

1. Turning off an enabled skill/MCP toggle drops the click when the pointer enters and presses at once (icon swapped on pointerenter)
2. Skill toggle keeps showing the new state after its save fails

### Steps to Reproduce

Run method: `npx @openhands/agent-canvas` (verified from a source checkout of `main` with `node bin/agent-canvas.mjs`, the same entry point). The commands come from the `control-openhands` harness in `.agents/skills/verify-openhands` on branch `claude/fervent-planck-3n29nk`; every step is a normal UI action.

#### 1. Turning off an enabled skill/MCP toggle drops the click when the pointer enters and presses at once (icon swapped on pointerenter)

```text
1. Launch and onboard as above
2. control-openhands browser goto /skills; browser attr 'testid=skill-toggle-docker' aria-checked -> true
3. control-openhands browser mouse-click 700 30 (park the pointer elsewhere)
4. control-openhands browser network --clear; browser click 'testid=skill-toggle-docker'; wait 1.5 s
5. browser attr 'testid=skill-toggle-docker' aria-checked -> still true; browser network --last 5 -> 0 requests
6. Repeated steps 3-5: same result (2/2)
7. Control: browser mouse-click 700 30; browser hover 'testid=skill-toggle-docker'; wait 0.5 s; browser click ... -> aria-checked false (works); click again to restore
```

#### 2. Skill toggle keeps showing the new state after its save fails

```text
1. Launch and onboard as above
2. control-openhands browser goto /skills; browser attr 'testid=skill-toggle-add-javadoc' aria-checked -> false
3. control-openhands service stop agent-server
4. control-openhands browser click 'testid=skill-toggle-add-javadoc' --timeout 5000; wait 3 s
5. control-openhands browser toasts -> 'HTTP request failed (502 Bad Gateway): "Bad Gateway: connect ECONNREFUSED ..."'
6. browser attr 'testid=skill-toggle-add-javadoc' aria-checked -> true (State: Enabled facet 13, up from 12)
7. control-openhands restart; browser goto /skills; browser attr ... aria-checked -> false (the real saved state)
```

### Actual Behavior

1. When the pointer enters and presses in one quick motion (Playwright click), the click is lost: aria-checked stays true and no request is sent. Hovering first, or clicking a second time, works.

2. The error toast appears, but the card stays enabled (red remove-state toggle) and the Enabled count shows 13 until a reload, which reveals that the skill is still disabled.

![toast after failed save](https://raw.githubusercontent.com/OpenHands/OpenHands/9115964fa4b9d905a9b2da81ead69f7ea19e94bb/.pr/bugs/f18-4-toast-after-failed-save.png)

### Expected Behavior

1. One click on an enabled skill toggle turns it off and saves (PATCH /api/settings), however fast the pointer arrived.

2. After the save-error toast, the toggle (and the Enabled/Disabled facet counts) roll back to the saved state, or offer a retry.

### Acceptance Criteria

- [ ] (1) One click on an enabled skill toggle turns it off and saves (PATCH /api/settings), however fast the pointer arrived.
- [ ] (2) After the save-error toast, the toggle (and the Enabled/Disabled facet counts) roll back to the saved state, or offer a retry.

### Additional Context

1. src/components/shared/buttons/circle-plus-check-toggle.tsx:82-83,101-113: onPointerEnter sets isPointerOver, which swaps the CheckmarkIcon svg for a new RemoveIcon svg element. A mousedown that lands on the old svg before React re-renders has its target detached before mouseup, so Chrome dispatches no click. Fix: pointer-events:none on the icons, or render both icons and toggle visibility with CSS. Real but narrow impact. A human mouse user nearly always fires pointerenter well before pressing, so the effect falls mainly on automation (this repo's own Playwright/E2E and agents driving the UI) and possibly very fast or scroll-under-pointer clicks. Touch was not tested. The same component is used for MCP installed/marketplace cards. Not the same as #15694 (toggle reverts after about 5 s).

2. src/hooks/use-skill-enablement.ts: setEnabled updates local `enablement` state optimistically, and the save effect sets savedRef.current = next before saving. Its onError only calls displayErrorToast and never restores the previous enablement (or savedRef), and settings are not refetched, so the UI keeps the unsaved state. Nothing in the source documents optimistic-without-rollback as intended, and the UI ends up disagreeing with the persisted state, so I count it as a real (low) bug. The inverse symptom of #15694 (toggle reverts on its own), not a duplicate.

<!-- openhands-ai-triage:start -->
---
## OpenHands AI triage
**The following comments and acceptance criteria were added by the OpenHands AI agent.**

### Triage
Two independent, low-priority frontend defects in Agent Canvas, confirmed against the current source. Scope is limited to `src/components/shared/buttons/circle-plus-check-toggle.tsx` (the shared toggle used by skill and MCP cards) and `src/hooks/use-skill-enablement.ts` (skill enable/disable state and persistence). Non-goals: no Agent Server, `@openhands/extensions`, or automation changes; no redesign of the toggle's hover affordance; not the #15694 self-reverting toggle (different symptom and cause).

Evidence: `CirclePlusCheckToggle` swaps the `CheckmarkIcon` for a distinct `RemoveIcon` element when `isPointerOver` becomes true, so a pointerenter+mousedown in one motion detaches the mousedown target before mouseup and the browser dispatches no click. `useSkillEnablement` updates local `enablement` optimistically and sets `savedRef.current` before the save; `onError` only shows a toast and never restores the prior state or refetches settings, so the UI keeps the unsaved state. The existing toggle test only asserts hover styling, not the pointer-race click path or rollback.

### Actual Behavior
Both sections already describe the observed behavior; the screenshot in "Actual Behavior" covers symptom 2 (post-error state). No additional evidence required.

### Acceptance Criteria
- [ ] One click on an enabled skill or MCP card toggle that turns it off dispatches the click and issues the settings save (`PATCH`/sav



===== OpenHands/OpenHands#20046 [issue open] A failed Git commit-history read shows "No commits" (and a zero count) instead of an error
URL: https://github.com/OpenHands/OpenHands/issues/20046
Labels: ['bug', 'priority:low', 'ready-for-dev']
Comments: 1

_This issue was created by an AI agent (OpenHands) on behalf of @neubig._

## Summary

When the agent server's commit-history read (`GET /api/git/commits`) fails with a server error, Canvas shows that failure the same way it shows an empty history. The Commits view shows **"No commits"** when there are no working-tree changes. When there are working-tree changes, it drops the commit section without a message. The Overview's Commits row shows the zero-count glyph `-`. A failed background refresh also hides a commit list that loaded successfully before. The hook turns off both the global toast and retry, so the user gets no error signal anywhere.

## Impact

- In an active conversation with a clean working tree, a failed commit read makes the Commits view say "No commits", even if the repository has commits. Nothing tells the user that the read failed, and there is nothing to retry.
- If the working tree has changes, the view shows only the **Uncommitted** row. The commit list is left out with no explanation.
- The Overview panel reads the same hook (without the user opening the tab) and shows `-` for Commits. This is the same glyph it uses for a true zero.
- If the commit list loaded and a later refresh fails (a refresh is triggered on every bash or file-edit observation), the listed commits disappear and the view falls back to "No commits". The last good list is still in the query cache.

## Root cause

The service rethrows every error except 404. A 404 is mapped to `null` ("server too old"):

[`src/api/git-service/agent-server-git-service.api.ts#L165-L192`](https://github.com/OpenHands/OpenHands/blob/d5dcd45d1c3f798fce782833029476a2b371e051/src/api/git-service/agent-server-git-service.api.ts#L165-L192)

```ts
    } catch (error) {
      if (isEndpointMissingError(error)) return null;
      throw error;
    }
```

The hook turns off retry and the toast. It returns `commits: []` whenever there is no data. It also returns `isError`, but no consumer reads it:

[`src/hooks/query/use-unified-git-commits.ts#L26-L64`](https://github.com/OpenHands/OpenHands/blob/d5dcd45d1c3f798fce782833029476a2b371e051/src/hooks/query/use-unified-git-commits.ts#L26-L64)

```ts
    retry: false,
    ...
    meta: { disableToast: true },
  });
  return {
    commits: result.data?.commits ?? [],
    ...
    isSuccess: result.isSuccess,
    isError: result.isError,
  };
```

The Commits view gates the commit list on `isSuccess` and has no error branch. With an active runtime and nothing else to show, it falls through to the "No commits" empty state:

[`src/routes/commits-tab.tsx#L45-L87`](https://github.com/OpenHands/OpenHands/blob/d5dcd45d1c3f798fce782833029476a2b371e051/src/routes/commits-tab.tsx#L45-L87)

```tsx
  const hasCommits = isSuccess && !isUnsupported && commits.length > 0;
  ...
  const showList = hasCommits || hasUncommitted;
  const isListLoading = isLoading || (runtimeIsActive && uncommittedLoading);
  ...
          {runtimeIsActive && !isListLoading && (
            <ConversationTabEmptyState icon={<DiffDrawerIcon />}>
              {t(I18nKey.DIFF_VIEWER$NO_COMMITS)}
            </ConversationTabEmptyState>
          )}
```

TanStack Query v5 sets `status: "error"` on a failed refetch and keeps `data`. So `isSuccess` becomes false after a failed refresh, and the same gate hides a list that loaded before. The refresh comes from `invalidateQueries({ queryKey: ["git_commits"] })` on bash and file-edit observations ([`src/hooks/use-auto-refresh-files-on-edit.ts#L136-L138`](https://github.com/OpenHands/OpenHands/blob/d5dcd45d1c3f798fce782833029476a2b371e051/src/hooks/use-auto-refresh-files-on-edit.ts#L136-L138)).

The Overview treats an error the same as zero:

[`src/components/features/conversation/conversation-overview-git-section.tsx#L85-L93`](https://github.com/OpenHands/OpenHands/blob/d5dcd45d1c3f798fce782833029476a2b371e051/src/components/features/conversation/conversation-overview-git-section.tsx#L85-L93)

```ts
  const commitsCount = commitsQuery.isUnsupported
    ? null
    : commitsQuery.commits.length;          // [] on error -> 0
  const commitsCountLabel =
    commitsCount !== null && commitsCount > 0 ? ... : ZERO_COUNT_LABEL; // "-"
```

The unsupported-server path (404 ΓåÆ `null` ΓåÆ section hidden) is separate and works as intended. Only the non-404 failure path falls into the empty state.

## Reproduction

The test uses these real modules: the `GitCommits` route, `ConversationOverviewGitSection`, the `useUnifiedGitCommits` and `useUnifiedGetGitChanges` hooks, `AgentServerGitService` with the SDK `RemoteWorkspace` HTTP client and `callCloudProxy`, and the production `createAgentServerQueryClient()`. Stubbed boundaries:
- **HTTP** (MSW, the repo's `#/mocks/node` server): the runtime host answers `/server_info` with a version, and answers `/api/git/commits` with 500 (or 200 where noted). The Cloud App API `/git/changes` proxy returns `[]` or one change. A unit test has no real runtime.
- **Conversation identity, runtime-ready, and agent-state hooks**: these come from the websocket and conversation metadata. They only supply the "active conversation, runtime running" precondition.
- **Overview-only collaborators** (`useConversationPrimaryRepository`, `useSettings`, `useRepositoryPullRequests`): they supply a connected repository so that the Commits row renders.

```bash
git checkout d5dcd45d1c3f798fce782833029476a2b371e051
npm ci
npm run make-i18n
# save the file below as __tests__/repro-commits-failure.test.tsx
npx vitest run __tests__/repro-commits-failure.test.tsx
```

<details><summary><code>__tests__/repro-commits-failure.test.tsx</code></summary>

```tsx
import React from "react";
import { render, screen, waitFor } from "@testing-library/react";
import { QueryClientProvider } from "@tanstack/react-query";
import { MemoryRouter } from "react-router";
import { http, HttpResponse } from "msw";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { server } from "#/mocks/node";
import { createAgentServerQueryClient } from "#/query-client-config";
import {
  __resetActiveStoreForTests,
  setActiveSelection,
  setRegisteredBackends,
} from "#/api/backend-registry/active-store";
import type { Backend } from "#/api/backend-registry/types";
import GitCommits from "#/routes/commits-tab";
import { ConversationOverviewGitSection } from "#/components/features/conversation/conversation-overview-git-section";

// Conversation metadata / websocket state are separate sources, not under test.
vi.mock("#/hooks/use-conversation-id", () => ({
  useConversationId: () => ({ conversationId: "conv-1" }),
  useOptionalConversationId: () => ({ conversationId: "conv-1" }),
}));
vi.mock("#/hooks/query/use-active-conversation", () => ({
  useActiveConversation: () => ({
    data: {
      conversation_url: `${RUNTIME}/api/conversations/conv-1`,
      session_api_key: "sk",
      workspace: { working_dir: "/workspace/project" },
    },
  }),
}));
vi.mock("#/hooks/use-r
