---
id: TASK-26
title: Vendor four superpowers skills
status: To Do
assignee: []
created_date: '2026-12-12 10:34'
labels: []
milestone: m-5
dependencies:
  - TASK-3
type: feature
ordinal: 26000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Confirm the upstream licence permits this; keep its LICENSE and add a NOTICE with the upstream commit SHA. Copy brainstorming, writing-plans, test-driven-development and executing-plans into plugins/qkit/skills/. Add disable-model-invocation: true to each. writing-plans: plan header must carry the backlog task ID and decision ID; last step runs the task's acceptance criteria.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 claude plugin validate . passes
- [ ] #2 NOTICE records the upstream SHA
- [ ] #3 A test asserts each vendored skill has disable-model-invocation: true
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->
