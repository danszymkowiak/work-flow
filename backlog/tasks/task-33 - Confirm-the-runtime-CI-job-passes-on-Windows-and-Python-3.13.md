---
id: TASK-33
title: Confirm the runtime CI job passes on Windows and Python 3.13
status: Done
assignee: []
created_date: '2026-12-12 18:48'
updated_date: '2026-12-12 19:49'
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
- [x] #1 runtime job green on windows-latest
- [x] #2 runtime job green on ubuntu-latest
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 make check passes
- [x] #2 claude plugin validate . passes (once the plugin manifests exist)
- [x] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
From TASK-10: on Windows, watch the test guard's path handling. git rev-parse --show-toplevel returns C:/... with forward slashes, while tool_input.file_path uses backslashes; a mismatch would make the guard misjudge which files are tests. The timeout kill now uses taskkill /T on Windows (no os.killpg).

2026-12-12: TASK-38 replaces the edit-time test guard with a git diff check, so the note above about Windows path handling in the guard becomes moot once TASK-38 lands; if the Windows job fails only in test_guard tests before then, fix it there or wait for TASK-38.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
CI run 49018347209 (f2d02fa): runtime job green on windows-latest and ubuntu-latest with Python 3.13. Getting there took: a test fake keyed by POSIX path (f1ecbbc); .gitattributes forcing LF, since CRLF checkouts broke bash scripts including the plugin launcher (ed14a55); the stop check running Git for Windows' bash instead of the WSL stub, found by walking absolute PATH folders (ed14a55, c67d3dc, 6602513, ebae025); removing memory-report, whose tests failed on Windows (TASK-29, 32ca25d). Remaining Windows hardening (git and taskkill by full path) is an AC on TASK-38.
<!-- SECTION:FINAL_SUMMARY:END -->
