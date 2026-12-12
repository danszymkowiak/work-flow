# 0005. Python tooling and test-driven development

- **Status:** Superseded by [0008](0008-python-tooling-and-plugin-validation.md)
- **Date:** 2026-12-12
- **Source:** project setup

## Context
The code needs a language version, tooling and a testing discipline that keep the layered design in [0004](0004-layered-architecture.md) honest and that run the same way on a laptop and in CI ([0006](0006-continuous-integration.md)).

## Decision
- **Python 3.14.**
- **uv** manages the interpreter, the virtual environment and dependencies. `uv.lock` is committed; development tools are in a `dev` dependency group, not in the runtime dependencies.
- **ruff** formats and lints, with a broad rule set (pycodestyle, pyflakes, isort, bugbear, pyupgrade, simplify, ruff-specific, pytest style, naming, bandit, pylint, docstrings) rather than every rule.
- **mypy in strict mode** type-checks all code, tests included.
- **pytest** runs the tests, split by marker into `unit` (no I/O, the default) and `integration` (real filesystem, network or database).
- **Hypothesis** property tests cover the pure core. A `ci` profile runs more examples, derandomized so CI is reproducible.
- **Coverage** is measured on branches, with a gate of 100% for `domain` and `application`. Adapters and entry points are judged by their integration tests, not by a line count.
- **vulture** reports dead code, with a checked-in whitelist for false positives such as protocol methods.
- **Test-driven development is the rule** for `domain` and `application`: a failing test comes first. Adapters get integration tests written alongside them.
- **A Makefile is the single entry point.** Each check is one target that runs `uv run …`, `make check` runs them all, and CI calls the same targets.
- **Git pre-commit hooks run the fast checks only.** `pre-commit` is in the `dev` group and `.pre-commit-config.yaml` runs, on staged files, ruff format, ruff check and file hygiene hooks. Ruff runs through `uv run`, so the hook uses the version in `uv.lock`. The whole-project checks (mypy, import contracts, vulture, tests) stay in `make check` and CI, so commits stay fast. `make setup` installs the hooks.

## Alternatives considered
- **pyright or ty instead of mypy:** pyright brings in Node; ty is younger.
- **nox or tox:** their value is a matrix of Python versions or dependency sets; one application on one version does not need it.
- **Running all of `make check` in the pre-commit hook:** catches more locally, but makes every commit slow, and CI runs it anyway.
- **The `ruff-pre-commit` mirror instead of a local hook:** pins ruff a second time, separately from `uv.lock`, so the two versions can drift.

## Consequences
- Contributors need only uv and make, and run `make setup` once. `make check` passing locally means CI will pass the same checks.
- Every core function ships with tests, and property tests catch edge cases that example tests miss.
- A new check is added by adding a Makefile target and a CI step, and, if it is fast and per-file, a pre-commit hook.
