---
id: TASK-42
title: 'scaffold.py: report sandbox placeholders as blocked, not skipped'
status: To Do
assignee: []
created_date: '2026-12-13 07:19'
labels: []
milestone: m-6
dependencies: []
ordinal: 42000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Inside Claude Code's sandbox, placeholders stand in for .mcp.json and .claude/settings.json, so scaffold.py lists them as 'skipped (exists)' and the files are silently never written. It should report a placeholder as blocked by the sandbox so the setup can write it outside the sandbox. Confirm the placeholder's real form in the sandbox first (expected: an empty character device bound over the path). Found in a test-project trial of the setup skill.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 Unit test in plugins/work-flow/skills/setup/test_scaffold.py passes: a placeholder target is listed as blocked by the sandbox, not as skipped
- [ ] #2 Unit test passes: a target with real content is still listed as skipped (exists)
- [ ] #3 make check passes
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->
