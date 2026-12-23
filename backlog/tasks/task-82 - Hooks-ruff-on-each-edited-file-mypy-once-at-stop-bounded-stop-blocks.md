---
id: TASK-82
title: 'Hooks: ruff on each edited file, mypy once at stop, bounded stop blocks'
status: Done
assignee: []
created_date: '2026-12-23 10:48'
updated_date: '2026-12-23 11:18'
labels:
  - feature
milestone: m-6
dependencies:
  - TASK-81
ordinal: 87000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
PostToolUse hook on Edit|Write runs the project's ruff on the edited Python file and reports without fixing. stop-check runs mypy where there is no scripts/check.sh; only errors in changed files block. At most 3 blocks in a row, then the stop is allowed with a notice. Silent without Python, the tool or its config.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Integration tests: a type error in a changed file blocks, a clean edit and a non-Python repo are silent
- [x] #2 Integration test: the fourth stop in a row with the same failure is allowed with a notice
- [x] #3 make check passes
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 make check passes
- [x] #2 claude plugin validate . passes (once the plugin manifests exist)
- [x] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Trial in a throwaway project: edit hook 0.2 s, stop 1.7 s cold and 0.4-0.5 s warm. The 'no scripts/check.sh' note was removed so the hooks are silent. Awaiting owner review.

Independent review: 12 findings, all fixed with regression tests (merge script verifies its result by reading it back, empty or nested config files cannot bypass the guard, no stop loop when .git is read-only, CRLF and BOM handled).
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
PostToolUse ruff hook, mypy in stop-check where there is no check.sh, at most 3 blocked stops in a row. ADR 0026.
<!-- SECTION:FINAL_SUMMARY:END -->
