# 0006. Continuous integration on Bitbucket Pipelines

- **Status:** Accepted
- **Date:** __DATE__
- **Source:** project setup

## Context
The rules in [0004](0004-layered-architecture.md) and [0005](0005-python-tooling-and-testing.md) only hold if every change is checked.

## Decision
- **Bitbucket Pipelines** runs CI on every push and every pull request (`bitbucket-pipelines.yml`).
- **CI mirrors `make check`.** Each check runs the same Makefile target a contributor runs locally, as its own command, so a failure shows exactly which check broke.
- **Steps:** `Checks` (format, lint, types, import contracts, dead code, semgrep rules, dependencies, complexity, backlog lint, unit tests with the coverage gate) and `Integration tests`, in parallel.
- **Pull requests add** diff coverage of the changed lines (diff-cover, branch coverage), a size warning above 400 changed lines, and the decision check: a change to dependencies or import contracts must add or cite an ADR.
- **No secrets** in the pipeline; the image is the official uv image for the project's Python.

## Alternatives considered
- **CI with its own commands instead of Makefile targets:** local runs and CI drift apart.
- **One step running `make check`:** simpler, but a failure is harder to read, and slow integration tests would block the fast checks.

## Consequences
- A green pull request means the same checks passed that a contributor can run locally.
- Adding a check means adding a Makefile target and a pipeline command.
