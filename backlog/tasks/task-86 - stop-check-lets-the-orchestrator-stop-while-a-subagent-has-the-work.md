---
id: TASK-86
title: stop-check lets the orchestrator stop while a subagent has the work
status: Done
assignee: []
created_date: '2026-12-23 10:00'
updated_date: '2026-12-23 10:00'
labels: []
dependencies: []
ordinal: 91000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
From personal-finances TASK-21: during an endlesstask hand-off the stop check judged the subagent's half-finished edits and blocked the orchestrator. A marker in the git folder, valid for 2 hours, skips every check of the working tree at stop (fast checks, mypy, test guard, type guard); endlesstask runs the hook by hand before any commit.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 test_a_handoff_skips_the_check_and_says_so_until_the_marker_is_removed passes
- [x] #2 test_a_forgotten_handoff_marker_expires passes
- [x] #3 test_a_handoff_leaves_the_push_guard_on passes
- [x] #4 test_endlesstask_judges_a_test_weakened_during_a_handoff_before_its_commit_hides_it passes
- [x] #5 test_a_handoff_runs_no_type_check_and_uses_up_no_finding_and_no_stop_block passes
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Done; independently reviewed twice. make check and make test-integration pass.
<!-- SECTION:FINAL_SUMMARY:END -->
