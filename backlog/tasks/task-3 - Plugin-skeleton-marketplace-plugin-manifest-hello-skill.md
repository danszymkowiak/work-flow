---
id: TASK-3
title: 'Plugin skeleton: marketplace, plugin manifest, hello skill'
status: To Do
assignee: []
created_date: '2026-12-12 10:33'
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
- [ ] #1 claude plugin validate . passes
- [ ] #2 claude plugin marketplace add ./ then claude plugin install qkit@qkit succeeds (in an isolated CLAUDE_CONFIG_DIR, so the user's config is untouched)
- [ ] #3 /qkit:hello runs in a new session and claude plugin details qkit lists the skill (manual; record the result in the task notes)
- [ ] #4 An integration test asserts both manifests parse and name qkit
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->
