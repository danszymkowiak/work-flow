---
id: TASK-9
title: Check-on-stop hook (Stop)
status: To Do
assignee: []
created_date: '2026-12-12 10:33'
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
- [ ] #1 Tests with fixture repos: passing, failing, missing, timeout
- [ ] #2 Failure output is cut to the last 60 lines
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->
