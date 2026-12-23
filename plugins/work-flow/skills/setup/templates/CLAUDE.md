# __PROJECT__

__DESCRIPTION__. See `README.md` for layout and `docs/` for vision, roadmap and decisions.

## Project management: Backlog.md is the standard
- All planned work is tracked in Backlog.md (`backlog/`), managed only through Backlog's MCP tools (server `backlog` in `.mcp.json`) or its CLI. Do not track work in ad hoc TODO lists, issues or docs.
- Roadmap phases in `docs/roadmap.md` map to Backlog milestones; the work within a phase is Backlog tasks, sequenced with `--dep`.
- When a task settles an entry in `docs/open-questions.md`, record the outcome (as an ADR if it is a decision) and update or remove the question.
- The adoption is recorded in [ADR 0003](docs/decisions/0003-backlog-md-for-project-management.md).

## Decisions (ADRs)
- Write an ADR only when closing the task that settled the decision, if at all. Never while planning or partway through: until then, keep the leaning in the task's notes.
- ADRs live in `docs/decisions/` as plain Markdown; follow `docs/decisions/README.md`. Do not use `backlog decision` for them.
- ADRs are **always superseded, never rewritten**. To change a decision, add a new ADR, set the old one's status to `Superseded by NNNN`, and update the index. Only typos and broken links are fixed in place.

## Code
- Layers and their rules: [ADR 0004](docs/decisions/0004-layered-architecture.md). Tooling and tests: [ADR 0005](docs/decisions/0005-python-tooling-and-testing.md).
- Test first for `domain` and `workflows`. Run `make check` before claiming work is done; `scripts/check.sh --fast` while working (the work-flow stop hook runs it too).
- `.claude/rules/` holds rules for pipeline code and tests; they load when you touch matching files.
- Never swallow exceptions, fill or drop NaN without a stated reason, or edit an existing test to make it pass.

## Commits
- Sign off every commit (`git commit -s`), per `CONTRIBUTING.md`.
- A commit critic (agent hook in `.claude/settings.json`, instructions in `.claude/commit-critic.md`) reviews every `git commit` against the ADRs and docs and blocks on verified inconsistencies. Fix what it reports rather than working around it; if a finding is wrong, fix the instructions.

## Sandbox
Claude Code's sandbox keeps `.git/hooks`, `.mcp.json` and `.claude/settings.json` (perhaps `.claude/settings.local.json` too) read-only and most of `$HOME` unwritable. Run these with the sandbox off:
- `make setup` (its `uv run pre-commit install` writes `.git/hooks`).
- `uv run pre-commit autoupdate`, and the first `git commit` or `pre-commit run` after `make setup` or a change to `.pre-commit-config.yaml`: pre-commit installs the hook environments in `~/.cache/pre-commit`. Later commits run in the sandbox.
- Edits to `.mcp.json` and `.claude/settings.json`.
- Any `uv` command, `make check` included, if it fails with "Read-only file system" under `~/.cache/uv`: uv takes a lock there. Allow writes to that folder in the sandbox settings, or run it with the sandbox off.

`make check`, `scripts/check.sh` and semgrep (`scripts/semgrep.sh` keeps its state in a temp folder) need nothing else.
