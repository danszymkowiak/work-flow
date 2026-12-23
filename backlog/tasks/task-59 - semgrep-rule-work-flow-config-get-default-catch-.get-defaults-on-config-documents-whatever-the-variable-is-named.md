---
id: TASK-59
title: >-
  semgrep rule work-flow-config-get-default: catch .get defaults on config
  documents whatever the variable is named
status: Done
assignee: []
created_date: '2026-12-13 10:04'
updated_date: '2026-12-13 11:19'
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
- [x] #1 Fixture in plugins/work-flow/skills/setup/templates/semgrep passes under make templates: document.get("hooks", {}) on a value read from json.loads is flagged, and a plain dict .get on a non-config mapping is not
- [x] #2 make check passes (including make semgrep over src/)
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Scope chosen in review: the parsed-document branch fires on any json/tomllib/yaml.safe_load value, not only config files, including tests/ (scanned since TASK-46.2); the message covers 'configuration or a parsed document' and offers # nosemgrep with a reason for keys optional by contract. Limits: one function; only module.function parse calls; a chain split across variables stops after two subscripts. semgrep test does not honour nosemgrep, so no fixture shows the escape.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
work-flow-config-get-default also flags .get(key, default) on values from json.load(s), tomllib.load(s) and yaml.safe_load (symbolic propagation, through subscripts), whatever the variable is called; name-based matches unchanged; plain dict lookups and merged copies not flagged. Message names the nosemgrep escape. Fixtures for each form and limit; src/ stays clean.
<!-- SECTION:FINAL_SUMMARY:END -->
