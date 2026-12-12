---
id: TASK-20
title: 'Text templates: CLAUDE.md, rules, settings, backlog config'
status: Done
assignee: []
created_date: '2026-12-12 10:34'
updated_date: '2026-12-12 11:07'
labels: []
milestone: m-4
dependencies: []
type: feature
ordinal: 20000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Under templates/ (copied into code repos, not loaded by Claude): CLAUDE.md, the ~10-line template (commands, reference modules, tracker-of-record line, legacy gotcha); rules/pipelines.md (paths for pipeline code): pandera at DataFrame boundaries, pydantic extra="forbid", no silent NaN; rules/tests.md (paths tests/**): invariants as Hypothesis properties, data from pandera strategies; backlog-config-snippet.yml: definition_of_done items; settings.json: autoMemoryEnabled false and a plugin enablement example. Check the rules frontmatter (paths) against the current docs.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Files exist; settings.json and the YAML parse (test)
- [x] #2 Rules files carry path frontmatter in the documented format
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 make check passes
- [x] #2 claude plugin validate . passes (once the plugin manifests exist)
- [x] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Docs checked via code.claude.com: rules use a 'paths' YAML list (docs/en/memory); autoMemoryEnabled false disables auto memory (docs/en/memory); enabledPlugins 'qkit@qkit': true plus extraKnownMarketplaces git source (docs/en/plugins/loading, marketplace-reference); both apply only after the folder is trusted.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
templates/: CLAUDE.md (7 lines with placeholders: commands, reference modules, tracker of record, decisions, rules, never-list, legacy gotcha), rules/pipelines.md (pandera at boundaries, pydantic extra=forbid, no .get defaults on config, no silent NaN, no broad except), rules/tests.md (Hypothesis properties, pandera strategies, no self-mocks, real assertions, tests are a contract), settings.json (autoMemoryEnabled false, qkit@qkit enabled, git marketplace placeholder), backlog-config-snippet.yml (DoD items), README with where each goes. PyYAML added as a dev dependency; tests parse settings, YAML and the rules' paths frontmatter.
<!-- SECTION:FINAL_SUMMARY:END -->
