---
id: TASK-76
title: 'Commit runs testmon-affected unit tests, push runs the full unit suite'
status: Done
assignee: []
created_date: '2026-12-16 07:14'
updated_date: '2026-12-16 19:22'
labels:
  - feature
dependencies: []
ordinal: 81000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
In this repository and in the repositories the setup skill scaffolds, git hooks run the tests deterministically: pre-commit runs only the unit tests pytest-testmon finds affected by the change, pre-push runs the full unit suite with the coverage gate. pytest uses one xdist worker per CPU (-n auto) instead of 8, pytest-randomly shuffles the order so hidden dependencies between tests show, and --strict-markers stays on.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 tests/integration/test_templates.py passes: in this repo's and the template's .pre-commit-config.yaml, make test-affected runs at pre-commit only and make test-unit at pre-push only, and both hook types are installed by default
- [x] #2 tests/integration/test_templates.py passes: pyproject.toml and the template set --strict-markers and -n auto, and .testmondata is ignored by git
- [x] #3 In a scratch clone, git commit of a failing source change is blocked by the affected tests, and a one-function change runs fewer tests than the suite
- [x] #4 In a scratch clone, git push with a failing unit test is refused
- [x] #5 tests/integration/test_skills.py passes: the setup skill installs pytest-testmon and pytest-randomly, and the TDD skill says -n auto
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 make check passes
- [x] #2 claude plugin validate . passes (once the plugin manifests exist)
- [x] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
The commit hook runs with -n 0 (owner's decision): worker start-up took about 8 s for a handful of tests.

Review fixes: the commit hook runs on every commit (a deletion-only commit was skipped), the remote hygiene hooks no longer run at push, and the setup skill says to merge the timing plugin into an existing conftest. testmon check: for 24 random functions made to raise, the tests it selected were exactly the unit tests that failed in the full suite (0 missed, 0 extra).
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
pre-commit runs make test-affected (testmon, --testmon-forceselect because -m disables selection), pre-push runs make test-unit; addopts use -n auto, pytest-randomly added, strict markers kept. Same in the setup templates. Unit test limit raised from 1 s to 3 s at the owner's request: with -n auto, sound tests ran just over 1 s under load. The TDD skill gained a section on speeding up slow tests (owner's request). Checked in a scratch clone: a breaking commit and a breaking push are refused; a one-function change ran 7 of 317 tests. ADR 0024 supersedes 0010.
<!-- SECTION:FINAL_SUMMARY:END -->
