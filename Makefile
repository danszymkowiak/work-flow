# Single entry point for every check (ADR 0010). CI runs the same targets (ADR 0011).
.PHONY: setup vendor vendor-check skills check format format-check lint types arch deadcode plugin templates test test-unit test-integration

# Run once after cloning.
setup:
	uv sync
	uv run pre-commit install

check: format-check lint types arch deadcode vendor-check plugin templates skills test-unit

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

# The plugin runs a copy of src/work_flow from plugins/work-flow/lib (nothing installed on the
# target machine). `make vendor` refreshes it; vendor-check fails when it has drifted.
VENDORED := plugins/work-flow/lib/work_flow

vendor:
	rm -rf $(VENDORED)
	mkdir -p $(dir $(VENDORED))
	cp -r src/work_flow $(VENDORED)
	find $(VENDORED) -name __pycache__ -type d -prune -exec rm -rf {} +

vendor-check:
	@diff -r -x __pycache__ src/work_flow $(VENDORED) \
		|| (echo "$(VENDORED) differs from src/work_flow: run make vendor" >&2; exit 1)

# Scripts that ship inside skills keep their own unittest suites next to them.
skills:
	uv run python -m unittest discover -q -s plugins/work-flow/skills/brainteam -p 'test_*.py'
	uv run python -m unittest discover -q -s plugins/work-flow/skills/mutants -p 'test_*.py'
	uv run python -m unittest discover -q -s plugins/work-flow/skills/setup -p 'test_*.py'

# Templates copied into code repositories: semgrep rules against their fixtures, through the
# templates' sandbox-safe wrapper.
templates:
	plugins/work-flow/skills/setup/templates/scripts/semgrep.sh test plugins/work-flow/skills/setup/templates/semgrep

# Plugin and marketplace manifests (ADR 0010). Needs the Claude Code CLI on PATH.
plugin:
	claude plugin validate .

test-unit:
	uv run pytest -m "not integration" --cov --cov-report=term-missing

# Exit code 5 means no tests were collected, which is fine until the first adapter exists.
test-integration:
	uv run pytest -m integration || [ $$? -eq 5 ]

test: test-unit test-integration
