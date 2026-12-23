---
id: TASK-79
title: Windows runtime CI job passes again
status: Done
assignee: []
created_date: '2026-12-23 08:24'
updated_date: '2026-12-23 08:29'
labels:
  - bug
milestone: m-3
dependencies: []
ordinal: 84000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
The runtime (windows-latest) job fails 16 integration tests, on main too. One cause is a bug: the refresh command in the session-start warning mixes backslashes with forward slashes on Windows. The others are tests: a bare bash is the WSL stub, and the fake uv scripts assume POSIX paths. Touches entrypoints.cli (imported by wiring only).
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 The runtime (windows-latest) job is green on PR 5
- [x] #2 make check passes and the runtime (ubuntu-latest) job stays green
- [x] #3 A test in tests/unit/test_cli.py passes: the refresh command names the plugin with forward slashes for a Windows path, and the project too (its Windows form is exercised by the windows-latest job)
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 make check passes
- [x] #2 claude plugin validate . passes (once the plugin manifests exist)
- [x] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
CI run 51286537310: windows-latest and ubuntu-latest green. The session-start refresh command uses forward slashes on Windows. Tests run Git Bash through find_bash instead of the WSL stub, and the fake uv works under Git Bash. The fresh-clone backlog-lint test is skipped off POSIX, like its neighbours, because make on Windows finds the real uv.exe.
<!-- SECTION:FINAL_SUMMARY:END -->
