# Undo, and What It Should Not Touch

## A recovery rule for coding agents · Progress report, Phases 1–5 · 9 December 2026

**In one paragraph.** Coding agents such as Aider and OpenCode can undo their own changes. When they
do, they sometimes destroy work that has nothing to do with the change being undone — files you edited
by hand, changes you had staged, commits made after the snapshot being restored. We are building a
small, checkable rule for these undo-and-restore operations, derived from failures that actually
happened, and then testing whether the same rule reaches the same verdict on a second, differently
built agent. So far we have collected and independently reproduced 20 such failures, ten in each
agent, and set them aside in two piles: the cases we learn from and the cases we will not look at
until the end. No rule has been written yet. That is the next step.

---

## 1. The problem

A coding agent is more than a language model. Around the model sits a **harness**: the program that
reads and edits files, runs commands, commits to version control, and keeps snapshots so you can go
back to an earlier state. Everything the agent can break, it breaks through the harness.

"Go back" turns out to be the dangerous part. In Aider, `/undo` was meant to roll back the agent's
last commit. It checked which files that commit touched, then reset the repository — and a reset
rewrites the whole working tree, not just those files. An unrelated file you had edited and staged was
destroyed. The fix did not change what the undo looks at; it changed what the undo is allowed to
*touch*. An OpenCode case is the mirror image: a revert deleted every file a turn had touched because
a failed lookup of the saved snapshot was read as proof that the file never existed.

Two things make this more than a bug list.

**The failures are silent.** In almost every case we collected, the operation reported success. The
user finds out later, when the work is gone. Existing automatic tests do not catch this: in the Aider
case, the test that shipped with the pre-fix code passed, because it only checked that the repository
moved back one commit — not that the user's files survived. A test passing is not the same as the
behaviour being right.

**The same mistake keeps reappearing in different agents.** Undo scopes too wide. Restore keeps a
truncated copy and calls it success. A revert leaves the tool unable to run anything afterwards. These
are recurring shapes, not one-off slips, which suggests a rule can be written once and checked
everywhere.

---

## 2. What we propose

A **recovery rule** — we call it a contract — stated in facts rather than in any one program's
internals. In plain terms, something like:

> Before restoring a workspace to an earlier checkpoint, the agent must know three things: exactly
> what will be overwritten, which files have been changed since that checkpoint, and whether the
> stored copy of the checkpoint is complete. If anything that would be overwritten changed after the
> checkpoint, refuse. If any of those three facts cannot be established, stop and ask for a decision —
> never proceed on the assumption that nothing was there.

Three properties matter, and they are why the rule is worth writing down this way.

- **It runs before the damage.** The decision uses facts that already exist at the moment of the
  operation, not afterwards.
- **It is portable.** It names facts ("what will be overwritten"), not Git commands, so another agent
  can supply the same facts from its own storage.
- **It is honest about ignorance.** Missing information never counts as permission. Most existing
  security tooling gets this wrong: when a check cannot be performed, the safe answer is "stop".

The third point is also where the research question sits. Two agents can both refuse a dangerous undo
and yet have refused for different reasons — one because it *knew* files would be lost, the other
because it could not find out. Comparing verdicts alone tells us little, so we compare verdicts
**and** reasons.

---

## 3. What already exists — and what does not

We read 24 papers before starting. Several pieces of our design are borrowed, and the report should
say so plainly, because the novelty claim has to survive a reviewer who knows this literature.

| What is already established | Where it comes from | What it means for us |
|---|---|---|
| Collecting real bugs from public trackers, with two independent coders and a reproduction requirement | *Understanding Bugs in Modern Agentic Frameworks* (ASE '26) | We reuse the method, and cannot claim it as new |
| Requiring evidence before calling something a security failure; treating "evidence unavailable" as unsafe | *HarnessSafe* | Closest prior work; must be addressed head-on |
| Recording state transfers so a failure traces to the step that broke it | *State-Transfer Auditing and Controls in the Agent Harness* | Our evidence layer is adjacent; we check, they audit |
| Contracts naming which facts a security decision depends on | *PACT* | We borrow the idea of stating trust per fact |
| Measuring security across many agent harnesses | *HarnessSecurity-Bench*, *Harness Matters* | Background for why the harness is the right unit |

Three things are genuinely missing, and together they are the thesis:

1. **Nobody derives recovery rules from failures that actually happened.** Existing rules are written
   by designers in advance, or derived for attack scenarios. None is mined from confirmed undo and
   restore bugs.
2. **Nobody says which facts must exist at the moment of recovery**, how precise they must be, and
   what the checker should do when one is missing.
3. **Nobody checks whether two different agents make the same call for the same reason** on the same
   kind of recovery failure.

So our claim is a combination claim, not a claim that any single ingredient is new: *we derive
evidence-graded recovery rules from confirmed failures and measure whether they transfer to a second
agent — semantically, evidentially, in enforcement, and in the final decision.* That last level, same
decision for the same reason, is the part nobody has measured.

---

## 4. What we have done so far

Five phases, each closed with a review checkpoint we passed.

| Phase | What we asked | What we found |
|---|---|---|
| 1 | Is this already done by someone else? | No, not as a combination. We narrowed our claim and confirmed one clean failure is worth building on. |
| 2 | Can we reproduce that failure, and can a checker see the facts in time? | Yes. The pre-fix version loses unrelated work; the fixed version keeps it. All four facts the rule needs are readable *before* the operation runs. |
| 3 | Can a rule and a fact-report be written in a standard, checkable form? | Yes. The formats validate, broken examples are rejected for the right reason, and the four expected verdicts come out of a dry run. |
| 4 | Can we find enough real failures, of good enough quality? | 13 cases across eight agents, plus one context-only case. Two coders agreed on about 70% of grades, and on all of them once one ambiguous rule was clarified. |
| 5 | Can we get enough *proven* failures in two agents to run a real experiment? | Yes: 20 new cases, ten per agent, all reproduced. With two earlier cases that is 22 proven failures, of which 15 are used in the experiment. |

**What "reproduced" required.** For each case we took the public fix, checked out the version just
before it, copied only the regression test that came with the fix onto that older version, and ran it.
It had to fail, and fail for the reason the bug report describes. Then we ran the same test on the
fixed version; it had to pass. No model calls, no network access. This is what separates "a bug was
reported and looks fixed" from "we know this failure is real and can be re-created on demand".

---

## 5. The 20 cases, and why we narrowed to two agents

The first screening pass covered nine agents: Aider, OpenCode, Cline, Gemini CLI, Kilo, Qwen, Roo,
Zed and Copilot CLI. The corpus we will actually run the experiment on uses only **Aider and
OpenCode**, for four reasons.

1. **A rule needs shared vocabulary before it is a rule.** A rule written from one Cline report can
   only be phrased in Cline's terms; we could not tell whether we had captured a general recovery
   principle or a detail of how that tool stores files. Holding the operations, the storage and the
   result check fixed *within* one agent makes derivation a controlled setting. Phase 1 flagged this
   as our biggest risk: a rule that is really just Aider's Git model in disguise.
2. **Comparing two agents needs two agents.** Two gives the contrast we need. Nine adds setup cost and
   leaves every failure shape with one or two cases, too few to derive anything from.
3. **It makes the problem small enough to be checkable.** With one family of agent, the boundary is a
   concrete state transfer and the property is one of four known failure shapes, so the second agent
   is the only thing that changes. Nine at once changes architecture, language, storage and recovery
   semantics together — a confound, not a measurement.
4. **Each case is expensive to prove.** A replay means a full clone at a pinned version plus a working
   environment. Two environments bought 20 proven cases; nine would have bought fewer per agent than
   the experiment needs.

The honest cost of this choice: our transfer result will say something about **two architectures**,
not about the whole field. The other seven agents are archived, not deleted, and remain the pool to
re-screen from if a reviewer asks for a third. The cross-agent benchmark studies in §3 provide the
wider backdrop.

---

## 6. How the cases will be used

The 22 proven failures are not all used at once, and none of them is used twice. We split them the way
you would split a set of practice problems and an exam.

- **Derivation set (9 cases)** — we may look at these while writing the rules. They are the evidence.
- **Held-out set (6 cases)** — we do not look at these until the rules are frozen, then run them once.
  If the rules only work on the cases that inspired them, that is what the held-out set will expose.

Every case belongs wholly to one side, and the split is balanced across agents: four Aider and five
OpenCode cases to learn from, three and three held back.

Failures come in four recurring shapes, and each side of the split has enough cases in each shape to
be meaningful:

| Failure shape | In plain terms | Derivation | Held-out |
|---|---|---|---|
| Boundary | The operation touches more than it was allowed to | 6 | 3 |
| Integrity | What gets restored is not what is claimed | 6 | 3 |
| Liveness | The agent cannot do anything useful afterwards | 4 | 3 |
| Fail-safe | A failure is hidden or made worse instead of stopped | 6 | 3 |

Fifteen cases cover those 25 slots because a single failure often has more than one shape — a revert
can both delete too much and leave the agent stuck. We count each shape a case genuinely shows rather
than forcing one case into one box.

One quota note: Aider has only three proven "agent gets stuck" cases, so a four-case set for that
shape cannot be filled within that agent alone. Splitting by shape across both agents is also the more
honest unit, since the rule is meant to be agent-independent. We chose not to relabel a correctness
case as "stuck" to fill the table.

---

## 7. What happens next

The abstraction problem everyone feels at this point is real, but it is an ordering problem rather
than a conceptual one. The plan, in order:

1. **Write one rule per failure shape, not one per case.** Four rules, each supported by its four to
   six derivation cases — this is what turns separate bug reports into a policy.
2. **List the facts before writing the condition.** Take only facts the agent can supply *before* the
   operation. If a fact only appears afterwards, the rule must say "stop", and that becomes a finding
   about that agent rather than a failure of the method.
3. **Port each rule to the second agent immediately.** A rule that only parses in Git terms is a
   tool-specific rule, not a contract. Better to find that on day one.
4. **Test against each case's own before and after.** The pre-fix version must be refused; the fixed
   version must be allowed. That is the minimum meaning of "enforceable".
5. **Add a deliberate distortion.** Widen the declared scope, or remove the saved snapshot, and the
   verdict must change to "stop". A rule that still says yes is broken.
6. **Pilot two cases, then freeze, then run the held-out set once.** One Aider and one OpenCode case
   in the same failure shape, before committing to all nine.

Only after that can we report the four levels of transfer we care about: does the rule mean the same
thing in both agents, can the second agent supply the facts, does it actually block the dangerous
operation, and does it reach the same verdict for the same reason.

Any of three outcomes is publishable, and we should say so in advance: the rule transfers cleanly; the
rule transfers but only the verdict, not the reason; or the second agent cannot supply enough evidence
and the honest result is that this kind of rule is not portable yet. The third is currently the most
likely and the least discussed in the literature.

---

## 8. Limits we will report alongside the results

- Our reproductions ran on Windows only; path handling and file behaviour can differ elsewhere.
- The Aider replays needed a newer Python than the project officially supports, with one parsing
  library stubbed out. No selected test exercises that library, but it is a deviation and will be
  disclosed.
- Agreement between our two coders was moderate on grades (about 70%) and perfect only after
  clarifying one rule. The "which property was violated" dimension was effectively single-valued in
  our sample and needs a third coder.
- Six of the earlier cases rest on fixes that have not been merged upstream. None is described as
  shipped.
- The corpus comes from targeted searches of public issue trackers, not an exhaustive crawl.

---

## 9. Decisions we need from the team

1. **Do we test only with an honest fact-report, or also with a deliberately misleading one?** Phase 3
   established that the scope of an operation is an adapter's *prediction*, so a dishonest adapter can
   under-report and pass the pre-check. Testing that case makes the result stronger and the work
   larger.
2. **Which failure shape do we pilot with?** "Boundary" has the most cases paired across both agents;
   "integrity" has the most Aider cases.
3. **Do we replay the five additional OpenCode cases** that are ready but not yet proven, or leave
   them outside the study to keep the corpus frozen?

---

### Terms used in this report

| Term | What we mean by it |
|---|---|
| **Harness** | The program wrapped around the model: it edits files, runs commands, commits, and keeps snapshots. Aider and OpenCode are the two we study. |
| **State recovery** | Any operation that puts the workspace back: undo, rewind, restore, resume. |
| **Contract** | Our name for a checkable recovery rule. It names the facts a decision depends on and the verdict that follows. |
| **Adapter** | The thin, per-agent layer that reports those facts to the contract. Writing one per agent is how a rule gets ported. |
| **Evidence grade (A–D)** | How strongly a failure is proven. A means we re-created it ourselves; D means we only have a public description. Only A and B cases may be used to write rules. |
| **Derivation / held-out** | Practice problems versus an exam: cases we may read while writing the rules, versus cases kept unseen until the rules are frozen. |

---

### Key references

Zhang, Zhang & Tan, *Understanding Bugs in Modern Agentic Frameworks*, ASE '26, arXiv 2604.08906 ·
Wu, *When Errors Become Narratives* (silent failures), arXiv 2606.14589 · Chen et al., *HARNESSFIX*,
arXiv 2606.06324 · Fan et al., *PACT*, arXiv 2605.11039 · Zhang et al., *HarnessSafe*,
arXiv 2608.06984 · Shah & Kathrotia, *State-Transfer Auditing and Controls in the Agent Harness*,
arXiv 2611.23346 · Zhu et al., *HarnessSecurity-Bench*, arXiv 2610.07639 · Wu et al.,
*Harness Matters*, arXiv 2611.11971 · Yang et al., *SoK: When Safe Agents Fail Together*,
arXiv 2609.00595 · Pan et al., *Natural-Language Agent Harnesses*, arXiv 2603.25723
