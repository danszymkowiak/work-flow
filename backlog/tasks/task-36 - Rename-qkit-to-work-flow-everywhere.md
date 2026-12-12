---
id: TASK-36
title: Rename qkit to work-flow everywhere
status: Done
assignee: []
created_date: '2026-12-12 18:57'
updated_date: '2026-12-12 19:00'
labels:
  - chore
dependencies: []
priority: high
ordinal: 36000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
User request (2026-12-12): stop using the qkit designation; the plugin, marketplace and every identifier use the project name work-flow. Covers plugin and marketplace names (work-flow@work-flow, /work-flow:<skill>), folders (plugins/work-flow, plugins/work-flow-probe), the launcher scripts, env vars (QKIT_* to WORK_FLOW_*), dotfiles (.work-flow-denylist, .work-flow/allow-test-edits, .claude/work-flow), semgrep rule files and ids, tests, docs and open task text. History stays as written: the deprecated IMPLEMENTATION_PLAN.md, accepted ADRs and Done tasks; a new ADR records the rename.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 git grep -i qkit finds nothing outside IMPLEMENTATION_PLAN.md, accepted ADRs before this rename, and backlog tasks that are Done
- [x] #2 make check and the integration tests pass
- [x] #3 No open backlog task refers to qkit
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 make check passes
- [x] #2 claude plugin validate . passes (once the plugin manifests exist)
- [x] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
qkit (a name from the deprecated plan) is now work-flow everywhere live: plugin and marketplace (work-flow@work-flow, /work-flow:<skill>), plugins/work-flow and plugins/work-flow-probe, launcher scripts/work-flow and work-flow.py, env vars WORK_FLOW_*, ~/.work-flow-denylist, .work-flow/allow-test-edits, .claude/work-flow install dir, semgrep/work-flow.yml with work-flow-* rule ids, tests, docs, templates, .gitignore/pre-commit/pyproject/Makefile paths. Vendored copy refreshed. Open tasks 29, 30, 31, 35 rewritten through the CLI; TASK-35's file renamed to match its new title. History untouched (deprecated plan, ADRs 0001-0012, Done tasks); ADR 0013 records the rename. No ~/.qkit* files existed on this machine. make check and integration tests pass.
<!-- SECTION:FINAL_SUMMARY:END -->
