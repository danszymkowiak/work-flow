---
id: TASK-27
title: Release and rollout (human steps)
status: To Do
assignee: []
created_date: '2026-12-12 10:34'
updated_date: '2026-12-23 10:48'
labels:
  - human
milestone: m-6
dependencies:
  - TASK-7
  - TASK-10
  - TASK-11
  - TASK-19
  - TASK-25
  - TASK-26
  - TASK-40
  - TASK-44
  - TASK-46
  - TASK-47
  - TASK-61
  - TASK-62
  - TASK-63
  - TASK-64
  - TASK-65
  - TASK-66
  - TASK-67
  - TASK-68
  - TASK-69
  - TASK-70
  - TASK-71
  - TASK-72
  - TASK-74
  - TASK-81
  - TASK-82
  - TASK-83
  - TASK-84
type: chore
ordinal: 27000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Set version 1.0.0 in plugin.json and bump on every release. Run the probe at work; choose the install mode that loads. Get an explicit OK from infosec or compliance before pulling the repo onto the work machine. Record a baseline (tokens per finished task with /usage, revert rate) before enabling anything. Enable one per week: hooks and check.sh; reviewer; write-task, brainteam and debrief; superpowers skills; red team; mutants, endlesstask and remaining checks. After two weeks compare against the baseline and remove what doesn't pay. Then remove the user's personal copies of brainteam, scaffolding-python-projects and endlesstask.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 plugin.json has version 1.0.0
- [ ] #2 Infosec or compliance OK recorded
- [ ] #3 Baseline and two-week comparison recorded
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-13: on the personal machine the plugin is installed (user scope, from the local checkout), and the personal copies of brainteam, endlesstask and scaffolding-python-projects were moved to ~/.claude/skills-disabled/ (not deleted). The work machine still follows the steps above.
<!-- SECTION:NOTES:END -->
