---
id: TASK-13
title: examples/sample_repo for skill and template trials
status: To Do
assignee: []
created_date: '2026-12-12 10:33'
labels: []
milestone: m-3
dependencies: []
type: chore
ordinal: 13000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
A tiny generic Python repo with backlog.md initialised, used to try the skills (Phase 4) and templates (Phase 5). Committed as plain files; trials copy it to a temp dir and git init there, so no nested repo.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 examples/sample_repo exists with a few backlog tasks and a small package with tests
- [ ] #2 A script or make target makes a fresh git copy of it in a temp dir
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->
