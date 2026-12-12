---
id: TASK-5
title: 'sync core: plan a plain-copy install'
status: To Do
assignee: []
created_date: '2026-12-12 10:33'
labels: []
milestone: m-0
dependencies: []
priority: high
type: feature
ordinal: 5000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Pure planning for the plain-copy mode, in domain/application. Input: the plugin's skills, agents, scripts and hooks.json, the target's current files, its settings.json and `.claude/qkit/manifest.json`. Output: a list of actions (create, update, skip) and the new settings and manifest. Rules: copy skills/* and agents/* into <repo>/.claude/skills and .claude/agents; merge hooks/hooks.json into <repo>/.claude/settings.json without touching other keys; rewrite `${CLAUDE_PLUGIN_ROOT}` to a path under <repo>/.claude/qkit/ and copy scripts/ there; idempotent; never delete or overwrite files it did not create (tracked in the manifest).
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 Unit tests: fresh repo plans every copy; settings keys other than our hooks are preserved; plugin root is rewritten
- [ ] #2 Property test: applying a plan then planning again yields no actions
- [ ] #3 Property test: no action touches a file that exists and is not in the manifest
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->
