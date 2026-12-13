---
id: TASK-48
title: 'mutants: test io, entrypoints and wiring with the integration tests too'
status: Done
assignee: []
created_date: '2026-12-13 09:11'
updated_date: '2026-12-13 10:55'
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
- [x] #1 Check in tests/integration/test_skills.py passes: mutants SKILL.md's default test-command runs the full suite and names the unit-only option with its domain/workflows module limit
- [x] #2 The .mutants.json entries whose reason starts 'killed by the integration test' are removed, and a full-suite run on the modules they name reports none of them as survivors
- [x] #3 make check passes
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Full-suite run (worktree at deaac24) on io/git.py, io/filesystem.py, io/process.py, wiring.py, entrypoints/cli.py: 526 mutants in about 33 min, 412 killed, 114 survived, all already accepted; none of the 123 removed 'killed by the integration test' keys survived. .mutants.json edited by a script (survivors.py has no remove command); last_checked unchanged. After review: cosmic-ray counts a timeout as killed, so the SKILL sets timeout to three times the measured test run (at least 30 s); unit-only runs list the modules they skip as 'not checked (unit-only)' in the summary.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
mutants runs the full test suite by default (test-command uv run pytest -x -q, gate in the worktree runs the same); unit-only is an up-front option for slow integration suites, with module-path limited to domain and workflows and the skipped modules reported. Timeout tied to the measured test run. 123 integration-killed entries removed from .mutants.json and confirmed by a full-suite run.
<!-- SECTION:FINAL_SUMMARY:END -->
