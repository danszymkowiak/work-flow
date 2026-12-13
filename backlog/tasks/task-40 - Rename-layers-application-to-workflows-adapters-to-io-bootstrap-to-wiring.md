---
id: TASK-40
title: 'Rename layers: application to workflows, adapters to io, bootstrap to wiring'
status: Done
assignee: []
created_date: '2026-12-13 06:45'
updated_date: '2026-12-13 06:47'
labels:
  - refactor
dependencies: []
ordinal: 40000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
User request (2026-12-13): keep domain and entrypoints; rename application to workflows, adapters to io, and bootstrap to wiring, in this repository's work_flow package and in the setup skill's templates, so every scaffolded repository uses the new names. ADR 0004 is accepted, so a new ADR supersedes it.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 src/work_flow has domain, workflows, io, entrypoints and wiring.py; no application, adapters or bootstrap module remains, and the vendored copy matches
- [x] #2 import-linter contracts in pyproject.toml and the setup template use the new names, and make arch keeps them
- [x] #3 The setup skill's templates (package, pyproject, ADR 0004, architecture doc, README, CONTRIBUTING, SKILL.md) use the new names, and a scaffolded repo still passes its tests
- [x] #4 A new ADR supersedes ADR 0004; CLAUDE.md, CONTRIBUTING.md and docs/architecture.md point to it
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Renamed in src/work_flow: application -> workflows, adapters -> io, bootstrap.py -> wiring.py (git mv; tests/unit/application -> tests/unit/workflows), all imports, the plugin launcher scripts/work-flow.py, the template launchers backlog_lint.py and decision_check.py, and the vendored copy. import-linter contracts renamed and kept. Setup skill templates moved to the same names (package folders, pyproject contracts and script entry, coverage include, ADR 0004/0005 starters, architecture, README, CONTRIBUTING, CLAUDE.md, SKILL.md); a freshly scaffolded repo passes make check and lint-imports. ADR 0016 supersedes ADR 0004 (status and index updated); CLAUDE.md, CONTRIBUTING.md, README.md, docs/architecture.md and docs/roadmap.md point to it. Accepted ADRs and Done tasks keep the old names as history. make check and integration tests pass.
<!-- SECTION:FINAL_SUMMARY:END -->
