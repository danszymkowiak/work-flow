---
id: TASK-80
title: 'mutants skill: run only the tests testmon finds affected by each mutant'
status: Done
assignee: []
created_date: '2026-12-23 09:14'
updated_date: '2026-12-23 09:19'
labels:
  - feature
milestone: m-6
dependencies: []
ordinal: 85000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
plugins/work-flow/skills/mutants/SKILL.md step 3 runs the whole suite for every mutant. Build a pytest-testmon baseline once in the worktree, then run only the affected tests per mutant (--testmon-nocollect, so mutants never change the baseline), falling back to the full suite where testmon is missing. Trial 2026-12-23, 40 random mutants of this repo: 49 s against 3 min 41 s, 25 of 27 kills found, no false kills. The owner accepts the missed kills (false survivors, from import-time code) without a recheck pass; triage runs the full suite on a survivor before a test is written for it.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Check in tests/integration/test_skills.py passes: step 3 builds the testmon baseline in the worktree before cosmic-ray init, and the default test-command uses --testmon-nocollect
- [x] #2 Same file: step 3 names the full-suite fallback without testmon, and the unit-only option adds --testmon-forceselect
- [x] #3 Same file: step 5 runs the full suite on a survivor before a test is written, and step 7 reports the false survivors
- [x] #4 Smoke test in a scratch clone with the documented commands: the 40-mutant sample takes under half the full-suite time and has no false kills
- [x] #5 make check passes
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 make check passes
- [x] #2 claude plugin validate . passes (once the plugin manifests exist)
- [x] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Independent review fixes: -o unit_test_limit goes on test-command too; switching to unit-only rebuilds the baseline; triage subagents get their own worktrees; the false-survivor check needs a green unchanged suite; testmon does not track child processes (confirmed on a toy project), so the skill says when to use the full suite.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
mutants step 3 builds a testmon baseline in the worktree and runs only the affected tests per mutant (-n 0 --testmon-nocollect); full suite where testmon is missing; unit-only adds --testmon-forceselect. Step 5 runs the full suite on a survivor before a test or task is written; step 7 counts the false survivors. Smoke test with the documented command, 40 random mutants of this repo in a scratch clone: 74 s (49 s in the first trial) plus a 19 s baseline, against 221 s with the full suite; 25 of 27 kills found, no false kills. Both missed kills are in wiring.py _plugin_root. make check and the integration tests pass.
<!-- SECTION:FINAL_SUMMARY:END -->
