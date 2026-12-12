---
id: TASK-33
title: Confirm the runtime CI job passes on Windows and Python 3.13
status: To Do
assignee: []
created_date: '2026-12-12 18:48'
updated_date: '2026-12-12 19:35'
labels:
  - chore
dependencies:
  - TASK-32
ordinal: 33000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
TASK-4 added the runtime job (.github/workflows/ci.yml, ADR 0011): unit and integration tests on Python 3.13, on ubuntu-latest and windows-latest, in bash. It passed locally on Linux with Python 3.13; Windows was not run. Needs a push to GitHub (an inbox question). If Windows fails, fix the code or the tests, not the job.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 runtime job green on windows-latest
- [ ] #2 runtime job green on ubuntu-latest
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
From TASK-10: on Windows, watch the test guard's path handling. git rev-parse --show-toplevel returns C:/... with forward slashes, while tool_input.file_path uses backslashes; a mismatch would make the guard misjudge which files are tests. The timeout kill now uses taskkill /T on Windows (no os.killpg).

2026-12-12: TASK-38 replaces the edit-time test guard with a git diff check, so the note above about Windows path handling in the guard becomes moot once TASK-38 lands; if the Windows job fails only in test_guard tests before then, fix it there or wait for TASK-38.
<!-- SECTION:NOTES:END -->
