---
id: TASK-15
title: Ship the brainteam skill in the plugin
status: Done
assignee: []
created_date: '2026-12-12 10:34'
updated_date: '2026-12-12 18:54'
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
- [x] #1 claude plugin validate . passes with plugins/qkit/skills/brainteam
- [x] #2 SKILL.md refers to contract.md and check.py by a path that works when installed as a plugin (no ~/.claude/skills path)
- [x] #3 test_check.py runs in make check
- [x] #4 docs/roadmap.md says brainteam, not design-options
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 make check passes
- [x] #2 claude plugin validate . passes (once the plugin manifests exist)
- [x] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
plugins/qkit/skills/brainteam: SKILL.md, contract.md, check.py, test_check.py copied from the user's skill (model-invocable, as before). The skill copies contract.md and check.py into the brief folder, so the red-team subagent runs python3 <folder>/check.py without knowing the skill dir; no ~/.claude/skills path remains; py -3 noted for Windows. check.py reads briefs as UTF-8 (Windows default encoding would break). make skills runs test_check.py (37 tests, also OK on 3.13); it is in make check and a CI step. Ruff skips the folder to keep the author's style. test_skills.py covers frontmatter and paths. roadmap says brainteam; TASK-27 already did. The user deletes ~/.claude/skills/brainteam once the plugin is installed.
<!-- SECTION:FINAL_SUMMARY:END -->
