---
id: TASK-21
title: 'Check templates: check.sh, pre-commit, import-linter'
status: To Do
assignee: []
created_date: '2026-12-12 10:34'
labels: []
milestone: m-4
dependencies: []
type: feature
ordinal: 21000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
templates/scripts/check.sh with --fast (ruff, type check, affected tests) and full (everything, including import-linter, semgrep, vulture, deptry, xenon). templates/pre-commit-config.yaml: ruff (BLE, S110, S112, TRY, C90, PLR, ERA, SIM, RET), mypy --strict, import-linter, semgrep, vulture with whitelist, deptry. templates/importlinter.toml.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 shellcheck passes on check.sh (if available) and the YAML/TOML parse
- [ ] #2 check.sh --fast and full run on the sample repo (verified in the templates trial task)
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->
