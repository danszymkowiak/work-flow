# 0016. Layer names: domain, workflows, io, entrypoints, wiring

- **Status:** Accepted
- **Date:** 2026-12-13
- **Source:** TASK-40 (user request)

## Context
[ADR 0004](0004-layered-architecture.md) split the package into `domain`, `application`, `adapters`, `entrypoints` and `bootstrap`. The user prefers names that say what each layer does in this codebase.

## Decision
- **Three layers are renamed; the rules of ADR 0004 are unchanged.** From lowest to highest:

  | Layer | Was | Holds | May import |
  |---|---|---|---|
  | `domain` | `domain` | Types and pure functions. No I/O, no clock, no randomness | Standard library (no I/O modules) |
  | `workflows` | `application` | Use cases, and the ports they need as `typing.Protocol` classes | `domain` |
  | `io` | `adapters` | Implementations of ports | `workflows`, `domain`, I/O libraries |
  | `entrypoints` | `entrypoints` | CLI; they translate input and output and call workflows only | everything below |
  | `wiring` | `bootstrap` | The composition root: builds the io implementations and hands them to the workflows | everything |

- **import-linter enforces the same three contracts** under the new names: layers in this order, `domain` and `workflows` import no I/O libraries, and the `io` modules are independent of each other.
- **The setup skill's templates use the same names**, so every scaffolded repository matches.

## Alternatives considered
- **Keep the textbook names:** familiar from the ports-and-adapters literature, but the user finds the new ones clearer.

## Consequences
- `work_flow.io` is a subpackage; absolute imports (`import io`) still reach the standard library.
- Launchers call `work_flow.wiring` (`plugins/work-flow/scripts/work-flow.py`, the template scripts).
- Repositories set up before this keep their names until they choose to move.
