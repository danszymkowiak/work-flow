---
id: TASK-12
title: redteam agent
status: Done
assignee: []
created_date: '2026-12-12 10:33'
updated_date: '2026-12-12 10:56'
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
- [x] #1 A run on a sample decision returns findings for every option in the format above; recorded in tests/fixtures/redteam/RESULTS.md
- [x] #2 A test asserts the agent frontmatter
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 make check passes
- [x] #2 claude plugin validate . passes (once the plugin manifests exist)
- [x] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
plugins/qkit/agents/redteam.md (Read, Grep, Glob): one lens per run, attacks every option, evidence required, 'severity | evidence | failure scenario', max 3 per option, no ranking. Fixture tests/fixtures/redteam (Proposed sessions decision + sessions.py). Headless run with lens reversibility returned findings for all three options in format; recorded in RESULTS.md. Frontmatter test added. make check and make test-integration pass.
<!-- SECTION:FINAL_SUMMARY:END -->
