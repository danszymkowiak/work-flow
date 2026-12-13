---
id: TASK-54
title: >-
  test-driven-development: name free-text generation as the usual cause of slow
  property tests
status: To Do
assignee: []
created_date: '2026-12-13 09:11'
updated_date: '2026-12-13 10:52'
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
- [ ] #1 Check in tests/integration/test_skills.py passes: test-driven-development SKILL.md's 1 s rule names st.text cost and the sampled_from/pregenerated-table remedy with explicit tricky cases
- [ ] #2 make check passes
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
<!-- SECTION:NOTES:END -->
