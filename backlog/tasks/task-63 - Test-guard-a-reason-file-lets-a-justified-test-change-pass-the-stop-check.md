---
id: TASK-63
title: 'Test guard: a reason file lets a justified test change pass the stop check'
status: Done
assignee: []
created_date: '2026-12-13 16:39'
updated_date: '2026-12-13 17:53'
labels: []
milestone: m-6
dependencies:
  - TASK-62
ordinal: 68000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Trial feedback (2026-12-13): a justified edit to a test or helper blocks every stop until it is undone. Accept a short written reason per change: a finding with a reason shows as a notice and does not block the stop; the push guard still asks the user, and shows the reasons. Where the reasons live (a file per change, one file keyed by finding, or a commit trailer) is decided in this task, and recorded in an ADR on closing.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 tests/unit/domain/test_test_guard.py: on_stop with a finding that has a matching reason returns a notice, not a block; the same finding without one still blocks
- [x] #2 Same file: a reason matches only its own finding (path and changed text); an empty reason or one for another finding does not clear it
- [x] #3 Same file: on_push lists the reasons next to their findings and still asks
- [x] #4 Integration test: the stop-check hook in a temp repo with a weakened test and a reason entry exits without blocking; removing the entry blocks
- [x] #5 endlesstask SKILL.md and the guard's block message name how to give a reason; a test in tests/integration/test_skills.py checks the skill names it
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Base: db55d4e2579fef09754a0c9d52c47618a287ec6c

Two review rounds. After the second, fixed in the main session: parent-folder symlink also rejected (+ integration test), the working-tree warning only at stop, the once-blocked test asserts the middle verdict. Left standing: a failed git show at the base fails open -> TASK-67. make check: test-unit fails only on the two untouched test_sync tests over 1 s under load; CI=1 unit 271 passed, integration 209 passed.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
A finding with a reason in the committed file .work-flow/test-reasons (`<finding key> <reason>`, key printed by the block message) does not block the stop and shows in the user notice; push still asks, listing each committed reason under its finding. Only entries new since the guard base count; a symlinked/unreadable file is ignored with a warning; adding or changing a reason shows a new notice. Domain parses and matches (test_guard.py), workflows pick worktree vs committed minus base (guard_tests.py), io reads via git show and a non-following file read (git.py). endlesstask rules table says how to give a reason. Unit, workflow and integration tests incl. the real Stop hook. ADR 0021 supersedes 0020. Follow-up: TASK-67.
<!-- SECTION:FINAL_SUMMARY:END -->
