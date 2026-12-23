---
id: TASK-78
title: >-
  import-graph skill: write-task and endlesstask read the architecture with
  grimp
status: Done
assignee: []
created_date: '2026-12-23 08:11'
updated_date: '2026-12-23 08:17'
labels:
  - feature
milestone: m-3
dependencies: []
ordinal: 83000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Tasks are written and worked with the project's real module dependencies in view. A shared, model-invocable import-graph skill holds the grimp query and how to act on it; write-task uses it to scope, split and sequence a task, and the endlesstask brief uses it before and after the change. Projects with no Python package skip it.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 tests/integration/test_skills.py passes with import-graph in MODEL_INVOCABLE
- [x] #2 A test in tests/integration/test_skills.py checks that write-task and the endlesstask brief both use import-graph
- [x] #3 claude plugin validate passes for the plugin (make plugin)
- [x] #4 Tests in tests/integration/test_skills.py run the skill's graph.py (with the test environment's Python, to stay off the network) on a small uninstalled package and get its importers, imports and downstream modules, and check that SKILL.md gives the uv command
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 make check passes
- [x] #2 claude plugin validate . passes (once the plugin manifests exist)
- [x] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
New model-invocable import-graph skill: graph.py (grimp, no cache file, never imports the project) and how to use it to write and carry out a task. write-task uses it in Gather and Check the size; endlesstask's subagent brief uses it before and after the change. The tests run graph.py with the test environment's Python, to stay off the network; the full uv run --no-project --with grimp command was run by hand on this repo and on a flat-layout project. The vendored executing-plans and writing-plans are unchanged.
<!-- SECTION:FINAL_SUMMARY:END -->
