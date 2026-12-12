---
id: TASK-18
title: simplify skill
status: To Do
assignee: []
created_date: '2026-12-12 10:34'
labels: []
milestone: m-3
dependencies:
  - TASK-3
type: feature
ordinal: 18000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
skills/simplify/SKILL.md, manual only (disable-model-invocation: true); argument is a module path. Behaviour-preserving: run the full check before and after; no public interface changes unless the user approves. Report lines removed, functions merged, and anything left alone with a reason.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 claude plugin validate . passes
- [ ] #2 A test asserts disable-model-invocation: true
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->
