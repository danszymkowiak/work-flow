---
id: TASK-46.1
title: Scaffolded .gitignore must not hide the vendored runtime
status: To Do
assignee: []
created_date: '2026-12-13 09:11'
labels: []
milestone: m-6
dependencies: []
parent_task_id: TASK-46
ordinal: 47000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
The template gitignore is GitHub's Python one; its lib/ rule also matches .claude/work-flow/lib, so a fresh clone lacks the runtime and make backlog-lint (and CI) fails with exit 2. Re-include the folder. Source: personal-finances test-bed feedback, 2026-12-13.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 test_scaffold.py passes: in a scaffolded repo, git check-ignore .claude/work-flow/lib/work_flow/wiring.py reports it is not ignored
- [ ] #2 Integration test passes: a fresh clone of a scaffolded and committed project passes make backlog-lint
- [ ] #3 make check passes
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->
