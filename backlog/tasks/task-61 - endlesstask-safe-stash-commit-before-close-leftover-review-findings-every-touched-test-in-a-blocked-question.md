---
id: TASK-61
title: >-
  endlesstask: safe stash, commit before close, leftover review findings, every
  touched test in a blocked question
status: Done
assignee: []
created_date: '2026-12-13 16:39'
updated_date: '2026-12-13 17:01'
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
- [x] #1 tests/integration/test_skills.py: When a task is blocked step 3 saves with `git stash create` then `git stash store -m "wip TASK-<n>"`, names only the task's own paths (never every untracked file, never the sandbox placeholders), and no longer says `stash push -u`; test_endlesstask_stashes_untracked_files_and_pops_the_stash_on_resume is rewritten to check this and the pop on resume
- [x] #2 Same file: loop step 6 runs the commit in a Bash call of its own, separate from the backlog edits, and after it checks with `backlog task view` that each task it closed is Done (or commits first, then closes)
- [x] #3 Same file: loop step 5 says findings still standing after the second review become tasks through work-flow:write-task and are listed in the Report, not fixed in a third round
- [x] #4 Same file: the subagent brief and When a task is blocked step 2 require the question to list every committed test the proposed change breaks, so one answer covers them all
- [x] #5 Trial: in a scratch repo with `git init --object-format=sha256`, the stash commands from step 3 save and restore an edited tracked file and a new untracked task file, and leave an unrelated untracked dotfile in place (commands and output in the notes)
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

Base: 13718a4b6e464859546aecb21d96a839435adec4
Brief: /tmp/claude-1000/s/238376332790/scratchpad/brief.md

Trial (#5), git 2.43.0, `git init --object-format=sha256`, script trial2.sh in the run scratchpad:
- `git stash push -u -m "wip TASK-1"` -> "Cannot save the current status", exit 1.
- Nothing staged: `h=$(git stash create "wip TASK-1") && test -n "$h" && ...` exits 1, stash list empty, untracked newdir/ kept.
- Save: `git add -- tracked.txt newdir` then the chain -> exit 0; status shows only `?? .unrelated-dotfile`; stash list `stash@{0}: wip TASK-1` (A newdir/new.py, M tracked.txt).
- Resume: `git stash pop stash@{0}` exit 0 -> `A newdir/new.py`, ` M tracked.txt`, `?? .unrelated-dotfile`, contents restored. apply+drop works the same.
- An unrelated tracked edit left in the tree makes pop abort ("Your local changes would be overwritten"): hence the git status precondition.
Step 6 order: close, then commit in its own call, then view: this repo commits the task file with the work, so closing first puts Done in the commit; a blocked commit sets the task back to In Progress.
Second review left two findings standing: TASK-66. Trivial test fixes made in the main session (inherit PATH, GIT_CONFIG_GLOBAL=/dev/null, guard asserted by exit 1 with empty stderr).
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
endlesstask SKILL.md: blocked step 3 checks `git status --short` first, then stashes only the task's own paths with `git add` and a guarded chain (`git stash create` && `test -n` && `git stash store` && restore && `git rm -r`), so it works on SHA-256 repos with git 2.43 and never touches sandbox placeholders; the cleanup runs only once the stash is stored. Step 6 closes, commits in a Bash call of its own, then checks with `backlog task view` that each closed task is Done (a blocked commit sets it back to In Progress). Step 5: findings left after the second review become tasks through write-task and go in the Report. The brief and blocked step 2 make a question list every committed test the change breaks. Tests: the old stash test rewritten as criterion #1 requires; new wording tests and two that run the chain from SKILL.md in a temp SHA-256 repo. Follow-up: TASK-66.
<!-- SECTION:FINAL_SUMMARY:END -->
