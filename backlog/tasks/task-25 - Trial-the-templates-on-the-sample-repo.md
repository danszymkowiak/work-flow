---
id: TASK-25
title: Trial the templates on the sample repo
status: Done
assignee: []
created_date: '2026-12-12 10:34'
updated_date: '2026-12-13 07:11'
labels: []
milestone: m-4
dependencies:
  - TASK-13
  - TASK-20
  - TASK-21
  - TASK-22
  - TASK-23
  - TASK-24
  - TASK-30
  - TASK-41
type: chore
ordinal: 25000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Apply the templates to a fresh copy of examples/sample_repo by running the setup skill (TASK-30), not by copying files by hand.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 scripts/check.sh passes on the sample repo with the templates applied
- [ ] #2 It fails on a planted violation for each semgrep rule
- [ ] #3 The denylist pre-commit hook passes on the whole repo
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-13 (endlesstask): not started; waits on TASK-41 (drop like TASK-19, or run; criterion #3 names a denylist hook the templates lack).
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Dropped at the user's request (2026-12-13, inbox TASK-41): the setup was verified end to end on freshly scaffolded repos during TASK-30 and TASK-40, and the user edits the plugin as they use it. Acceptance criteria left unchecked on purpose.
<!-- SECTION:FINAL_SUMMARY:END -->
