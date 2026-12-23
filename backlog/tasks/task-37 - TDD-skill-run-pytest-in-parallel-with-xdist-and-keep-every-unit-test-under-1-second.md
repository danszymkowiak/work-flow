---
id: TASK-37
title: >-
  TDD skill: run pytest in parallel with xdist, and keep every unit test under 1
  second
status: Done
assignee: []
created_date: '2026-12-12 19:15'
updated_date: '2026-12-13 06:17'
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
- [x] #1 pytest-xdist is a dev dependency, and every pytest run by the agent uses 8 workers (-n 8)
- [x] #2 A unit test that takes over 1 second fails the check and the TDD skill says to rewrite it
- [x] #3 The test-driven-development SKILL.md states both rules, and NOTICE records the change from upstream
- [x] #4 make check passes with coverage still at 100% under xdist
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 make check passes
- [x] #2 claude plugin validate . passes (once the plugin manifests exist)
- [x] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
pytest-xdist is a dev dependency and pyproject addopts carries -n 8, so every pytest run here (make check, CI, the agent's bare pytest) uses 8 workers; coverage stays 100% and Hypothesis works under xdist. tests/timing.py is a pytest plugin (loaded from tests/conftest.py) that fails any unit test, not marked integration, whose call phase takes over unit_test_limit seconds (ini option, default 1.0), with a message saying to rewrite it; tests/unit/test_timing.py covers it through pytester. Under the CI Hypothesis profile (1000 examples) two sync property tests took about 1.25 s; they are capped at 300 examples (min with the profile). The TDD SKILL.md has a 'Running Python Tests' section with both rules and a checklist item; NOTICE records the change; CONTRIBUTING.md states the rule. Enforced through addopts rather than a hook (leaning chosen). The scaffold template side is TASK-30 AC #6. Risk: GitHub runners are slower than this machine; the slowest unit test here is 0.63 s under the CI profile, so a CI timing failure is possible and would mean another budget cut. No ADR: a tooling detail under ADR 0010.
<!-- SECTION:FINAL_SUMMARY:END -->
