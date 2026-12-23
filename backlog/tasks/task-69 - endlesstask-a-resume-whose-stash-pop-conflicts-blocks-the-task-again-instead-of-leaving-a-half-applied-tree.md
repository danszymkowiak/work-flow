---
id: TASK-69
title: >-
  endlesstask: a resume whose stash pop conflicts blocks the task again instead
  of leaving a half-applied tree
status: Done
assignee: []
created_date: '2026-12-13 18:47'
updated_date: '2026-12-13 19:39'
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
- [x] #1 tests/integration/test_skills.py: a run test in a temp SHA-256 repo, where a commit after the stash changed the same file, follows the resume steps from SKILL.md and ends with the stash still listed and the tree as clean as before the pop
- [x] #2 Same file: loop step 3 says that a pop that stops sends the task to When a task is blocked, with a question naming the conflicting files
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Base: 8a5c8c9e08614a91cd04c5e8c318a195df69adac

Trial (git 2.43, SHA-256): a conflicting pop exits 1, leaves UU markers and keeps the stash; a pop blocked by a dirty file refuses and keeps it; a staged user hunk in a stash path is merged without refusing, so a check before the pop is needed; a deletion on both sides makes a plain restore fail as a whole. Two review rounds; the second found nothing.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
endlesstask loop step 3 resumes in two steps: (a) the stash's paths must be clean (git status --porcelain on them prints nothing), otherwise do not pop and block on those paths; (b) pop; a pop that stops keeps the stash, the conflicts are listed with git diff --diff-filter=U, and the stash's paths that HEAD or the index knows are restored from HEAD, leaving the tree as before; the task then goes to When a task is blocked with a question naming the files, skipping its step 3. Run tests in a temp SHA-256 repo for a conflict, a user change in a stash path, an untracked file in the way and a deletion on both sides.
<!-- SECTION:FINAL_SUMMARY:END -->
