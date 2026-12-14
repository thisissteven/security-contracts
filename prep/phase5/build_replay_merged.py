"""Build the merged 40-case replay report from the two 20-case reports.

Reads replay_report.html (20 fixes in review) and replay_report_official.html
(20 merged fixes), keeps their metadata, test tables and raw logs, replaces the
per-case headings with continuous prose, and drops the Limits and Sources
sections.

Run from the folder that holds both source reports:

    python build_replay_merged.py
"""

import re

SRC_REVIEW = "replay_report.html"
SRC_MERGED = "replay_report_official.html"
OUT = "replay_report_merged.html"

CASE_RE = re.compile(r'<section class="case" id="([^"]+)">(.*?)\n</section>', re.S)
H3_RE = re.compile(
    r'<h3><span class="num">([^<]+)</span>\s*<code>([^<]+)</code>\s*—\s*(.*?)</h3>',
    re.S,
)
META_RE = re.compile(r'<p class="case-meta">(.*?)</p>', re.S)
STYLE_RE = re.compile(r"<style>(.*?)</style>", re.S)
TBODY_RE = re.compile(r'<section id="results">.*?<tbody>(.*?)</tbody>', re.S)

PROSE = {}


def P(*paragraphs):
    return list(paragraphs)


PROSE["AIDER-882"] = P(
    "A user asks Aider to create a new file, Aider commits it, and then the user runs "
    "<code>/undo</code>. Undo stops with a Git error because the file it is restoring did "
    "not exist in the previous commit, so the undo never completes and the workspace can be "
    "left half-changed. To see it, make a new file in a Git repository, let Aider commit it, "
    "and run <code>/undo</code>.",
    "Undo should either restore the previous commit completely or refuse without changing "
    "any files. The cause is that undo copies every file in the commit back from the commit "
    "before it; a file that was just added has no version there, so Git rejects that copy, "
    "and the error is not caught. Files restored before the error may already have changed. "
    "The fix recognises a commit whose files cannot be safely undone, such as newly added "
    "files or files with unsaved changes, and refuses with a clear message, and it also "
    "handles the first commit in a repository. Undo still restores a commit that only "
    "changes existing files.",
)

PROSE["AIDER-5874"] = P(
    "With undo replies turned on (<code>send_undo_reply=true</code>), <code>/undo</code> "
    "reverts the file but never tells the model that it happened, so the model's history "
    "still shows the edit as applied. That means the model can immediately redo the change "
    "you just undid, because nothing told it the change was reversed. To see it, turn on undo "
    "replies, have the model edit a file, run <code>/undo</code>, and send another prompt.",
    "The model should receive the usual message saying the change was undone before the next "
    "prompt. The cause is that the undo command builds that message but the command system "
    "does not pass it back to the chat; only what a command returns is added to the model's "
    "history, so the message is lost. The fix returns the undo message from the command so it "
    "is added to the conversation. With undo replies off, the number of model requests is "
    "unchanged and the file is still reset.",
)

PROSE["AIDER-5878"] = P(
    "Typing <code>/code</code> with no prompt switches to code mode but summarises and "
    "replaces the chat history, while the separate <code>/chat-mode code</code> command keeps "
    "the history intact. An ordinary mode switch therefore replaces the detailed conversation "
    "with a summary, and earlier context is lost. To see it, have a conversation in ask mode "
    "and then run <code>/code</code> with no arguments.",
    "The session should switch to code mode and keep the conversation as it is. The cause is "
    "that an empty <code>/code</code> reaches the chat-mode command in a way that turns on "
    "summarisation, whereas <code>/chat-mode code</code> takes the normal path. The fix sends "
    "empty and whitespace-only <code>/code</code> through the same path as "
    "<code>/chat-mode code</code>. <code>/chat-mode code</code> and <code>/code</code> with a "
    "prompt still keep the history.",
)

PROSE["AIDER-5689"] = P(
    "If the background summarisation step fails, the session's saved history is replaced with "
    "an empty list, and the conversation continues without any earlier messages. A temporary "
    "summary failure therefore loses the entire conversation, not just the summary. To see "
    "it, let a conversation grow enough to trigger background summarisation, make the "
    "summariser fail, and wait for the background step to finish.",
    "A failed summary should keep the original history and show a warning. The cause is that "
    "when summarisation fails, the background job leaves its result empty, and the step that "
    "saves the summary treats that empty result as valid and replaces the history with it. The "
    "fix keeps the original messages as a fallback when summarisation fails, while a later "
    "successful summary still replaces the history, and a history that changed during "
    "summarisation is still protected.",
)

PROSE["AIDER-6048"] = P(
    "With <code>--restore-chat-history</code>, restored assistant messages lose any line that "
    "starts with <code>#</code>, such as <code># Summary</code> or a Python comment written at "
    "the start of a line. The restored conversation is not the one that was saved; headings "
    "and comments silently disappear, so the model sees different content. To see it, save a "
    "chat whose assistant reply contains a heading or a comment line, then start Aider with "
    "<code>--restore-chat-history</code>.",
    "Only the session header should be removed; message content should be restored exactly. "
    "The cause is that the code reading the saved chat treats every line beginning with "
    "<code>#</code> as the session heading and cannot tell the real header from a heading or "
    "comment inside a message. The fix skips only the actual session heading and preserves the "
    "other lines, so the real header is still removed.",
)

PROSE["AIDER-5410"] = P(
    "If a saved chat ends with tool output, a line beginning with <code>&gt;</code>, restoring "
    "it with tools included drops that last line. The model then sees an incomplete record, "
    "because the last tool result disappears from the restored context. To see it, save a chat "
    "whose final line is tool output and restore it with tool output included.",
    "The final tool line should be present in the restored history. The cause is that at the "
    "end of the file the code saves the message text it has collected so far but forgets the "
    "tool output it is holding, so that last piece is never written. The fix also writes the "
    "held tool output when the file ends. Histories that do not end in tool output, and "
    "restores with tools excluded, behave as before.",
)

PROSE["AIDER-6017"] = P(
    "Check out an older commit instead of a branch, stage an edit, edit the file again, and "
    "restore it to its committed content; the commit message Aider writes still describes the "
    "intermediate edit and shows two changes that cancel out. The message can therefore "
    "describe content that is no longer present, and a clean, restored file can still look "
    "modified in the changes used to write it.",
    "The message should describe only the change that actually remains, and after the restore "
    "there is no change at all. The cause is that Aider adds together the unstaged and staged "
    "changes instead of comparing the files with the last commit, so the two sets still "
    "contain the staged edit and its reversal. When there is a commit to compare against, the "
    "fix compares the files with the last commit, as it already does on a branch, while "
    "repositories with no commits keep the old fallback. Attached HEAD, filename filtering, "
    "and repositories without commits behave as before.",
)

PROSE["AIDER-5845"] = P(
    "When changed files have names like <code>café.py</code>, Aider receives quoted strings "
    'such as <code>"caf\\303\\251.py"</code> instead of the real path, so it can miss those '
    "files or fail to match them during a commit or undo. Changes to files with accented or "
    "non-Latin names can be left out of a commit or undo, or attributed to the wrong file. To "
    "see it, turn on Git's quoting of unusual file names (<code>core.quotePath=true</code>), "
    "change a file whose name is not plain ASCII, and ask Aider to commit or undo.",
    "Aider should see the real Unicode path and handle the file normally. The cause is that "
    "<code>git diff --name-only</code> escapes non-ASCII names by default, and Aider parses "
    "that quoted text as if it were the filename. The fix asks Git to separate names with a "
    "null character instead of quoting them and reads that list for both staged and unstaged "
    "changes. Plain ASCII paths and empty repositories behave as before.",
)

PROSE["AIDER-5085"] = P(
    "If the file Git uses to record staged changes (<code>.git/index</code>) is truncated or "
    "malformed, Aider stops at startup with <code>struct.error: unpack requires a buffer of 8 "
    "bytes</code> and a raw traceback. Aider will not start in that repository, and the "
    "traceback gives no useful explanation of what is wrong or how to fix it. To see it, "
    "damage the <code>.git/index</code> file, for example by cutting it short, and start Aider "
    "in that repository.",
    "Aider should report that the repository is corrupt, using its existing "
    "repository-corruption message. The cause is that Aider reads the staging file while "
    "checking the repository, a damaged file makes the low-level reader raise a Python "
    "<code>struct.error</code>, and the existing corruption check does not catch it. The fix "
    "catches non-Git errors during the changed-file check and reports the repository as "
    "corrupt instead of crashing. Healthy repositories and the existing Git corruption cases "
    "follow the same path as before.",
)

PROSE["AIDER-5987"] = P(
    "In a repository where <code>git user.name</code> is not set, asking Aider to commit "
    "raises an uncaught <code>GitCommandError</code>; the edit is applied, but no commit is "
    "made and the usual \u201cUnable to commit\u201d message never appears. The work is left "
    "uncommitted, and you get a stack trace instead of an actionable message. To see it, use a "
    "repository with no Git user name set, such as a dotfiles repository, and ask Aider to "
    "make a change that results in a commit.",
    "Aider should fall back to the configured author identity, or report that it cannot "
    "commit, without crashing. The cause is that the code reads the existing "
    "<code>user.name</code> and <code>user.email</code> before entering the error handling "
    "that protects the rest of the commit, so when the read fails nothing catches it. The fix "
    "reads both values with error handling in place and falls back to the author and committer "
    "identity Aider already has. Normal user-name attribution and co-author handling are "
    "unchanged.",
)

PROSE["OPENCODE-39736"] = P(
    "Start an assistant reply, send a follow-up message while it is still running, interrupt, "
    "and run <code>/undo</code>. Undo reports <code>Message not found: &lt;id&gt;</code> and "
    "the latest visible message stays in the conversation, so the message you tried to undo "
    "remains and the interface and the session disagree about what can be undone.",
    "Undo should remove the latest visible message, or clearly say that it cannot yet be "
    "undone. The cause is that the interface lets you undo a message the session has not saved "
    "yet; the session only knows about saved messages, so it cannot find the one the interface "
    "points to. The fix handles messages that are still waiting to be saved: it removes them "
    "from the queue instead of looking for them in saved history, and finishing the undo "
    "clears only those waiting messages. A message that was fully delivered still undoes "
    "normally; a message waiting its turn is withdrawn; another session's waiting messages are "
    "untouched.",
)

PROSE["OPENCODE-54150"] = P(
    "Send a prompt, run <code>/undo</code> before the reply starts, then edit the restored text "
    "and send it again. The text comes back in the input box, but the next request still "
    "includes the message, and resending can create duplicate entries, so the model sees the "
    "turn you thought you removed and can refer to it.",
    "The undone turn should be gone from the next request, and the resend should appear once. "
    "The cause is that the interface decides what to cancel from a local copy that is behind "
    "the session, and it treats a successful cancel response as proof that the prompt was "
    "withdrawn even when the prompt had already been sent. The fix waits for the send to "
    "finish, cancels the message, then checks whether it was actually withdrawn or already "
    "delivered, and the undo result now says which happened. Undo after the reply starts or "
    "finishes still removes the turn, and an undo started while a prompt is still waiting to "
    "send still withdraws it.",
)

PROSE["OPENCODE-56667"] = P(
    "After <code>/undo</code>, running a shell command shows no output, no spinner, and no "
    "error. The problem survives a restart and clears only after you send a normal chat "
    "message, so the session looks broken after an undo and shell input seems to do nothing "
    "until unrelated chat work completes. To see it, run a shell command, let the agent edit a "
    "tracked file, run <code>/undo</code>, and then run another shell command.",
    "The shell output should appear as usual. The cause is that a shell command does not "
    "finish the undo that is still in progress; the command runs and its output is saved, but "
    "the interface keeps it hidden behind the undo until a chat turn finishes that undo. The "
    "fix finishes the unfinished undo after the shell starts successfully, before saving shell "
    "history, and if the shell fails to start, undo and redo stay available. Shell before undo "
    "works, a failed shell start keeps undo and redo, and reload keeps a redo performed while "
    "the shell was starting.",
)

PROSE["OPENCODE-61550"] = P(
    "Change the project rule in <code>AGENTS.md</code> twice while chatting (say \u201cUse "
    "tabs\u201d, then \u201cUse spaces\u201d, and finally \u201cUse two-space indents\u201d) "
    "and fork from the prompt sent under the second rule. The fork copies the messages up to that "
    "prompt, but it takes the rule as it is now, the third one; the copied history still "
    "contains the old note saying the second rule replaced the first, and the model can follow "
    "the second rule. A fork can therefore behave as if an outdated rule were current, even "
    "though it inherited the newest one. To see it, send a prompt under \u201cUse tabs\u201d, "
    "change the rule to \u201cUse spaces\u201d and send another, change it to \u201cUse "
    "two-space indents\u201d and send a third, then fork from the second prompt and continue.",
    "The fork should follow only the current rule, \u201cUse two-space indents\u201d. The "
    "cause is that a fork copies the conversation, not the old rule state; it takes the "
    "parent's current rules because <code>AGENTS.md</code> on disk has changed since that "
    "prompt, and the older \u201cthe second rule replaced the first\u201d note is copied with "
    "the messages but nothing marks it as out of date, while the note that would correct it "
    "came after the fork point. The model sees the third rule in the starting instructions and "
    "the second rule in a later note, and can follow the second. The fix marks the copied "
    "older notes as replaced, keeps their IDs so fork and redo still work, and leaves them out "
    "of what the model sees. Rule changes made after the fork are still delivered, and other "
    "messages and IDs are preserved.",
)

PROSE["OPENCODE-62027"] = P(
    "After undoing to an earlier point, the next request contains the current project rule but "
    "also an older message saying a different rule replaced it, so the model can follow the "
    "older one and behave in a way that contradicts the rule actually in effect. To see it, "
    "put a rule in the project's <code>AGENTS.md</code> and send a prompt, change the rule and "
    "send another, change it again and send a third, then undo back to the second prompt and "
    "continue.",
    "The request should contain only the rule that was current at the undo point. The cause is "
    "that undo rebuilds the current rules but does not remove older \u201cthis rule replaced "
    "the previous one\u201d messages from before the undo point, so those messages remain in "
    "what the model sees and can look like the latest word. When undo replaces the rules, the "
    "fix marks the older messages as no longer current and leaves them out of what the model "
    "sees, while keeping their IDs so redo and forks still work. Undos that keep the same rule "
    "still deliver valid updates, and other messages and IDs are preserved.",
)

PROSE["OPENCODE-62138"] = P(
    "After <code>/undo</code>, running <code>/goal OBJECTIVE</code> marks the goal as active "
    "but never starts it, so you have to clear the session and start again by hand, and the "
    "goal looks active while nothing happens. To see it, finish two prompts, undo back to the "
    "first prompt, and run <code>/goal OBJECTIVE</code>.",
    "The goal should start, and the undo in progress should be finished first. The cause is "
    "that new work is paused while an undo is in progress, and the goal command does not "
    "finish that undo before adding the goal to the work queue; finishing the undo afterwards "
    "would delete the goal, so the command does nothing. The fix finishes the undo inside the "
    "goal command, only in the two commands that start work, and re-reads the session before "
    "finishing it. Commands that do not start work and pausing an active goal leave the undo "
    "untouched, while resuming a paused goal completes the undo and finishes.",
)

PROSE["OPENCODE-63282"] = P(
    "A session can end up pointing at a message that no longer exists. Every later prompt then "
    "fails with <code>Revert boundary message not found</code>, and the session stays blocked "
    "even after a restart, so deleting it is the only way out. This is a timing problem that "
    "cannot be triggered reliably by hand: the test starts an undo and a commit so that the "
    "undo is recorded after the commit has removed the message it points to, then sends "
    "another prompt.",
    "A completed undo should leave no reference to a deleted message. The cause is that the "
    "undo records its target after checking that the message exists, but a commit can delete "
    "that message in between, and the delayed save then restores a reference to the deleted "
    "message. The fix only records the undo if the target message still exists and clears the "
    "reference when a commit finds it gone. Normal undo and commit sequences are unchanged, "
    "and sessions blocked by an older build recover once the fixed build completes the missing "
    "undo.",
)

PROSE["OPENCODE-61189"] = P(
    "After a revert, the app can hide the wrong messages, or a completed revert can drop the "
    "whole loaded transcript, and reloading does not fix it until the next prompt is sent and "
    "saved. The conversation on screen no longer matches the conversation the session has: "
    "messages can disappear or be grouped into the wrong turn. To see it, create a "
    "conversation whose message IDs do not sort in the order the messages were sent, for "
    "example by forking it or by sending two messages in the same millisecond, then revert to "
    "an earlier message and finish the revert.",
    "The app should hide exactly the reverted messages and keep the rest. The cause is that "
    "the app compares message IDs as text while the session stores the real order separately; "
    "for example <code>..._10</code> sorts before <code>..._9</code>, so the cut lands at the "
    "wrong message, or at the very start, which hides everything. The fix adds one small "
    "shared function that finds the message's position in the loaded list and cuts the list "
    "there, and it is used in the app, the client library, and the terminal interface. "
    "Normally ordered IDs behave as before, and when the target is absent and the whole "
    "history is loaded, nothing is cut.",
)

PROSE["OPENCODE-37751"] = P(
    "A session can start or resume the model while an undo is still in progress. The model "
    "runs on the code as it was before the undo, and a new message can be saved before the "
    "undo finishes, so the workspace can end up matching neither the old state nor the new one "
    "and the next message can interleave with the undo. To see it, start a reply, start an "
    "undo, and resume the session before the undo finishes.",
    "No model work should start until the undo in progress has finished. The cause is that the "
    "code that pauses work during an undo and the code that checks whether it is safe to "
    "resume do not use the same internal guard, so a wake-up can slip through between them. "
    "The fix pauses work while an undo is in progress, uses the same guard for both checks, "
    "and reloads the undo target when the work is ready to finish. Other sessions remain "
    "independent, preparing a prompt stays outside the guard, and normal runs and background "
    "work still recover as before.",
)

PROSE["OPENCODE-44357"] = P(
    "After <code>/undo</code>, quickly submitting the restored prompt can be swept into the "
    "undo that is still finishing. The interface says two messages were reverted, and the new "
    "instruction disappears, so the replacement prompt is lost and you have to type it again, "
    "possibly without noticing. To see it, run <code>/undo</code>, immediately submit the "
    "restored prompt, and let the undo finish.",
    "The resubmitted prompt should survive as new work and appear once. The cause is that the "
    "undo can remove a replacement message that is still waiting to be saved, and the app also "
    "hides messages by comparing IDs as text, which can hide the replacement. The fix keeps "
    "the replacement message, cuts the list at the undo point, reloads messages that are still "
    "waiting, and ignores old responses. Messages not involved in the undo, conversations that "
    "were never opened, and cache cleanup behave as before.",
)

PROSE["AIDER-a9fe4532c"] = P(
    "Aider adds a file that matches <code>.aiderignore</code> when the file is named on the "
    "command line or added with <code>/add</code>. Ignored files are sent to the model and can "
    "be edited, so a rule the user wrote to protect a file is silently bypassed. To see it, "
    "create <code>.aiderignore</code> containing <code>secret.txt</code>, then start Aider "
    "with <code>aider secret.txt</code> or run <code>/add secret.txt</code> in a session.",
    "A file covered by <code>.aiderignore</code> must not enter the chat, whether it is passed "
    "at startup or added later. The cause is that the coder adds initial filenames to its list "
    "before it constructs the repository object, so the ignore filter never sees them, and "
    "<code>/add</code> also expands paths without consulting the filter. The fix constructs "
    "the repository first and passes the initial filenames through the ignore filter, and "
    "makes <code>/add</code> skip any path that filter rejects; the repository search also "
    "tolerates a missing path instead of raising. Ordinary files that do not match "
    "<code>.aiderignore</code> are still added, because the filter only rejects matching paths.",
)

PROSE["AIDER-c1e55614"] = P(
    "<code>/undo</code> reports that the last commit was not made by Aider even though its "
    "hash is the commit Aider recorded for the session. A user who changed their Git name "
    "cannot undo an Aider commit, and the suggested command is a hard reset that discards "
    "work. To see it, set a Git author name that does not end in <code>(aider)</code>, let "
    "Aider make a commit, and run <code>/undo</code>.",
    "Undo must accept the exact commit Aider recorded for this chat, regardless of how Git "
    "renders the author name. The cause is that the undo check requires both the recorded "
    "commit hash and an author name ending in <code>(aider)</code>, and that suffix is not a "
    "durable record of authorship. The fix drops the author-name test and decides ownership "
    "from the recorded commit hash alone. A commit that this chat did not record is still "
    "refused; only the name-based part of the check is removed.",
)

PROSE["AIDER-a57d9e55"] = P(
    "Starting Aider with a new project name raises an uncaught <code>OSError</code> when the "
    "home or project directory cannot be created. Aider terminates before the session starts, "
    "and the user sees a Python traceback instead of the reason. To see it, make the target "
    "home or project directory unwritable, start Aider, and choose a new project name.",
    "A directory that cannot be created must produce a reported error and a controlled exit, "
    "not a traceback. The cause is that the startup routine calls <code>mkdir</code> and "
    "<code>chdir</code> without handling <code>OSError</code> on either the existing-project "
    "path or the new-project path. The fix wraps both directory-creation paths and reports "
    "\u201cError creating directory\u201d, returning nothing so startup can stop cleanly. A "
    "writable directory still becomes the working directory and is returned as before.",
)

PROSE["AIDER-1a5a6186"] = P(
    "When <code>git</code> is missing from <code>PATH</code>, starting Aider in a directory "
    "that is not a repository raises <code>GitCommandNotFound</code>, and Aider exits with a "
    "traceback instead of reporting that it cannot create a repository. Aider cannot start on "
    "a machine without Git, and the user gets an internal traceback rather than an actionable "
    "message. To see it, remove <code>git</code> from <code>PATH</code> and start Aider in a "
    "directory that is not a repository.",
    "A missing Git binary must be reported as a normal startup error, without an uncaught "
    "exception. The cause is that the repository-creation code catches only one Git error "
    "class, while <code>GitCommandNotFound</code> is a different class and escapes. The fix "
    "catches both and reports \u201cUnable to create git repo\u201d. A repository that can be "
    "created still starts normally; only the missing-binary path changes.",
)

PROSE["AIDER-e8e1bd55"] = P(
    "An edit block that creates a new file next to an existing file is applied to the existing "
    "file instead, and the new file is never created. The requested file is missing, and an "
    "unrelated file in the same directory is modified instead. To see it, put "
    "<code>path/to/a/file1.txt</code> in the chat, then emit a new-file block for "
    "<code>path/to/a/file2.txt</code> with an empty search section.",
    "A block with an empty search section is a file creation and must not be redirected to an "
    "existing file. The cause is that the parser always passes the list of chat files to the "
    "name matcher, so the fuzzy matcher prefers the existing sibling over the new name. The "
    "fix detects the divider after the search marker and resolves the name without that list, "
    "marking the block as a new file. Ordinary edit blocks still resolve to the existing file "
    "named in the block.",
)

PROSE["AIDER-c71a92ac"] = P(
    "A request to create a new file fails, and the edit is retried against an unrelated file "
    "already in the chat. The file is not created, and the retry can modify the wrong file. To "
    "see it, keep another file in the chat and ask Aider to create a new file with an empty "
    "search section.",
    "A new-file block must succeed when its original content is empty and another file happens "
    "to be in the chat. The cause is that an empty replacement result is treated as a failed "
    "replacement, even when the block is a legitimate new file whose original content is "
    "empty. The fix enters the fallback loop only when the original content is non-empty, so a "
    "new file with empty original content is written directly. A genuine failed replacement "
    "still tries the other files in the chat.",
)

PROSE["AIDER-5c92491b"] = P(
    "A repository whose paths cannot be decoded raises <code>UnicodeDecodeError</code>, and "
    "Aider prints the raw codec error instead of a clear repository message. Startup fails with "
    "a codec error, and the user is not told that the repository path encoding is the cause. To "
    "see it, create a repository path that is not valid UTF-8 and run the repository sanity "
    "check.",
    "An undecodable path must be reported with the expected filesystem encoding and must not "
    "surface as an internal traceback. The cause is that the sanity check catches Git errors "
    "but not <code>UnicodeDecodeError</code>, which is raised while GitPython decodes paths. "
    "The fix catches <code>UnicodeDecodeError</code> separately and reports the expected "
    "encoding plus the internal error. A valid repository still passes the check, and other "
    "Git errors keep their existing handling.",
)

PROSE["AIDER-bc1272f0"] = P(
    "<code>aider --file not_in_git.txt</code> adds the file to the chat although "
    "<code>.gitignore</code> excludes it. An ignored file is sent to the model, and the warning "
    "is contradicted by the file being present. To see it, initialise a repository, add "
    "<code>not_in_git.txt</code> to <code>.gitignore</code>, and run "
    "<code>aider --file not_in_git.txt</code>.",
    "A file that Git ignores must not be admitted merely because it was named on the command "
    "line. The cause is that the ignore branch prints a warning but does not skip the file, so "
    "it is still added to the chat. The fix skips the file after the warning. A tracked file "
    "still loads through <code>--file</code>, and <code>--no-gitignore</code> still opts out "
    "of the filter.",
)

PROSE["AIDER-bfaad12c"] = P(
    "In a repository with a file in a single-byte encoding such as Latin-1, asking for the "
    "diffs returns text that cannot be encoded as UTF-8, and the turn fails before the model "
    "sees the diff. The user cannot work with the repository. To see it, create a repository "
    "with a file in a single-byte encoding and request the diffs.",
    "Every diff Aider sends to the model must be encodable as UTF-8, whatever encoding the "
    "repository uses. The cause is that <code>git diff</code> is decoded with the default text "
    "decoding rather than the repository's own encoding, which leaves surrogate escapes in the "
    "string. The fix requests bytes and decodes them with the repository's encoding in all "
    "three diff paths. UTF-8 repositories produce the same diffs as before; only the decode "
    "step changes.",
)

PROSE["AIDER-66e9c383"] = P(
    "The name matcher returns <code>file3.py</code> when the only known file is "
    "<code>dir/file3.py</code>, so the edit block targets a path that does not exist. The block "
    "is applied to the wrong path or fails, and the user has to correct the file name by hand. "
    "To see it, set the known files to <code>dir/file3.py</code> and call the matcher with a "
    "fence containing <code>file3.py</code>.",
    "When a known file matches the written name, the matcher must return that known path. The "
    "cause is that the function returns a single candidate immediately, before exact and fuzzy "
    "matching, and its fuzzy cutoff is low enough to accept a partial name. The fix removes "
    "the single-candidate shortcut, raises the cutoff, and only falls back to the first "
    "candidate after matching. Exact names and unambiguous fuzzy matches still resolve, and an "
    "unknown name does not invent a path.",
)

PROSE["OPENCODE-c29392d085"] = P(
    "When a bash tool is aborted, the model receives only \u201cTool execution aborted\u201d, "
    "and the output produced before the abort is lost. The model loses the evidence it asked "
    "for and may repeat the command or draw the wrong conclusion. To see it, start a "
    "long-running shell command, cancel the turn while it runs, and inspect the tool result "
    "sent back to the model.",
    "Output produced before an abort must remain available to the model, while the turn still "
    "reports that it was interrupted. The cause is that cleanup marks every unfinished tool as "
    "an error with no output, and the conversion to model messages maps every error part to an "
    "error output. The fix marks interrupted tools in metadata, keeps their partial output, and "
    "sends it as available output when it is a string. An interrupted tool with no captured "
    "output still reports an error rather than a fabricated result.",
)

PROSE["OPENCODE-ca28dd02ec"] = P(
    "After compaction, the most recent turns are missing or paraphrased, and repeated "
    "compactions lose more of the tail. The model continues without the latest exchange, and "
    "later compactions compound the loss. To see it, run compaction with a recent-turn count "
    "and a recent-token budget set, then inspect the messages kept after the summary and the "
    "input to the summary.",
    "The configured recent turns must survive compaction verbatim and must not be folded into "
    "the summary. The cause is that the tail was turned into text inside the summary prompt "
    "rather than retained, and the filter that removes compacted messages had no stable "
    "message ID at which to cut. The fix records the ID of the first retained message, keeps "
    "the tail verbatim, filters from that ID, and stops putting the tail into the summary "
    "prompt. With the recent-turn count set to zero, no tail is retained, and the head is "
    "still summarised as before.",
)

PROSE["OPENCODE-e76cf967e6"] = P(
    "If cancellation arrives while the processor is being created, the assistant message "
    "keeps no completion time and no error, so later readers see an unfinished turn. The "
    "session is left with an assistant message that never completes, and the next turn sees "
    "stale state. To see it, make the processor's creation wait, then cancel the prompt while "
    "it is waiting.",
    "Every assistant message that was started must be completed or marked failed before the "
    "turn ends. The cause is that finalisation is attached to the processing effect but not to "
    "processor creation, so an interrupt during creation bypasses it. The fix wraps both "
    "processor creation and the turn effect so that an interrupt sets an abort error and a "
    "completion time. A normal turn still completes once and records its own completion time.",
)

PROSE["OPENCODE-748fcb7ebd"] = P(
    "After an abort, the session issues another model request even though the last assistant "
    "message contains only tools that cleanup already marked as interrupted. The session loops "
    "after an abort, spending another request and re-entering work the user cancelled. To see "
    "it, interrupt a tool call and let the run loop check whether the last assistant message "
    "has pending tools.",
    "An interrupted orphan tool must not be treated as work that still needs a model response. "
    "The cause is that the check counts every non-provider tool part, including error parts "
    "that cleanup marked as interrupted. The fix excludes parts whose state is an error and "
    "whose metadata marks them interrupted, and logs the orphan on exit. A genuinely pending "
    "tool still keeps the loop running so its result can be sent back.",
)

PROSE["OPENCODE-5970c12d90"] = P(
    "When a terminal run reconnects to an existing session, the scrollback starts empty; "
    "earlier messages and events buffered during startup never appear. The user sees a blank "
    "or partial conversation and cannot tell what happened before reconnecting. To see it, "
    "start an interactive run against a session that already has history and inspect the "
    "scrollback after startup.",
    "A resumed session must show the saved history and must apply every event that arrived "
    "during startup exactly once. The cause is that startup fetched only a small subagent "
    "window and did not replay saved messages or buffer live events until the tab was known. "
    "The fix fetches and reduces saved history, buffers live events during startup, and "
    "applies them once the tab is known, with a configurable replay limit. A fresh session "
    "with no history still starts empty, and replay is limited to the configured number of "
    "messages.",
)

PROSE["OPENCODE-42a3cf9645"] = P(
    "After a revert is staged, sending a new prompt starts from the old post-boundary history "
    "instead of the reverted boundary. The model answers from history the user reverted, and "
    "the revert is effectively bypassed. To see it, stage a revert and call the session's "
    "prompt path without committing the revert.",
    "A staged revert must be committed before new input is admitted, or the prompt must be "
    "refused. The cause is that prompt handling fetches the session but ignores the staged "
    "revert, so the boundary is not applied before the prompt is resolved. The fix commits a "
    "staged revert before resolving the prompt. A prompt with no staged revert still resolves "
    "against the current session.",
)

PROSE["OPENCODE-a2dcf2dff0"] = P(
    "After a restart, a completed or failed background shell is recorded but the session stays "
    "idle, so the model never sees the result. The session remains idle after restart, and the "
    "background result is never delivered. To see it, save a shell outcome before its "
    "completion notification, then restart and run suspended-session recovery.",
    "A recovered shell outcome must wake the owning session exactly once, and must not bypass "
    "a claimed owner's restart budget. The cause is that recovery always passed \u201cdo not "
    "resume\u201d, and child claims were released before the suspended set was computed. The "
    "fix includes child sessions in the suspended set, releases claims after that set is "
    "built, admits shell outcomes before subagents, and passes \u201cdo not resume\u201d only "
    "when the session is suspended. A session that is still active is not resumed twice, and a "
    "claimed owner keeps its restart budget.",
)

PROSE["OPENCODE-d484f070d1"] = P(
    "Reading <code>foo bar.txt</code> fails when the real name contains a non-breaking space; "
    "the tool reports the file as missing. The agent cannot read a file the user can see and "
    "may conclude that it does not exist. To see it, create a file whose name contains a "
    "non-breaking space and call read with the same name written with an ordinary space.",
    "A unique sibling that differs only in non-breaking spaces may be recovered; an ambiguous "
    "match or a directory must not be. The cause is that the read tool resolves the literal "
    "path and only handles a missing file by reporting it. The fix, on a missing file, tries an "
    "alternate path with non-breaking spaces normalised, resolves and authorises it, and "
    "returns the actual path, while rejecting ambiguous matches and directories. Ambiguous "
    "matches and directories are still reported as missing, so no arbitrary file is opened.",
)

PROSE["OPENCODE-820c984d47"] = P(
    "When the provider rejects a request because the context is too long, the turn fails "
    "instead of compacting once and retrying. Long sessions fail at the first overflow instead "
    "of recovering, and the user must start over. To see it, configure a small context window "
    "and run a prompt that exceeds it so the provider returns an overflow error.",
    "A context overflow may trigger one compaction and one retry; a second overflow must be "
    "reported, and a failed summary must preserve the original error. The cause is that the "
    "runner had no overflow classification and no path to compact after an overflow, so "
    "provider errors were surfaced as ordinary failures. The fix adds provider-error "
    "classification, a compact-after-overflow step, and a turn transition that rebuilds once "
    "after compaction, publishing the original overflow when recovery fails. Non-overflow "
    "provider errors are still reported without compaction, and an interrupted recovery does "
    "not publish a summary.",
)

PROSE["OPENCODE-49593c1ec4"] = P(
    "When the provider stream is interrupted during partial text, reasoning, or tool input, "
    "the step is not closed, so dangling parts remain and no failure event is published. The "
    "transcript keeps an open step, and later turns may wait for a step that will never "
    "finish. To see it, abort the provider stream during a partial text, reasoning, or "
    "tool-input delta, then inspect the step state and events.",
    "An interrupted step must be closed exactly once, with the partial content settled and a "
    "failure event recorded. The cause is that the stream published a step failure directly "
    "without closing the active assistant, and the event publisher did not track an active "
    "assistant. The fix flushes and publishes the failure once, tracks whether an assistant is "
    "active, calls it on provider error and interruption, and omits empty assistant turns when "
    "rebuilding messages. A completed step is closed once and does not receive a second "
    "failure event.",
)


def parse_cases(path):
    text = open(path, encoding="utf-8").read()
    cases = []
    for m in CASE_RE.finditer(text):
        anchor, block = m.group(1), m.group(2)
        h3 = H3_RE.search(block)
        meta = META_RE.search(block)
        chunk = block[h3.end():]
        chunks = re.split(r"<h4>(.*?)</h4>\n", chunk)
        secs = {}
        for i in range(1, len(chunks), 2):
            secs[chunks[i].strip()] = chunks[i + 1].strip()
        test = secs.get("Test evidence", "")
        controls = secs.get("Other behavior checked", "")
        table = re.search(r'<div class="table-wrap">.*?</div>', test, re.S)
        note = re.search(r'<p class="replay-note">.*?</p>', test, re.S)
        details = re.search(r"<details>.*?</details>", controls, re.S)
        cases.append({
            "anchor": anchor,
            "id": h3.group(2).strip(),
            "title": h3.group(3).strip(),
            "meta": meta.group(1).strip(),
            "table": table.group(0) if table else "",
            "note": note.group(0) if note else "",
            "details": details.group(0) if details else "",
        })
    return cases, text


def results_rows(text, offset):
    rows = TBODY_RE.search(text).group(1)
    if offset:
        rows = re.sub(
            r'<td class="num">(\d+)</td>',
            lambda m: '<td class="num">%d</td>' % (int(m.group(1)) + offset),
            rows,
        )
    return rows.strip()


review, review_text = parse_cases(SRC_REVIEW)
merged, merged_text = parse_cases(SRC_MERGED)

css = STYLE_RE.search(review_text).group(1)
css += """
.part{font-size:.8rem;letter-spacing:.09em;text-transform:uppercase;color:#57606a;font-weight:600;margin:52px 0 4px;padding-top:22px;border-top:1px solid #afb8c1}
.case + .part{margin-top:56px}
.evidence-label{font-size:.78rem;letter-spacing:.06em;text-transform:uppercase;color:#57606a;font-weight:600;margin:20px 0 6px}
"""


def case_block(case, number):
    prose = PROSE[case["id"]]
    paragraphs = "\n  ".join("<p>%s</p>" % p for p in prose)
    parts = [
        '<section class="case" id="%s">' % case["anchor"],
        '  <h3><span class="num">5.%d</span> <code>%s</code> — %s</h3>'
        % (number, case["id"], case["title"]),
        '  <p class="case-meta">%s</p>' % case["meta"],
        "  " + paragraphs,
        '  <p class="evidence-label">Test evidence</p>',
        "  " + case["table"],
    ]
    if case["note"]:
        parts.append("  " + case["note"])
    if case["details"]:
        parts.append("  " + case["details"])
    parts.append("</section>")
    return "\n".join(parts)


case_blocks = []
for i, case in enumerate(review, 1):
    case_blocks.append(case_block(case, i))
case_blocks.append('<p class="part">Part two — fixes merged into the default branch</p>')
for i, case in enumerate(merged, 21):
    case_blocks.append(case_block(case, i))

page = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Replay report: undo and restore fixes in Aider and OpenCode</title>
<style>%(css)s</style>
</head>
<body>
<main>

<header class="doc-head">
  <p class="doc-kind">Replay report</p>
  <h1>Undo, restore, and commit bugs in Aider and OpenCode</h1>
  <p class="doc-sub">Forty reported bugs in two coding assistants, each re-run on the code before its fix and on the code after it. For every case: what goes wrong, how to trigger it, why it happens, and the test output from both versions.</p>
  <p class="doc-meta">8–9 December 2026 · Windows 11 (10.0.22631.0) · 40 of 40 bugs reproduced</p>
</header>

<nav class="toc" aria-label="Contents">
  <ol>
    <li><a href="#summary">Summary</a></li>
    <li><a href="#environment">Setup</a></li>
    <li><a href="#method">How the tests were run</a></li>
    <li><a href="#results">Results table</a></li>
    <li><a href="#cases">The 40 cases</a></li>
  </ol>
</nav>

<section id="summary">
  <h2>1. Summary</h2>
  <p>This report brings together two runs of the same replay method on two coding assistants, Aider and OpenCode. The first run, on 8 December, took twenty reported fixes at different stages: one was merged into the project's default branch, fourteen were open pull requests, and five were closed without being merged. The second run, on 9 December, took twenty more fixes, all of which had been merged. In both runs the same test was run twice, once on the code from before the fix and once on the code after it. A case counts as reproduced when the test fails on the old code and passes on the new code, and all forty cases met that bar.</p>
  <p>Grade A, the label used in the underlying records, means that the failure and the fix reproduce. It does not by itself mean that the fix shipped; in the first set most of the fixes were still under review when they were replayed.</p>
  <div class="table-wrap"><table class="kv">
    <tbody>
      <tr><th>Cases</th><td>40 (20 Aider, 20 OpenCode)</td></tr>
      <tr><th>Result</th><td><strong>40 of 40 reproduced</strong></td></tr>
      <tr><th>Fix status</th><td>21 merged; 14 open pull requests; 5 closed, unmerged pull requests.</td></tr>
      <tr><th>Runs</th><td>8 December 2026, 20:37–20:45 and 9 December 2026, 14:35–15:37 (+08:00)</td></tr>
      <tr><th>System</th><td>Windows 11 (10.0.22631.0); Git 2.33.0.windows.2; Python 3.14.10; Bun 1.4.5</td></tr>
      <tr><th>What is shown</th><td>The commit tested, the test result, and the full output for each case (section 5)</td></tr>
    </tbody>
  </table></div>
</section>

<section id="environment">
  <h2>2. Setup</h2>
  <p>The runs used fresh copies of both projects in one working folder. No personal checkout, account, or login was reused. Each test builds its own temporary repository or session, so cases do not affect each other.</p>
  <div class="table-wrap"><table class="kv">
    <tbody>
      <tr><th>Operating system</th><td>Windows 11 (10.0.22631.0)</td></tr>
      <tr><th>Git</th><td>2.33.0.windows.2</td></tr>
      <tr><th>Python (Aider)</th><td>Python 3.14.10 in its own virtual environment. A small local stand-in for the <code>tree_sitter_languages</code> package was used.</td></tr>
      <tr><th>Bun (OpenCode)</th><td>1.4.5</td></tr>
      <tr><th>Working folder</th><td><code>C:\\Users\\Steven\\replay2</code></td></tr>
      <tr><th>Runs</th><td>8 December 2026, 20:37–20:45 and 9 December 2026, 14:35–15:37 (+08:00)</td></tr>
    </tbody>
  </table></div>
</section>

<section id="method">
  <h2>3. How the tests were run</h2>
  <ol>
    <li>Clone the project and check out the commit from before the fix.</li>
    <li>Copy in the test that comes with the fix, so the only difference is the product code. If the test already exists at that commit, use it as it is.</li>
    <li>Run only that one test. Record the commit, command, exit code, and output.</li>
    <li>Check out the commit after the fix and run the same command. Record the same details.</li>
    <li>Call the case <strong>Reproduced</strong> only when the old code fails for the reported reason and the new code passes.</li>
  </ol>
  <p>Only the specified test is run, not the whole project. For OpenCode, dependencies are reinstalled to match each commit; that install output is kept with the run but does not affect the result.</p>

  <h3>What the result labels mean</h3>
  <div class="table-wrap"><table>
    <thead><tr><th>Label</th><th>Meaning</th></tr></thead>
    <tbody>
      <tr><td>Reproduced</td><td>The old code failed for the reported reason, and the new code passed.</td></tr>
      <tr><td>Direction only</td><td>The old code failed and the new code passed, but the expected error text was missing.</td></tr>
      <tr><td>Failed</td><td>The old code passed, the new code failed, or the expected failure and pass did not occur.</td></tr>
      <tr><td>Setup error</td><td>A dependency was missing, tests could not start, or no tests ran.</td></tr>
      <tr><td>Error</td><td>Cloning, downloading, installing, or a Git command failed.</td></tr>
    </tbody>
  </table></div>
  <p>All 40 cases in these runs are <strong>Reproduced</strong>.</p>
</section>

<section id="results">
  <h2>4. Results table</h2>
  <p>The commit columns show the exact code each test ran against. In the first set, three OpenCode cases start from the commit that already contains the new test rather than the commit named in the pull request; the table and the case entries show which commit was used. In the second set, every starting commit is the parent of the fix commit. Test counts are repeated with each case in section 5.</p>

  <p class="part">Part one — fixes mostly still in review when replayed (20 cases)</p>
  <div class="table-wrap"><table class="results">
    <thead><tr><th>#</th><th>Case</th><th>Project</th><th>Report</th><th>Fix state</th><th>Before the fix</th><th>After the fix</th><th>Result</th></tr></thead>
    <tbody>%(rows1)s</tbody>
  </table></div>

  <p class="part">Part two — fixes merged into the default branch (20 cases)</p>
  <div class="table-wrap"><table class="results">
    <thead><tr><th>#</th><th>Case</th><th>Project</th><th>Issue / PR</th><th>Fix state</th><th>Before the fix</th><th>After the fix</th><th>Result</th></tr></thead>
    <tbody>%(rows2)s</tbody>
  </table></div>
</section>

<section id="cases">
  <h2>5. The 40 cases</h2>
  <p>The cases are grouped the same way as the results table. Each entry tells the story of one failure, then gives the test evidence: the commits that were tested, the result on each, and the full output from both runs, collapsed at the end. Output is unchanged apart from removed terminal color codes and one PowerShell error line.</p>

  <p class="part">Part one — fixes mostly still in review when replayed (20 cases)</p>
%(cases1)s

  <p class="part">Part two — fixes merged into the default branch (20 cases)</p>
%(cases2)s
</section>

<footer>
  <p>Generated 10 December 2026 from the runs of 8 and 9 December 2026. Driver: <code>build_replay_merged.py</code>.</p>
</footer>

</main>
</body>
</html>
""" % {
    "css": css,
    "rows1": results_rows(review_text, 0),
    "rows2": results_rows(merged_text, 20),
    "cases1": "\n".join(case_blocks[:20]),
    "cases2": "\n".join(case_blocks[21:]),
}

open(OUT, "w", encoding="utf-8").write(page)
print("wrote", OUT)
