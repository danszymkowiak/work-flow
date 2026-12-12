---
id: TASK-33
title: Confirm the runtime CI job passes on Windows and Python 3.13
status: To Do
assignee: []
created_date: '2026-12-12 18:48'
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
