---
id: TASK-70
title: Two test_sync property tests fit the 1 s unit-test limit under load
status: To Do
assignee: []
created_date: '2026-12-13 18:47'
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
- [ ] #1 `uv run pytest tests/unit/domain/test_sync.py -n0 --durations=0` on an idle machine shows each of the two tests under 0.5 s
- [ ] #2 A mutation check: the mutants that these two tests kill today (`/work-flow:mutants` on src/work_flow/domain/sync.py, or the baseline in the mutants state file) are still killed
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->
