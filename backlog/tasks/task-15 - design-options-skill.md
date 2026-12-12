---
id: TASK-15
title: Ship the brainteam skill in the plugin
status: To Do
assignee: []
created_date: '2026-12-12 10:34'
updated_date: '2026-12-12 18:36'
labels: []
milestone: m-3
dependencies:
  - TASK-3
  - TASK-12
type: feature
ordinal: 15000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Replaces the planned design-options skill (inbox TASK-1, 2026-12-12): design-options is the user's existing brainteam skill. Copy ~/.claude/skills/brainteam (SKILL.md, contract.md, check.py, test_check.py) into plugins/qkit/skills/brainteam/. Replace the hard-coded ~/.claude/skills/brainteam path with one that resolves inside the plugin. check.py stays stdlib-only and runs on Python 3.13 and Windows. Its tests run under make check. Rename design-options to brainteam in docs/roadmap.md and TASK-27. The user deletes their personal copy once the plugin is installed.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 claude plugin validate . passes with plugins/qkit/skills/brainteam
- [ ] #2 SKILL.md refers to contract.md and check.py by a path that works when installed as a plugin (no ~/.claude/skills path)
- [ ] #3 test_check.py runs in make check
- [ ] #4 docs/roadmap.md and TASK-27 say brainteam, not design-options
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->
