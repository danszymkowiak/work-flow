---
id: TASK-65
title: Warn at session start when the vendored runtime differs from the plugin
status: To Do
assignee: []
created_date: '2026-12-13 16:39'
labels: []
milestone: m-6
dependencies: []
ordinal: 70000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Trial feedback (2026-12-13): a project's .claude/work-flow/lib fell behind the plugin and nothing said so. Setup writes a stamp of the runtime it vendors (the plugin manifest has no version, so a content hash of lib/work_flow without __pycache__), and a SessionStart hook in the plugin compares it with the plugin's own runtime and tells the session how to refresh when they differ. Silent when they match or the project vendors nothing.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 tests/unit/domain: the pure comparison (project stamp, plugin stamp) gives a warning naming the refresh step when they differ, and nothing when equal or when the project has no stamp
- [ ] #2 Integration test: scaffold.py files writes the stamp into .claude/work-flow/lib, and it equals the hash of the plugin's lib/work_flow
- [ ] #3 Integration test: `work-flow hook session-start` in a temp project with an altered vendored file prints the warning; with a fresh copy it prints nothing; both exit 0
- [ ] #4 plugins/work-flow/hooks/hooks.json registers SessionStart running the hook; claude plugin validate . passes
- [ ] #5 setup SKILL.md "Keeping the runtime current" names the warning and says the refresh rewrites the stamp; a test in tests/integration/test_skills.py checks it
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->
