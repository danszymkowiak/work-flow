---
id: TASK-75
title: 'endlesstask: never run mutation testing, even when a task asks for it'
status: Done
assignee: []
created_date: '2026-12-14 07:15'
updated_date: '2026-12-14 07:22'
labels: []
dependencies: []
ordinal: 80000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Owner's request (2026-12-14): mutation testing is run only by the operator. endlesstask and its subagents never run /work-flow:mutants, cosmic-ray, or /work-flow:tidyup (which ends in mutants), even when a backlog task asks for one. A task that is a mutation run is labelled owner, so the run skips it. When one criterion of a task needs a mutation run, the rest of the task is done and committed, and the criterion goes to an owner task that the task waits on, as in Answer: later. When the owner task is Done, the run checks the criterion off from the owner task's notes.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 tests/integration/test_skills.py checks that endlesstask SKILL.md's rules forbid running /work-flow:mutants, cosmic-ray and /work-flow:tidyup, even when a task asks for one
- [x] #2 Same check: the subagent brief forbids running mutation testing
- [x] #3 Same check: loop step 2 gives a task that is a mutation run the owner label, and hands a criterion that needs a run to an owner task the task waits on
- [x] #4 make check passes
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 make check passes
- [x] #2 claude plugin validate . passes (once the plugin manifests exist)
- [x] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
endlesstask never runs mutation testing (/work-flow:mutants, cosmic-ray, /work-flow:tidyup), in the loop or in the subagent brief, even when a task asks for it; a rules row says only the user runs it. Step 2: a task that is a mutation run or a tidyup gets the owner label and is skipped; a criterion needing a run is left unchecked. Step 6 then commits the work without closing, creates one owner task (Run /work-flow:mutants for TASK-<n>) listing those criteria, and makes the task wait on it as in Answer: later with the note 'Mutation run: TASK-<owner>' (not 'waits on', so the deferred-once rule does not match it). When the owner task is Done the user has run and triaged, so the criteria are checked off and the task closes. Checks in test_skills.py; two review rounds.
<!-- SECTION:FINAL_SUMMARY:END -->
