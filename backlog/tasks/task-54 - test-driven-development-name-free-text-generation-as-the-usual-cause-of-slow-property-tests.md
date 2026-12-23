---
id: TASK-54
title: >-
  test-driven-development: name free-text generation as the usual cause of slow
  property tests
status: Done
assignee: []
created_date: '2026-12-13 09:11'
updated_date: '2026-12-13 11:26'
labels: []
milestone: m-6
dependencies: []
ordinal: 59000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
The skill's timing rule suggests a smaller Hypothesis budget, but in the test bed free-text generation (st.text) was the cost: 1.6-1.9 s on a cold cache under xdist even at ~1 ms per example, 0.2 s outside pytest. st.sampled_from pools or pregenerated tables, with the tricky cases listed explicitly (dots, spaces, non-ASCII, placeholders), fixed it. Source: personal-finances test-bed feedback, 2026-12-13.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Check in tests/integration/test_skills.py passes: test-driven-development SKILL.md's 1 s rule names st.text cost and the sampled_from/pregenerated-table remedy with explicit tricky cases
- [x] #2 make check passes
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Seen in TASK-48 (2026-12-13): tests/unit/domain/test_denylist.py::test_a_term_inserted_anywhere_is_found_in_any_case failed once on a cold first pytest run in a fresh worktree (likely the 200 ms deadline of the dev Hypothesis profile), then passed 3 times. A flaky failure during a mutants run counts a mutant as killed.

Also changed the existing test_denylist.py property test_a_term_inserted_anywhere_is_found_in_any_case (it failed once on a cold run in TASK-48): before/after now come from a fixed pool of tricky pieces instead of st.text(). Review found it no weaker against the matcher (casefold containment per splitlines line: no input around an ASCII term can make it fail) and keeps classes st.text rarely produces (adjacent letter, dots, placeholders); a combining mark and a zero-width space were added to the pool after review.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
test-driven-development's 1 s rule names free-text generation (st.text) as the usual cost of a slow property test and the remedy: st.sampled_from pools or pregenerated tables with the tricky cases listed (dots, spaces, non-ASCII, placeholders). Check in test_skills.py. The denylist property test now uses such a pool.
<!-- SECTION:FINAL_SUMMARY:END -->
