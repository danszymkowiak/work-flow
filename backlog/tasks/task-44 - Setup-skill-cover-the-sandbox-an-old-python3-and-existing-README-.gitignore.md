---
id: TASK-44
title: 'Setup skill: cover the sandbox, an old python3 and existing README/.gitignore'
status: To Do
assignee: []
created_date: '2026-12-13 07:19'
updated_date: '2026-12-13 09:16'
labels: []
milestone: m-6
dependencies:
  - TASK-42
  - TASK-43
ordinal: 44000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
A test-project trial found setup steps that fail in Claude Code's sandbox or on a machine where python3 is older than 3.13. SKILL.md should: run scaffold.py with uv run --python <version> instead of python3; name make setup / pre-commit install as needing the sandbox off (.git/hooks is read-only); have placeholders that scaffold.py reports as blocked (TASK-42) written outside the sandbox; stage files in step 7 without the placeholders instead of git add -A (the end-of-file fixer also fails on them); and, for an existing repository, say what to do with README.md (take the template's when the existing one is a stub, else merge) and .gitignore (keep the repository's, add lines it lacks from the template).
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 Check in tests/integration/test_skills.py passes: setup SKILL.md runs scaffold.py via uv run --python, not python3
- [ ] #2 Same check passes: SKILL.md names make setup / pre-commit install as needing the sandbox off
- [ ] #3 Same check passes: SKILL.md says to write blocked placeholders outside the sandbox and step 7 no longer uses git add -A
- [ ] #4 Same check passes: the Existing repository section covers README.md and .gitignore
- [ ] #5 Trial: /work-flow:setup on a fresh folder inside the sandbox reaches make check passing
- [ ] #6 Template .pre-commit-config.yaml excludes .mcp.json and .claude/ from trailing-whitespace and end-of-file-fixer; test_templates.py checks it
- [ ] #7 The scaffold's CLAUDE.md (or CONTRIBUTING.md) lists the make targets and hooks that need the sandbox off; test_templates.py checks the section exists
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Absorbed item A4 of the personal-finances feedback (2026-12-13): end-of-file-fixer fails opening the sandbox-protected .mcp.json and .claude/settings.json, so every commit ran unsandboxed.

From TASK-42: during the sandbox trial (#5), confirm the placeholder's form with stat -c %F .mcp.json .claude/settings.json (scaffold.py expects a character device); if it differs, fix _is_sandbox_placeholder.
<!-- SECTION:NOTES:END -->
