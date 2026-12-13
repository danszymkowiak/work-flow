---
id: TASK-56
title: 'endlesstask: run each task in its own subagent'
status: To Do
assignee: []
created_date: '2026-12-13 09:13'
labels: []
milestone: m-6
dependencies: []
ordinal: 61000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Owner's request (2026-12-13): the loop should prefer one subagent per task, so the main session stays an orchestrator whose context holds only each task's summary, and a long run does not degrade as context fills. The main session picks the task (step 1), sets In Progress, and briefs a subagent with the task id, the project rules and the test-first and blocking rules; the subagent does the work and verification and returns a summary (done, blocked with the inbox question, or failed). Subagents cannot start agents, so the reviewer step (step 5) and anything else that needs an agent stays with the main session, on the subagent's diff. The main session checks off criteria, closes the task and commits. Without an agent tool, the loop runs inline as today.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 Check in tests/integration/test_skills.py passes: endlesstask SKILL.md's loop hands each task to a subagent and says what the brief holds and what the subagent returns
- [ ] #2 Same check: the reviewer step, criteria check-off, Done and the commit stay with the main session; the inline fallback without an agent tool is named
- [ ] #3 Trial: /work-flow:endlesstask on examples/sample_repo with two ready tasks runs each in a separate subagent, reviews each diff from the main session, and leaves one commit per task
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->
