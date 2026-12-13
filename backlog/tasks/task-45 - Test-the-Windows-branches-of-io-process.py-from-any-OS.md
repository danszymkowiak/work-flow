---
id: TASK-45
title: Test the Windows branches of io/process.py from any OS
status: To Do
assignee: []
created_date: '2026-12-13 08:41'
labels: []
dependencies: []
ordinal: 45000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
The mutants baseline (2026-12-13) left 99 survivors in the Windows-only code of src/work_flow/io/process.py: find_bash's Git-for-Windows search (lines 17-29: os.name check, git.exe parents[1:3], bin/bash.exe and usr/bin/bash.exe), find_git's os.name branch (35) and _kill_tree's taskkill call (98-103). No test reaches them: Linux runs skip them and the windows-latest CI job never asserts which bash or taskkill path is chosen. Make the OS, PATH, SYSTEMROOT and the killer injectable (or split pure path-choosing functions out), so the choices can be tested on any OS with tmp_path files.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 Integration tests in tests/integration/test_process_adapter.py pass on Linux: find_bash, told it runs on Windows, prefers <git root>/bin/bash.exe, then usr/bin/bash.exe, then the first non-WSL bash on PATH, then 'bash'
- [ ] #2 A test passes: on Windows find_git returns git.exe from PATH, elsewhere 'git'
- [ ] #3 A test passes: the Windows kill runs <SYSTEMROOT>/System32/taskkill.exe /F /T /PID <pid>, falling back to C:\Windows
- [ ] #4 A cosmic-ray run on src/work_flow/io/process.py with the full test suite leaves no survivor in these branches (or each is accepted in .mutants.json with a reason)
- [ ] #5 make check passes
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->
