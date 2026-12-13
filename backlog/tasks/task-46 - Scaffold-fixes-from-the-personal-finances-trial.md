---
id: TASK-46
title: Scaffold fixes from the personal-finances trial
status: Done
assignee: []
created_date: '2026-12-13 09:11'
updated_date: '2026-12-13 10:08'
labels: []
milestone: m-6
dependencies: []
ordinal: 46000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
The personal-finances test bed found five scaffold defects that leave a generated project failing its own checks or enforcing less than its ADRs promise. Done when every subtask is Done. Source: personal-finances test-bed feedback, 2026-12-13. (Sandbox item A4 went to TASK-43 and TASK-44.)
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Every subtask of this task is Done (backlog task list -p <this id> --plain)
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
All five subtasks from the personal-finances trial done: 46.1 gitignore keeps the runtime, 46.2 .semgrepignore, 46.3 core-is-pure contract, 46.4 plugin follows its semgrep rules, 46.5 cosmic-ray as a dev dependency.
<!-- SECTION:FINAL_SUMMARY:END -->
