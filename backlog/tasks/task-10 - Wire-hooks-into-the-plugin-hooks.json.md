---
id: TASK-10
title: Wire hooks into the plugin (hooks.json)
status: Done
assignee: []
created_date: '2026-12-12 10:33'
updated_date: '2026-12-12 18:53'
labels: []
milestone: m-1
dependencies:
  - TASK-3
  - TASK-4
  - TASK-8
  - TASK-9
priority: high
type: feature
ordinal: 10000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
plugins/qkit/hooks/hooks.json registers the test guard and the stop check, calling the shipped runtime via ${CLAUDE_PLUGIN_ROOT}.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 claude plugin validate . passes
- [x] #2 Integration test pipes sample hook JSON through each hook command as hooks.json runs it and checks the exit code
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 make check passes
- [x] #2 claude plugin validate . passes (once the plugin manifests exist)
- [x] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
From TASK-4 (ADR 0009): hook commands should be bash "${CLAUDE_PLUGIN_ROOT}/scripts/qkit" hook test-guard|stop-check, with "shell": "bash". On Windows hooks run in Git Bash, or PowerShell when Git Bash is missing (docs: code.claude.com/docs/en/hooks). Matcher Bash|PowerShell where a hook matches the shell tool.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
plugins/qkit/hooks/hooks.json: PreToolUse (Edit|Write|MultiEdit) runs the test guard and Stop runs the stop check (timeout 180 s, above the 120 s check timeout). Both run bash "${CLAUDE_PLUGIN_ROOT}/scripts/qkit" hook <name> with shell: bash. The launcher now also tries python3.14 and python3.13, then uv python find '>=3.13' (installed only, no download); this machine's PATH has only 3.12. The adapter's timeout kill uses taskkill /T where os.killpg is missing (Windows). tests/integration/test_hooks_json.py runs each hooks.json command through bash with sample JSON: test guard blocks a weakened test (2) and allows an addition (0); stop check blocks a failing check.sh (2) and passes a passing one (0). ADR 0012 supersedes 0009. make check and the integration tests pass.
<!-- SECTION:FINAL_SUMMARY:END -->
