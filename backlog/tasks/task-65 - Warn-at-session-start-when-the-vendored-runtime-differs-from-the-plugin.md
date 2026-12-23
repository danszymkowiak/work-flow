---
id: TASK-65
title: Warn at session start when the vendored runtime differs from the plugin
status: Done
assignee: []
created_date: '2026-12-13 16:39'
updated_date: '2026-12-13 18:25'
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
- [x] #1 tests/unit/domain: the pure comparison (project stamp, plugin stamp) gives a warning naming the refresh step when they differ, and nothing when equal or when the project has no stamp
- [x] #2 Integration test: scaffold.py files writes the stamp into .claude/work-flow/lib, and it equals the hash of the plugin's lib/work_flow
- [x] #3 Integration test: `work-flow hook session-start` in a temp project with an altered vendored file prints the warning; with a fresh copy it prints nothing; both exit 0
- [x] #4 plugins/work-flow/hooks/hooks.json registers SessionStart running the hook; claude plugin validate . passes
- [x] #5 setup SKILL.md "Keeping the runtime current" names the warning and says the refresh rewrites the stamp; a test in tests/integration/test_skills.py checks it
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Base: 3eff75932aba07d01788efce3783cd4f0ca43284

Two review rounds. First: sync-layout import failure, scaffold.py runtime command, hash the copy, skip plain-copy mode, failure messages, reuse read_tree, stronger stamp test. Second: runtime deletes before copying -> TASK-68; test class after __main__ moved (main session). endlesstask hook table listing session-start added to TASK-66.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
scaffold.py writes .claude/work-flow/lib/STAMP (content hash of the copied work_flow, defined once in domain/runtime_stamp.py and imported by scaffold lazily, with a fallback for the sync layout). New SessionStart hook `work-flow hook session-start` (hooks.json): when a project has a STAMP it hashes the project copy and the plugin runtime and, if they differ, warns via systemMessage and additionalContext with the full `scaffold.py runtime <project>` command; silent when equal, without a STAMP, or in plain-copy mode; failures shown as systemMessage, exit 0. New `scaffold.py runtime DEST` refreshes only the runtime and STAMP. Setup SKILL.md "Keeping the runtime current" rewritten. Unit, workflow, CLI, scaffold and hook integration tests. ADR 0022. Follow-up: TASK-68.
<!-- SECTION:FINAL_SUMMARY:END -->
