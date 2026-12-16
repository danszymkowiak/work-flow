# 0010. Python tooling with a 3.13 runtime floor

- **Status:** Superseded by [0024](0024-python-tooling-tests-in-git-hooks.md)
- **Date:** 2026-12-12
- **Source:** TASK-4
- **Supersedes:** [0008](0008-python-tooling-and-plugin-validation.md)

## Context
[0008](0008-python-tooling-and-plugin-validation.md) pinned Python 3.14. The plugin's runtime code must also run on the work machine, which has Python 3.13, and ships as a vendored copy ([0009](0009-runtime-packaging-vendored-copy.md)). This ADR restates 0008 with the runtime floor and the copy check added.

## Decision
- **Python 3.13 is the floor, 3.14 the development version.** `requires-python` is `>=3.13`, and mypy checks against 3.13. `.python-version` stays 3.14.
- **uv** manages the interpreter, the virtual environment and dependencies. `uv.lock` is committed; development tools are in a `dev` dependency group, not in the runtime dependencies.
- **ruff** formats and lints, with a broad rule set (pycodestyle, pyflakes, isort, bugbear, pyupgrade, simplify, ruff-specific, pytest style, naming, bandit, pylint, docstrings) rather than every rule.
- **mypy in strict mode** type-checks all code, tests included.
- **pytest** runs the tests, split by marker into `unit` (no I/O, the default) and `integration` (real filesystem, network or database).
- **Hypothesis** property tests cover the pure core. A `ci` profile runs more examples, derandomized so CI is reproducible.
- **Coverage** is measured on branches, with a gate of 100% for `domain` and `application`. Adapters and entry points are judged by their integration tests, not by a line count.
- **vulture** reports dead code, with a checked-in whitelist for false positives such as protocol methods.
- **Test-driven development is the rule** for `domain` and `application`: a failing test comes first. Adapters get integration tests written alongside them.
- **`make plugin` validates the plugin and marketplace manifests** with `claude plugin validate .`, and `make check` includes it. CI installs the Claude Code CLI from npm at a pinned version, which Dependabot does not track and is bumped by hand, and runs it as its own step in the `checks` job. Warnings do not fail the check; the missing `version` warning is expected until the release phase.
- **`make vendor-check` fails when `plugins/qkit/lib/work_flow` differs from `src/work_flow`**, and `make check` includes it.
- **A Makefile is the single entry point.** Each check is one target that runs `uv run …`, `make check` runs them all, and CI calls the same targets.
- **Git pre-commit hooks run the fast checks only.** `pre-commit` is in the `dev` group and `.pre-commit-config.yaml` runs, on staged files, ruff format, ruff check and file hygiene hooks. Ruff runs through `uv run`, so the hook uses the version in `uv.lock`. The whole-project checks (mypy, import contracts, vulture, tests) stay in `make check` and CI, so commits stay fast. `make setup` installs the hooks.

## Alternatives considered
- **pyright or ty instead of mypy:** pyright brings in Node; ty is younger.
- **nox or tox:** their value is a matrix of Python versions or dependency sets. Two versions are covered by one extra CI job ([0011](0011-continuous-integration-runtime-job.md)), which does not need them.
- **Developing on 3.13:** gives up 3.14 locally for no gain; the CI job checks 3.13.
- **Running all of `make check` in the pre-commit hook:** catches more locally, but makes every commit slow, and CI runs it anyway.
- **The `ruff-pre-commit` mirror instead of a local hook:** pins ruff a second time, separately from `uv.lock`, so the two versions can drift.
- **Our own JSON schema tests for the manifests:** would duplicate the CLI's rules and drift from them.
- **Plugin validation in a pre-commit hook:** it checks the whole plugin, not staged files, so it belongs with the whole-project checks.

## Consequences
- Contributors need uv, make and the Claude Code CLI, and run `make setup` once. `make check` passing locally means CI will pass the same checks.
- Every core function ships with tests, and property tests catch edge cases that example tests miss.
- A new check is added by adding a Makefile target and a CI step, and, if it is fast and per-file, a pre-commit hook.
- Code must not use features newer than 3.13; mypy and the 3.13 CI job catch them.
- A Claude Code CLI upgrade can change what passes; the pinned version in CI makes that a deliberate step.
