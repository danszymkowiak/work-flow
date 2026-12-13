---
id: TASK-49
title: >-
  endlesstask: name the comment command, skip owner tasks, describe deferred
  answers
status: To Do
assignee: []
created_date: '2026-12-13 09:11'
labels: []
milestone: m-6
dependencies: []
ordinal: 54000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Three gaps from the test bed: (9) 'comment on the inbox' names no command; (10) step 1 skips only the inbox, so tasks for the owner (label owner) or plugin recommendations (label work-flow-recommendation) show as ready and would be started; (11) when the owner answers 'later', the waiting task must not depend on the inbox; the pattern that worked: an owner task with the steps, and the blocked task's --dep repointed to it. Source: personal-finances test-bed feedback, 2026-12-13.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 Check in tests/integration/test_skills.py passes: endlesstask SKILL.md names backlog task edit <id> --comment for inbox questions and answers (with --append-notes as the fallback for backlog versions without --comment)
- [ ] #2 Same check: step 1 skips tasks carrying any label of a configurable set, default inbox and owner, and says where the set is configured
- [ ] #3 Same check: 'When a task is blocked' describes deferred answers via an owner-labelled task and repointing --dep to it
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->
