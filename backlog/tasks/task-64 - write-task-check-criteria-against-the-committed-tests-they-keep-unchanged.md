---
id: TASK-64
title: 'write-task: check criteria against the committed tests they keep unchanged'
status: Done
assignee: []
created_date: '2026-12-13 16:39'
updated_date: '2026-12-13 18:01'
labels: []
milestone: m-6
dependencies: []
ordinal: 69000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Trial feedback (2026-12-13): a task was written with "mask every number" and "the committed test passes unchanged", which contradict each other, and the contradiction surfaced only mid-task. When a criterion says a committed test stays unchanged (or passes unchanged), write-task reads that test and checks the other criteria against its assertions, trying the behaviour change against it where it can; a contradiction is put to the user like an unrunnable criterion, before the task is created.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 tests/integration/test_skills.py: write-task SKILL.md has a step that, for a criterion keeping a committed test unchanged, reads that test and checks the other criteria against it before creating the task
- [x] #2 Same file: the step says a contradiction is asked about together with the other unclear criteria (step 2's single question), with the conflicting assertion named
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Base: b20a72cbfc33ad194a8ce851db393396fe265829

One review round: live-edit advice replaced by a scratch clone (never the working tree), "Do not create the task with it." added, a phrase-pinning assertion replaced. Second review: no findings. make check: only the two test_sync tests over 1 s under load.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
write-task step 2: when a criterion keeps a committed test unchanged, read that test and compare its assertions with the other criteria before creating the task; work its inputs through the new rule by hand, or try the change in a scratch clone, never the working tree. A contradiction cannot be met as written: do not create the task; ask about it in step 2's single question, naming the conflicting assertion. Two tests in tests/integration/test_skills.py.
<!-- SECTION:FINAL_SUMMARY:END -->
