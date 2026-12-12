---
id: TASK-37
title: >-
  TDD skill: run pytest in parallel with xdist, and keep every unit test under 1
  second
status: To Do
assignee: []
created_date: '2026-12-12 19:15'
labels:
  - feature
dependencies: []
priority: medium
ordinal: 37000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Part of the test-driven-development skill (plugins/work-flow/skills/test-driven-development). Whenever the agent runs pytest, it runs with pytest-xdist on 8 workers (-n 8), so pytest-xdist must be a dev dependency (this repo's pyproject and the template the setup skill applies). A unit test that takes more than 1 second when timed is a broken test and must be rewritten (faster fixture, fake instead of real I/O, smaller Hypothesis budget), not tolerated. Leanings to settle while working: enforce -n 8 through pytest config (addopts) or a PreToolUse hook that adds it to the agent's pytest calls, rather than only skill prose; time unit tests with --durations or a conftest check that fails a unit test over 1 s, with integration tests exempt; check that coverage (pytest-cov) and Hypothesis still work under xdist. The skill is vendored from superpowers, so record the change in plugins/work-flow/NOTICE. Must work on Windows and Python 3.13.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 pytest-xdist is a dev dependency, and every pytest run by the agent uses 8 workers (-n 8)
- [ ] #2 A unit test that takes over 1 second fails the check and the TDD skill says to rewrite it
- [ ] #3 The test-driven-development SKILL.md states both rules, and NOTICE records the change from upstream
- [ ] #4 make check passes with coverage still at 100% under xdist
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->
