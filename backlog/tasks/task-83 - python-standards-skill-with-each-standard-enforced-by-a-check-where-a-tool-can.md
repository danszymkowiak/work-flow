---
id: TASK-83
title: >-
  python-standards skill, with each standard enforced by a check where a tool
  can
status: Done
assignee: []
created_date: '2026-12-23 10:48'
updated_date: '2026-12-23 11:18'
labels:
  - feature
milestone: m-6
dependencies:
  - TASK-81
ordinal: 88000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
One skill for typing, validation and test standards. Checkable rules live in ruff, mypy, import-linter and semgrep/python-standards.yml; the skill keeps the judgement calls. Moves the Python test sections out of the vendored test-driven-development skill and the pandera/pydantic text out of the rules templates. Turns xdist off by default here and in the templates (owner decision 2026-12-23: slower on this repo, 9-11 s against 7.5-8 s).
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 make templates passes: every semgrep rule has a matching and a non-matching fixture
- [x] #2 tests/integration/test_skills.py passes with the TDD skill pointing to python-standards
- [x] #3 The skill's Pydantic and Pandera examples run and pass mypy with the standard config
- [x] #4 ADR superseding 0025 recorded at closing; make check passes
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 make check passes
- [x] #2 claude plugin validate . passes (once the plugin manifests exist)
- [x] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Owner decisions 2026-12-23: enforce by checks where possible; beartype dropped; tests/pure replaces tests/unit in new scaffolds; E501 ignored in the setup template (not in this repo). Awaiting owner review; ADR at closing.

Independent review: 12 findings, all fixed with regression tests (merge script verifies its result by reading it back, empty or nested config files cannot bypass the guard, no stop loop when .git is read-only, CRLF and BOM handled).
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
python-standards skill with testing.md; six semgrep rules, ruff, mypy and import-linter settings; Python text moved out of the TDD skill and rules templates; xdist off by default; semgrep added to CI. ADR 0026.
<!-- SECTION:FINAL_SUMMARY:END -->
