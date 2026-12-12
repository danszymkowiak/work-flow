---
id: TASK-18
title: simplify skill
status: Done
assignee: []
created_date: '2026-12-12 10:34'
updated_date: '2026-12-12 11:03'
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
- [x] #1 claude plugin validate . passes
- [x] #2 A test asserts disable-model-invocation: true
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 make check passes
- [x] #2 claude plugin validate . passes (once the plugin manifests exist)
- [x] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
plugins/qkit/skills/simplify/SKILL.md: manual only (disable-model-invocation: true, argument-hint <module path>). Full check before (stop if red, no baseline) and after; small steps with module tests after each; no test edits; no public interface change without approval; report lines removed, merges, and what was left alone and why. Test asserts the frontmatter.
<!-- SECTION:FINAL_SUMMARY:END -->
