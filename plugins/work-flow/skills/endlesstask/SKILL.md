---
name: endlesstask
description: Work through a Backlog.md project's ready tasks one after another, unattended, until none is ready. Questions for the user never stop the run; they go to an inbox task and the run moves on. Run only when the user invokes /work-flow:endlesstask.
disable-model-invocation: true
---

# endlesstask

## Overview
Work through ready Backlog.md tasks one after another until none is ready. Nobody is
watching: a question for the user never stops the run. It goes to one **inbox task** as a
comment, the task that needs the answer waits on the inbox, and the run moves on to the next
ready task.

The run leans on what the work-flow plugin provides instead of prose rules:

| Piece | Kind | Where the loop uses it |
|---|---|---|
| `stop-check` | hook (Stop) | Ending a turn runs `scripts/check.sh --fast` and the test guard; a red check or a weakened test blocks the stop |
| `push-guard` | hook (PreToolUse on Bash) | A `git push` with weakened tests asks the user; the run never pushes anyway |
| `work-flow:test-driven-development` | skill (manual) | Step 4: its rules for writing code, test first. It cannot be invoked by the model: read its SKILL.md in the plugin's `skills/` folder |
| `work-flow:reviewer` | agent | Step 5: reviews each task's diff against its criteria before the commit |
| `work-flow:write-task` | skill | New work found along the way becomes a task through it |
| `work-flow:brainteam` | skill | A design choice the criteria leave open: its red-teamed recommendation goes into the inbox question |
| `work-flow:debrief` | skill | The end of the run: lessons worth keeping |
| `work-flow:mutants` | skill (manual) | The report proposes a run when modules changed |

## The inbox task
- One task with the label `inbox`, title `Inbox: questions for the user`, status To Do.
- Find it: `backlog task list -l inbox -s "To Do" --plain`. None: create it when the first
  question comes up.
- The user answers in its comments and marks it Done. Every task that waits on it becomes
  ready again. The next question after that opens a new inbox.

## The loop
1. `backlog task list --ready --sort priority --plain`. Leave out the inbox task. Nothing
   left: go to **Report**.
2. Take the first task. `backlog task view <id> --plain`: read the description, acceptance
   criteria, notes and comments. If it waited on an earlier inbox, read that inbox's
   comments for the answer.
3. `backlog task edit <id> -s "In Progress"`.
4. Do the work under the project's own rules (CLAUDE.md, its checks) and the test-first rules
   of `work-flow:test-driven-development`.
5. Verify: run the tests and checks the task and the project name. Then give the diff and the
   acceptance criteria to the `work-flow:reviewer` agent and fix what it finds that holds up.
   Check off each criterion that is met (`--check-ac <n>`).
6. Done: `--final-summary`, `-s Done`. If the task settled a significant decision, write the
   ADR now (never earlier). Then a local commit in the project's commit style. If the
   `stop-check` hook blocks, the work is not done: fix it, or block the task. Go to 1.

Work found along the way that is outside the task becomes a new task through
`work-flow:write-task`, after reviewing the open tasks: close, or check off the criteria of,
open tasks the work already covers. The current task stays in its scope.

## When a task is blocked
A task is blocked when any of these hold:
- it needs a decision that belongs to the user (scope, design, naming, a trade-off the
  criteria leave open);
- the next step is outward-facing or hard to undo: push, publish, file an issue, send,
  delete outside the repo, `sudo`, a paid service;
- it needs a credential, an account or something the user has to do on their machine;
- the same failure survives 3 different approaches;
- its criteria contradict each other or the code.

Then, in this order:
1. For a design choice, run `work-flow:brainteam` on it first, so the question carries a
   red-teamed recommendation. brainteam's own questions follow this skill: state the
   assumption and go on.
2. Comment on the inbox:
   `TASK-<n>: <question>. Options: <a>, <b>. I recommend <a> because <reason>.`
3. Save the unfinished work. Green and complete in itself: commit it. Otherwise
   `git stash push -m "wip TASK-<n>"`.
4. Note on the task what is done, what was tried and where the work is (`--append-notes`).
5. Make the task wait on the inbox. `--dep` *replaces* the dependencies, so read the
   existing ones first (`backlog task view <id> --json`, `.task.dependencies`) and pass them
   together with the inbox. Then set `-s "To Do"`.
6. Go to step 1 of the loop with the next ready task.

## Report
When nothing is ready:
1. Run `work-flow:debrief` on the run. Its question about which lessons to keep goes to the
   inbox as a comment listing the candidates; record none until the user answers.
2. End with:
   - the tasks done, each with its commit;
   - the tasks waiting on the inbox, each with its question;
   - the new tasks created;
   - stashes left behind;
   - if Python modules changed, a proposal to run `/work-flow:mutants`;
   - one line on answering: comment on the inbox task, then mark it Done.

## Rules for the whole run
| Situation | What to do |
|---|---|
| Want to ask the user something | Inbox comment. Never AskUserQuestion, never wait for a reply. |
| Inbox has open questions | Keep going with the other ready tasks. |
| A task is blocked | Block it and move on. Never stop the run for one task. |
| Context got summarized | Re-read the task with `backlog task view`. The backlog holds the state, not the memory. |
| Checks fail on work you call done | It is not done. Fix it, or block the task. |
| The test guard flags a test you changed | Restore it, or block the task with the reason as the question. |
| Push | Never during the run. Pushing is an inbox question. |
