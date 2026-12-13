---
id: TASK-24
title: Bitbucket pipelines snippet
status: Done
assignee: []
created_date: '2026-12-12 10:34'
updated_date: '2026-12-13 06:23'
labels: []
milestone: m-4
dependencies:
  - TASK-4
type: feature
ordinal: 24000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
templates/bitbucket-pipelines-snippet.yml: diff-cover with branch coverage, PR size warning (~400 lines), and a check that a dependency or import-contract change carries a decision reference. The decision-reference check is logic in work_flow, shipped like backlog lint. Mutation testing is not in this snippet: the mutants skill (TASK-31) runs cosmic-ray in batches instead of on every PR.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 YAML parses (test)
- [x] #2 Unit tests for the decision-reference check: dependency change without reference fails, with reference passes, unrelated change passes
- [x] #3 PR size warning threshold is a variable, default 400
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 make check passes
- [x] #2 claude plugin validate . passes (once the plugin manifests exist)
- [x] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
templates/bitbucket-pipelines-snippet.yml: one pull-request step (uv image, full clone) that runs pytest with branch coverage, diff-cover against the destination branch (DIFF_COVER_FAIL_UNDER, default 100), a PR size warning that never fails (PR_SIZE_WARN_LINES, default 400, counted with git diff --numstat), and scripts/decision_check.py. Decision check: pure rule in domain/decision_check.py, use case application/check_decisions.py, GitBranch adapter (merge base, changed paths with -z, pyproject at fork and HEAD, commit messages), CLI 'work-flow decision-check --base B [--root R]' (exit 1 problems, 2 base unreadable), template launcher templates/scripts/decision_check.py (finds the package like backlog_lint.py). Definition chosen here, since the criteria left it open: a dependency change is a difference in parsed pyproject [project] dependencies/optional-dependencies, [dependency-groups] or [tool.importlinter], or a changed requirements*.txt, requirements/*.txt or .importlinter (uv.lock alone does not count); a reference is a changed docs/decisions/*.md on the branch or 'ADR NNNN' / a docs/decisions/NNNN path in a commit message. Tests: YAML parses (existing parametrized test), unit tests for the rule (without reference fails, with reference passes, unrelated passes), integration tests for the git reader, the template on a real repo and the size warning line run in bash (warns at 401 by default, silent with 500). templates/README.md lists both. make check and integration tests pass.
<!-- SECTION:FINAL_SUMMARY:END -->
