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
| `stop-check` | hook (Stop) | Ending a turn runs `scripts/check.sh --fast` and the test guard; a red check or a weakened test blocks the stop. It also runs the type guard, and mypy where there is no `scripts/check.sh`. While the hand-off marker of step 4 exists (at most 2 hours) it skips all of them and says so |
| `session-start` | hook (SessionStart) | Before step 1: a warning that the project's `.claude/work-flow/lib` differs from the plugin's runtime means the hooks run a stale copy. Do not refresh it in the run; the **Report** names it |
| `push-guard` | hook (PreToolUse on Bash) | A `git push` with weakened tests asks the user; the run never pushes anyway |
| `work-flow:test-driven-development` | skill (manual) | Step 4: its rules for writing code, test first. It cannot be invoked by the model: read its SKILL.md in the plugin's `skills/` folder |
| `work-flow:import-graph` | skill | Step 4: what depends on the modules a task changes, read before and after the change |
| `work-flow:reviewer` | agent | Step 5: reviews each task's diff against its criteria before the commit |
| `work-flow:write-task` | skill | New work found along the way becomes a task through it |
| `work-flow:brainteam` | skill | A design choice the criteria leave open: its red-teamed recommendation goes into the inbox question |
| `work-flow:debrief` | skill | The end of the run: records the lessons worth keeping |
| `work-flow:mutants` | skill (manual) | Never run in the loop. The report proposes a run when modules changed |

## The inbox task
- One task with the label `inbox`, title `Inbox: questions for the user`, status To Do.
- Find it: `backlog task list -l inbox -s "To Do" --plain`. None: create it when the first
  question comes up.
- Questions go in as comments: `backlog task edit <inbox-id> --comment "<text>"`. The user
  answers with `/work-flow:inbox`, or by hand in its comments (the same `--comment`), and
  marks it Done. Every task that waits on it becomes
  ready again. The next question after that opens a new inbox.

## The loop
`<project root>` below is the absolute path of the folder this session was started in, the one
the hooks check, and `<plugin dir>` the plugin's folder, two levels above the one holding this
SKILL.md (in a plain copy, `<project root>/.claude/work-flow`).

At the start of a run, remove a hand-off marker that a crashed run left, with step 5's command.
The marker's 2-hour limit covers one left in any other way.

1. `backlog task list --ready --sort priority --json` prints an object whose `.tasks[]` each
   have an `id` and `labels` (a list). Leave out every task whose `labels` hold any label of
   the skip set. `inbox` and `owner` are always skipped: the inbox and the tasks only the user
   can do. `WORK_FLOW_SKIP_LABELS` adds labels to them, comma-separated, for example
   `work-flow-recommendation`; read it with `echo "${WORK_FLOW_SKIP_LABELS:-}"` (set it in the
   shell or in the `env` block of the project's `.claude/settings.json`). Nothing left: go to
   **Report**.
2. Take the first remaining task, in the listed (priority) order. `backlog task view <id>
   --plain`: read the description, acceptance criteria, notes and comments. If it waited on
   an earlier inbox, read that inbox's comments for the answer. If the answer is that it
   waits until later, follow **Answer: later** below and go to 1, unless the answer or the
   task's notes already name `waits on TASK-<owner>`: then it was deferred once, the owner
   task being Done is the go-ahead, and the task is worked.
   Mutation testing is the user's to run (see **Rules for the whole run**). A task whose
   notes name `Mutation run: TASK-<owner>` has come back from that run: the owner task being
   Done means the user ran it and triaged every survivor. Check off the criteria the owner
   task lists, citing it, then go to step 6 to close the task. Otherwise, a task whose work is
   a mutation run or a tidyup is for the user: `backlog task edit <id> --add-label owner`,
   then go to 1. For a criterion that needs a mutation run, work the task and leave that
   criterion unchecked; step 6 hands it to the user.
3. `backlog task edit <id> -s "In Progress"`. If the notes hold no `Base:` line yet, record
   where the task starts, so it survives summarization and a resume after a block:
   `backlog task edit <id> --append-notes "Base: $(git rev-parse HEAD)"`. If the notes name a
   stash (`wip TASK-<n>`), find it in `git stash list` and `git stash pop stash@{<k>}` before
   handing the task over, in two steps:
   - Check that the stash's paths are clean:
     `git stash show -z --name-only stash@{<k>} | xargs -0 git status --porcelain --` prints
     nothing. If it prints paths, do not pop: the pop would merge into the changes there. The
     resume is blocked on those paths.
   - Pop. A clean pop drops the stash. A pop that stops keeps the stash. List the conflicting
     files with `git diff --name-only --diff-filter=U` (none: the pop's error names the files).
     Then put the stash's paths back as they were. They were clean, so nothing else is lost:
     `git stash show -z --name-only stash@{<k>} | xargs -0 git ls-files -z --with-tree=HEAD -- | xargs -0 -r git restore --source=HEAD --staged --worktree --`.
     The `ls-files` drops the paths that neither `HEAD` nor the index holds.

   A blocked resume follows **When a task is blocked** with a question naming the conflicting
   files (or the paths), and skips its step 3: the work is still in the stash.
4. Hand the task to a subagent (the Agent tool), so this context holds reports, not the work.
   Run them one at a time: tasks share the working tree. Just before the hand-off, write the
   marker that keeps `stop-check` from blocking this session on the subagent's half-finished
   edits:
   `d="$(git -C "<project root>" rev-parse --absolute-git-dir)/work-flow" && mkdir -p "$d" && touch "$d/handoff"`.
   It counts for 2 hours, so a forgotten one cannot keep the check off; if the subagent is still
   working after that, write it again. Brief it with a standing brief file
   in the scratchpad, written once per run; note its path in the run's first task's notes,
   and rewrite it if it is lost. Add a few lines per task: what recent commits changed in the
   same files, known gotchas. The brief holds:
   - the task id, to read with `backlog task view <id> --plain`, then CLAUDE.md and the
     decisions it points to;
   - do the work test first, under the project's rules and `work-flow:test-driven-development`
     (the path of its SKILL.md), and run the checks the task and the project name;
   - when the task changes a Python package, follow `work-flow:import-graph` (the path of its
     SKILL.md): read the graph before the first edit to choose where the change goes and which
     tests it reaches, and again after the change to explain or remove new edges;
   - do not commit, push, change the status, check off criteria, write the final summary or
     ADRs, or edit other tasks; do not weaken tests, and explain any test change;
   - never AskUserQuestion: a question comes back as a blocked report;
   - never run mutation testing (`/work-flow:mutants`, cosmic-ray, `/work-flow:tidyup`),
     even when a criterion asks for it: report that criterion as not run;
   - list work outside the task instead of doing it;
   - the conditions of **When a task is blocked**, not its numbered steps: if one holds, stop,
     leave the working tree as it is and return the question in the inbox form;
   - a question must list every committed test the proposed change breaks or changes, so one
     answer covers them all.

   The subagent returns: `STATUS: done | blocked` (the same failure after 3 different
   approaches is blocked too, with a question); the files changed and why; each criterion
   with the command that shows it; the check results; tests changed, with reasons; if
   blocked, the inbox question and what was tried; work found outside the task. On a blocked
   report, this session follows **When a task is blocked** from its step 1, after it has
   used step 5's command to remove the hand-off marker. Subagents cannot
   start agents, so the reviewer, `work-flow:brainteam` and `work-flow:write-task` stay with
   this session. Without an agent tool, do the work inline under the same rules,
   without the marker.
5. Verify: as soon as the subagent returns, remove the hand-off marker with
   `d="$(git -C "<project root>" rev-parse --absolute-git-dir)" && rm -f "$d/work-flow/handoff"`,
   then rerun the checks yourself. Run the `stop-check` hook by hand too, before any commit:
   `CLAUDE_PROJECT_DIR="<project root>" bash "<plugin dir>/scripts/work-flow" hook stop-check < /dev/null`.
   The stops during the hand-off skipped the test guard and the type guard, and in a repository
   without an upstream or a base branch the next stop no longer sees what they look for once it is
   committed. Exit 2 names what to fix (see the test guard row in **Rules for the whole run**);
   run it again after the fix, until it exits 0. The guards block on each finding only once, so
   exit 0 on a rerun does not show that a reported finding is gone: check each in the diff.
   For a type guard finding fix the type: a reason in
   `.work-flow/type-reasons` needs the owner, so without one the task is blocked. A notice it prints
   goes into the **Report**, because the user will not see it again before the push. The
   `stop-check` hook does not gate a subagent and its report can be stale, so this rerun is the
   gate. Then give the diff and the acceptance
   criteria to the `work-flow:reviewer` agent. The reviewer cannot run git. Diff from the
   task's `Base:` note, not `HEAD` (a resumed task may already have a partial commit): paste
   the output of `git diff <base>` and `git status --short` (it lists untracked files) into
   the prompt, or save it to a scratch file and pass its absolute path. When the reviewer
   says it needs history, pass the output of `git show <rev>:<path>` or
   `git log -p -- <path>` and have it review again. Send the findings that hold up back to
   the same subagent (`SendMessage` resumes it with its context); without `SendMessage`,
   start a new subagent with the findings and the diff. This is a hand-off
   too: write the marker again before it, and remove it when the subagent returns. Fix only
   trivial ones yourself. A blocked reply goes to **When a task is blocked**. After the fixes, rerun the checks and
   review again, once, the hook by hand included. Findings still standing after the second
   review become tasks through `work-flow:write-task` and are listed in the **Report**; never fix them in a third round.
   Check off each criterion that is met (`--check-ac <n>`).
6. This session, not the subagent: when a criterion is left for a mutation run (step 2),
   skip `--final-summary` and `-s Done`, and commit the work. Then, in calls of
   their own, create one owner task for all such criteria of the task:
   `backlog task create "Run /work-flow:mutants for TASK-<n>" -l owner`, with a description
   that lists the criteria and asks the user to triage every survivor before marking it Done.
   Make the task wait on it as in **Answer: later**, with the note `Mutation run: TASK-<owner>`
   in place of `Deferred: ...`, and commit those backlog edits. Go to 1.

   Otherwise: `--final-summary`, `-s Done`. If the task settled a
   significant decision, write the ADR now (never earlier). Then a local commit in the
   project's commit style, in a Bash call of its own, separate from the backlog edits: a hook
   that blocks the commit cancels its whole call. Closing first puts the Done status in the
   commit. Then check with `backlog task view` that each task it closed is Done; close any
   that is not and commit that too. If a hook blocks the commit, set the task back to
   `In Progress`: the work is not done. Fix it, or block the task. Go to 1.

Work found along the way that is outside the task (yours, or listed in a subagent's report)
becomes a new task through `work-flow:write-task`, after reviewing the open tasks: close, or
check off the criteria of, open tasks the work already covers. The current task stays in
its scope.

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
2. Comment on the inbox: `backlog task edit <inbox-id> --comment "TASK-<n>: <question>.
   Options: <a>, <b>. I recommend <a> because <reason>."`. On a backlog version without
   `--comment` (not in `backlog task edit --help`), use `--append-notes` with the same text.
   The question must list every committed test the proposed change breaks or changes, so one
   answer covers them all.
3. Save the unfinished work. Green and complete in itself: run the hook by hand
   as in loop step 5, and when it passes, commit it. Work with a test guard or type guard
   finding that is neither fixed nor given a reason is not green, even when a second run of the hook passes:
   the hook blocks on each finding only once. Otherwise stash it, so
   it does not leak into the next task. Name only the task's own paths: never every untracked
   file, never the sandbox placeholder files. Other changes in the tree stay where they are.
   - First run `git status --short`, and split the task's paths into tracked ones (changed or
     deleted) and new ones. A new path is one the status shows as `??`. Name a new directory
     only when everything untracked in it is the task's; otherwise, and inside a directory
     that holds tracked files, name the new files one by one. `<task paths>` below is both
     lists.
   - Count the `wip TASK-<n>` entries in `git stash list`.
   - Then save and clean up in one call. Plain `git stash` fails on SHA-256 repos or takes
     every tracked change, so the save builds the stash from a temporary index that holds
     `HEAD` plus the task's paths:
     `i="$(git rev-parse --absolute-git-dir)/wip-index" && GIT_INDEX_FILE="$i" git read-tree HEAD && GIT_INDEX_FILE="$i" git add -- <task paths> && t=$(GIT_INDEX_FILE="$i" git write-tree) && test "$t" != "$(git rev-parse HEAD^{tree})" && h=$(git commit-tree -p HEAD -p "$(git commit-tree -p HEAD -m index "$t")" -m "wip TASK-<n>" "$t") && git stash store -m "wip TASK-<n>" "$h" && git restore --staged --worktree -- <tracked task paths> && git rm -q -r -f --cached --ignore-unmatch -- <new task paths> && git clean -q -f -d -- <new task paths>`.
     Leave out each part whose path list is empty: the `git rm` and `git clean` with no new
     paths, the `git restore` with no tracked ones. The `test` stops the call when there is
     nothing to save.
   - The cleanup (the `git restore`, `git rm` and `git clean` after `git stash store`) runs
     only once the stash is stored. If the call stops, nothing is lost. Count the
     `wip TASK-<n>` entries again: one more than before means the stash is stored, so rerun
     only the cleanup, not the store. Otherwise rerun the whole call. An older
     `wip TASK-<n>` (left by a resume whose pop stopped) is why you count, not just look.
   - Then check with `git stash show --name-only stash@{0}` that the stash holds exactly the
     task's paths. If it does not, `git stash pop stash@{0}`, fix the path lists and save
     again.
4. Note on the task what is done, what was tried and where the work is (`--append-notes`).
5. Make the task wait on the inbox. `--dep` *replaces* the dependencies, so read the
   existing ones first (`backlog task view <id> --json`, `.task.dependencies`) and pass them
   together with the inbox. Then set `-s "To Do"`.
6. Go to step 1 of the loop with the next ready task.

**Answer: later.** When the answer to a task's question is that it waits (the user will do
something first, or decide later), the task must not wait on the inbox, which closes. Create
an owner task with the steps the user has to take: `backlog task create "<what the user
does>" -l owner` and the steps in its description. Then repoint the waiting task to the
owner task. `--dep` *replaces* the dependencies, so read the existing ones first
(`backlog task view <id> --json`, `.task.dependencies`), drop the inbox id, and pass the
other dependencies together with the owner task instead of the inbox:
`backlog task edit <id> --dep <other-ids>,<owner-id> -s "To Do"`, then
`backlog task edit <id> --append-notes "Deferred: waits on TASK-<owner>"`, so the task is
not deferred again when it comes back. The owner task is skipped
by step 1; marking it Done makes the waiting task ready again.

## Report
When nothing is ready:
1. Run `work-flow:debrief` on the run. It records the lessons that pass its filter itself.
   A question about lessons never goes to the inbox.
2. End with:
   - the tasks done, each with its commit;
   - the tasks waiting on the inbox, each with its question;
   - the open owner tasks, each with the task waiting on it;
   - the new tasks created;
   - the review findings left standing, each with its new task;
   - stashes left behind;
   - the notices the `stop-check` run by hand printed in step 5;
   - the runtime warning from session start, with its refresh command;
   - the debrief's report: the memory files it touched and the deletions it proposes;
   - if Python modules changed, a proposal to run `/work-flow:mutants`;
   - one line on answering: run `/work-flow:inbox`, or comment on the inbox task and mark it
     Done.

## Rules for the whole run
| Situation | What to do |
|---|---|
| Want to ask the user something | Inbox comment. Never AskUserQuestion, never wait for a reply. |
| Inbox has open questions | Keep going with the other ready tasks. |
| A task is blocked | Block it and move on. Never stop the run for one task. |
| Context got summarized | Re-read the task with `backlog task view`. The backlog holds the state, not the memory. |
| Checks fail on work you call done | It is not done. Fix it, or block the task. |
| The test guard flags a test you changed | Restore it. If the change is right (test data, or a rewrite a criterion asks for), add the `<key> <reason>` line its block message prints to `.work-flow/test-reasons` and commit it with the change: the stop passes and the user sees the reason at push. Otherwise block the task with the reason as the question. |
| Push | Never during the run. Pushing is an inbox question. |
| Mutation testing | Never run it: not `/work-flow:mutants`, not cosmic-ray, not `/work-flow:tidyup` (it ends in a mutants run), even when a task asks for it. Only the user runs it; loop step 2 hands such work to an owner task. |
