---
id: TASK-48
title: 'mutants: test io, entrypoints and wiring with the integration tests too'
status: To Do
assignee: []
created_date: '2026-12-13 09:11'
labels: []
milestone: m-6
dependencies: []
ordinal: 53000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
The test command is pytest -m 'not integration', but io/entrypoints/wiring modules are covered by integration tests (ADR 0016), so nearly all their mutants survive. Here, the 2026-12-13 baseline had 123 survivors killed only by the integration tests, re-run by hand and accepted as noise; the full suite costs 2.2 s against 1.5 s. Default to the full test suite; keep unit-only as an option for projects whose integration tests are slow, with module-path then limited to domain and workflows. Source: personal-finances test-bed feedback, 2026-12-13.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 Check in tests/integration/test_skills.py passes: mutants SKILL.md's default test-command runs the full suite and names the unit-only option with its domain/workflows module limit
- [ ] #2 The .mutants.json entries whose reason starts 'killed by the integration test' are removed, and a full-suite run on the modules they name reports none of them as survivors
- [ ] #3 make check passes
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->
