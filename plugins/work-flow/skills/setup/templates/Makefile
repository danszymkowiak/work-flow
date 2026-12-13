# Single entry point for every check (ADR 0005). CI runs the same targets (ADR 0006).
.PHONY: setup check format format-check lint types arch deadcode semgrep deps complexity backlog-lint test test-unit test-integration

# Run once after cloning.
setup:
	uv sync
	uv run pre-commit install

# scripts/check.sh wraps these targets for the work-flow stop hook (check.sh --fast).
check: format-check lint types arch deadcode semgrep deps complexity backlog-lint test-unit

format:
	uv run ruff format
	uv run ruff check --fix

format-check:
	uv run ruff format --check

lint:
	uv run ruff check

types:
	uv run mypy

arch:
	uv run lint-imports

deadcode:
	uv run vulture

# work-flow's rules for agent-written code, and their own fixture tests. scripts/semgrep.sh keeps
# semgrep out of $HOME and these flags keep it off the network, so it runs in Claude Code's sandbox.
semgrep:
	scripts/semgrep.sh --quiet --error --metrics=off --disable-version-check --config semgrep/work-flow.yml src tests
	scripts/semgrep.sh test --quiet semgrep

deps:
	uv run deptry src

complexity:
	uv run xenon --max-absolute B --max-modules A --max-average A src

# Needs the work-flow runtime in .claude/work-flow/lib (the setup skill copies it there).
backlog-lint:
	uv run python scripts/backlog_lint.py

test-unit:
	uv run pytest -m "not integration" --cov --cov-report=term-missing

# Exit code 5 means no tests were collected, which is fine until the first io module exists.
test-integration:
	uv run pytest -m integration || [ $$? -eq 5 ]

test: test-unit test-integration
