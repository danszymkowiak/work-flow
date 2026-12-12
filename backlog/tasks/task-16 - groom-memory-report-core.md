---
id: TASK-16
title: groom memory report core
status: Done
assignee: []
created_date: '2026-12-12 10:34'
updated_date: '2026-12-12 10:59'
labels: []
milestone: m-3
dependencies: []
type: feature
ordinal: 16000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Logic behind groom's memory pass. Enabled only if QKIT_MEMORY_CMD is set; that command prints JSON entries with id, text, source, created, last_used, hits. Classify each: promote (hits >= QKIT_PROMOTE_HITS, default 3), expire (unused for 90 days), re-check (older than 30 days), each with a proposed destination. Pure classification in domain (today passed in); command runner as adapter; CLI `work-flow memory-report` prints the rows.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Unit and property tests for the classification, including boundaries (exactly 3 hits, exactly 90/30 days)
- [x] #2 Integration test runs the CLI with a fake QKIT_MEMORY_CMD; unset variable prints nothing and exits 0
- [x] #3 Malformed JSON from the command fails loudly with the reason, not silently
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 make check passes
- [x] #2 claude plugin validate . passes (once the plugin manifests exist)
- [x] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
work-flow memory-report. domain/memory.py parses and validates the QKIT_MEMORY_CMD JSON (every field checked, errors name entry and field) and classifies: promote at hits >= QKIT_PROMOTE_HITS (default 3), else expire when unused (last_used, or created if never used) >= 90 days, else re-check when created >= 30 days ago; each proposal carries a destination. Use case application/memory_report.py (CommandFailedError port error); adapters/process.run_shell. CLI prints a Markdown table; no command prints nothing; bad output or a failing command exits 2 with the reason. make check (100% core coverage) and integration tests pass.
<!-- SECTION:FINAL_SUMMARY:END -->
