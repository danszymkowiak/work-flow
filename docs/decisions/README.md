# Architecture Decision Records

This folder holds one short document per significant decision, following the Architecture Decision Record (ADR) format. An ADR records what was decided and why, so the reasoning survives when the decision is revisited. Open questions that are not yet decisions live in [`../open-questions.md`](../open-questions.md).

## Conventions

- **One decision per file**, named `NNNN-kebab-case-title.md`. Numbers are sequential, zero-padded and never reused.
- **Sections:** Status, Date, Source, Context, Decision, Alternatives considered, Consequences.
- **When:** an ADR is written only when the task that settled the decision is closed, and only if the decision is significant. Never during planning or partway through a task.
- **Statuses:** `Accepted`, `Deprecated`, `Superseded by NNNN`.
- **Immutability:** once accepted, an ADR is not rewritten. To change a decision, add a new ADR that supersedes it, and update the old one's status line and this index. Typos and broken links may be fixed in place.
- **Links:** relate ADRs with relative Markdown links, and cite the source (a chat, issue or document) in the Source line.
- Keep each ADR short. Details belong in the docs the ADR points to.

To add one, copy the section headings from any existing ADR, take the next number, and add a row to the index below.

## Index

| # | Decision | Status |
|---|----------|--------|
| [0001](0001-record-decisions-as-adrs.md) | Record decisions as ADRs in plain Markdown | Accepted |
| [0002](0002-licensing-and-dco.md) | Apache-2.0 code, CC-BY-4.0 docs, DCO sign-off | Accepted |
| [0003](0003-backlog-md-for-project-management.md) | Backlog.md for project management | Accepted |
| [0004](0004-layered-architecture.md) | Layered architecture: functional core, ports and adapters | Superseded by 0016 |
| [0005](0005-python-tooling-and-testing.md) | Python tooling and test-driven development | Superseded by 0008 |
| [0006](0006-continuous-integration.md) | Continuous integration on GitHub Actions | Superseded by 0011 |
| [0007](0007-commit-critic.md) | A commit critic reviews Claude's commits against the spec | Accepted |
| [0008](0008-python-tooling-and-plugin-validation.md) | Python tooling, test-driven development and plugin validation | Superseded by 0010 |
| [0009](0009-runtime-packaging-vendored-copy.md) | The plugin runs a vendored copy of the package | Superseded by 0012 |
| [0010](0010-python-tooling-runtime-floor.md) | Python tooling with a 3.13 runtime floor | Superseded by 0024 |
| [0011](0011-continuous-integration-runtime-job.md) | Continuous integration with a runtime job | Accepted |
| [0012](0012-runtime-packaging-and-hook-launcher.md) | The plugin runs a vendored copy of the package, launched from hooks | Accepted |
| [0013](0013-work-flow-name-everywhere.md) | One name: work-flow | Accepted |
| [0014](0014-test-guard-git-diff-at-stop-and-push.md) | The test guard reads git diffs at stop and push, not edits | Superseded by 0017 |
| [0015](0015-setup-skill-single-template-source.md) | The setup skill is the single template source | Accepted |
| [0016](0016-layer-names-workflows-io-wiring.md) | Layer names: domain, workflows, io, entrypoints, wiring | Accepted |
| [0017](0017-test-guard-review-fixes.md) | The test guard judges every stop, and reads diffs the same way everywhere | Superseded by 0018 |
| [0018](0018-test-guard-notice-once-skips-on-new-tests.md) | The test guard shows each notice once, and skips on new tests are no findings | Superseded by 0019 |
| [0019](0019-test-guard-judges-test-named-files-that-hold-tests.md) | The test guard judges a test-named file only when it holds tests, and flags `collect_ignore` only in test config | Superseded by 0020 |
| [0020](0020-test-guard-exempts-comments-docstrings-and-caller-keeping-signatures.md) | The test guard reads one line of context and exempts comments, docstrings and caller-keeping signatures | Superseded by 0021 |
| [0021](0021-test-guard-reasons-file.md) | A reason in `.work-flow/test-reasons` lets a justified test change pass the stop check | Superseded by 0023 |
| [0022](0022-session-start-warns-on-a-stale-vendored-runtime.md) | A SessionStart hook warns when a project's vendored runtime differs from the plugin's | Accepted |
| [0023](0023-test-guard-reasons-fail-closed.md) | The test guard ignores every reason when it cannot read the reasons file at a commit | Superseded by 0027 |
| [0024](0024-python-tooling-tests-in-git-hooks.md) | Python tooling, with the tests run from git hooks | Superseded by 0025 |
| [0025](0025-python-tooling-affected-tests-on-every-commit.md) | Python tooling, with the affected tests run on every commit | Superseded by 0026 |
| [0026](0026-python-tooling-checked-typing-standards.md) | Python tooling, with the typing standards enforced by checks | Accepted |
| [0027](0027-stop-check-skipped-during-a-hand-off.md) | The stop check and its guards skip a stop while a subagent has the work | Accepted |
