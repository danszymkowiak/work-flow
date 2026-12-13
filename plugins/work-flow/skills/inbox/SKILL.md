---
name: inbox
description: Walk the user through the open inbox task's questions one at a time, each with its context, the implications of every option and a recommendation, record each answer on the inbox, and mark the inbox Done once all are answered so the waiting tasks become ready. Run only when the user invokes /work-flow:inbox.
disable-model-invocation: true
---

# inbox

## Overview
An unattended `/work-flow:endlesstask` run puts its questions for the user on one **inbox
task** as comments, and the tasks that need the answers wait on it. This skill is the other
half: the user is here, so it takes the open questions one at a time, gives each the context
needed to answer it without opening the tasks, asks it, and records the answer on the inbox
with the same comment command endlesstask uses. When every question has an answer, the inbox
is marked Done and the tasks waiting on it become ready for the next run.

## Steps
1. **Find the inbox.** `backlog task list -l inbox -s "To Do" --plain`. None: say there are
   no open questions and stop. More than one: take them in id order, each through steps 2-6.
2. **Sort the comments.** `backlog task view <inbox-id> --plain` and read its comments. A
   question is a comment in the form endlesstask writes,
   `TASK-<n>: <question>. Options: <a>, <b>. I recommend <a> because <reason>.`
   Any later comment that names `TASK-<n>` and asks nothing itself counts as its answer,
   whatever its form, so answers the user wrote by hand count too. This skill writes its own
   as `Answer to TASK-<n>: <answer>`, or as `Answer to TASK-<n> (<short question>): <answer>`
   when the inbox holds more than one question for that task. A comment that neither asks nor
   answers is listed once, never asked about, and never holds the inbox open. On a backlog
   version without `--comment`, the questions and answers are in the notes instead: read them
   there.
3. **Take the open questions one at a time,** in comment order. For each, in this order:
   - **Context:** read the blocked task (`backlog task view <n> --plain`): its description,
     the criterion the question is about, its notes (what was done, what was tried, where
     the work is: a commit or a `wip TASK-<n>` stash). Read the files or research the
     question names. Show a short block: the blocked task, what was done, the relevant
     files, anything the question assumes the user knows.
   - **Implications:** for each option, what follows if the user picks it: what changes,
     which tasks it unblocks or creates, what it costs, what is hard to undo.
   - **Recommendation:** the question's own recommendation and its reason; if the context
     you read contradicts it, say so and give yours.
   - **Ask:** Ask the user with one AskUserQuestion call with exactly one question. The skill
     must never put two questions in one call, even when they touch the same task. The
     choices are the question's options, the recommended one first and marked
     `(Recommended)`, plus **Later**, for a task that waits until the user has done something
     or decided. AskUserQuestion takes at most 4 choices: with more than 3 options, offer the
     recommended one and the next two, and name the rest in the question so the user can type
     one. A free-text answer counts as an answer. A question back from the user is answered
     first, then the same question is asked again.
4. **Record the answer** on the inbox before the next question:
   `backlog task edit <inbox-id> --comment "Answer to TASK-<n>: <answer>"` (with the short
   question in brackets when the task has more than one), holding the chosen option and
   anything the user added, in the user's words. On a backlog version without `--comment`
   (not in `backlog task edit --help`), use `--append-notes` with the same text. An answer
   that asks for new work outside the blocked task becomes a new task through
   `work-flow:write-task`, after the user has answered the rest. A **Later** answer is
   recorded by step 5 only.
5. **A Later answer** is applied now, by the **Answer: later** flow of endlesstask's
   SKILL.md (in the plugin's `skills/endlesstask/` folder), because the blocked task must
   not wait on an inbox that is about to close. First ask, in its own AskUserQuestion call,
   what the user will do before the task can go on (the steps, or the decision to make);
   that is the owner task's content. Create it:
   `backlog task create "<what the user does>" -l owner` with the steps in its description.
   Read the blocked task's dependencies (`backlog task view <n> --json`,
   `.task.dependencies`), drop the inbox id, and pass the other dependencies with the owner
   task: `backlog task edit <id> --dep <other-ids>,<owner-id> -s "To Do"`. Then record the
   answer, once: `backlog task edit <inbox-id> --comment` with
   `Answer to TASK-<n>: later, waits on TASK-<owner>.` endlesstask reads that line as already
   deferred, so marking the owner task Done lets the task be worked.
6. **Close the inbox.** First check the tasks that wait on it: the Dependents in
   `backlog task view <inbox-id> --plain` (direct ones only). A dependent with no question in
   the inbox would become ready with nothing answered: list them, and ask the user about each,
   one AskUserQuestion call per task, what it waits for; record the answer as in step 4
   (step 5 for Later). Never mark it Done over them silently. When every question has an
   answer, `backlog task edit <inbox-id> -s Done`, and every task waiting on it becomes ready
   for the next endlesstask run. While a question is still open, do not mark it Done; if the
   user stops partway, leave the inbox To Do with the answers so far, and the next
   `/work-flow:inbox` starts from the first open question.

## Report
End with one line per question (the task and the answer), the comments that neither asked
nor answered, the owner tasks created, the new tasks created, and whether the inbox is Done
or how many questions are still open.
