---
id: TASK-57
title: debrief records lessons itself instead of asking which to keep
status: To Do
assignee: []
created_date: '2026-12-13 09:27'
labels: []
milestone: m-6
dependencies: []
ordinal: 62000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Owner's request (2026-12-13): debrief should be automated. It applies its own keep-filter (saves 5 minutes or more next time, not already recorded in the repo) and writes the memories without asking the user which to keep, then lists what it recorded (file and one-line hook) so the user can delete any. endlesstask's Report step runs it this way instead of posting candidates to the inbox and waiting.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 Check in tests/integration/test_skills.py passes: debrief SKILL.md (body and description) records the lessons that pass its filter without asking or waiting for the user, and ends by listing what it recorded
- [ ] #2 Same file: a check passes that endlesstask SKILL.md's Report step records the debrief's lessons directly and lists them in the report, with no inbox question about lessons
- [ ] #3 make check passes
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->
