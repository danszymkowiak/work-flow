# 0001. Record decisions as ADRs in plain Markdown

- **Status:** Accepted
- **Date:** 2026-12-12
- **Source:** project setup

## Context
Decisions made early shape everything after them, and the reasons are lost unless written down. Agents and people both need to find and follow them.

## Decision
- Significant decisions are recorded as Architecture Decision Records in `docs/decisions/`, one file per decision, with the conventions in [the index](README.md).
- All documentation is plain Markdown with standard relative links, so it renders on GitHub and reads well as text.
- **Accepted ADRs are superseded, never rewritten.** Only typos and broken links are fixed in place.

## Alternatives considered
- **A wiki or a documentation site generator:** separates decisions from the code they govern, or adds a build step.
- **Editing decisions in place:** loses the history of why a decision changed.

## Consequences
- Changing a decision costs a new ADR, which makes the change and its reasons visible.
- The commit critic ([0007](0007-commit-critic.md)) checks changes against accepted ADRs.
