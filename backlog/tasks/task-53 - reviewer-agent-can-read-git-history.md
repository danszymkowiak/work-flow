---
id: TASK-53
title: reviewer agent can read git history
status: Done
assignee: []
created_date: '2026-12-13 09:11'
updated_date: '2026-12-13 11:23'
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
- [x] #1 plugins/work-flow/agents/reviewer.md either lists a Bash permission limited to git diff/show/log, or endlesstask SKILL.md passes the diff text; tests/integration/test_agents.py checks the chosen form
- [x] #2 claude plugin validate . passes
- [x] #3 make check passes
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Chosen: (b) callers pass the diff. (a) is not possible in a plugin agent: per the Claude Code subagent docs, tools takes tool names only, a specifier in disallowedTools removes the whole tool, and plugin agents ignore hooks and permissionMode, so Bash cannot be limited to git diff/show/log; adding Bash would let the reviewer write files. Only endlesstask was changed; the review gate before push lives in the user's global setup (~/.claude/CLAUDE.md, review_gate.py), outside this repo.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Reviewer keeps Read, Grep, Glob (a plugin agent cannot have a git-only Bash); it is told it cannot run git and that what the caller gives it is the change. endlesstask notes a Base: commit when a task goes In Progress, gives the reviewer git diff <base> plus git status --short (pasted or as a file path), and answers a request for history with git show / git log -p output. Checks in test_agents.py.
<!-- SECTION:FINAL_SUMMARY:END -->
