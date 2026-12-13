---
id: TASK-57
title: debrief records lessons itself instead of asking which to keep
status: Done
assignee: []
created_date: '2026-12-13 09:27'
updated_date: '2026-12-13 12:07'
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
- [x] #1 Check in tests/integration/test_skills.py passes: debrief SKILL.md (body and description) records the lessons that pass its filter without asking or waiting for the user, and ends by listing what it recorded
- [x] #2 Same file: a check passes that endlesstask SKILL.md's Report step records the debrief's lessons directly and lists them in the report, with no inbox question about lessons
- [x] #3 make check passes
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
After review: debrief adds and updates memories without asking but never deletes one; a memory it judges wrong is a proposed deletion in its report. The report lists every memory file touched (added: file and hook, undo by deleting; updated or corrected: old and new text, undo by restoring). Triggers unchanged (owner asked for automation), so debrief now writes memory unprompted after a PR or on 'remember'. Test helper forbids() matches only lowercase 'never'/'do not' before the action, so the prose puts 'never' mid-sentence.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
debrief records the lessons that pass its filter without asking which to keep, never deletes a memory (deletions are proposals), and reports every memory file it touched with its undo. endlesstask's Report step runs it that way and lists its report; no inbox question about lessons. Sentence-level checks in test_skills.py.
<!-- SECTION:FINAL_SUMMARY:END -->
