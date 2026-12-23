---
id: TASK-72
title: >-
  scaffold.py runtime: a stale .work_flow.old that cannot be deleted does not
  stop the next update
status: Done
assignee: []
created_date: '2026-12-13 21:31'
updated_date: '2026-12-13 21:38'
labels: []
milestone: m-6
dependencies: []
ordinal: 77000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
After TASK-71, if a committed run leaves a .work_flow.old it cannot delete (for example because of locked files on Windows), every later 'scaffold.py runtime' fails at its first rename, work_flow -> .work_flow.old. The message is now correct, but the runtime can never be updated until the user deletes the folder by hand. The run should get past it, for example by moving the stale copy to a free name the way _set_aside does for .work_flow.failed*, and sweeping it later.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 plugins/work-flow/skills/setup/test_scaffold.py: with a stale non-empty .work_flow.old that cannot be deleted (rmtree patched) and a STAMP matching the current copy, 'scaffold.py runtime' exits 0 and installs the new copy and STAMP
- [x] #2 Same file: a later run without the patch leaves only STAMP and work_flow in the lib folder
- [x] #3 make check passes with the existing rollback and interrupted-swap tests in test_scaffold.py unchanged
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [x] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Base: a39214bc399d69d542a4f9f8999bd23e3627402e
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
On a committed run, scaffold.py runtime now moves a stale .work_flow.old aside to a free .work_flow.failed[.<n>] name, and the sweep removes it later. If the rename fails, it falls back to deleting the folder. A stale copy that cannot be deleted no longer blocks the update. A copy that can be neither renamed nor deleted still fails as before: the copy and STAMP are left as they were, with a note to delete the folder by hand. One test from TASK-71 was replaced; the reasons are in .work-flow/test-reasons. The setup suite runs 45 tests.
<!-- SECTION:FINAL_SUMMARY:END -->
