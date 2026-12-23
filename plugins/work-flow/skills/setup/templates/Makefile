# Single entry point for every check (ADR 0005). CI runs the same targets (ADR 0006).
.PHONY: setup check format format-check lint types type-guard arch deadcode semgrep deps complexity backlog-lint test test-unit test-affected test-integration

# Run once after cloning.
setup:
	uv sync
	uv run pre-commit install

# scripts/check.sh wraps these targets for the work-flow stop hook (check.sh --fast).
check: format-check lint types type-guard arch deadcode semgrep deps complexity backlog-lint test-unit

format:
	uv run ruff format
	uv run ruff check --fix

format-check:
	uv run ruff format --check

lint:
	uv run ruff check

types:
	uv run mypy

# Fails when the branch adds a type ignore or a cast, or loosens the mypy or ruff settings, without
# the owner's reason in .work-flow/type-reasons. Passes while the repository has no remote.
BASE ?= origin/main

type-guard:
	uv run python scripts/type_guard.py --base $(BASE)

arch:
	uv run lint-imports

deadcode:
	uv run vulture

# work-flow's rules for agent-written code, and their own fixture tests. scripts/semgrep.sh keeps
# semgrep out of $HOME and these flags keep it off the network, so it runs in Claude Code's sandbox.
semgrep:
	scripts/semgrep.sh --quiet --error --metrics=off --disable-version-check --config semgrep/work-flow.yml --config semgrep/python-standards.yml src tests
	scripts/semgrep.sh test --quiet semgrep

deps:
	uv run deptry src

complexity:
	uv run xenon --max-absolute B --max-modules A --max-average A src

# Needs the work-flow runtime in .claude/work-flow/lib (the setup skill copies it there).
backlog-lint:
	uv run python scripts/backlog_lint.py

# The unit tests affected by what changed since testmon last ran them (the pre-commit hook). Without
# --testmon-forceselect, -m turns testmon's selection off. testmon's tracing slows the tests, so the
# 3 second limit is raised here; test-unit (the pre-push hook) enforces it; CI is exempt.
test-affected:
	uv run pytest -m "not integration" --testmon --testmon-forceselect -o unit_test_limit=60

test-unit:
	uv run pytest -m "not integration" --cov --cov-report=term-missing

# Exit code 5 means no tests were collected, which is fine until the first io module exists.
test-integration:
	uv run pytest -m integration || [ $$? -eq 5 ]

test: test-unit test-integration
