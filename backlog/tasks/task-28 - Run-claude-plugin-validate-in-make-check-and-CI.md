---
id: TASK-28
title: Run claude plugin validate in make check and CI
status: To Do
assignee: []
created_date: '2026-12-12 10:38'
labels: []
milestone: m-0
dependencies:
  - TASK-3
type: chore
ordinal: 28000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Every task must leave 'claude plugin validate .' green, but nothing enforces it. Add a Makefile target and a CI step (CI needs the Claude Code CLI installed). Adding a check changes the starter decisions: record it in a new ADR superseding the relevant part of 0005/0006 when closing.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 make check runs claude plugin validate . and fails on an invalid manifest
- [ ] #2 CI runs the same target
- [ ] #3 ADR recorded at close
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->
