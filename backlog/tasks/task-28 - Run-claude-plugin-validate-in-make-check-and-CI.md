---
id: TASK-28
title: Run claude plugin validate in make check and CI
status: Done
assignee: []
created_date: '2026-12-12 10:38'
updated_date: '2026-12-12 10:51'
labels: []
milestone: m-0
dependencies:
  - TASK-3
type: chore
ordinal: 28000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Every task must leave 'claude plugin validate .' green, but nothing enforces it. Add a Makefile target and a CI step (CI needs the Claude Code CLI installed). Adding a check changes the starter decisions: record it in a new ADR superseding the relevant part of 0005/0006 when closing.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 make check runs claude plugin validate . and fails on an invalid manifest
- [x] #2 CI runs the same target
- [x] #3 ADR recorded at close
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 make check passes
- [x] #2 claude plugin validate . passes (once the plugin manifests exist)
- [x] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
make plugin (claude plugin validate .) is part of make check; CI installs @anthropic-ai/claude-code@2.1.346 and runs it as its own step. Verified exit 1 on an invalid manifest, 0 on the real one. ADR 0008 supersedes 0005 (restated, plus plugin validation; contributors now need the Claude Code CLI); CLAUDE.md, CONTRIBUTING, README, Makefile and the vulture whitelist point at 0008. CI itself not run yet (no remote).
<!-- SECTION:FINAL_SUMMARY:END -->
