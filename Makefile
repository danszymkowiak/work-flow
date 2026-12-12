# Single entry point for every check (ADR 0008). CI runs the same targets (ADR 0006).
.PHONY: setup check format format-check lint types arch deadcode plugin test test-unit test-integration

# Run once after cloning.
setup:
	uv sync
	uv run pre-commit install

check: format-check lint types arch deadcode plugin test-unit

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

# Plugin and marketplace manifests (ADR 0008). Needs the Claude Code CLI on PATH.
plugin:
	claude plugin validate .

test-unit:
	uv run pytest -m "not integration" --cov --cov-report=term-missing

# Exit code 5 means no tests were collected, which is fine until the first adapter exists.
test-integration:
	uv run pytest -m integration || [ $$? -eq 5 ]

test: test-unit test-integration
