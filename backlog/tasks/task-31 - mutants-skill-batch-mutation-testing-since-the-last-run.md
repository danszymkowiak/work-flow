---
id: TASK-31
title: 'mutants skill: batch mutation testing since the last run'
status: To Do
assignee: []
created_date: '2026-12-12 18:40'
updated_date: '2026-12-12 18:58'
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
- [ ] #1 claude plugin validate . passes with plugins/work-flow/skills/mutants
- [ ] #2 State file format documented in SKILL.md: last-checked commit plus accepted survivors with reasons
- [ ] #3 Already-accepted survivors are not reported again on a later run
- [ ] #4 Each real survivor ends as a new test or a backlog task; the run summary lists which
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->
