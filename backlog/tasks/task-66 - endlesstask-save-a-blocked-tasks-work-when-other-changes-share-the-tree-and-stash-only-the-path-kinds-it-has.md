---
id: TASK-66
title: >-
  endlesstask: save a blocked task's work when other changes share the tree, and
  stash only the path kinds it has
status: To Do
assignee: []
created_date: '2026-12-13 17:00'
updated_date: '2026-12-13 18:24'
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
- [ ] #1 tests/integration/test_skills.py: with an unrelated tracked change in the tree, blocked step 3 still takes the task's own work out of the tree without touching the other change (a test runs the steps from SKILL.md in a temp SHA-256 repo and checks both), or the skill stops the run and the Report names it
- [ ] #2 Same file: step 3 says to leave out the restore or rm part whose path list is empty; chain-running tests pass for a task with only new files and for one with only tracked edits
- [ ] #3 Same file: step 3 says that when `wip TASK-<n>` is already in `git stash list`, only the cleanup is rerun, not the store
- [ ] #4 tests/integration/test_skills.py: the endlesstask hook table lists the `session-start` hook (TASK-65) and what it does in a run
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->
