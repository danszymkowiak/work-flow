---
id: TASK-21
title: 'Check templates: check.sh, pre-commit, import-linter'
status: Done
assignee: []
created_date: '2026-12-12 10:34'
updated_date: '2026-12-12 11:12'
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
- [x] #1 shellcheck passes on check.sh (if available) and the YAML/TOML parse
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 make check passes
- [x] #2 claude plugin validate . passes (once the plugin manifests exist)
- [x] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Removed AC 'check.sh --fast and full run on the sample repo': TASK-25 AC1 already covers it. Deviation from the plan, following the user's standard (ADR 0008, scaffolding skill): the pre-commit template runs only fast per-file hooks (hygiene, ruff format, ruff check with the plan's extra rules, semgrep). mypy --strict, import-linter, vulture+whitelist and deptry run in check.sh full and CI instead of pre-commit. The commit critic flagged the plan's version as contradicting ADR 0008.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
templates/scripts/check.sh (--fast: ruff format/check with BLE,S110,S112,TRY,C90,PLR,ERA,SIM,RET, mypy --strict, tests for changed files; full: also all tests, lint-imports, semgrep qkit rules, vulture with whitelist, deptry, xenon; uv run when uv.lock exists; reports every failed step), templates/pre-commit-config.yaml (fast per-file hooks only: hygiene, ruff with the extra rules, semgrep), templates/importlinter.toml (layers + forbidden I/O contracts for 'mypackage'). shellcheck-py dev dependency; tests run shellcheck and parse the YAML/TOML.
<!-- SECTION:FINAL_SUMMARY:END -->
