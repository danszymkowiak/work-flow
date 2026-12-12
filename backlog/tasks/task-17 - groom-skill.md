---
id: TASK-17
title: groom skill
status: To Do
assignee: []
created_date: '2026-12-12 10:34'
labels: []
milestone: m-3
dependencies:
  - TASK-3
  - TASK-16
  - TASK-1
type: feature
ordinal: 17000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
skills/groom/SKILL.md. Start from the draft already written (not in this repo; waits on the inbox), plus: the memory pass via work-flow memory-report when QKIT_MEMORY_CMD is set; proposes /simplify for modules whose complexity grew since the last report (via xenon or wily output if available). Propose mode changes no task files.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 claude plugin validate . passes
- [ ] #2 Skill includes the draft plus the memory pass and the simplify proposals
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->
