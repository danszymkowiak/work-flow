# 0002. Licensing: Apache-2.0 for code, CC-BY-4.0 for docs, DCO sign-off

- **Status:** Accepted
- **Date:** 2026-12-12
- **Source:** project setup

## Context
The repository holds code and documentation, and may attract outside contributors.

## Decision
- **Code:** Apache-2.0 (`LICENSE`).
- **Documentation:** CC-BY-4.0 (`LICENSE-docs`, the unmodified legal code text).
- **Contributions:** the Developer Certificate of Origin 1.1, using `git commit -s`, instead of a contributor license agreement. Contributions are licensed under the license of the part of the repository they modify.
- The split is stated in the README and in `CONTRIBUTING.md`.

## Alternatives considered
- **MIT** for code: simpler, but lacks Apache-2.0's explicit patent grant.
- **A CLA:** heavier than a DCO for the same purpose.
- **Apache-2.0 for docs:** a software license that fits prose poorly.

## Consequences
- Every commit carries a `Signed-off-by:` line; CI enforcement is described in [0006](0006-continuous-integration.md).
