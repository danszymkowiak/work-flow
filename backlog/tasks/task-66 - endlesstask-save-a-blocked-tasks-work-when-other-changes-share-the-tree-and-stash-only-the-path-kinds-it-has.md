---
id: TASK-66
title: >-
  endlesstask: save a blocked task's work when other changes share the tree, and
  stash only the path kinds it has
status: Done
assignee: []
created_date: '2026-12-13 17:00'
updated_date: '2026-12-13 18:46'
labels: []
milestone: m-6
dependencies:
  - TASK-61
ordinal: 71000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Left standing after TASK-61's second review. (1) When `git status --short` shows a tracked change outside the task's paths, blocked step 3 says do not stash and goes on, so the blocked task's own unfinished work stays in the tree; the next task builds on it, reviews it in its diff and can commit it under the wrong task. (2) The guarded stash chain always has both `git restore -- <tracked task paths>` and `git rm -- <new task paths>`; a task with only new files (or only tracked edits) gets an empty path list, the cleanup fails after the stash is stored, and "check git stash list and try again" stores a second wip stash.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 tests/integration/test_skills.py: with an unrelated tracked change in the tree, blocked step 3 still takes the task's own work out of the tree without touching the other change (a test runs the steps from SKILL.md in a temp SHA-256 repo and checks both), or the skill stops the run and the Report names it
- [x] #2 Same file: step 3 says to leave out the restore or rm part whose path list is empty; chain-running tests pass for a task with only new files and for one with only tracked edits
- [x] #3 Same file: step 3 says that when `wip TASK-<n>` is already in `git stash list`, only the cleanup is rerun, not the store
- [x] #4 tests/integration/test_skills.py: the endlesstask hook table lists the `session-start` hook (TASK-65) and what it does in a run
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Base: f8509c5b58e3da61e1bc5d1feafdf8c8631534f8

Two review rounds. Second round left three wording points, fixed in the main session: a new path is one git status shows as ??; name a new directory only when all untracked in it is the task's, else its files one by one; if the stash-show check differs, pop, fix the lists and save again. Committed tests from TASK-61 rewritten for the new chain; each removal has a specific reason in .work-flow/test-reasons (23 entries, 6 reasons). The guard findings on the branch were marked reported when the hook was run by hand.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
endlesstask blocked step 3 builds the wip stash from a temporary index (HEAD plus the task's paths: read-tree, add, write-tree, an empty-stash test, commit-tree index and worktree commits, git stash store), then cleans only the task's paths (restore; rm --cached and clean for new ones), so unrelated staged or unstaged changes stay put and git stash pop still resumes it. Parts with empty path lists are left out; the cleanup is rerun alone when the count of wip TASK-<n> entries grew; git stash show checks the stash. The hook table lists session-start (stale runtime: do not refresh in the run; the Report names it). Run tests in a temp SHA-256 repo for unrelated changes (staged and not), only-new, only-tracked, a deletion, nothing to save, an early stop and a cleanup rerun.
<!-- SECTION:FINAL_SUMMARY:END -->
