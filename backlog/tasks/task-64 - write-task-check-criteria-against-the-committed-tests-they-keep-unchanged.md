---
id: TASK-64
title: 'write-task: check criteria against the committed tests they keep unchanged'
status: To Do
assignee: []
created_date: '2026-12-13 16:39'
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
- [ ] #1 tests/integration/test_skills.py: write-task SKILL.md has a step that, for a criterion keeping a committed test unchanged, reads that test and checks the other criteria against it before creating the task
- [ ] #2 Same file: the step says a contradiction is asked about together with the other unclear criteria (step 2's single question), with the conflicting assertion named
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->
