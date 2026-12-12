---
id: TASK-6
title: 'sync shell: filesystem adapter and CLI'
status: Done
assignee: []
created_date: '2026-12-12 10:33'
updated_date: '2026-12-12 10:43'
labels: []
milestone: m-0
dependencies:
  - TASK-5
priority: high
type: feature
ordinal: 6000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
`work-flow sync --target <repo> [--dry-run]` runs the plan from the sync core against the filesystem, prints what changed, and with --dry-run writes nothing.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Integration tests: fresh repo, existing settings.json with other keys preserved, second run produces no changes, --dry-run writes nothing
- [x] #2 After syncing into a scratch repo, the skills and agents are present under .claude/ and settings.json holds the hooks
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 make check passes
- [x] #2 claude plugin validate . passes (once the plugin manifests exist)
- [x] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
work-flow sync --target <repo> [--plugin <dir>] [--dry-run]: LocalFilesystem adapter (skips __pycache__), CLI output per action ('would ' prefix on dry run, 'up to date' when nothing to do), exit 1 on conflicts, 2 on invalid JSON. Default plugin folder is plugins/qkit in this checkout. Integration tests: fresh repo, settings keys preserved, second run byte-identical, dry run writes nothing, deletes only own files, real plugin syncs. Running without the package installed (tools/sync.py) is TASK-4.
<!-- SECTION:FINAL_SUMMARY:END -->
