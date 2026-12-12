---
id: TASK-23
title: backlog lint
status: To Do
assignee: []
created_date: '2026-12-12 10:34'
updated_date: '2026-12-12 18:57'
labels: []
milestone: m-4
dependencies:
  - TASK-4
type: feature
ordinal: 23000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Fails if a backlog task is In Progress without acceptance criteria. Logic in work_flow (pure check over parsed tasks), shipped to repos as templates/scripts/backlog_lint.py via the runtime packaging mechanism.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 pytest tests for the check pass (In Progress without AC fails; with AC, and other statuses, pass)
- [ ] #2 templates/scripts/backlog_lint.py runs standalone on the sample repo
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->
