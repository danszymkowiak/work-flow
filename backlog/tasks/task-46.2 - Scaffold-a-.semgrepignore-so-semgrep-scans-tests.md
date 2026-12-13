---
id: TASK-46.2
title: Scaffold a .semgrepignore so semgrep scans tests/
status: Done
assignee: []
created_date: '2026-12-13 09:11'
updated_date: '2026-12-13 09:56'
labels: []
milestone: m-6
dependencies: []
parent_task_id: TASK-46
ordinal: 48000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
semgrep's built-in default ignore skips tests/, and the scaffold writes no .semgrepignore, so the rules for tests (e.g. work-flow-mock-unit-under-test) never fire. Scaffold one that replaces the defaults: .git/ .venv/ .claude/ backlog/ docs/ node_modules/ build/ dist/, without tests/. Source: personal-finances test-bed feedback, 2026-12-13.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Template .semgrepignore exists and does not list tests/; test_templates.py checks it
- [x] #2 Integration test passes: semgrep on a scaffolded project with a planted tests/test_x.py violation flags it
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
semgrep's default ignore of tests/ applies only inside a git repo. The mock-unit-under-test rule matches only when the patched call is a statement (TASK-52 territory). Not done: an existing repository that already has a .semgrepignore keeps it (scaffold.py skips existing files); if it lists tests/, test rules stay off; the setup skill's Existing repository steps do not mention it.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Scaffold writes .semgrepignore (template semgrepignore, renamed by scaffold.py): semgrep's defaults without tests/, plus .claude/, backlog/, docs/. Integration test scaffolds a git repo, plants a mock-unit-under-test violation in tests/test_x.py and runs the scaffolded Makefile's scan line, which flags it; shared scaffolded-repo fixture and fake_uv helper in test_templates.py.
<!-- SECTION:FINAL_SUMMARY:END -->
