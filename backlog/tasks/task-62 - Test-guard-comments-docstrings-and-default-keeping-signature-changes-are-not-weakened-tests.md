---
id: TASK-62
title: >-
  Test guard: comments, docstrings and default-keeping signature changes are not
  weakened tests
status: To Do
assignee: []
created_date: '2026-12-13 16:39'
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
- [ ] #1 tests/unit/domain/test_test_guard.py: removing or rewording a `#` comment line in a test file gives no finding; removing a line with code and a trailing comment still does
- [ ] #2 Same file: changing a docstring's opening line, and a line inside a multi-line docstring whose opening is in the hunk, gives no finding
- [ ] #3 Same file: `def __init__(self, a, b=1):` to `def __init__(self, a, b=1, c=None):` gives no finding; dropping a parameter, changing a default or adding one without a default stays a finding
- [ ] #4 Same file: an existing assertion removed in the same hunk as a docstring or signature change is still reported (no regression in the current guard tests)
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->
