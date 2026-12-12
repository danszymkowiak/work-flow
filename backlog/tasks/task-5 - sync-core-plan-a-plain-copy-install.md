---
id: TASK-5
title: 'sync core: plan a plain-copy install'
status: Done
assignee: []
created_date: '2026-12-12 10:33'
updated_date: '2026-12-12 10:41'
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
- [x] #1 Unit tests: fresh repo plans every copy; settings keys other than our hooks are preserved; plugin root is rewritten
- [x] #2 Property test: applying a plan then planning again yields no actions
- [x] #3 Property test: no action touches a file that exists and is not in the manifest
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 make check passes
- [x] #2 claude plugin validate . passes (once the plugin manifests exist)
- [x] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
domain/sync.py plans a plain-copy install: skills/ and agents/ go to .claude/, everything else (scripts, later lib) to .claude/qkit/; hooks/hooks.json is merged into .claude/settings.json with ${CLAUDE_PLUGIN_ROOT} rewritten to ${CLAUDE_PROJECT_DIR}/.claude/qkit. A manifest at .claude/qkit/manifest.json records owned files and the hook entries added, so updates replace our hooks only and deletes touch only owned files. Unowned differing files are conflicts. Invalid JSON raises SyncError, never overwrites. application/sync_plugin.py applies non-conflict actions through a Filesystem port, with dry-run. Property tests: idempotence, never touching unowned files (1000 examples pass).
<!-- SECTION:FINAL_SUMMARY:END -->
