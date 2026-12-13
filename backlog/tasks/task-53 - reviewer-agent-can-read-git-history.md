---
id: TASK-53
title: reviewer agent can read git history
status: To Do
assignee: []
created_date: '2026-12-13 09:11'
labels: []
milestone: m-6
dependencies: []
ordinal: 58000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
The reviewer agent (tools: Read, Grep, Glob) could not run git diff to confirm committed tests were unchanged, and said so. Give it read-only git (git diff, git show, git log) through a Bash tool restricted to those commands, or have the callers (endlesstask, review gate) pass the diff text in the prompt; record which in the task notes. Source: personal-finances test-bed feedback, 2026-12-13.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 plugins/work-flow/agents/reviewer.md either lists a Bash permission limited to git diff/show/log, or endlesstask SKILL.md passes the diff text; tests/integration/test_agents.py checks the chosen form
- [ ] #2 claude plugin validate . passes
- [ ] #3 make check passes
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->
