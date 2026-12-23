---
id: TASK-19
title: Trial the skills on the sample repo
status: Done
assignee: []
created_date: '2026-12-12 10:34'
updated_date: '2026-12-13 06:36'
labels: []
milestone: m-3
dependencies:
  - TASK-13
  - TASK-14
  - TASK-15
  - TASK-17
  - TASK-18
  - TASK-31
  - TASK-35
  - TASK-39
type: chore
ordinal: 19000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Run each Phase 4 skill once on a fresh copy of examples/sample_repo and record a transcript summary.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 examples/RESULTS.md has a summary per skill
- [ ] #2 debrief run on the sample repo updates or adds memory files only, leaving the repo's git status clean
- [ ] #3 mutants run on the sample repo with a planted untested branch reports it and writes the state file
- [ ] #4 endlesstask run on the sample repo works through its ready tasks and files one question to the inbox
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-13 (endlesstask): not started; waits on TASK-39 (whether to run nested headless Claude sessions, which cost usage, and which skills the user runs by hand). Ready to go: examples/fresh_sample.sh makes the copy; the sample's TASK-3 is planted for the backlog lint, and AC 3 still needs a planted untested branch in the sample's src for mutants.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Dropped at the user's request (2026-12-13, inbox TASK-39): no separate trial run; the user installs the plugin and edits the skills as they use them. Acceptance criteria left unchecked on purpose.
<!-- SECTION:FINAL_SUMMARY:END -->
