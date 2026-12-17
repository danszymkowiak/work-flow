---
id: TASK-77
title: 'memory-optimization skill: ship it in the plugin'
status: Done
assignee: []
created_date: '2026-12-17 08:09'
updated_date: '2026-12-17 08:10'
labels:
  - feature
milestone: m-3
dependencies: []
ordinal: 82000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
The owner's memory-optimization skill (DuckDB, Polars and pandas memory use) ships in the work-flow plugin, so every install mode provides it. Claude can invoke it on its own, as with the standalone version. The content is unchanged.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 tests/integration/test_skills.py passes with memory-optimization in MODEL_INVOCABLE: the name matches its folder and model invocation is not disabled
- [x] #2 claude plugin validate passes for the plugin (make plugin)
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 make check passes
- [x] #2 claude plugin validate . passes (once the plugin manifests exist)
- [x] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Copied the owner's uploaded skill to plugins/work-flow/skills/memory-optimization/; wording unchanged, the embedded memlog.py sample is ruff-formatted. Model-invocable.
<!-- SECTION:FINAL_SUMMARY:END -->
