---
id: TASK-14
title: write-task skill
status: To Do
assignee: []
created_date: '2026-12-12 10:34'
labels: []
milestone: m-3
dependencies:
  - TASK-3
type: feature
ordinal: 14000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
skills/write-task/SKILL.md, model-invocable. Creates a backlog.md task with backlog task create, using --ac for each criterion. Refuses criteria that can't be run (no test name, command or check) and asks for them. Records dependencies; if the work looks bigger than one session, proposes a split instead.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 claude plugin validate . passes
- [ ] #2 Skill text covers every rule in the description
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->
