# Architecture

The code is one package, `__PACKAGE__`, in five layers ([ADR 0004](decisions/0004-layered-architecture.md)):

| Layer | Holds | May import |
|---|---|---|
| `domain` | Types and pure functions. No I/O, no clock, no randomness | Standard library (no I/O modules) |
| `application` | Use cases, and the ports they need as `typing.Protocol` classes | `domain` |
| `adapters` | Implementations of ports | `application`, `domain`, I/O libraries |
| `entrypoints` | CLI (and later any API); they call use cases only | everything below |
| `bootstrap` | The composition root: builds adapters and hands them to use cases | everything |

import-linter enforces the layers in `make check` and CI.
