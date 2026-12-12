---
id: TASK-14
title: write-task skill
status: Done
assignee: []
created_date: '2026-12-12 10:34'
updated_date: '2026-12-12 11:02'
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
- [x] #1 claude plugin validate . passes
- [x] #2 Skill text covers every rule in the description
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 make check passes
- [x] #2 claude plugin validate . passes (once the plugin manifests exist)
- [x] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
plugins/qkit/skills/write-task/SKILL.md, model-invocable: gathers outcome, runnable criteria and dependencies; refuses criteria with no test, command or check and offers rewrites; proposes a 2-4 task split when bigger than one session; checks open tasks for overlap; creates with backlog task create --ac/--dep. Frontmatter tests in tests/integration/test_skills.py. Trial on the sample repo is TASK-19.
<!-- SECTION:FINAL_SUMMARY:END -->
