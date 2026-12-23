---
id: TASK-87
title: Ruff no longer checks line length (E501) in this repository
status: To Do
assignee: []
created_date: '2026-12-23 11:59'
labels: []
dependencies: []
ordinal: 92000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Owner's request, 2026-12-23. The setup template already ignores E501: line length is the formatter's job. The same ignore goes in this repository's pyproject.toml, with the owner's reason in .work-flow/type-reasons for the type guard.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 uv run ruff check passes with E501 in the ignore list of pyproject.toml
- [ ] #2 make type-guard passes with the committed reason
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->
