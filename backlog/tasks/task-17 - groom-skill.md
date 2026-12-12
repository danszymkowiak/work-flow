---
id: TASK-17
title: 'debrief skill: record lessons after a PR'
status: To Do
assignee: []
created_date: '2026-12-12 10:34'
updated_date: '2026-12-12 18:36'
labels: []
milestone: m-3
dependencies:
  - TASK-3
type: feature
ordinal: 17000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Replaces groom (inbox TASK-1, 2026-12-12). There is no SQLite memory store or QKIT_MEMORY_CMD. Claude Code's built-in auto memory (MEMORY.md index plus one file per fact) is the store. plugins/qkit/skills/debrief/SKILL.md is model-invocable and runs after a pull request is opened or merged. It reviews the session and the PR, then asks the user what is worth remembering: anything that would save 5+ minutes next time (gotchas, non-obvious commands, environment quirks, dead ends). For each lesson, it updates an existing memory that covers it, or records a new one only if the information is new. It skips what the repo already records (code, git history, CLAUDE.md, ADRs). groom's other planned parts (stale/stuck backlog thresholds, /simplify proposals by complexity) are dropped. templates/settings.json currently sets autoMemoryEnabled false, so this skill flips that.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 claude plugin validate . passes with plugins/qkit/skills/debrief
- [ ] #2 Skill checks existing memories first and updates one that covers the lesson instead of adding a duplicate
- [ ] #3 Skill records only lessons worth 5+ minutes and skips what the repo already records
- [ ] #4 templates/settings.json no longer disables auto memory, and the settings test matches
- [ ] #5 docs/roadmap.md and TASK-27 say debrief, not groom
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->
