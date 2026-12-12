# 0011. Continuous integration with a runtime job

- **Status:** Accepted
- **Date:** 2026-12-12
- **Source:** TASK-4
- **Supersedes:** [0006](0006-continuous-integration.md)

## Context
[0006](0006-continuous-integration.md) runs CI on one Python version and Linux only. The plugin's runtime must also work on Python 3.13 and on Windows ([0009](0009-runtime-packaging-vendored-copy.md), [0010](0010-python-tooling-runtime-floor.md)). The rules in [0004](0004-layered-architecture.md) and [0010](0010-python-tooling-runtime-floor.md) only hold if every change is checked, and every commit must be signed off ([0002](0002-licensing-and-dco.md)). This ADR restates 0006 with a runtime job added.

## Decision
- **GitHub Actions** runs CI on every pull request and every push to `main`.
- **CI mirrors `make check`.** Each check runs the same Makefile target a contributor runs locally, as its own named step, so a failure shows exactly which check broke.
- **Jobs:** `checks` (format, lint, types, import contracts, dead code, vendored copy, plugin manifests, template rules, unit tests with the coverage gate), `integration` (integration tests, with service containers added when the code needs them) and `runtime`.
- **`runtime` runs the unit and integration tests on Python 3.13, on Linux and on Windows**, in bash (Git Bash on Windows, as hooks use). It calls `uv run pytest` directly, not Makefile targets, because make is not on every Windows runner.
- **Least privilege:** workflows get read-only repository access and use no secrets. Third-party actions are pinned to commit SHAs.
- **Dependabot** proposes weekly, grouped updates for Python dependencies and for GitHub Actions.
- **DCO sign-off is enforced on pull requests** by the DCO GitHub App, and **`main` is protected** so that the CI and DCO checks must pass, once the repository's plan allows it.

## Alternatives considered
- **A full OS and version matrix for every job:** triples CI time for checks whose result does not depend on the platform.
- **CI with its own commands instead of Makefile targets:** local runs and CI drift apart.
- **One job running `make check`:** simpler, but a failure is harder to read, and slow integration tests would block the fast checks.

## Consequences
- A green pull request means the same checks passed that a contributor can run locally.
- Adding a check means adding a Makefile target and a CI step.
