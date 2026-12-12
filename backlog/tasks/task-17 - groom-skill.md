---
id: TASK-17
title: 'debrief skill: record lessons after a PR'
status: Done
assignee: []
created_date: '2026-12-12 10:34'
updated_date: '2026-12-12 18:56'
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
- [x] #1 claude plugin validate . passes with plugins/qkit/skills/debrief
- [x] #2 Skill checks existing memories first and updates one that covers the lesson instead of adding a duplicate
- [x] #3 Skill records only lessons worth 5+ minutes and skips what the repo already records
- [x] #4 templates/settings.json no longer disables auto memory, and the settings test matches
- [x] #5 docs/roadmap.md says debrief, not groom
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 make check passes
- [x] #2 claude plugin validate . passes (once the plugin manifests exist)
- [x] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
plugins/qkit/skills/debrief/SKILL.md (model-invocable; triggers after a PR is opened or merged, or on request). Steps: stop if auto memory is off; gather from the PR and the session; keep lessons worth 5+ minutes (gotchas, commands, environment quirks, dead ends, preferences), skip what the repo records and secrets; ask the user which to keep (unattended: only clear ones, flagged); check MEMORY.md and the memory files and update or correct before adding; new memories use the auto-memory frontmatter format plus a MEMORY.md line; writes only in the memory folder. templates/settings.json now sets autoMemoryEnabled true (test renamed), templates/README and roadmap say debrief. Trigger is the description only; a hook on PR creation was not added.
<!-- SECTION:FINAL_SUMMARY:END -->
