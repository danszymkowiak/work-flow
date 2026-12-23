---
id: TASK-84
title: 'setup-typing: merge the typing config into an existing repository'
status: Done
assignee: []
created_date: '2026-12-23 10:48'
updated_date: '2026-12-23 11:18'
labels:
  - feature
milestone: m-6
dependencies:
  - TASK-83
ordinal: 89000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
A manual skill with a script that merges the mypy, ruff and pre-commit settings into a repository's own files, keeping comments, shows the diff first and writes only with --apply. Reports existing violations, never fixes or suppresses them. The setup skill calls it for existing repositories.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Script tests pass: comments and stricter values are kept, a second run changes nothing, nothing is written without --apply
- [x] #2 Trial on a throwaway project recorded in the notes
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
Trial on a throwaway project: comments and values kept, dry run wrote nothing, second run had nothing to add; reported 2 mypy, 3 ruff and 3 semgrep violations. pre-commit hooks are inserted as text so the file is not restyled. Awaiting owner review.

Independent review: 12 findings, all fixed with regression tests (merge script verifies its result by reading it back, empty or nested config files cannot bypass the guard, no stop loop when .git is read-only, CRLF and BOM handled).
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
setup-typing skill and merge_config.py: shows the diff, writes with --apply, never changes an existing value, leaves files it cannot extend safely alone, reports violations.
<!-- SECTION:FINAL_SUMMARY:END -->
