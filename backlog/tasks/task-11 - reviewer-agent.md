---
id: TASK-11
title: reviewer agent
status: Done
assignee: []
created_date: '2026-12-12 10:33'
updated_date: '2026-12-12 10:54'
labels: []
milestone: m-2
dependencies:
  - TASK-3
type: feature
ordinal: 11000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
agents/reviewer.md. Frontmatter: tools Read, Grep, Glob; model inherit. Input: a diff or file list plus the task's acceptance criteria (and spec or decision if any). Checks: swallowed or broad exceptions, silent defaults and fallbacks, unexplained NaN handling, duplicated helpers (search for existing ones), mocks of the unit under test, tests that assert little, needless abstraction, unrequested scope, acceptance criteria not covered. Output: at most 10 findings, each 'severity | file:line | problem | suggested fix'; no style comments.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 tests/fixtures/review/ holds a small diff with 5 planted issues
- [x] #2 A run finds at least 4 of them and reports no style nits; result recorded in tests/fixtures/review/RESULTS.md
- [x] #3 A test asserts the agent frontmatter (tools, model)
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 make check passes
- [x] #2 claude plugin validate . passes (once the plugin manifests exist)
- [x] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
plugins/qkit/agents/reviewer.md (Read, Grep, Glob; model inherit) with the nine checks, no-style rule and 'severity | file:line | problem | suggested fix' output, max 10. Fixture tests/fixtures/review (TASK.md, change.diff, 5 planted issues). Two headless runs via claude -p --plugin-dir: 5/5 found both times, no style nits; known gaps (diff-relative lines in later hunks, stray notes) recorded in RESULTS.md. Frontmatter test plus shared tests/integration/frontmatter.py helper.
<!-- SECTION:FINAL_SUMMARY:END -->
