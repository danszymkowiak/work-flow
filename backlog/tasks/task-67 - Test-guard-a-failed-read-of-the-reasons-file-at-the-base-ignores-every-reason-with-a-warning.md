---
id: TASK-67
title: >-
  Test guard: a failed read of the reasons file at the base ignores every
  reason, with a warning
status: Done
assignee: []
created_date: '2026-12-13 17:53'
updated_date: '2026-12-13 19:17'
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
- [x] #1 tests/unit/workflows/test_guard_tests.py: when reading the base version fails (a Reasons value marking the failure), no reason clears a finding at stop or push, and the message carries a warning
- [x] #2 tests/integration/test_git_history.py: a reasons file absent at the base reads as empty with no warning; a failing read at the base (e.g. an unknown base rev that still passes the log step, or a fake git) gives the failure marker and a warning
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Base: a0529404ca3d9292e81edbe249144926d25d16a5

Two review rounds. First: symlink/folder modes, guard_stop assertion, base warning wording. Second (fixed in the main session): the symlink/folder test asserts the base wording; a gitlink-at-the-reasons-path test. make check green.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
io/git.py reads the committed reasons file by its ls-tree mode: absent or submodule reads "", a regular file is read with git show, a symlink, folder or failing git is None. guard_tests: a None base ignores every reason at stop and push, a None HEAD at push, each with a warning. Unit tests on the workflow, integration tests with a fake git failing at ls-tree or show, a committed symlink, folder and gitlink. ADR 0023 supersedes 0021.
<!-- SECTION:FINAL_SUMMARY:END -->
