---
id: TASK-2
title: Denylist pre-commit hook
status: To Do
assignee: []
created_date: '2026-12-12 10:33'
labels: []
milestone: m-0
dependencies: []
priority: high
type: feature
ordinal: 2000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Boundary rule: this repo holds generic material only. A local pre-commit hook checks staged files for terms in a denylist kept OUTSIDE the repo (`~/.qkit-denylist`, one term per line; `QKIT_DENYLIST` overrides the path) and blocks the commit on a match. Matching is a pure domain function (case-insensitive; blank and #-comment lines ignored); the CLI `work-flow denylist-check FILE...` reads the files and the list. A missing denylist file passes with a warning on stderr (guardrail, not boundary). Never print the matched term's context beyond file:line and the term.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 Unit tests cover matching: case-insensitive hit, no hit, blank/comment lines ignored, several terms
- [ ] #2 Integration test: CLI exits 1 with file:line on a match, 0 without, 0 with a warning when the denylist is missing
- [ ] #3 Hook is in .pre-commit-config.yaml and passes on the whole repo
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->
