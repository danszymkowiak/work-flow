---
id: TASK-10
title: Wire hooks into the plugin (hooks.json)
status: To Do
assignee: []
created_date: '2026-12-12 10:33'
labels: []
milestone: m-1
dependencies:
  - TASK-3
  - TASK-4
  - TASK-8
  - TASK-9
priority: high
type: feature
ordinal: 10000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
plugins/qkit/hooks/hooks.json registers the test guard and the stop check, calling the shipped runtime via ${CLAUDE_PLUGIN_ROOT}.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 claude plugin validate . passes
- [ ] #2 Integration test pipes sample hook JSON through each hook command as hooks.json runs it and checks the exit code
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->
