# work-flow

Claude Code plugin with shared hooks, agents, skills and repo templates for agentic coding quality. See `README.md` for layout and `docs/` for vision, roadmap and decisions.

## Project management: Backlog.md is the standard
- All planned work is tracked in Backlog.md (`backlog/`), managed only through the `backlog` CLI. Do not track work in ad hoc TODO lists, issues or docs.
- Roadmap phases in `docs/roadmap.md` map to Backlog milestones; the work within a phase is Backlog tasks, sequenced with `--dep`.
- When a task settles an entry in `docs/open-questions.md`, record the outcome (as an ADR if it is a decision) and update or remove the question.
- The adoption is recorded in [ADR 0003](docs/decisions/0003-backlog-md-for-project-management.md).

## Decisions (ADRs)
- Write an ADR only when closing the task that settled the decision, if at all. Never while planning or partway through: until then, keep the leaning in the task's notes.
- ADRs live in `docs/decisions/` as plain Markdown; follow `docs/decisions/README.md`. Do not use `backlog decision` for them.
- ADRs are **always superseded, never rewritten**. To change a decision, add a new ADR, set the old one's status to `Superseded by NNNN`, and update the index. Only typos and broken links are fixed in place.

## Code
- Layers and their rules: [ADR 0016](docs/decisions/0016-layer-names-workflows-io-wiring.md). Tooling and tests: [ADR 0025](docs/decisions/0025-python-tooling-affected-tests-on-every-commit.md). Runtime packaging (edit `src/`, then `make vendor`): [ADR 0012](docs/decisions/0012-runtime-packaging-and-hook-launcher.md).
- Test first for `domain` and `workflows`. Run `make check` before claiming work is done.

## Commits
- Sign off every commit (`git commit -s`), per `CONTRIBUTING.md`.
- A commit critic (agent hook in `.claude/settings.json`, instructions in `.claude/commit-critic.md`) reviews every `git commit` against the ADRs and docs and blocks on verified inconsistencies. Fix what it reports rather than working around it; if a finding is wrong, fix the instructions.
