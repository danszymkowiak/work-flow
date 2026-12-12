# Vision

## Problem
Agentic coding sessions drift in predictable ways: tests get edited to pass, checks are skipped
before a session ends, exceptions are swallowed, tasks start without runnable acceptance
criteria, and expensive design choices are made without anyone attacking them. Each repo
re-invents its own guardrails against this, or has none.

work-flow is `work-flow`, a Claude Code plugin that packages one set of shared guardrails: hooks,
review agents, skills and repo templates. They then apply the same way in every repo.

## Users
- A developer using Claude Code on personal and work repos, where the work machine may forbid
  plugin installs. The kit therefore installs three ways: from a marketplace, as a plugin
  folder, or as a plain copy into a repo's `.claude/` (`sync`).
- The repos it is applied to. They get templates (`CLAUDE.md`, rules, check scripts, semgrep
  rules, pre-commit and CI snippets) that they adopt and then own.

## Non-goals
- **Anything firm-specific.** No firm, desk, table or column names, no thresholds tuned on
  real data, no decision records or knowledge copied from work systems. Those live only in the
  work repos. A pre-commit hook checks staged files against a denylist kept outside this repo
  (`~/.work-flow-denylist`).
- **A security boundary.** The hooks are guardrails: when git or a base branch is missing they
  allow the action with a warning, not block it.
- **Runtime dependencies on the work machine.** The hooks and `sync` use the standard library
  only.
