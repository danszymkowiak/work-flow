---
id: TASK-46.4
title: The plugin follows its own semgrep rules
status: To Do
assignee: []
created_date: '2026-12-13 09:11'
labels: []
milestone: m-6
dependencies: []
parent_task_id: TASK-46
ordinal: 50000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
src/work_flow/domain/sync.py calls .get("hooks", {}) (lines 116, 145, 167), which the work-flow-config-get-default rule blocks; it surfaced when a project committed the vendored lib and the pre-commit semgrep hook scanned it. Fix the code (index the key or name the default), vendor it (make vendor, ADR 0012), run the rules over this repo's src in make check, and have the template's semgrep hook exclude ^\.claude/work-flow/. Source: personal-finances test-bed feedback, 2026-12-13.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 make check runs semgrep with the template rules over src/ and passes
- [ ] #2 Template .pre-commit-config.yaml semgrep hook excludes ^\.claude/work-flow/; test_templates.py checks it
- [ ] #3 make check passes (including the vendored-copy check)
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->
