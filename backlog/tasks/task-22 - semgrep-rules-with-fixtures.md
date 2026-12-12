---
id: TASK-22
title: semgrep rules with fixtures
status: To Do
assignee: []
created_date: '2026-12-12 10:34'
labels: []
milestone: m-4
dependencies: []
type: feature
ordinal: 22000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
templates/semgrep/qkit.yml: silent fillna(, except Exception: return None / pass, .get(key, default) on config objects, patching the module under test. Every rule's message explains why. One positive and one negative fixture per rule. semgrep added as a dev dependency and a make target.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 semgrep --test templates/semgrep passes
- [ ] #2 Each rule has a positive and a negative fixture
- [ ] #3 A make target and CI step run the semgrep tests
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->
