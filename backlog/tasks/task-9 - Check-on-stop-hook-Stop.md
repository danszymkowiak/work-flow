---
id: TASK-9
title: Check-on-stop hook (Stop)
status: Done
assignee: []
created_date: '2026-12-12 10:33'
updated_date: '2026-12-12 10:49'
labels: []
milestone: m-1
dependencies: []
priority: high
type: feature
ordinal: 9000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
If $CLAUDE_PROJECT_DIR/scripts/check.sh exists, run check.sh --fast with a timeout (QKIT_STOP_TIMEOUT, default 120 s). On failure exit 2 and print the last 60 lines of output to stderr. No script, or a timeout: exit 0 with a note on stderr. Verify the Stop hook input (stop_hook_active loop guard) against the current docs.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Tests with fixture repos: passing, failing, missing, timeout
- [x] #2 Failure output is cut to the last 60 lines
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 make check passes
- [x] #2 claude plugin validate . passes (once the plugin manifests exist)
- [x] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Stop input per docs has stop_hook_active (true when already continuing because of a stop hook). Leaning kept from the plan: block on every failure regardless of stop_hook_active; Claude Code caps consecutive stop-hook continuations at 8 (CLAUDE_CODE_STOP_HOOK_BLOCK_CAP), which bounds loops. Script runs with bash (no exec bit needed) in its own session; the whole process group is killed on timeout.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
work-flow hook stop-check: domain/stop_check.py (verdict, 60-line tail, QKIT_STOP_TIMEOUT parsing with warning), application/check_on_stop.py, adapters/process.py (bash script --fast, stderr merged, killpg on timeout). No CLAUDE_PROJECT_DIR or no script: exit 0 with a note. Integration tests: passing, failing (tail checked), missing, timeout with a lingering child.
<!-- SECTION:FINAL_SUMMARY:END -->
