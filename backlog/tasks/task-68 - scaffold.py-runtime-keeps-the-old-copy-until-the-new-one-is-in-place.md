---
id: TASK-68
title: scaffold.py runtime keeps the old copy until the new one is in place
status: To Do
assignee: []
created_date: '2026-12-13 18:24'
labels: []
milestone: m-6
dependencies:
  - TASK-65
ordinal: 73000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Left standing after TASK-65's second review. `scaffold.py runtime DEST` deletes DEST/.claude/work-flow/lib/work_flow before copying, and nothing checks first that the plugin runtime exists. A missing runtime or a copy or import failing partway leaves the project with no runtime or a partial one, and a traceback.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 plugins/work-flow/skills/setup/test_scaffold.py: with the plugin runtime missing, `runtime` exits 1 with a message and the old copy and STAMP are unchanged
- [ ] #2 Same file: `runtime` copies into a sibling temp folder, stamps it, then swaps it into place; a test that makes the copy fail midway (e.g. an unreadable source file) leaves the old copy and STAMP unchanged and no temp folder behind
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->
