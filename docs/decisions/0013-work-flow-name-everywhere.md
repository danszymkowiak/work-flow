# 0013. One name: work-flow

- **Status:** Accepted
- **Date:** 2026-12-12
- **Source:** TASK-36 (user request)

## Context
The plugin was called `qkit`, a name carried over from the original implementation plan, now deprecated. The project, the repository and the Python package are `work-flow` (`work_flow`), so two names were in use for one thing.

## Decision
- **Everything uses the project name.** The plugin and its marketplace are `work-flow` (`claude plugin install work-flow@work-flow`, skills run as `/work-flow:<skill>`), the probe plugin is `work-flow-probe`, and they live in `plugins/work-flow/` and `plugins/work-flow-probe/`.
- **Identifiers follow:** the hook launcher is `scripts/work-flow` with `scripts/work-flow.py`, environment variables start with `WORK_FLOW_`, the plain-copy install goes to `.claude/work-flow/`, the denylist defaults to `~/.work-flow-denylist`, the test-guard override is `.work-flow/allow-test-edits`, and the semgrep rules are `semgrep/work-flow.yml` with ids starting `work-flow-`.
- **History is not rewritten.** Accepted ADRs up to 0012, Done tasks and the deprecated plan keep the name `qkit`; read it as `work-flow`.

## Alternatives considered
- **Keep `qkit` for the plugin only:** shorter skill prefixes, but a second name for the same project.
- **Rewrite the older ADRs:** breaks the rule that ADRs are superseded, never rewritten ([0001](0001-record-decisions-as-adrs.md)).

## Consequences
- Nothing had been released, so no installed copy needs migrating. A local `~/.qkit-denylist` or `QKIT_*` variable from before the rename is ignored and must be renamed.
- Paths named in ADRs 0009 to 0012 (`plugins/qkit/...`) now live under `plugins/work-flow/`.
