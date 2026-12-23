# Architecture

The code is one package, `work_flow`, in five layers ([ADR 0016](decisions/0016-layer-names-workflows-io-wiring.md)):

| Layer | Holds | May import |
|---|---|---|
| `domain` | Types and pure functions. No I/O, no clock, no randomness | Standard library (no I/O modules) |
| `workflows` | Use cases, and the ports they need as `typing.Protocol` classes | `domain` |
| `io` | Implementations of ports | `workflows`, `domain`, I/O libraries |
| `entrypoints` | CLI (and later any API); they call use cases only | everything below |
| `wiring` | The composition root: builds the io implementations and hands them to the workflows | everything |

import-linter enforces the layers in `make check` and CI.
