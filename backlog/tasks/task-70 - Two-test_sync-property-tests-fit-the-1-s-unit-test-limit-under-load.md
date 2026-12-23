---
id: TASK-70
title: Two test_sync property tests fit the 1 s unit-test limit under load
status: Done
assignee: []
created_date: '2026-12-13 18:47'
updated_date: '2026-12-13 21:21'
labels: []
milestone: m-6
dependencies: []
ordinal: 75000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
During the 2026-12-13 run, make check failed on most runs under machine load only because test_planning_after_applying_plans_nothing_but_conflicts and test_never_touches_an_existing_file_it_does_not_own in tests/unit/domain/test_sync.py took 1.0-1.5 s, over the 1 s limit; CI=1 passed every time. Make them fast enough to have headroom (smaller Hypothesis budget or smaller strategies), without losing what they check.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 `uv run pytest tests/unit/domain/test_sync.py -n0 --durations=0` on an idle machine shows each of the two tests under 0.5 s
- [x] #2 A mutation check: the mutants that these two tests kill today (`/work-flow:mutants` on src/work_flow/domain/sync.py, or the baseline in the mutants state file) are still killed
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [x] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Base: ca6cda419daf318470e3e777321ae5d0e0bc276e
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
The two sync property tests draw each tree as one fixed-length byte string over the same path pools. Byte i mod 4 makes path i absent or gives it one of b'', b'a', b'b'. Each test now runs in 0.13-0.19 s (it was 0.25-0.34 s, and 1.0-1.5 s under load). With cosmic-ray on sync.py, seeds 0, 1 and 2 at 100 examples, each test kills the same mutants before and after: 62 and 33 of 224. The test bodies are unchanged. The removed strategy lines are recorded in .work-flow/test-reasons.
<!-- SECTION:FINAL_SUMMARY:END -->
