---
id: TASK-3
title: 'Plugin skeleton: marketplace, plugin manifest, hello skill'
status: Done
assignee: []
created_date: '2026-12-12 10:33'
updated_date: '2026-12-12 10:38'
labels: []
milestone: m-0
dependencies: []
priority: high
type: feature
ordinal: 3000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
`.claude-plugin/marketplace.json` (name `qkit`, owner, one entry with source `./plugins/qkit`) and `plugins/qkit/.claude-plugin/plugin.json` (name `qkit`, no `version` until Phase 7). A temporary `skills/hello/SKILL.md` smoke test. Check the manifest schemas against the current plugin docs.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 claude plugin validate . passes
- [x] #2 claude plugin marketplace add ./ then claude plugin install qkit@qkit succeeds (in an isolated CLAUDE_CONFIG_DIR, so the user's config is untouched)
- [x] #3 /qkit:hello runs in a new session and claude plugin details qkit lists the skill (manual; record the result in the task notes)
- [x] #4 An integration test asserts both manifests parse and name qkit
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 make check passes
- [x] #2 claude plugin validate . passes (once the plugin manifests exist)
- [x] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Verified 2026-12-12: claude plugin validate . passes (only warning: no version, intended until Phase 7). marketplace add ./ and install qkit@qkit succeeded with CLAUDE_CONFIG_DIR set to a scratch dir; plugin details lists the hello skill. claude -p --plugin-dir plugins/qkit '/qkit:hello' replied 'qkit is loaded.' Validate also advises a README install line; that belongs to TASK-7.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Marketplace (.claude-plugin/marketplace.json), plugin manifest (plugins/qkit, no version) and a manual-only hello skill. Integration test checks both manifests. Plugin validation in make check/CI split out as TASK-28.
<!-- SECTION:FINAL_SUMMARY:END -->
