# 0015. The setup skill is the single template source

- **Status:** Accepted
- **Date:** 2026-12-13
- **Source:** TASK-30; inbox TASK-39 (user answers, 2026-12-13)

## Context
Two template sets existed: the user's personal scaffolding skill (layered package, Makefile, CI on GitHub, ADRs) and this repository's `templates/` (rules, semgrep, `check.sh`, settings, backlog lint, decision check, a Bitbucket snippet), each applied by hand. Several files existed in both. Once installed, the plugin cannot reach files outside `plugins/work-flow/`.

## Decision
- **One source, in the plugin:** `plugins/work-flow/skills/setup/` holds `templates/` (every repository) and `ci/github/` or `ci/bitbucket/` (one per host). `templates/` at the root only points there. Files that were in both sets are merged.
- **The Makefile is the single check entry.** `scripts/check.sh` is a thin wrapper: `--fast` (format, lint, types, tests for what changed) for the work-flow stop hook, and `make check` otherwise. semgrep, deptry, xenon and the backlog lint are Makefile targets and CI steps. The extra ruff rules live in `pyproject.toml`, so pre-commit and `make` agree.
- **Bitbucket repositories get a whole `bitbucket-pipelines.yml`**: the same checks as `make check`, the integration tests, and the pull request checks (diff-cover, size warning, decision check).
- **The runtime ships in the repository:** `scaffold.py` copies the plugin's `lib/work_flow` to `.claude/work-flow/lib`, where `scripts/backlog_lint.py` and `scripts/decision_check.py` find it, in CI too. This settles what [ADR 0012](0012-runtime-packaging-and-hook-launcher.md) left to the setup skill.
- **Backlog runs with its MCP server** (`backlog init --integration-mode mcp`, server registered in `.mcp.json`); `scaffold.py backlog-dod` adds the Definition of Done, which `backlog config` cannot set.
- **Per-project choices are flags:** Python version (default 3.14), host, license (optional for work repositories), marketplace URL.

## Alternatives considered
- **`check.sh` as the source with Makefile targets calling it:** CI and the starter ADRs already mirror Makefile targets.
- **Keeping both entry points independent:** the stop hook and CI would drift.
- **Finding the runtime in the installed plugin at run time:** CI has no plugin installed.

## Consequences
- A plugin update means refreshing `.claude/work-flow/lib` in each repository.
- Template changes are tested by `make skills` (scaffold.py) and the integration tests, which check that each CI file runs every `make check` target.
