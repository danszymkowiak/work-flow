---
id: TASK-62
title: >-
  Test guard: comments, docstrings and default-keeping signature changes are not
  weakened tests
status: Done
assignee: []
created_date: '2026-12-13 16:39'
updated_date: '2026-12-13 17:32'
labels: []
milestone: m-6
dependencies: []
ordinal: 67000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Trial feedback (2026-12-13): the guard compares removed lines, so it flagged the first line of a docstring in a fake and a fake's __init__ that only gained an optional argument. Neither can weaken a test. Removed or changed comments and docstring lines, and a def line whose new signature keeps every old parameter with its old default and only adds parameters with defaults, are not findings. Anything else on the same lines (an assertion, a removed parameter, a changed default) still is. If this changes a rule ADR 0014 or 0017 records, supersede it on closing.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 tests/unit/domain/test_test_guard.py: removing or rewording a `#` comment line in a test file gives no finding; removing a line with code and a trailing comment still does
- [x] #2 Same file: changing a docstring's opening line, and a line inside a multi-line docstring whose opening is in the hunk, gives no finding
- [x] #3 Same file: `def __init__(self, a, b=1):` to `def __init__(self, a, b=1, c=None):` gives no finding; dropping a parameter, changing a default or adding one without a default stays a finding
- [x] #4 Same file: an existing assertion removed in the same hunk as a docstring or signature change is still reported (no regression in the current guard tests)
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Base: aadd39e8c9aad9d8a431e8f777557effcdcc7311

Two review rounds. Second round left: ADR (written at close: 0020 supersedes 0019); the documented gap widened to comment- or docstring-looking lines in a string opened out of sight; the moved-test integration test pinned to [SKIP, REMOVED] (main session). make check: test-unit fails only on two untouched test_sync tests over the 1 s limit under machine load (an unrelated process at 100% CPU); CI=1 unit 252 passed, integration 200 passed.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
The test guard reads diffs with -U1 (context lines never judged, still hunk boundaries) and no longer reports comment lines, docstrings (a string right after a visible def/class header, and its lines while the opening is in the hunk) or a def line whose new signature keeps every caller (old parameters an unchanged prefix, new ones only with literal defaults, no *args/**kwargs change); none of these when the line holds a skip. Expected strings in assertions stay findings. Unit tests in test_test_guard.py for each criterion and the review cases; integration tests in test_git_history.py on real git output (the trial case, a changed expected string, skips on new/existing/moved tests with context). ADR 0020 supersedes 0019. Known gaps in the module docstring and ADR: look-alike lines inside a string opened out of sight; multi-line signatures.
<!-- SECTION:FINAL_SUMMARY:END -->
