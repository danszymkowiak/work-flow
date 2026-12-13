---
id: TASK-60
title: >-
  test guard: no findings on the guard's own source or on collect_ignore in
  ordinary code
status: Done
assignee: []
created_date: '2026-12-13 11:05'
updated_date: '2026-12-13 12:37'
labels: []
milestone: m-6
dependencies:
  - TASK-51
ordinal: 65000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Seen in this repo while doing TASK-51 (2026-12-13): is_test_path treats src/work_flow/domain/test_guard.py and its vendored copy as test files because the name matches test_*.py, so every edit to the guard's source is reported as removed test lines; and any line containing collect_ignore in any file (the guard's own source included) raises a config flag. A test_*.py file under a source package that holds no tests should not count as a test file, and collect_ignore should be a flag only in conftest.py and test config files. Refactors that move test setup into a fixture or helper stay findings by design (the guard works line by line).
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Unit test in tests/unit/domain/test_test_guard.py passes: a change to src/<pkg>/domain/test_guard.py (no test functions, outside tests/) gives no finding
- [x] #2 Unit test passes: collect_ignore added to conftest.py is a flag; the same word in a module outside test config is not
- [x] #3 make check passes
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
A test_*.py / *_test.py file outside tests/ is judged only when it holds a test definition (def test*, class Test*, assigned Test* name) in the working tree (git grep -L, fail closed) or a diff adds or removes one; the guard's own source is no longer reported. collect_ignore is a flag only in conftest.py and test config files. Shared table keeps the POSIX and Python patterns in step. ADR 0019 supersedes 0018.
<!-- SECTION:FINAL_SUMMARY:END -->
