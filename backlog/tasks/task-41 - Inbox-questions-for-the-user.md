---
id: TASK-41
title: 'Inbox: questions for the user'
status: Done
assignee: []
created_date: '2026-12-13 06:47'
updated_date: '2026-12-13 07:11'
labels:
  - inbox
dependencies: []
priority: high
ordinal: 41000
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
created: 2026-12-13 06:47
---
TASK-25 (trial the templates on a copy of examples/sample_repo through the setup skill): drop it like TASK-19, or run it? Its criterion #3 asks for a denylist pre-commit hook, which the templates never had (only this repo's own pre-commit config runs it). Options: (a) drop it; the setup was already verified end to end on a freshly scaffolded repo (pre-commit, make check, check.sh --fast all pass); (b) run it on the sample copy, and either add the denylist hook to the template (it needs the work-flow runtime, now copied into .claude/work-flow/lib) or remove criterion #3. I recommend (a), in line with your answer on TASK-19.
---

created: 2026-12-13 07:11
---
Answer (user, 2026-12-13): drop TASK-25.
---
<!-- COMMENTS:END -->
