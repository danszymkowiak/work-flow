---
id: TASK-55
title: >-
  tidyup skill: clear stray files, stale branches and worktrees, bring the
  backlog up to date, then run mutants
status: To Do
assignee: []
created_date: '2026-12-13 09:11'
labels: []
milestone: m-6
dependencies:
  - TASK-47
ordinal: 60000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
A user-invoked /work-flow:tidyup for the end of a stretch of work: (1) find stray files (untracked, not ignored, not part of open work) and offer to delete or ignore each; (2) find local branches merged into the main branch and worktrees whose branch is merged or gone, and offer to remove them (never unmerged work without asking); (3) bring the backlog up to date: open tasks whose criteria the merged work meets are checked off and closed, overlapping open tasks merged; (4) invoke work-flow:mutants on the changes since its last run. Destructive steps list what they would remove and wait for the user's yes.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 plugins/work-flow/skills/tidyup/SKILL.md exists with disable-model-invocation: true; tests/integration/test_skills.py checks it
- [ ] #2 Same check: SKILL.md covers stray files, merged branches, stale worktrees, backlog closing/merging and ends by invoking work-flow:mutants
- [ ] #3 Same check: every removal is listed and confirmed by the user first, and unmerged branches or worktrees with changes are never removed without an explicit yes
- [ ] #4 Trial: on a scratch clone with one merged branch, one unmerged branch, a leftover worktree and a stray file, the skill proposes removing exactly the merged branch, the worktree and the stray file, and keeps the unmerged branch
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->
