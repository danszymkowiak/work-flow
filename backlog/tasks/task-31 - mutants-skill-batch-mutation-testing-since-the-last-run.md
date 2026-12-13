---
id: TASK-31
title: 'mutants skill: batch mutation testing since the last run'
status: Done
assignee: []
created_date: '2026-12-12 18:40'
updated_date: '2026-12-13 06:27'
labels:
  - feature
dependencies:
  - TASK-3
ordinal: 31000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
plugins/work-flow/skills/mutants/SKILL.md, run by hand or on a schedule; it replaces per-PR cosmic-ray in CI (TASK-24). Steps: read the last-checked commit from a state file committed in the repo. Find the Python modules changed between that commit and HEAD, which covers every PR merged since the last run. Run cosmic-ray on just those modules (add it with uv add --dev if missing). Triage each surviving mutant: a real gap gets a test written (test first, per the TDD skill) or a backlog task if it is too big; an equivalent or irrelevant mutant is recorded in the state file with a one-line reason, so it is not reported again. Finally move the marker to HEAD in the same change. With no state file, start from the merge base with the main branch or ask for a starting commit. May hand triage to a subagent when the survivor list is large. Must work on the Windows work machine and with Bitbucket.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 claude plugin validate . passes with plugins/work-flow/skills/mutants
- [x] #2 State file format documented in SKILL.md: last-checked commit plus accepted survivors with reasons
- [x] #3 Already-accepted survivors are not reported again on a later run
- [x] #4 Each real survivor ends as a new test or a backlog task; the run summary lists which
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 make check passes
- [x] #2 claude plugin validate . passes (once the plugin manifests exist)
- [x] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
plugins/work-flow/skills/mutants/: SKILL.md (manual-only, disable-model-invocation: true) and survivors.py, a stdlib helper with report/accept/mark/last over .mutants.json. State file documented in SKILL.md: last_checked commit plus accepted survivors keyed by a hash of module, operator and the mutation's changed lines (so line shifts keep the key), each with module, operator, change and reason. report lists only survivors not yet accepted, with counts (survived / already accepted / to triage). Steps: start from last_checked (else merge base with origin/main, else ask), changed non-test modules via git diff, cosmic-ray with module-path as a list in a temp folder (uv add --dev cosmic-ray if missing), triage each survivor into a test (written test first by applying the change by hand), a backlog task, or accept with a reason, then mark and commit .mutants.json with the new tests; summary lists each survivor's outcome (AC 4 is met by the skill's required steps). Verified against real cosmic-ray 8.9.0 output (dump format and list module-path) on a toy module. test_survivors.py (7 unittest tests) runs in make skills; tests/integration/test_skills.py checks the frontmatter and the documented state file. Ruff per-file ignores extended to skill test files. make check, plugin validate and integration tests pass.
<!-- SECTION:FINAL_SUMMARY:END -->
