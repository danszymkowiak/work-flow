---
id: TASK-4
title: 'Runtime packaging: plugin and templates reach the work_flow code'
status: To Do
assignee: []
created_date: '2026-12-12 10:33'
updated_date: '2026-12-12 18:28'
labels: []
milestone: m-0
dependencies:
  - TASK-1
priority: high
type: feature
ordinal: 4000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
The hook scripts, `sync` and the template scripts must run on a locked-down machine where the package cannot be installed, using the standard library only. Decide how the plugin folder (and copied templates) get the `work_flow` code, and which Python versions the runtime must support (scaffold: >=3.14, plan: 3.11+). Waits on the inbox.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 Chosen mechanism implemented, with a make target and a check (make check and CI) that fails when the shipped copy drifts from src/
- [ ] #2 Runtime code runs on the agreed minimum Python version, checked in CI
- [ ] #3 tools/sync.py (or its replacement) runs from a fresh clone without installing anything
- [ ] #4 Hook commands and shipped scripts run on Windows (CI job on windows-latest with Python 3.13)
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Waits on inbox TASK-1: packaging mechanism and Python floor. Leaning: vendored lib/ copy plus drift check; requires-python >=3.11.

Inbox answered 2026-12-12: option (a) vendored lib/ + drift check; Python floor 3.13 (new ADR superseding the version part of 0008/0005 when closing). Target machine is Windows: hook commands cannot assume python3 or POSIX paths (python3 is usually absent on Windows; consider py -3 / python), and the install location differs.
<!-- SECTION:NOTES:END -->
