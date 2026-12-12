---
id: TASK-12
title: redteam agent
status: To Do
assignee: []
created_date: '2026-12-12 10:33'
labels: []
milestone: m-2
dependencies:
  - TASK-3
type: feature
ordinal: 12000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
agents/redteam.md. Frontmatter: tools Read, Grep, Glob. The caller passes the Proposed decision record, the relevant file list and one lens (data-integrity, operations or reversibility). Attacks every option, not only the recommended one. Output per option: up to 3 findings, 'severity | evidence (file:line) | failure scenario'.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 A run on a sample decision returns findings for every option in the format above; recorded in tests/fixtures/redteam/RESULTS.md
- [ ] #2 A test asserts the agent frontmatter
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->
