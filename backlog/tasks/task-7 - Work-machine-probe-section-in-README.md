---
id: TASK-7
title: Work-machine probe section in README
status: Done
assignee: []
created_date: '2026-12-12 10:33'
updated_date: '2026-12-12 11:05'
labels: []
milestone: m-0
dependencies:
  - TASK-3
  - TASK-6
type: docs
ordinal: 7000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
README section "Probe": a 5-minute check to run at work before anything else. /status: note setting sources and whether managed settings are present. Try each install mode with only the hello skill and one no-op hook that logs to a file. Record which modes load; if none do, stop: the kit needs admin approval.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 README lists the exact commands and the expected output for each of the three install modes
- [x] #2 A no-op logging hook for the probe exists in the plugin and is documented
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 make check passes
- [x] #2 claude plugin validate . passes (once the plugin manifests exist)
- [x] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Verified on this machine 2026-12-12 (Claude Code 2.1.346): plain copy via work-flow sync loads /probe and the SessionStart hook writes ~/.qkit-probe.log; --plugin-dir loads /qkit-probe:probe and runs the hook; marketplace add + install succeed in an isolated CLAUDE_CONFIG_DIR (session not run there: no auth in the isolated dir). Plugin folder in a project's .claude/skills/ did NOT load in claude -p in an untrusted scratch folder; per docs (code.claude.com/docs/en/plugins/loading) repository skills-dir plugins load only after the folder is trusted, and ~/.claude/skills/<plugin>/ loads as <name>@skills-dir. Not tested at user level to avoid changing the user's config; the probe covers it. Log file removed after the trial.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
README: Install section (three modes) and Probe section (steps and expected output per mode, infosec OK first, stop if none load). New plugins/qkit-probe (probe skill, SessionStart hook appending to ~/.qkit-probe.log) listed in the marketplace, so qkit itself carries no probe hook. Manifest test covers both plugins.
<!-- SECTION:FINAL_SUMMARY:END -->
