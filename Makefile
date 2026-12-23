# Single entry point for every check (ADR 0026). CI runs the same targets (ADR 0011).
.PHONY: setup vendor vendor-check skills check format format-check lint types type-guard arch deadcode semgrep plugin templates test test-unit test-affected test-integration

# Run once after cloning.
setup:
	uv sync
	uv run pre-commit install

check: format-check lint types type-guard arch deadcode semgrep vendor-check plugin templates skills test-unit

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
# the owner's reason in .work-flow/type-reasons.
BASE ?= origin/main

type-guard:
	uv run work-flow type-guard --base $(BASE)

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
	uv run python -m unittest discover -q -s plugins/work-flow/skills/setup-typing -p 'test_*.py'

# The plugin's own code follows the rules it ships to code repositories, through the templates'
# sandbox-safe wrapper with the flags that keep semgrep off the network.
SETUP_TEMPLATES := plugins/work-flow/skills/setup/templates

semgrep:
	$(SETUP_TEMPLATES)/scripts/semgrep.sh --quiet --error --metrics=off --disable-version-check --config $(SETUP_TEMPLATES)/semgrep/work-flow.yml --config $(SETUP_TEMPLATES)/semgrep/python-standards.yml src

# Templates copied into code repositories: semgrep rules against their fixtures, through the
# templates' sandbox-safe wrapper.
templates:
	plugins/work-flow/skills/setup/templates/scripts/semgrep.sh test plugins/work-flow/skills/setup/templates/semgrep

# Plugin and marketplace manifests (ADR 0026). Needs the Claude Code CLI on PATH. The variable stops
# the CLI's usage stats and other optional requests: the check reads only local files.
plugin:
	CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1 claude plugin validate .

# The unit tests affected by what changed since testmon last ran them (the pre-commit hook). Without
# --testmon-forceselect, -m turns testmon's selection off. testmon's tracing slows the tests, so the
# 3 second limit is raised here; test-unit (the pre-push hook) enforces it; CI is exempt.
test-affected:
	uv run pytest -m "not integration" --testmon --testmon-forceselect -o unit_test_limit=60

test-unit:
	uv run pytest -m "not integration" --cov --cov-report=term-missing

# Exit code 5 means no tests were collected, which is fine until the first adapter exists. These tests
# mostly wait for child processes, so workers help here: 17 s with -n 4 against 24 s without.
test-integration:
	uv run pytest -m integration -n 4 || [ $$? -eq 5 ]

test: test-unit test-integration
