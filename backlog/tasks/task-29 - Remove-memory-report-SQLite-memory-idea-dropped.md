---
id: TASK-29
title: Remove memory-report (SQLite memory idea dropped)
status: Done
assignee: []
created_date: '2026-12-12 18:36'
updated_date: '2026-12-12 19:41'
labels:
  - chore
dependencies: []
ordinal: 29000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Inbox TASK-1 (2026-12-12) dropped the SQLite memory store, and the debrief skill (TASK-17) uses Claude Code's built-in auto memory instead. That leaves the TASK-16 code unused. Remove domain/memory.py, application/memory_report.py, the memory-report CLI command and its WORK_FLOW_MEMORY_CMD / WORK_FLOW_PROMOTE_HITS handling, and their tests. Also remove adapters/process.run_shell and the run_command context field if nothing else uses them. Remove the SQLite entry and the '3 hits to promote' threshold from docs/open-questions.md.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 No reference to memory-report, WORK_FLOW_MEMORY_CMD or WORK_FLOW_PROMOTE_HITS remains in src/, tests/ or docs/
- [x] #2 docs/open-questions.md no longer lists the SQLite memory store
- [x] #3 make check passes (coverage, vulture and import-linter included)
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Removed the unused memory-report feature: domain/memory.py, application/memory_report.py, the CLI command, WORK_FLOW_MEMORY_CMD/WORK_FLOW_PROMOTE_HITS, run_shell and the run_command/today context fields, with their tests; dropped the SQLite question and the promote threshold from open-questions. Done now because its tests failed on Windows (shell=True quoting) and the code was due to go.
<!-- SECTION:FINAL_SUMMARY:END -->
