---
id: TASK-63
title: 'Test guard: a reason file lets a justified test change pass the stop check'
status: To Do
assignee: []
created_date: '2026-12-13 16:39'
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
- [ ] #1 tests/unit/domain/test_test_guard.py: on_stop with a finding that has a matching reason returns a notice, not a block; the same finding without one still blocks
- [ ] #2 Same file: a reason matches only its own finding (path and changed text); an empty reason or one for another finding does not clear it
- [ ] #3 Same file: on_push lists the reasons next to their findings and still asks
- [ ] #4 Integration test: the stop-check hook in a temp repo with a weakened test and a reason entry exits without blocking; removing the entry blocks
- [ ] #5 endlesstask SKILL.md and the guard's block message name how to give a reason; a test in tests/integration/test_skills.py checks the skill names it
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->
