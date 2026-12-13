---
id: TASK-61
title: >-
  endlesstask: safe stash, commit before close, leftover review findings, every
  touched test in a blocked question
status: To Do
assignee: []
created_date: '2026-12-13 16:39'
updated_date: '2026-12-13 16:39'
labels: []
milestone: m-6
dependencies: []
ordinal: 66000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Trial feedback (2026-12-13) on endlesstask SKILL.md. (1) `git stash push -u` fails on SHA-256 repos with git 2.43 ("Cannot save the current status") and -u also stashes the sandbox placeholder dotfiles the sandbox rules say never to touch: save with `git stash create` + `git stash store -m "wip TASK-<n>"`, over the task's own paths only. (2) Step 6 closed tasks and committed in one Bash call; a PreToolUse hook (the commit critic) blocking the commit cancelled the whole call, so the closes never happened (TASK-19, TASK-27 stayed In Progress in the trial project). (3) Step 5 "review again, once" does not say what happens to findings left after that round. (4) A blocked question named one of two committed tests the change breaks, needing a second inbox round. The committed test test_endlesstask_stashes_untracked_files_and_pops_the_stash_on_resume asserts the old `stash push -u` text and is rewritten by this task (criterion #1), not kept unchanged.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 tests/integration/test_skills.py: When a task is blocked step 3 saves with `git stash create` then `git stash store -m "wip TASK-<n>"`, names only the task's own paths (never every untracked file, never the sandbox placeholders), and no longer says `stash push -u`; test_endlesstask_stashes_untracked_files_and_pops_the_stash_on_resume is rewritten to check this and the pop on resume
- [ ] #2 Same file: loop step 6 runs the commit in a Bash call of its own, separate from the backlog edits, and after it checks with `backlog task view` that each task it closed is Done (or commits first, then closes)
- [ ] #3 Same file: loop step 5 says findings still standing after the second review become tasks through work-flow:write-task and are listed in the Report, not fixed in a third round
- [ ] #4 Same file: the subagent brief and When a task is blocked step 2 require the question to list every committed test the proposed change breaks, so one answer covers them all
- [ ] #5 Trial: in a scratch repo with `git init --object-format=sha256`, the stash commands from step 3 save and restore an edited tracked file and a new untracked task file, and leave an unrelated untracked dotfile in place (commands and output in the notes)
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Leaning: `git stash create` leaves untracked files out and does not clean the tree. So: `git add -- <task paths>`, `h=$(git stash create "wip TASK-<n>")`, `git stash store -m "wip TASK-<n>" "$h"`, then `git restore --staged --worktree -- <tracked task paths>` and remove the new task files. Resume: `git stash apply` + `git stash drop` (pop may hit the same SHA-256 bug; the trial in #5 should show which works).
<!-- SECTION:NOTES:END -->
