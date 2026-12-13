---
id: TASK-39
title: 'Inbox: questions for the user'
status: To Do
assignee: []
created_date: '2026-12-13 06:24'
updated_date: '2026-12-13 06:24'
labels:
  - inbox
dependencies: []
priority: high
ordinal: 39000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Questions from an unattended endlesstask run. Answer each in a comment on this task, then mark it Done; every task that waits on it becomes ready again.
<!-- SECTION:DESCRIPTION:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Comments

<!-- COMMENTS:BEGIN -->
created: 2026-12-13 06:24
---
TASK-30: merging the scaffold skill's templates with templates/ gives two check entry points: the scaffold's Makefile (make check; CI and the ADR 0005/0006 templates mirror its targets) and templates/scripts/check.sh (the stop hook runs check.sh --fast; its full run adds semgrep, deptry and xenon). Which one is the single source? Options: (a) Makefile stays the entry; check.sh becomes a thin wrapper (--fast = format, lint, types, affected tests; full = make check), and semgrep/deptry/xenon become Makefile targets and CI steps; (b) check.sh is the source and the Makefile targets call it; (c) keep both independent. I recommend (a): CI and the ADR templates already mirror Makefile targets, and the stop hook and people then run the same checks. Second question, same task: for a Bitbucket repo, should setup write a whole bitbucket-pipelines.yml (a checks step mirroring make check, plus the pull-request snippet from TASK-24) instead of .github/? I recommend yes, so both hosts get the same checks.
---
<!-- COMMENTS:END -->
