---
id: TASK-59
title: >-
  semgrep rule work-flow-config-get-default: catch .get defaults on config
  documents whatever the variable is named
status: To Do
assignee: []
created_date: '2026-12-13 10:04'
labels: []
milestone: m-6
dependencies: []
ordinal: 64000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
The rule matches only when the receiver's name ends in config, settings, conf, cfg, options or params, so document.get("hooks", {}) on a parsed config file in sync.py escaped it (found in TASK-46.4). Widen what it matches (for example values from json.load/tomllib.load, or more names such as document and manifest) without flagging ordinary dict lookups.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 Fixture in plugins/work-flow/skills/setup/templates/semgrep passes under make templates: document.get("hooks", {}) on a value read from json.loads is flagged, and a plain dict .get on a non-config mapping is not
- [ ] #2 make check passes (including make semgrep over src/)
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->
