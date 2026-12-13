---
id: TASK-68
title: scaffold.py runtime keeps the old copy until the new one is in place
status: Done
assignee: []
created_date: '2026-12-13 18:24'
updated_date: '2026-12-13 19:28'
labels: []
milestone: m-6
dependencies:
  - TASK-65
ordinal: 73000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Left standing after TASK-65's second review. `scaffold.py runtime DEST` deletes DEST/.claude/work-flow/lib/work_flow before copying, and nothing checks first that the plugin runtime exists. A missing runtime or a copy or import failing partway leaves the project with no runtime or a partial one, and a traceback.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 plugins/work-flow/skills/setup/test_scaffold.py: with the plugin runtime missing, `runtime` exits 1 with a message and the old copy and STAMP are unchanged
- [x] #2 Same file: `runtime` copies into a sibling temp folder, stamps it, then swaps it into place; a test that makes the copy fail midway (e.g. an unreadable source file) leaves the old copy and STAMP unchanged and no temp folder behind
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Base: 45fd38a6463b4cc7e595e4e2c8f080e9b608e74b

Two review rounds. First: rollback never deletes before restoring, leftovers decided by STAMP, files reports a missing runtime (exit 1), onexc cleanup, tests for each path. Second left two findings (a leftover .work_flow.failed blocks the rollback on Windows; a misleading message with a stale .work_flow.old) -> TASK-71.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
scaffold.py copies the runtime into lib/.work_flow.new, stamps it there, then swaps: old aside to .work_flow.old, new in, STAMP replaced last, old deleted. A failure renames the partial copy aside and puts the old one back before deleting anything; the next run decides leftovers by hashing work_flow against STAMP. runtime exits 1 with a true message; files exits 1 with 'runtime not installed'. Cleanup retries read-only files and names what it could not delete. 35 setup tests incl. patched failures at each step. Follow-up: TASK-71.
<!-- SECTION:FINAL_SUMMARY:END -->
