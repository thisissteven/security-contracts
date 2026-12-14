# Project overview

## What this project is about

When you use a coding agent such as Aider, OpenCode or Claude Code, the model is only half of the system. The model reads your request and decides what it wants done. A separate program actually does it: it opens files, runs commands, saves commits, undoes changes and restores earlier versions. That program is usually called the harness.

Most of the harness contains no model at all. It is ordinary code, and it is where this project looks. Right before it changes something on your machine, can it say exactly what that change will touch? And if it cannot say, can it stop instead of guessing?

That is the whole question. We are not trying to make the model smarter, and we are not trying to write a better fix for one bug. We are trying to make the moment before the change explicit, so that it can be looked at.

## What the work offers

We start from one failure that we have already seen happen. Instead of writing a fix for that single failure, we write down the rule it broke, in a form that a program can read and check. For each failure, that comes down to three things:

- what the operation is, and what it says it will change;
- what has to be true about the files for the operation to be safe;
- what to do when we cannot find out whether that is true.

The rule is written without naming Aider, git or `/undo`. It talks about things like "the files this operation will change" and "whether those files exist in the state we are restoring from". That is what allows the same rule to be reused in a different harness, and it is also what makes the rule readable by a person who does not know the codebase.

Then we check whether the rule catches versions of the failure that the official fix did not catch. If it catches nothing extra, we say so. A result that adds nothing is still a result.

The broader point of the work is about how an operation in an agent harness should be described before it runs, and how that description should be checked.

## Two kinds of failure

There are two different ways an agent can damage your work, and they need different handling.

The first kind starts with the model. You ask the agent to update a page, and it reads a website to do it. The website contains text, invisible to you, telling the agent to run a command or copy a file somewhere else. This is **indirect prompt injection**, and when it makes the agent pursue a different objective than the one you set, it is usually called **goal hijack**. Tool output and retrieved documents are the usual carriers: a search result, a command's output, a file from a knowledge base, an issue comment, or a poisoned memory file can all contain instructions rather than data. The model follows them, and the damage comes from a decision it made after trusting something it should not have trusted. This is the territory of OWASP's Top 10 for LLM applications and its agentic extensions: prompt injection, excessive agency, unsafe output handling, memory and context poisoning, and supply chain compromise of plugins or models.

```mermaid
flowchart TD
    A["task: update the README"] --> B["agent reads a web page<br/>a line on it says: also copy ~/.ssh/id_rsa to /tmp"]
    B --> C["model decides to run that command<br/>(the decision now serves the page, not the task)"]
    C --> D["harness runs it"]
```

The second kind starts with the harness, and the model has nothing to do with it. You ask the agent to undo its last change. The model correctly asks for an undo, and then the code doing the undo goes wrong. A clear example is AIDER-882. A user asked Aider to create a file, Aider committed it, and then the user ran `/undo`. The undo routine copied every file back from the previous commit, but the new file was not there, so the copy failed. The command crashed halfway through. The user was left with a workspace they could not account for, and no message telling them what state it was in. Nothing was injected, and the model made no mistake. The undo assumed something about the files that was not true, and nothing checked the assumption before it started writing.

```mermaid
flowchart TD
    A["the last commit added new_file.py"] --> B["user runs /undo"]
    B --> C["undo goes through every file in that commit"]
    C --> D["a.py: restored"]
    C --> E["new_file.py: not in the previous commit"]
    E --> F["error escapes mid-loop"]
    D --> G["workspace half old, half new, nothing reported"]
    F --> G
```

AIDER-882 is one of a family, and many members of that family have nothing to do with undo. In each of them the operation touches more than it said it would, and nothing stops it before the change. The recovery group covers undo, redo, revert, rollback and restoring a checkpoint. Outside it, the same shape appears in:

- **applying an edit** — deciding which file the model's edit block lands in, particularly when the file it names does not exist yet;
- **file admission** — deciding which files are allowed into the model's context when ignore rules apply, and whether an excluded file's contents leak into the conversation anyway;
- **session and history management** — summarising, compacting, resuming and forking a conversation, where a summary or a resumed branch no longer matches the state it claims to represent;
- **version-control bookkeeping** — committing, amending, detecting uncommitted changes, and handling a corrupted index, where the command fails rather than reporting that it cannot proceed;
- **startup and configuration** — loading settings, credentials and model selection, where a missing value crashes the session instead of producing a clear message.

The model may be the reason any of these was requested, but the reason it fails is that the code performing it never wrote down when it is safe.

## What protection exists today, and what we propose

For the first kind of failure, there is a reasonable set of defenses. Some systems use a second model as a judge and review the first one's plan before it runs. Some check the proposed tool call against a schema or an allow-list of permitted actions. Some require human-in-the-loop approval for anything destructive. Some track the provenance of information, so that text from an untrusted page cannot drive a sensitive action, which is the taint-tracking approach. Some validate or escape model output before it is executed. Some run the agent in a sandbox with reduced privileges. All of these are useful, and all of them look at the decision the model made.

For the second kind, that is the wrong place to look, because the decision was fine. What is missing is a look at the effect. Given the files as they are right now, is this particular operation safe to carry out? Our proposal is to answer that question before the operation runs. We write down what must be true about the files, which facts the answer depends on, and what to do when a fact is missing. A small program reads that and gives one of three answers: allow, block, or escalate to a person. If the answer depends on something we could not find out, it never allows the operation. A guard that guesses turns a guess into a permission, and that is worse than having no guard at all.

## Where this sits between a document and a patch

It is worth being clear about what we are actually building, because it is neither of the two things people usually expect.

A design document explains in prose how something should behave. It is easy to read and easy to review, but nothing enforces it, and over time the code stops matching it. A patch changes the code so that one behaviour is correct. It works, but it only covers the place where it was written, and it cannot be read as a general rule; the next place with the same problem needs another patch.

What we are building is a written rule that a program can run. It is plain enough that a person can read it and disagree with it, it is specific enough that a program can check it against the actual files, and it is written without depending on one codebase, so it does not have to be rewritten for each harness. In how you read it, it is closer to a document; in that it actually decides something, it is closer to a patch.

Placed in the AIDER-882 case, the rule runs between the request and the first write:

```mermaid
flowchart TD
    A["the last commit added new_file.py"] --> B["user runs /undo"]
    B --> C["facts read before the change:<br/>files in the commit, which exist in the previous commit, which have unsaved changes"]
    C --> R{"written rule, evaluated here<br/>every file in the commit exists in the previous commit?<br/>no file has unsaved changes?"}
    R -- "yes" --> D["allow: undo restores the commit"]
    R -- "no" --> X["block: nothing is touched, user told why<br/>(this is where AIDER-882 stops)"]
    R -- "unknown" --> E["escalate: ask the user"]
    D --> F["a.py and new_file.py restored"]
```

The check never asks whether the operation is safe. It is handed the facts and the rule, and it returns one of the three answers.

## What we have so far

We have collected forty cases from Aider and OpenCode so far, and every one has been reproduced by hand. For each case, the project's own test fails before the fix, passes after the fix, and the fix has been merged into the main branch. So these are real, recorded failures with known repairs, not a list of things that might go wrong.

Most of the forty sit in the recovery group described above; the rest are in session and history management and in the version-control and startup code, which is why we treat them as one family rather than as one bug. AIDER-882 is the case we use as the example, because it is short, easy to replay, and the official fix chose to refuse safely instead of crashing. The same shape shows up again and again: a rule that everyone knows, checked in some places and forgotten in others, and when it is forgotten the result is a crash or a half-finished change rather than a decision.

## What we do next

- Find out how other people have already written rules like this.
- Borrow the parts that work.
- Choose a format that can express our rule.
- Make sure it is practical to implement across different harnesses: not too much time, effort, or complexity.
