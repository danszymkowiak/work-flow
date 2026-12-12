---
id: TASK-15
title: design-options skill
status: To Do
assignee: []
created_date: '2026-12-12 10:34'
labels: []
milestone: m-3
dependencies:
  - TASK-3
  - TASK-12
  - TASK-1
type: feature
ordinal: 15000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
skills/design-options/SKILL.md. Start from the draft already written (not in this repo; waits on the inbox), plus a red-team escalation step between drafting and stopping: if a wrong choice would be expensive to reverse, record the current ranking first, then run three redteam agents in parallel (one per lens), passing the record and file list. Append a 'Red team' section: findings per option, and what changed in the ranking and why. The agent's output is the Recommendation; the Decision line stays blank for the user.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 claude plugin validate . passes
- [ ] #2 Skill includes the draft plus the red-team step as described
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->
