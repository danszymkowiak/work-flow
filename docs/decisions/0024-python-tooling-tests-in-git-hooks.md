# 0024. Python tooling, with the tests run from git hooks

- **Status:** Superseded by [0025](0025-python-tooling-affected-tests-on-every-commit.md)
- **Date:** 2026-12-16
- **Source:** TASK-76
- **Supersedes:** [0010](0010-python-tooling-runtime-floor.md)

## Context
[0010](0010-python-tooling-runtime-floor.md) kept every test out of the git hooks, so a commit or push could carry a failing unit test until `make check` or CI ran. pytest-testmon records which code each test executes and can run only the affected ones, which is fast enough for a commit. This ADR restates 0010 with the tests in the hooks, and with random order and one worker per CPU.

## Decision
- **Python 3.13 is the floor, 3.14 the development version.** `requires-python` is `>=3.13`, and mypy checks against 3.13. `.python-version` stays 3.14.
- **uv** manages the interpreter, the virtual environment and dependencies. `uv.lock` is committed; development tools are in a `dev` dependency group, not in the runtime dependencies.
- **ruff** formats and lints, with a broad rule set (pycodestyle, pyflakes, isort, bugbear, pyupgrade, simplify, ruff-specific, pytest style, naming, bandit, pylint, docstrings) rather than every rule.
- **mypy in strict mode** type-checks all code, tests included.
- **pytest** runs the tests, split by marker into `unit` (no I/O, the default) and `integration` (real filesystem, network or database). It runs with `--strict-markers`, on one pytest-xdist worker per CPU (`-n auto`), in random order (pytest-randomly), so tests that depend on each other show. A unit test over 3 seconds fails locally (`tests/timing.py`), raised from 1 second: with a worker on every CPU, sound tests ran just over 1 second.
- **Hypothesis** property tests cover the pure core. A `ci` profile runs more examples, derandomized so CI is reproducible.
- **Coverage** is measured on branches, with a gate of 100% for `domain` and `workflows`. Adapters and entry points are judged by their integration tests, not by a line count.
- **vulture** reports dead code, with a checked-in whitelist for false positives such as protocol methods.
- **Test-driven development is the rule** for `domain` and `workflows`: a failing test comes first. Adapters get integration tests written alongside them.
- **`make plugin` validates the plugin and marketplace manifests** with `claude plugin validate .`, and `make check` includes it. CI installs the Claude Code CLI from npm at a pinned version, which Dependabot does not track and is bumped by hand, and runs it as its own step in the `checks` job. Warnings do not fail the check; the missing `version` warning is expected until the release phase.
- **`make vendor-check` fails when `plugins/work-flow/lib/work_flow` differs from `src/work_flow`**, and `make check` includes it.
- **A Makefile is the single entry point.** Each check is one target that runs `uv run …`, `make check` runs them all, and CI calls the same targets.
- **Git hooks run the fast checks and the affected unit tests at commit, and the full unit suite at push.** `pre-commit` is in the `dev` group and `.pre-commit-config.yaml` runs, on staged files, ruff format, ruff check and file hygiene hooks, then, when Python files are staged, `make test-affected`: the unit tests testmon finds affected. The pre-push hook runs `make test-unit`, coverage gate included. Both are git hooks, so they run the same for a person and for Claude. Ruff runs through `uv run`, so the hook uses the version in `uv.lock`. The whole-project checks (mypy, import contracts, vulture, integration tests) stay in `make check` and CI, so commits stay fast. `make setup` installs the hooks.

## Alternatives considered
- **pyright or ty instead of mypy:** pyright brings in Node; ty is younger.
- **nox or tox:** their value is a matrix of Python versions or dependency sets. Two versions are covered by one extra CI job ([0011](0011-continuous-integration-runtime-job.md)), which does not need them.
- **Developing on 3.13:** gives up 3.14 locally for no gain; the CI job checks 3.13.
- **A Claude Code hook for the tests:** runs only for Claude's commits and pushes; a git hook covers everyone.
- **The full unit suite at commit:** simpler, but its cost grows with the suite.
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
- testmon follows Python code only: a test that depends on a data file is not selected when that file changes, and is caught at push.
- testmon's tracing slows the tests, so `make test-affected` raises the 3 second limit on unit tests; `make test-unit` enforces it.
- `make test-affected` is the one run without workers (`-n 0`): starting one per CPU took about 8 seconds for a handful of tests that run in under 1. A change that affects many slow tests runs them one at a time.
- `.testmondata` is local and ignored by git. The first commit in a clone has none and runs every unit test.
