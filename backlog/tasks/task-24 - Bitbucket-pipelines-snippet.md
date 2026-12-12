---
id: TASK-24
title: Bitbucket pipelines snippet
status: To Do
assignee: []
created_date: '2026-12-12 10:34'
updated_date: '2026-12-12 18:40'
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
- [ ] #1 YAML parses (test)
- [ ] #2 Unit tests for the decision-reference check: dependency change without reference fails, with reference passes, unrelated change passes
- [ ] #3 PR size warning threshold is a variable, default 400
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->
