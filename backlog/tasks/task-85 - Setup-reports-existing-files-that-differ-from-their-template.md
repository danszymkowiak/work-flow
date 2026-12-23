---
id: TASK-85
title: Setup reports existing files that differ from their template
status: Done
assignee: []
created_date: '2026-12-23 10:00'
updated_date: '2026-12-23 10:00'
labels: []
dependencies: []
ordinal: 90000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
From personal-finances TASK-16: after a plugin update, a file setup had written earlier (such as a Makefile that should call a new script) was silently skipped, so the update had no effect there.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 test_an_existing_file_that_differs_from_its_template_is_reported_apart_from_one_that_matches passes
- [x] #2 test_values_filled_in_by_an_earlier_run_are_no_difference passes
- [x] #3 test_setup_reviews_the_files_that_differ_from_their_templates_after_a_plugin_update passes
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Done; independently reviewed twice. make check and make test-integration pass.
<!-- SECTION:FINAL_SUMMARY:END -->
