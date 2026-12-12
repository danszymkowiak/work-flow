---
id: TASK-22
title: semgrep rules with fixtures
status: Done
assignee: []
created_date: '2026-12-12 10:34'
updated_date: '2026-12-12 11:08'
labels: []
milestone: m-4
dependencies: []
type: feature
ordinal: 22000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
templates/semgrep/qkit.yml: silent fillna(, except Exception: return None / pass, .get(key, default) on config objects, patching the module under test. Every rule's message explains why. One positive and one negative fixture per rule. semgrep added as a dev dependency and a make target.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 semgrep --test templates/semgrep passes
- [x] #2 Each rule has a positive and a negative fixture
- [x] #3 A make target and CI step run the semgrep tests
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 make check passes
- [x] #2 claude plugin validate . passes (once the plugin manifests exist)
- [x] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
templates/semgrep/qkit.yml: qkit-silent-fillna, qkit-swallowed-exception (bare/Exception/BaseException with pass or return None, with or without 'as'), qkit-config-get-default (.get(key, default) on names ending config/settings/conf/cfg/options/params), qkit-mock-unit-under-test (patch.object(M, 'f') then M.f(...) inside the with). Each message says why. qkit.py fixtures: ruleid and ok cases per rule; semgrep --test passes 4/4. semgrep 1.189.0 as dev dependency; make templates in make check and CI (per ADR 0008: target plus CI step). Ruff excludes the fixtures.
<!-- SECTION:FINAL_SUMMARY:END -->
