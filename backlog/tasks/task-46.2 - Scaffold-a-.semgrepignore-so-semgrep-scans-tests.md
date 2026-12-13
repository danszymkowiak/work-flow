---
id: TASK-46.2
title: Scaffold a .semgrepignore so semgrep scans tests/
status: To Do
assignee: []
created_date: '2026-12-13 09:11'
labels: []
milestone: m-6
dependencies: []
parent_task_id: TASK-46
ordinal: 48000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
semgrep's built-in default ignore skips tests/, and the scaffold writes no .semgrepignore, so the rules for tests (e.g. work-flow-mock-unit-under-test) never fire. Scaffold one that replaces the defaults: .git/ .venv/ .claude/ backlog/ docs/ node_modules/ build/ dist/, without tests/. Source: personal-finances test-bed feedback, 2026-12-13.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 Template .semgrepignore exists and does not list tests/; test_templates.py checks it
- [ ] #2 Integration test passes: semgrep on a scaffolded project with a planted tests/test_x.py violation flags it
- [ ] #3 make check passes
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->
