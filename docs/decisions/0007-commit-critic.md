# 0007. A commit critic reviews Claude's commits against the spec

- **Status:** Accepted
- **Date:** 2026-12-12
- **Source:** project setup

## Context
Much of the work is done by Claude Code. Linters catch code problems, but not a change that contradicts an accepted ADR, breaks a relative link, or rewrites an accepted decision.

## Decision
- A Claude Code `PreToolUse` agent hook in `.claude/settings.json` runs before every `git commit` Claude makes. It follows `.claude/commit-critic.md`: it reviews the staged change against `CLAUDE.md`, `CONTRIBUTING.md`, the accepted ADRs and the docs, and blocks the commit only on verified inconsistencies.
- Claude fixes what the critic reports rather than working around it. If a finding is wrong, the critic's instructions are fixed.

## Alternatives considered
- **Review at pull request time only:** finds the problem later, after more work is built on it.
- **A git hook calling a model:** would run on every contributor's commits and need credentials.

## Consequences
- Commits made by hand are not reviewed by the critic; the pre-commit hooks ([0005](0005-python-tooling-and-testing.md)) and CI still apply.
- Each Claude commit takes a little longer.
