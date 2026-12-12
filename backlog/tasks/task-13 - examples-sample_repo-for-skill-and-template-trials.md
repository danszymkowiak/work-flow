---
id: TASK-13
title: examples/sample_repo for skill and template trials
status: Done
assignee: []
created_date: '2026-12-12 10:33'
updated_date: '2026-12-12 11:01'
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
- [x] #1 examples/sample_repo exists with a few backlog tasks and a small package with tests
- [x] #2 A script or make target makes a fresh git copy of it in a temp dir
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 make check passes
- [x] #2 claude plugin validate . passes (once the plugin manifests exist)
- [x] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
examples/sample_repo: 'inventory' package (stock.py, 4 tests passing under pytest) and a backlog with 3 tasks; TASK-3 is In Progress without acceptance criteria on purpose, for the backlog lint trial. examples/fresh_sample.sh <dir> copies it and makes a git repo with one commit (refuses an existing dir). Root ruff excludes the sample (extend-exclude plus force-exclude, so pre-commit honours it). make check and integration tests pass.
<!-- SECTION:FINAL_SUMMARY:END -->
