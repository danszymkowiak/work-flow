---
id: TASK-30
title: 'setup skill: ship scaffolding-python-projects in the plugin'
status: Done
assignee: []
created_date: '2026-12-12 18:39'
updated_date: '2026-12-13 06:42'
labels:
  - feature
dependencies:
  - TASK-4
  - TASK-17
  - TASK-23
  - TASK-24
  - TASK-37
  - TASK-39
ordinal: 30000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Ship the user's ~/.claude/skills/scaffolding-python-projects (SKILL.md, scaffold.py, templates/) as plugins/work-flow/skills/setup/. It is the one-time setup for a repo: the layered architecture (domain/application/adapters/entrypoints, import-linter contracts), uv dev tools, pre-commit, Backlog.md with its MCP server (was --integration-mode cli), ADRs, DCO, commit critic. It runs once per project, so it is manual-only (disable-model-invocation: true) and its description is not loaded every session. It also becomes the way repo templates are applied, replacing the manual copy steps in templates/README.md: rules, semgrep, check.sh, settings.json, backlog DoD snippet, backlog lint, CI. There is a single template source. Files in both sets (pre-commit config, import-linter, CLAUDE.md, settings.json) are merged, not kept twice. Must run on the Windows work machine (Python 3.13, no python3 command) and offer Bitbucket as well as GitHub for CI and the remote. Nothing firm-specific. The user deletes their personal copy once the plugin is installed.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 claude plugin validate . passes with plugins/work-flow/skills/setup, marked disable-model-invocation: true
- [x] #2 One template source: no file exists in both the skill's templates and templates/; templates/README.md points to the skill
- [x] #3 Backlog is set up with its MCP server, not CLI-only integration
- [x] #4 scaffold.py (or its replacement) has tests in make check and runs on Python 3.13 and Windows
- [x] #5 SKILL.md uses no ~/.claude/skills path and covers a new repo and an existing one, with GitHub or Bitbucket
- [x] #6 The scaffolded repo has pytest-xdist in its dev dependencies and the 8-worker, 1-second unit test rules from TASK-37
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 make check passes
- [x] #2 claude plugin validate . passes (once the plugin manifests exist)
- [x] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Leanings (2026-12-12): skill name 'setup' (invoked as /work-flow:setup). Python version stays a per-project choice (3.14 default; 3.13 where the machine needs it). LICENSE/LICENSE-docs/DCO and the GitHub repo step are optional for work repos. Step 10 (GitHub MCP) gains a Bitbucket path.

2026-12-13 (endlesstask): not started; blocked on TASK-39 (Makefile vs scripts/check.sh as the single check entry, and whether Bitbucket repos get a whole bitbucket-pipelines.yml). Found while reading: the personal skill's templates also hold .claude/settings.json, .claude/commit-critic.md, .pre-commit-config.yaml (to merge with templates/pre-commit-config.yaml, which adds the extended ruff rules and semgrep), .github/ and .python-version. The plugin cannot reach the repo's templates/ once installed, so the single template source has to live in the skill folder.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
plugins/work-flow/skills/setup/ (manual-only): SKILL.md (new and existing repos, GitHub or Bitbucket, Python/license/marketplace choices, no personal paths), scaffold.py (subcommands files and backlog-dod; --python, --ci github|bitbucket|none, --no-license, --marketplace; LF on every platform; copies the plugin runtime to .claude/work-flow/lib) with 12 unittest tests in make skills. One template source: all of templates/ moved into the skill (templates/README.md now points there); overlapping files merged: pre-commit (semgrep hook; extra ruff rules moved into pyproject select), import-linter (pyproject contracts kept), CLAUDE.md, .claude/settings.json (auto memory, plugin, optional marketplace, commit critic). Per the inbox answer: Makefile is the single check entry (new targets semgrep, deps, complexity, backlog-lint), check.sh a thin wrapper; Bitbucket gets a whole bitbucket-pipelines.yml (checks, integration, PR checks). Backlog via MCP (.mcp.json; backlog init --integration-mode mcp, which rejects --agent-instructions); DoD written by scaffold.py since backlog config cannot set it. Scaffolded repos have pytest-xdist with -n 8 and tests/timing.py. Verified end to end: scaffolded a repo (Python 3.13), uv add of the dev tools, backlog init, pre-commit run --all-files, make check and check.sh --fast all pass (found and fixed a missing ruff force-exclude). Integration tests check each CI file runs every make check target. ADR 0015 recorded.
<!-- SECTION:FINAL_SUMMARY:END -->
