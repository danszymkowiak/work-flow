# 0006. Continuous integration on GitHub Actions

- **Status:** Superseded by [0011](0011-continuous-integration-runtime-job.md)
- **Date:** 2026-12-12
- **Source:** project setup

## Context
The rules in [0004](0004-layered-architecture.md) and [0005](0005-python-tooling-and-testing.md) only hold if every change is checked, and every commit must be signed off ([0002](0002-licensing-and-dco.md)).

## Decision
- **GitHub Actions** runs CI on every pull request and every push to `main`.
- **CI mirrors `make check`.** Each check runs the same Makefile target a contributor runs locally, as its own named step, so a failure shows exactly which check broke.
- **Jobs:** `checks` (format, lint, types, import contracts, dead code, unit tests with the coverage gate) and `integration` (integration tests, with service containers added when the code needs them).
- **Least privilege:** workflows get read-only repository access and use no secrets. Third-party actions are pinned to commit SHAs.
- **Dependabot** proposes weekly, grouped updates for Python dependencies and for GitHub Actions.
- **DCO sign-off is enforced on pull requests** by the DCO GitHub App, and **`main` is protected** so that the CI and DCO checks must pass, once the repository's plan allows it.

## Alternatives considered
- **CI with its own commands instead of Makefile targets:** local runs and CI drift apart.
- **One job running `make check`:** simpler, but a failure is harder to read, and slow integration tests would block the fast checks.

## Consequences
- A green pull request means the same checks passed that a contributor can run locally.
- Adding a check means adding a Makefile target and a CI step.
