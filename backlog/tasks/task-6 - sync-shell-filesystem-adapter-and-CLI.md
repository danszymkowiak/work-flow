---
id: TASK-6
title: 'sync shell: filesystem adapter and CLI'
status: To Do
assignee: []
created_date: '2026-12-12 10:33'
labels: []
milestone: m-0
dependencies:
  - TASK-5
priority: high
type: feature
ordinal: 6000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
`work-flow sync --target <repo> [--dry-run]` runs the plan from the sync core against the filesystem, prints what changed, and with --dry-run writes nothing.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 Integration tests: fresh repo, existing settings.json with other keys preserved, second run produces no changes, --dry-run writes nothing
- [ ] #2 After syncing into a scratch repo, the skills and agents are present under .claude/ and settings.json holds the hooks
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->
