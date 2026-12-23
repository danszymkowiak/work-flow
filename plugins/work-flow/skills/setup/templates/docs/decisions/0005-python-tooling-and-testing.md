# 0005. Python tooling and test-driven development

- **Status:** Accepted
- **Date:** __DATE__
- **Source:** project setup

## Context
The code needs a language version, tooling and a testing discipline that keep the layered design in [0004](0004-layered-architecture.md) honest and that run the same way on a laptop and in CI ([0006](0006-continuous-integration.md)).

## Decision
- **Python __PYTHON__.**
- **uv** manages the interpreter, the virtual environment and dependencies. `uv.lock` is committed; development tools are in a `dev` dependency group, not in the runtime dependencies.
- **ruff** formats and lints, with a broad rule set (pycodestyle, pyflakes, isort, bugbear, pyupgrade, simplify, ruff-specific, pytest style, naming, bandit, pylint, docstrings) rather than every rule, plus broad-except, exception-style, complexity, commented-out-code and return rules.
- **mypy in strict mode**, with explicit `Any` disallowed, type-checks all code, tests included. ruff bans `typing.cast`, and the work-flow **type guard** (`make type-guard`) fails a branch that adds an ignore or loosens the mypy or ruff settings without the owner's reason in `.work-flow/type-reasons`.
- **pytest** runs the tests, split by marker into `unit` (no I/O, the default) and `integration` (real filesystem, network or database). It runs in random order (pytest-randomly), without pytest-xdist until a benchmark shows it is faster for this suite, with `--strict-markers`, and a unit test slower than 3 seconds fails when run locally (`tests/timing.py`; CI is exempt, so it can run larger Hypothesis budgets).
- **Hypothesis** property tests cover the pure core. A `ci` profile runs more examples, derandomized so CI is reproducible.
- **Coverage** is measured on branches, with a gate of 100% for `domain` and `workflows`. `io` modules and entry points are judged by their integration tests, not by a line count.
- **vulture** reports dead code, with a checked-in whitelist for false positives such as protocol methods.
- **semgrep** runs work-flow's rules for agent-written code (`semgrep/work-flow.yml`) and its Python standards (`semgrep/python-standards.yml`), **deptry** checks declared against imported dependencies, **xenon** caps complexity, and the work-flow **backlog lint** fails a task In Progress without acceptance criteria. **cosmic-ray** runs batch mutation testing through `/work-flow:mutants`; it is not part of `make check`.
- **Test-driven development is the rule** for `domain` and `workflows`: a failing test comes first. `io` modules get integration tests written alongside them.
- **A Makefile is the single entry point.** Each check is one target that runs `uv run …`, `make check` runs them all, and CI calls the same targets. `scripts/check.sh` is a thin wrapper over them: `--fast` (format, lint, types, the tests for what changed) is what the work-flow stop hook runs.
- **Git hooks run the fast checks and the affected unit tests at commit, and the full unit suite at push.** `pre-commit` is in the `dev` group and `.pre-commit-config.yaml` runs, on staged files, ruff format, ruff check, semgrep and file hygiene hooks, then `make test-affected`: the unit tests pytest-testmon finds affected by the change. The pre-push hook runs `make test-unit`, coverage gate included. testmon follows Python code only, so a test that reads a data file is caught at push. Ruff runs through `uv run`, so the hook uses the version in `uv.lock`. The whole-project checks (mypy, import contracts, vulture, integration tests) stay in `make check` and CI, so commits stay fast. `make setup` installs the hooks.

## Alternatives considered
- **pyright or ty instead of mypy:** pyright brings in Node; ty is younger.
- **nox or tox:** their value is a matrix of Python versions or dependency sets; one application on one version does not need it.
- **Running all of `make check` in the pre-commit hook:** catches more locally, but makes every commit slow, and CI runs it anyway.
- **The `ruff-pre-commit` mirror instead of a local hook:** pins ruff a second time, separately from `uv.lock`, so the two versions can drift.

## Consequences
- Contributors need only uv and make, and run `make setup` once. `make check` passing locally means CI will pass the same checks.
- Every core function ships with tests, and property tests catch edge cases that example tests miss.
- A new check is added by adding a Makefile target and a CI step, and, if it is fast and per-file, a pre-commit hook.
