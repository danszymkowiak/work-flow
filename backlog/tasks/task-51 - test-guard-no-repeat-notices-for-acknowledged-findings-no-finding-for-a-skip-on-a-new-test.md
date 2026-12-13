---
id: TASK-51
title: >-
  test guard: no repeat notices for acknowledged findings, no finding for a skip
  on a new test
status: Done
assignee: []
created_date: '2026-12-13 09:11'
updated_date: '2026-12-13 11:11'
labels: []
milestone: m-6
dependencies: []
ordinal: 56000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
(13) on_stop blocks once per finding, but the user notice listing findings repeats at every stop until the push, even after the owner approved the change (a switch from st.text to st.sampled_from in the test bed). Let an acknowledgement stick, e.g. show the notice only when the findings change, or a reviewed marker per commit like review_gate's claude-reviewed. (This repo, 2026-12-13) a skipif on a test function added in the same change was reported as 'skip added' to existing tests. Source: personal-finances test-bed feedback, 2026-12-13.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Unit test in tests/unit/domain/test_test_guard.py passes: after a blocked stop, a later stop with the same findings returns no notice
- [x] #2 Unit test passes: a new findings set after that brings the notice back
- [x] #3 Unit test passes: a skip decorator added together with the test function it decorates is no finding
- [x] #4 make check passes
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Test guard shows its user notice once per set of findings and flags (a set hash kept in .git/work-flow/reported), so an acknowledged set stays quiet until it changes. A skip on a newly added test definition (def test*, or class Test* of test methods only, outside conftest.py) is no finding, unless any name it defines was removed in the diff or earlier on the branch. Diffs use --inter-hunk-context=0 and hunks split at context lines. ADR 0018 supersedes 0017.
<!-- SECTION:FINAL_SUMMARY:END -->
