---
id: TASK-69
title: >-
  endlesstask: a resume whose stash pop conflicts blocks the task again instead
  of leaving a half-applied tree
status: To Do
assignee: []
created_date: '2026-12-13 18:47'
labels: []
milestone: m-6
dependencies: []
ordinal: 74000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Found in TASK-66. Loop step 3 resumes a blocked task with `git stash pop stash@{<k>}`. When a later task committed changes to the same files, the pop stops with conflicts (or refuses), and the skill does not say what to do: the tree may be left half-applied and the next step hands it to a subagent anyway.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 tests/integration/test_skills.py: a run test in a temp SHA-256 repo, where a commit after the stash changed the same file, follows the resume steps from SKILL.md and ends with the stash still listed and the tree as clean as before the pop
- [ ] #2 Same file: loop step 3 says that a pop that stops sends the task to When a task is blocked, with a question naming the conflicting files
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->
