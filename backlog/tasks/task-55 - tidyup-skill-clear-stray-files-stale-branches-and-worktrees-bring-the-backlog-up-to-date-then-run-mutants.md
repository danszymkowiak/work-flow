---
id: TASK-55
title: >-
  tidyup skill: clear stray files, stale branches and worktrees, bring the
  backlog up to date, then run mutants
status: Done
assignee: []
created_date: '2026-12-13 09:11'
updated_date: '2026-12-13 12:20'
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
- [x] #1 plugins/work-flow/skills/tidyup/SKILL.md exists with disable-model-invocation: true; tests/integration/test_skills.py checks it
- [x] #2 Same check: SKILL.md covers stray files, merged branches, stale worktrees, backlog closing/merging and ends by invoking work-flow:mutants
- [x] #3 Same check: every removal is listed and confirmed by the user first, and unmerged branches or worktrees with changes are never removed without an explicit yes
- [x] #4 Trial: on a scratch clone with one merged branch, one unmerged branch, a leftover worktree and a stray file, the skill proposes removing exactly the merged branch, the worktree and the stray file, and keeps the unmerged branch
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Trial (#4) on a scratch repo: proposal removes exactly the stray file (run.log), the merged branch feature-done and the worktree wt-done; keeps feature-wip, main, a detached mutants-style <tmp>/wt worktree and ignored caches. After review the stray-file default is 'leave' for content a person made, so the trial's stray file is a tool log; a hand-written note would be proposed as leave. Mutants step: tidyup reads mutants SKILL.md and follows it (mutants is manual-only). Review hardened: worktrees and nested repos excluded from stray files, --ignored status for worktrees, no delete for secret-like names, prune only after --dry-run, check-offs with evidence share the user's yes, never -D without an explicit yes.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
New manual-only /work-flow:tidyup: stray files (delete, ignore via .git/info/exclude, or leave), merged branches and stale worktrees (keeping detached/locked ones such as mutants' <tmp>/wt), backlog check-offs and closes with evidence, then mutants. Every removal listed and confirmed in separate AskUserQuestion calls; unmerged work only with an explicit yes per item. Checks in test_skills.py.
<!-- SECTION:FINAL_SUMMARY:END -->
