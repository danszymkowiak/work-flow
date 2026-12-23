---
id: TASK-71
title: >-
  scaffold.py runtime: a leftover .work_flow.failed or .work_flow.old cannot
  block the rollback
status: Done
assignee: []
created_date: '2026-12-13 19:28'
updated_date: '2026-12-13 21:31'
labels: []
milestone: m-6
dependencies:
  - TASK-68
ordinal: 76000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Left standing after TASK-68's second review. (1) `_put_back` and the no-old-copy rollback rename `work_flow` to `.work_flow.failed` without checking it exists; it does whenever an earlier delete only printed its "could not delete" note (locked files on Windows). Rename onto an existing folder fails on Windows (and on POSIX when non-empty), so the rollback raises before the old copy is renamed back, and every later run fails the same way in `_clear_leftovers`. The interrupted-swap test uses an empty `.work_flow.failed`, which POSIX rename replaces silently. (2) `_after_failure` says the old copy is in `.work_flow.old` whenever that folder exists, even when a stale one made the first rename fail and the good copy is still in `work_flow`.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 plugins/work-flow/skills/setup/test_scaffold.py: with a non-empty `.work_flow.failed` already present, a failing swap and a later run both put the old copy back (the rename goes to a unique name or the leftover is cleared first; leftovers `.work_flow.failed*` are swept)
- [x] #2 Same file: with a stale `.work_flow.old` that could not be deleted, a failing run says the copy and STAMP were left as they were, not that the old copy is in `.work_flow.old`
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [x] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Base: df901814f5ca3c96b7a0ce5f299c9ffc161d2875
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
scaffold.py runtime moves a failed copy aside to the first free name, .work_flow.failed or .work_flow.failed.<n>, so leftovers from a failed delete cannot block the rollback. Later runs sweep only those names. When undoing fails, the error names both failures, and an interrupt stays an interrupt. The message says the old copy is in .work_flow.old only when putting it back failed, which includes an earlier run's copy. A stale .work_flow.old no longer leads to that wrong message. A first install that cannot be moved aside says the copy is unstamped. The setup suite runs 43 tests.
<!-- SECTION:FINAL_SUMMARY:END -->
