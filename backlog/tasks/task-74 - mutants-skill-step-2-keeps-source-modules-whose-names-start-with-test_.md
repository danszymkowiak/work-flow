---
id: TASK-74
title: 'mutants skill: step 2 keeps source modules whose names start with test_'
status: To Do
assignee: []
created_date: '2026-12-14 01:58'
labels: []
milestone: m-6
dependencies: []
ordinal: 79000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Step 2 of plugins/work-flow/skills/mutants/SKILL.md drops every file named test_*.py when it lists changed modules. That also drops source modules such as src/work_flow/domain/test_guard.py, which had the most changes and mutants in the 2026-12-14 run and had to be added back by hand. Only files under the test folders (tests/, and the test folders the pytest config names) should be dropped.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 tests/integration/test_skills.py checks that mutants SKILL.md step 2 drops test files by their folder (tests/ or the pytest testpaths), not by a test_*.py name alone
- [ ] #2 Same check: SKILL.md step 2 names a source module such as src/pkg/domain/test_guard.py as kept
- [ ] #3 make check passes
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->
