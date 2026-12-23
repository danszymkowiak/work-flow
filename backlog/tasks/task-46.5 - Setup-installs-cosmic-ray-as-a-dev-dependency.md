---
id: TASK-46.5
title: Setup installs cosmic-ray as a dev dependency
status: Done
assignee: []
created_date: '2026-12-13 09:11'
updated_date: '2026-12-13 10:08'
labels: []
milestone: m-6
dependencies: []
parent_task_id: TASK-46
ordinal: 51000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
work-flow:mutants runs uv add --dev cosmic-ray (~30 packages) on first use, changing pyproject.toml and uv.lock mid-run. Add cosmic-ray to the setup skill's uv add --dev list; the mutants skill keeps the add only as a fallback for projects not set up by work-flow. Owner's request. Source: personal-finances test-bed feedback, 2026-12-13.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Check in tests/integration/test_skills.py passes: setup SKILL.md's uv add --dev list includes cosmic-ray
- [x] #2 Same check: mutants SKILL.md step 3 describes adding cosmic-ray only when it is missing
- [x] #3 make check passes
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Setup's uv add --dev list includes cosmic-ray; mutants step 3 adds it only when uv run cosmic-ray --version fails (a project not set up by work-flow). Generated ADR 0005 names cosmic-ray. Checks in test_skills.py, on a shared skill_step helper.
<!-- SECTION:FINAL_SUMMARY:END -->
