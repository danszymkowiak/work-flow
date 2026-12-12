---
id: TASK-26
title: Vendor four superpowers skills
status: Done
assignee: []
created_date: '2026-12-12 10:34'
updated_date: '2026-12-12 11:15'
labels: []
milestone: m-5
dependencies:
  - TASK-3
type: feature
ordinal: 26000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Confirm the upstream licence permits this; keep its LICENSE and add a NOTICE with the upstream commit SHA. Copy brainstorming, writing-plans, test-driven-development and executing-plans into plugins/qkit/skills/. Add disable-model-invocation: true to each. writing-plans: plan header must carry the backlog task ID and decision ID; last step runs the task's acceptance criteria.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 claude plugin validate . passes
- [x] #2 NOTICE records the upstream SHA
- [x] #3 A test asserts each vendored skill has disable-model-invocation: true
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 make check passes
- [x] #2 claude plugin validate . passes (once the plugin manifests exist)
- [x] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Licence: superpowers is MIT (Jesse Vincent), so vendoring with the licence kept is allowed. Commit 22f0b463e7a5e579904dd6211a520321035526f7 confirmed from installed_plugins.json gitCommitSha for the local 7.0.2 cache the files were copied from. Limitation: with disable-model-invocation, brainstorming's handoff to writing-plans cannot invoke it through the Skill tool; the user runs /qkit:writing-plans. Note the user's global CLAUDE.md prefers Backlog tasks over writing-plans; the vendored copy is manual-only, as the plan asks.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Vendored brainstorming, writing-plans, test-driven-development and executing-plans (with supporting files) from superpowers 7.0.2 into plugins/qkit/skills/. Each is manual-only; references among the four point to qkit:; a link to the unvendored requesting-code-review became plain text; writing-plans header carries Backlog task and Decision, and the plan's last task runs and checks off the acceptance criteria. LICENSE-superpowers and NOTICE (upstream URL, version, SHA, changes). Pre-commit whitespace fixers skip the vendored folders. Tests: frontmatter flag, NOTICE SHA and skills, writing-plans changes.
<!-- SECTION:FINAL_SUMMARY:END -->
