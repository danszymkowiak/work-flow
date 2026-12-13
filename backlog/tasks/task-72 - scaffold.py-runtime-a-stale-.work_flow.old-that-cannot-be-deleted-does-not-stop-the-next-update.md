---
id: TASK-72
title: >-
  scaffold.py runtime: a stale .work_flow.old that cannot be deleted does not
  stop the next update
status: To Do
assignee: []
created_date: '2026-12-13 21:31'
updated_date: '2026-12-13 21:31'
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
- [ ] #1 plugins/work-flow/skills/setup/test_scaffold.py: with a stale non-empty .work_flow.old that cannot be deleted (rmtree patched) and a STAMP matching the current copy, 'scaffold.py runtime' exits 0 and installs the new copy and STAMP
- [ ] #2 Same file: a later run without the patch leaves only STAMP and work_flow in the lib folder
- [ ] #3 make check passes with the existing rollback and interrupted-swap tests in test_scaffold.py unchanged
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->
