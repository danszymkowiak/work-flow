---
id: TASK-7
title: Work-machine probe section in README
status: To Do
assignee: []
created_date: '2026-12-12 10:33'
labels: []
milestone: m-0
dependencies:
  - TASK-3
  - TASK-6
type: docs
ordinal: 7000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
README section "Probe": a 5-minute check to run at work before anything else. /status: note setting sources and whether managed settings are present. Try each install mode with only the hello skill and one no-op hook that logs to a file. Record which modes load; if none do, stop: the kit needs admin approval.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 README lists the exact commands and the expected output for each of the three install modes
- [ ] #2 A no-op logging hook for the probe exists in the plugin and is documented
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->
