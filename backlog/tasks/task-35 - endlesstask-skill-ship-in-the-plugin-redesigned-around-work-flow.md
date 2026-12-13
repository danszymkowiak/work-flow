---
id: TASK-35
title: 'endlesstask skill: ship in the plugin, redesigned around work-flow'
status: Done
assignee: []
created_date: '2026-12-12 18:50'
updated_date: '2026-12-13 06:29'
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
- [x] #1 claude plugin validate . passes with plugins/work-flow/skills/endlesstask, marked disable-model-invocation: true
- [x] #2 The loop names the work-flow skills, agents and hooks it uses at each step, and each one it names exists in plugins/work-flow
- [x] #3 Inbox rules kept: a question never stops the run, the blocked task waits on the inbox, and push is always an inbox question
- [x] #4 SKILL.md uses no ~/.claude/skills path
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 make check passes
- [x] #2 claude plugin validate . passes (once the plugin manifests exist)
- [x] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
plugins/work-flow/skills/endlesstask/SKILL.md, manual-only. Kept the loop, inbox, blocking and report rules of the personal skill and adopted the description's leanings as written: a table names each plugin piece and where it is used: hooks stop-check (check.sh --fast + test guard) and push-guard, work-flow:test-driven-development (manual-only, so the loop reads its SKILL.md instead of invoking it), the work-flow:reviewer agent on each diff before the commit, work-flow:write-task for new work, work-flow:brainteam to give a design question a red-teamed recommendation, work-flow:debrief at the end (its keep-which-lessons question goes to the inbox), and a /work-flow:mutants proposal in the report when modules changed. Integration tests check every work-flow:<name> it names is a plugin skill or agent, every hook it names is in hooks.json, the inbox rules are present, and no ~/.claude/skills path. The leanings were to be settled with the user; adopted as written, flagged in the run report for confirmation. The user removes the personal copy once the plugin is installed. make check, plugin validate and integration tests pass.
<!-- SECTION:FINAL_SUMMARY:END -->
