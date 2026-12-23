# 0026. Python tooling, with the typing standards enforced by checks

- **Status:** Accepted
- **Date:** 2026-12-23
- **Source:** TASK-81 to TASK-84 (user decisions, 2026-12-23)
- **Supersedes:** [0025](0025-python-tooling-affected-tests-on-every-commit.md)

## Context
Under [0025](0025-python-tooling-affected-tests-on-every-commit.md) mypy was strict, but nothing stopped an agent from adding a `type: ignore`, a cast or a looser setting to get to green. The user's typing, validation and test standards were to become a skill, and checks where a tool can decide. 0025 also ran every test on one xdist worker per CPU; measured on 14 CPUs, the unit suite took 9 to 11 seconds with workers and 7.5 to 8 without, while the integration suite took 17 with four and 24 without. This ADR restates 0025 with both changed.

## Decision
- **Python 3.13 is the floor, 3.14 the development version.** `requires-python` is `>=3.13`, and mypy checks against 3.13. `.python-version` stays 3.14.
- **uv** manages the interpreter, the virtual environment and dependencies. `uv.lock` is committed; development tools are in a `dev` dependency group, not in the runtime dependencies.
- **ruff** formats and lints, with a broad rule set (pycodestyle, pyflakes, isort, bugbear, pyupgrade, simplify, ruff-specific, pytest style, naming, bandit, pylint, docstrings) rather than every rule.
- **mypy in strict mode**, with explicit `Any` disallowed and every ignore naming its code, type-checks all code, tests included. ruff bans `typing.cast`.
- **A standard is a check wherever a tool can decide it.** ruff, mypy, import-linter and semgrep (`python-standards.yml` in the setup templates) enforce them; the `python-standards` skill holds what needs judgement.
- **The type guard fails a change that switches type checks off:** a new ignore, `cast` or `no_type_check`, or loosened mypy or ruff settings. It compares whole files and parsed settings between the merge base and the change, at stop, at push and in CI (`make type-guard`). An exception needs the owner's reason in `.work-flow/type-reasons`; reasons are read as in [0023](0023-test-guard-reasons-fail-closed.md).
- **Claude Code hooks run the project's own ruff on each edited Python file, and mypy at stop** where there is no `scripts/check.sh`. Type errors in changed files block, others are shown once. A failing check blocks at most three stops in a row.
- **pytest** runs the tests, split by marker into `unit` (no I/O, the default) and `integration` (real filesystem, network or database). It runs with `--strict-markers`, in random order (pytest-randomly), so tests that depend on each other show. A unit test over 3 seconds fails locally (`tests/timing.py`).
- **No xdist by default.** It is used only where a benchmark of that suite shows it is faster: here, `make test-integration` with four workers.
- **Hypothesis** property tests cover the pure core. A `ci` profile runs more examples, derandomized so CI is reproducible.
- **Coverage** is measured on branches, with a gate of 100% for `domain` and `workflows`. Adapters and entry points are judged by their integration tests, not by a line count.
- **vulture** reports dead code, with a checked-in whitelist for false positives such as protocol methods.
- **Test-driven development is the rule** for `domain` and `workflows`: a failing test comes first. Adapters get integration tests written alongside them.
- **`make plugin` validates the plugin and marketplace manifests** with `claude plugin validate .`, and `make check` includes it. CI installs the Claude Code CLI from npm at a pinned version, which Dependabot does not track and is bumped by hand, and runs it as its own step in the `checks` job. Warnings do not fail the check; the missing `version` warning is expected until the release phase.
- **`make vendor-check` fails when `plugins/work-flow/lib/work_flow` differs from `src/work_flow`**, and `make check` includes it.
- **A Makefile is the single entry point.** Each check is one target that runs `uv run …`, `make check` runs them all, and CI calls the same targets.
- **Git hooks run the fast checks and the affected unit tests at commit, and the full unit suite at push.** `pre-commit` is in the `dev` group and `.pre-commit-config.yaml` runs, on staged files, ruff format, ruff check and file hygiene hooks, then, on every commit, `make test-affected`: the unit tests testmon finds affected. The pre-push hook runs `make test-unit`, coverage gate included, and nothing else: each hygiene hook names the pre-commit stage. Both are git hooks, so they run the same for a person and for Claude. Ruff runs through `uv run`, so the hook uses the version in `uv.lock`. The whole-project checks (mypy, import contracts, vulture, integration tests) stay in `make check` and CI, so commits stay fast. `make setup` installs the hooks.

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

- **Reading the type guard's findings from diff lines, as the test guard does:** flags ignores inside strings and on lines edited for another reason.
- **Accepting no exceptions:** a justified ignore, such as for a wrong stub, could then never pass CI.
- **mypy after every edit:** half-finished edits fail it, and it checks the whole project each time.

## Consequences
- Contributors need uv, make and the Claude Code CLI, and run `make setup` once. `make check` passing locally means CI will pass the same checks.
- Every core function ships with tests, and property tests catch edge cases that example tests miss.
- A new check is added by adding a Makefile target and a CI step, and, if it is fast and per-file, a pre-commit hook.
- Code must not use features newer than 3.13; mypy and the 3.13 CI job catch them.
- A Claude Code CLI upgrade can change what passes; the pinned version in CI makes that a deliberate step.
- testmon follows Python code only: a test that depends on a data file is not selected when that file changes, and is caught at push.
- testmon's tracing slows the tests, so `make test-affected` raises the 3 second limit on unit tests; `make test-unit` enforces it.
- `.testmondata` is local and ignored by git. The first commit in a clone has none and runs every unit test.
- Repositories set up earlier keep `-n auto` until they change it.
