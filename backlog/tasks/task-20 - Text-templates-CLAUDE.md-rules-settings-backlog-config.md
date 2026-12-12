---
id: TASK-20
title: 'Text templates: CLAUDE.md, rules, settings, backlog config'
status: To Do
assignee: []
created_date: '2026-12-12 10:34'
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
- [ ] #1 Files exist; settings.json and the YAML parse (test)
- [ ] #2 Rules files carry path frontmatter in the documented format
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->
