---
name: brainteam
description: Use when the user runs /brainteam, or asks to brainstorm several competing solutions to a problem and have them red-teamed by an independent reviewer before settling on one.
---

# brainteam

## Overview
You write competing solutions. A fresh agent with none of your reasoning flags the framing, adds one
solution of its own and red-teams all of them to the same standard. You verify its points and pick.
The winner is always a candidate that was attacked, plus a visible list of fixes.

`contract.md` and `check.py` sit next to this file, in this skill's base directory (`<skill dir>`
below; it is shown when the skill loads). Both are copied into the brief folder, so the red team
finds them there. The check script
tests form only (files, table cells, rulings, verdicts); it exists because these are the parts that
get skipped when synthesis is rushed.

## 1. Frame the problem
In the session scratchpad (or `$TMPDIR`) create `brainteam-<slug>/` and write `problem.md`:
- **Problem**: one paragraph, plus the context a stranger needs (file paths, versions, prior attempts)
- `## Hard constraints`: a list, each item `- H1: ...`
- `## Acceptance criteria`: numbered pass/fail tests the final solution must meet. Each is checkable
  ("migrating a 10M-row table never blocks writes", not "performs well") and says how: by a probe of
  the real system, by reading, by arithmetic or by user call.
- Tag every constraint and criterion `(user)` if the user asked for it, in whatever words, or
  `(inferred)` if you added it.
- `## Priorities`: the remaining qualities that rank passing solutions, most important first

Write `run.md` with two lines, `Tier: light | standard | heavy` and `Reason: ...`, and state the tier
to the user in one line:
- *Light*: reversible and cheap to redo. 2 candidates.
- *Standard* (default): 3 candidates.
- *Heavy*: irreversible, risks data loss, touches security, is costly to undo, or the user calls it
  high-stakes. 3-4 candidates plus a final attack (step 5).

An explicit `/brainteam` always runs the process, however obvious the answer looks. If a missing fact
would change which solutions are viable, ask the user once. Otherwise state the assumption and go on.

## 2. Generate solutions
Write `solutions.md` with one `## A`, `## B`, ... section per candidate, in shuffled order and with no
preference wording. Each candidate uses a different mechanism, not a different setting of the same
one, and is developed to the same depth: 300-500 words, not counting Claims, under these headings.
- `### Approach`: two or three sentences
- `### How it works`: enough detail to attack concretely
- `### Assumptions`
- `### Costs`: effort, complexity, maintenance
- `### Claims`: one line per constraint and criterion, `- H1: meets, because ...` or `- 2: not shown`

A candidate that cannot claim `meets` on every hard constraint is repaired or replaced, not sent. If
no candidate can claim a criterion, the criterion is probably broken or asks for a deliverable:
rewrite it before going on.

## 3. Red team
```
cp <skill dir>/contract.md <skill dir>/check.py <folder>/
python3 <folder>/check.py <folder> --stage brief
```
On Windows, use `py -3` wherever this skill says `python3`.
Dispatch an Agent with `subagent_type: general-purpose`, never `fork` (a fork inherits your biases).
The whole prompt is: `You are an independent red team. Read contract.md in <folder> and follow it
exactly.` Add nothing to it. Context the reviewer needs goes into `problem.md`, where it applies to
every candidate.

If it returns flags, do not open `blind-proposal.md` yet. Under each flag in `flags.md` add
`Ruling: accepted`, `Ruling: rejected` or `Ruling: user call`, with a reason. For an accepted flag
edit `problem.md` and update each candidate's Claims. On a `(user)` item you may accept a flag that
makes your wording checkable; a flag that changes what the user asked for is a `user call`. With
the user away, a user call carries a working reading (`Ruling: user call, working reading: ...`),
which goes into `problem.md` marked as such and into the report's decisions. Then continue the same
agent (SendMessage): `Flags are ruled on. Go on with leg 2.`

## 4. Synthesize
The reviewer's `critique.md` holds the verdict table, the ledger, the cruxes and its pick. Leave its
cells as written; you add rows and fill the last two columns.
1. Its blind proposal is candidate D, and D's verdicts were written by D's own author. Judge D
   yourself on each constraint and criterion. Add a ledger row for each failure the reviewer did
   not log, and say in the report what this check found, even if nothing.
2. Verify each fatal or major row that would change the pick: read the code or docs, or run a probe
   inside the brief folder. Fill Resolution and Evidence on every fatal and major row. Resolution is
   `fixed`, `rejected` (a row with no concrete scenario is rejected), `user call`, or `moot` for a
   row on a candidate that lost for other reasons. Evidence is `checked`, `reasoned` or `user call`.
3. Settle each open crux you have the means to settle. `simulated` is not settled. A crux still open
   that would change the pick makes the result provisional; one that no longer changes it is
   reported with the reason.
4. A candidate with a standing fatal row is out. The rest survive with their fixes applied. Rank the
   survivors by priority; the reviewer's pick is one opinion.
5. Write `final.md`. Its first line is `Winner: C + fixes 3, 7` (add `, provisional` if so), then the
   winner with its fixes worked in, then `## Acceptance check`, a table of
   `| Criterion | Verdict | How verified |` with a row per criterion. Judge the text of `final.md`,
   not the candidate as it was reviewed: a fix can break a criterion the candidate used to pass.
6. Run `python3 <folder>/check.py <folder>` and fix what it lists before reporting.
7. A dispute that evidence cannot settle (taste, risk appetite) becomes a decision for the user. Ask
   all such decisions together, in the report.

## 5. Final attack (Heavy tier only)
Dispatch a new general-purpose agent with the prompt: `Read contract.md in <folder> and follow only
its "Final attack" section.` Fix each fatal and major row in `attack.md`, or reject it with a reason.
Stop after this one pass. Any fatal row still open goes to the user.

## Report
1. **Final solution**: what to do, concretely, and whether it is provisional
2. **Acceptance check**: each criterion, pass or fail, and how it was verified
3. **Why**: which candidate won, which fixes it took and from where, and the candidates beaten
4. **Objections**: every fatal row and the major rows on the winner, one line each, with the path
   to `critique.md` for the rest; and what your own judging of D found
5. **Decisions for you**, if any, each with its tradeoff, including flags ruled `user call`
6. **Open cruxes and residual risks**, and what would make the runner-up better
7. **Discarded**: one line per candidate on why it lost

## Common mistakes
- Fuzzy acceptance criteria. If you can't say how to check one, rewrite it.
- Variants of one idea, thin sketches, or preference wording in `solutions.md`.
- Adding requirements to the dispatch prompt, so the reviewer's proposal is held to a different brief.
- Copying the reviewer's pick into `final.md` without steps 1-3. It has had no independent test yet.
- Filling Resolution with `reasoned` on a factual point that a probe or a file read would settle.
