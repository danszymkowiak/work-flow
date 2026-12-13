---
id: TASK-52
title: >-
  semgrep rule work-flow-mock-unit-under-test: match the call anywhere in the
  with body
status: To Do
assignee: []
created_date: '2026-12-13 09:11'
labels: []
milestone: m-6
dependencies: []
ordinal: 57000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
The rule matches $MODULE.$NAME(...) only as a bare statement inside with patch.object(...), so assert json.dumps(1) == 'x' under with patch.object(json, 'dumps', ...) is not flagged (probe confirmed). Use pattern-inside on the with block plus the call as an expression. Source: personal-finances test-bed feedback, 2026-12-13.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 templates/semgrep/work-flow.py has a # ruleid: case with the call inside an assert under patch.object
- [ ] #2 make check passes (it runs semgrep --test on the template rules)
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->
