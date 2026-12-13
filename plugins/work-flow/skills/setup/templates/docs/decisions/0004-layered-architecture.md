# 0004. Layered architecture: functional core, ports and adapters

- **Status:** Accepted
- **Date:** __DATE__
- **Source:** project setup

## Context
Conventions set by accident in early code are hard to undo, so the structure of the code is decided first and enforced mechanically rather than by review.

## Decision
- **Functional core, imperative shell.** All decisions about data live in a pure core. Everything that touches the outside world lives in a thin shell around it.
- **One package, `__PACKAGE__`, in a src layout**, split into five layers, from lowest to highest:

  | Layer | Holds | May import |
  |---|---|---|
  | `domain` | Types and pure functions. No I/O, no clock, no randomness; times and IDs are passed in | Standard library (no I/O modules) |
  | `workflows` | Use cases, and the ports they need as `typing.Protocol` classes (for example a store, a fetcher, a clock, an ID generator). Use cases sequence domain calls and port calls with as little branching as possible | `domain` |
  | `io` | Implementations of ports: HTTP clients, file stores, databases | `workflows`, `domain`, I/O libraries |
  | `entrypoints` | CLI now, any API later. They translate input and output and call use cases only | everything below |
  | `wiring` | The composition root: builds the io implementations and hands them to the workflows | everything |

- **Contracts are enforced by [import-linter](https://import-linter.readthedocs.io/)** (`make arch`):
  - a *layers* contract in the order above, so no layer imports one above it;
  - a *forbidden* contract that stops `domain` and `workflows` from importing I/O, clock or randomness modules (among them `os`, `pathlib`, `io`, `time`, `random`, `uuid`); each new I/O dependency is added to it. `datetime` stays allowed for its types: reading the clock goes through a port;
  - an *independence* contract between `io` modules, so each can be replaced without touching the others.

## Alternatives considered
- **No layering, modules by feature:** quickest to start, but I/O spreads into logic and backends stop being replaceable.
- **Ports in `domain`:** keeps use cases thinner, but ports describe what the application needs from the world, which is not domain knowledge.
- **Enforcing layers by code review only:** drifts silently.

## Consequences
- The core can be tested with plain values and property-based tests; use cases are tested against in-memory fakes of the ports.
- Replacing a backend means writing one `io` module and changing `wiring`.
- import-linter cannot catch I/O that needs no forbidden import (for example the `open` builtin, or `datetime.now()` on the allowed `datetime`) in the core; that part relies on review and on the core's tests needing no filesystem or real clock.
- With `pathlib` and `io` forbidden, even in type hints, core signatures take `str` or a domain type, never `Path`; `PurePath` is out too. File-based ports convert at the `io` boundary.
