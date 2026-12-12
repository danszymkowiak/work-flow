---
id: TASK-35
title: 'endlesstask skill: ship in the plugin, redesigned around work-flow'
status: To Do
assignee: []
created_date: '2026-12-12 18:50'
updated_date: '2026-12-12 19:35'
labels:
  - feature
dependencies:
  - TASK-10
  - TASK-15
  - TASK-17
  - TASK-31
  - TASK-38
ordinal: 35000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Ship the user's ~/.claude/skills/endlesstask (work through ready Backlog tasks unattended; questions go to an inbox task) as plugins/work-flow/skills/endlesstask/, redesigned so the loop uses what the plugin provides instead of generic steps. Leanings, to settle with the user while working: new work found along the way is filed through write-task; a design choice left open by the criteria goes through brainteam, so the inbox gets a red-teamed recommendation rather than a bare question; the test guard and check-on-stop hooks (TASK-10) enforce test-first and green checks instead of prose rules; the reviewer agent reviews each task's diff before its commit, satisfying the review-before-push gate; debrief runs at the end of the run (or after each task) to record lessons; the report proposes a mutants run when modules changed. Manual-only (disable-model-invocation: true): it is started by the user. Must work on the Windows work machine. Nothing firm-specific. The user removes their personal copy once the plugin is installed.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 claude plugin validate . passes with plugins/work-flow/skills/endlesstask, marked disable-model-invocation: true
- [ ] #2 The loop names the work-flow skills, agents and hooks it uses at each step, and each one it names exists in plugins/work-flow
- [ ] #3 Inbox rules kept: a question never stops the run, the blocked task waits on the inbox, and push is always an inbox question
- [ ] #4 SKILL.md uses no ~/.claude/skills path
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->
