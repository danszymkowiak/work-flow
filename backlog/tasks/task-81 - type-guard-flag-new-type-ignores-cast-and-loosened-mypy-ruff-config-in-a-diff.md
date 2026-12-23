---
id: TASK-81
title: >-
  type-guard: flag new type ignores, cast and loosened mypy/ruff config in a
  diff
status: Done
assignee: []
created_date: '2026-12-23 10:48'
updated_date: '2026-12-23 11:18'
labels:
  - feature
milestone: m-6
dependencies: []
ordinal: 86000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
A domain check on the diff since the base: added type ignores (type: ignore, pyright: ignore, mypy: comments, blanket noqa, noqa of ANN401/PGH003/TID251), added cast, and mypy/ruff settings loosened (parsed config before and after). Runs at stop, push and in CI. Exceptions go in .work-flow/type-reasons, owner-approved.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Unit tests in tests/unit/domain/test_type_guard.py pass: each kind of ignore, cast and loosened setting is found, a tightened config is not
- [x] #2 Integration test: work-flow type-guard --base exits 1 on a branch with a new ignore, 0 with a committed reason
- [x] #3 make type-guard runs in make check and as a CI step here and in both CI templates
- [x] #4 make check passes
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 make check passes
- [x] #2 claude plugin validate . passes (once the plugin manifests exist)
- [x] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Compares whole files (tokenize, ast, parsed TOML/INI), not diff lines. Awaiting owner review; not committed. ADR leaning: supersede 0025 at closing (type guard, no explicit Any, no xdist by default with -n 4 for the integration tests).

Independent review: 12 findings, all fixed with regression tests (merge script verifies its result by reading it back, empty or nested config files cannot bypass the guard, no stop loop when .git is read-only, CRLF and BOM handled).
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
type-guard command, used at stop, push and in CI (make type-guard here and in both CI templates); reasons in .work-flow/type-reasons. ADR 0026.
<!-- SECTION:FINAL_SUMMARY:END -->
