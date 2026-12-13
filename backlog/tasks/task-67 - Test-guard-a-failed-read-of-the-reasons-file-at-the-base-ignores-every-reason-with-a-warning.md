---
id: TASK-67
title: >-
  Test guard: a failed read of the reasons file at the base ignores every
  reason, with a warning
status: To Do
assignee: []
created_date: '2026-12-13 17:53'
labels: []
milestone: m-6
dependencies:
  - TASK-63
ordinal: 72000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Left standing after TASK-63's second review. io/git.py reads the reasons file at HEAD and at the base with `git show` and treats any failure as "missing at that commit" (""). At the base that fails open: if the show fails while the file exists there, every old entry counts as new, so a reason from an earlier branch clears a new removal at stop again, silently. Tell "path not in this commit" apart from a git failure (e.g. `git cat-file -e <rev>:<path>` first); on a real failure ignore all reasons and warn.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 tests/unit/workflows/test_guard_tests.py: when reading the base version fails (a Reasons value marking the failure), no reason clears a finding at stop or push, and the message carries a warning
- [ ] #2 tests/integration/test_git_history.py: a reasons file absent at the base reads as empty with no warning; a failing read at the base (e.g. an unknown base rev that still passes the log step, or a fake git) gives the failure marker and a warning
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->
