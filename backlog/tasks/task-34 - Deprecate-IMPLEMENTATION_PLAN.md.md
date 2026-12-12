---
id: TASK-34
title: Deprecate IMPLEMENTATION_PLAN.md
status: Done
assignee: []
created_date: '2026-12-12 18:49'
updated_date: '2026-12-12 18:49'
labels:
  - chore
dependencies: []
ordinal: 34000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
User request (2026-12-12): the Backlog tasks cover the plan and are more accurate. Mark it deprecated, kept for history.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 IMPLEMENTATION_PLAN.md opens with a deprecation notice pointing to the backlog
- [x] #2 docs/roadmap.md no longer presents the plan as a source
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 make check passes
- [x] #2 claude plugin validate . passes (once the plugin manifests exist)
- [x] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
IMPLEMENTATION_PLAN.md opens with a deprecation notice (backlog replaces it; kept for history). docs/roadmap.md says the plan is deprecated and the tasks replace it.
<!-- SECTION:FINAL_SUMMARY:END -->
