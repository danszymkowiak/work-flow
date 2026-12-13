---
id: TASK-23
title: backlog lint
status: Done
assignee: []
created_date: '2026-12-12 10:34'
updated_date: '2026-12-13 06:21'
labels: []
milestone: m-4
dependencies:
  - TASK-4
type: feature
ordinal: 23000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Fails if a backlog task is In Progress without acceptance criteria. Logic in work_flow (pure check over parsed tasks), shipped to repos as templates/scripts/backlog_lint.py via the runtime packaging mechanism.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 pytest tests for the check pass (In Progress without AC fails; with AC, and other statuses, pass)
- [x] #2 templates/scripts/backlog_lint.py runs standalone on the sample repo
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 make check passes
- [x] #2 claude plugin validate . passes (once the plugin manifests exist)
- [x] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Pure rule in domain/backlog_lint.py: a task whose frontmatter status is In Progress (quotes and CRLF accepted) fails unless its AC:BEGIN/AC:END block holds at least one checkbox; Definition of Done items do not count. Use case application/lint_backlog.py reads backlog/tasks/*.md through the existing read_tree port; CLI command 'work-flow backlog-lint [--root DIR]' prints one line per problem and exits 1. bootstrap.run(argv) added for launchers. templates/scripts/backlog_lint.py is a standalone stdlib launcher: it finds work_flow in WORK_FLOW_LIB, then the plain-copy install .claude/work-flow/lib, then an installed package, else exits 2 with a hint; documented in templates/README.md. Integration tests run it with python -I -S on copies of examples/sample_repo: it flags the planted TASK-3 (exit 1), passes once TASK-3 has criteria, finds the plain-copy lib, and exits 2 without work-flow. make check (100% coverage) and integration tests pass. Hooking it into check.sh/CI is left to the setup skill (TASK-30), which applies templates.
<!-- SECTION:FINAL_SUMMARY:END -->
