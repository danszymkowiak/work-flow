# Roadmap

Each phase is a Backlog milestone; the work within a phase is Backlog tasks ([ADR 0003](decisions/0003-backlog-md-for-project-management.md)).
The phases come from the original implementation plan, which is now deprecated. The tasks
replace it and build on this repo's layered package ([ADR 0016](decisions/0016-layer-names-workflows-io-wiring.md)).

## Phase 1: Skeleton and install modes
Plugin and marketplace manifests, a `hello` smoke-test skill, the `sync` plain-copy tool and
the work-machine probe. Gate: `claude plugin validate .` passes and all three install modes
are documented.

## Phase 2: Hooks
Check-on-stop (`Stop`) and the test guard (a git diff check at `Stop` and before `git push`),
with their logic in `work_flow`.
Gate: both hooks tested on fixture repos.

## Phase 3: Agents
`reviewer` and `redteam` agents. Gate: the reviewer finds at least 4 of 5 planted issues.

## Phase 4: Skills
`write-task`, `brainteam`, `debrief` and `simplify`. Gate: each skill run once on
`examples/sample_repo`, results recorded.

## Phase 5: Repo templates
Templates copied into code repos: `CLAUDE.md`, rules, `check.sh`, pre-commit, semgrep rules,
CI snippet, backlog lint. Gate: the sample repo passes with the templates applied and fails on
each planted violation.

## Phase 6: superpowers fork
Vendor four upstream skills under their licence, made manual-only. Gate: NOTICE records the
upstream commit; a test asserts the frontmatter.

## Phase 7: Release and rollout
Human steps: version 1.0.0, run the probe at work, record a baseline, enable one part per
week, and remove what doesn't pay after two weeks.
