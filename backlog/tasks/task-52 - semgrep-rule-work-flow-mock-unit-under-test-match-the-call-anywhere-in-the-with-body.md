---
id: TASK-52
title: >-
  semgrep rule work-flow-mock-unit-under-test: match the call anywhere in the
  with body
status: Done
assignee: []
created_date: '2026-12-13 09:11'
updated_date: '2026-12-13 11:14'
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
- [x] #1 templates/semgrep/work-flow.py has a # ruleid: case with the call inside an assert under patch.object
- [x] #2 make check passes (it runs semgrep --test on the template rules)
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
work-flow-mock-unit-under-test matches the whole with patch.object(...) block (with or without 'as fake', any number of managers) and looks for $MODULE.$NAME(...) anywhere in its body via metavariable-pattern, so calls inside asserts, if/for and nested with are flagged; findings stay on the with line. Fixtures for each form plus ok cases (call after the block, a different patched function, assertions on the mock only).
<!-- SECTION:FINAL_SUMMARY:END -->
