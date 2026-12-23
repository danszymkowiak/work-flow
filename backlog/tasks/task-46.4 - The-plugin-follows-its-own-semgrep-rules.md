---
id: TASK-46.4
title: The plugin follows its own semgrep rules
status: Done
assignee: []
created_date: '2026-12-13 09:11'
updated_date: '2026-12-13 10:04'
labels: []
milestone: m-6
dependencies: []
parent_task_id: TASK-46
ordinal: 50000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
src/work_flow/domain/sync.py calls .get("hooks", {}) (lines 116, 145, 167), which the work-flow-config-get-default rule blocks; it surfaced when a project committed the vendored lib and the pre-commit semgrep hook scanned it. Fix the code (index the key or name the default), vendor it (make vendor, ADR 0012), run the rules over this repo's src in make check, and have the template's semgrep hook exclude ^\.claude/work-flow/. Source: personal-finances test-bed feedback, 2026-12-13.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 make check runs semgrep with the template rules over src/ and passes
- [x] #2 Template .pre-commit-config.yaml semgrep hook excludes ^\.claude/work-flow/; test_templates.py checks it
- [x] #3 make check passes (including the vendored-copy check)
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Only sync.py:145 (settings.get) matched work-flow-config-get-default; 116 and 167 (document.get) escaped it because the rule matches the receiver's name. All three handled: 145 keeps an explicit default with the reason (a settings file may have no hooks); hooks.json and the manifest now index their keys and raise SyncError when missing (every manifest version since TASK-5 writes both files and hooks). The rule's name-based matching is a gap, filed separately.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
make check runs the template semgrep rules over src/ (make semgrep, through the offline wrapper). sync.py no longer hides missing config keys behind .get defaults: explicit default for settings hooks, SyncError for a hooks.json or manifest missing its keys, with unit tests. Template pre-commit semgrep hook excludes ^\.claude/work-flow/, checked in test_templates.py.
<!-- SECTION:FINAL_SUMMARY:END -->
