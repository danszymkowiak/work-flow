# Implementation plan: agentic coding quality kit

> **Deprecated (2026-12-12).** The Backlog tasks (`backlog task list`) replace this plan and
> are more accurate: decisions made since (ADRs in `docs/decisions/`, inbox answers) changed
> its layout, Python version, packaging and several skills. Kept for history only; do not
> work from it.

A Claude Code plugin with the shared hooks, agents, skills and repo templates from the
agentic coding plan. It must work three ways, because the work machine may not allow
plugin installs:

1. **Marketplace install**: `claude plugin marketplace add <repo URL>`, then `claude plugin install qkit@qkit`
2. **Plugin folder**: clone `plugins/qkit/` into `~/.claude/skills/` or a repo's `.claude/skills/`
3. **Plain copy**: `tools/sync.py` copies skills, agents and hooks into a repo's `.claude/`

## Boundary rules (apply to every task)

- This repo holds **generic** material only. No firm name, desk names, table or column
  names, thresholds tuned on real data, decision records, desk-kb content or anything
  copied from work systems.
- Desk-specific rules, decisions and knowledge are written only inside the work
  Bitbucket repos.
- A local pre-commit hook greps staged files for terms in a denylist file kept
  **outside** this repo (`~/.qkit-denylist`, one term per line) and blocks the commit on a match.
- Before the first use at work, get an explicit OK from infosec or compliance on
  pulling this repo onto the work machine.

## Repo layout

```
.
├── .claude-plugin/marketplace.json
├── plugins/qkit/
│   ├── .claude-plugin/plugin.json
│   ├── hooks/hooks.json
│   ├── scripts/
│   │   ├── test_guard.py
│   │   └── stop_check.sh
│   ├── agents/
│   │   ├── reviewer.md
│   │   └── redteam.md
│   └── skills/
│       ├── write-task/SKILL.md
│       ├── design-options/SKILL.md
│       ├── groom/SKILL.md
│       ├── simplify/SKILL.md
│       └── superpowers-*/          (vendored, see Phase 6)
├── templates/                      (copied into code repos, not loaded by Claude)
│   ├── CLAUDE.md
│   ├── rules/pipelines.md
│   ├── rules/tests.md
│   ├── scripts/check.sh
│   ├── scripts/backlog_lint.py
│   ├── semgrep/qkit.yml (+ test fixtures)
│   ├── pre-commit-config.yaml
│   ├── importlinter.toml
│   ├── backlog-config-snippet.yml
│   ├── bitbucket-pipelines-snippet.yml
│   └── settings.json
├── tools/sync.py
├── tests/
└── README.md
```

Plugin name `qkit`, so skills run as `/qkit:groom` etc. in plugin modes, and as `/groom` in
plain-copy mode.

## Conventions for every task

- Python 3.11+, stdlib only for hooks and `sync.py` (they must run on a locked-down machine).
- Every task ends with its acceptance criteria passing and `claude plugin validate .` green.
- Hook scripts read the hook JSON from stdin, exit 0 to allow, exit 2 with a short reason on
  stderr to block. Verify the input and output format against the current hooks docs before
  writing each hook.
- No `version` in `plugin.json` until Phase 7; installs track commits during development.

---

## Phase 1: Skeleton and install modes

### T1. Plugin skeleton
- `marketplace.json` (name `qkit`, owner, one entry with source `./plugins/qkit`) and `plugin.json` (name `qkit`).
- A temporary `skills/hello/SKILL.md` smoke test.

**Acceptance criteria**
- `claude plugin validate .` passes
- `claude plugin marketplace add ./` then `claude plugin install qkit@qkit` succeeds
- `/qkit:hello` runs in a new session; `claude plugin details qkit` lists the skill

### T2. Plain-copy sync tool
`tools/sync.py --target <repo> [--dry-run]`:
- Copies `skills/*` and `agents/*` into `<repo>/.claude/skills/` and `<repo>/.claude/agents/`
- Merges `hooks/hooks.json` into `<repo>/.claude/settings.json` without touching other keys;
  rewrites `${CLAUDE_PLUGIN_ROOT}` to a path under `<repo>/.claude/qkit/` and copies `scripts/` there
- Idempotent; prints what changed; never deletes files it didn't create
  (track them in `.claude/qkit/manifest.json`)

**Acceptance criteria**
- `pytest tests/test_sync.py` covers: fresh repo, existing settings.json with other keys
  preserved, second run produces no changes, `--dry-run` writes nothing
- After syncing into a scratch repo, `/groom` and the reviewer agent are available there

### T3. Work-machine probe
README section "Probe" with a 5-minute check to run at work before anything else:
- `/status`: note setting sources and whether managed settings are present
- Try each install mode with only the `hello` skill and one no-op hook that logs to a file
- Record which modes load. If none do, stop: the kit needs admin approval

**Acceptance criteria**
- README lists the exact commands and the expected output for each mode

## Phase 2: Hooks

### T4. Test guard (`PreToolUse`, matcher `Edit|Write|MultiEdit`)
- Applies to paths under `tests/` or named `test_*.py` / `*_test.py`
- Allows creating new test files and adding to them
- Blocks editing or deleting content of a test file that exists on the base branch
  (`QKIT_BASE_BRANCH`, default `origin/main`; check with `git cat-file -e <base>:<path>`)
- Override: file `.qkit/allow-test-edits` in the repo root (gitignored) lets edits through;
  the block message says how to create it
- If git or the base branch is unavailable: allow, with a warning on stderr (this is a guardrail, not a security boundary)

**Acceptance criteria**
- `pytest tests/test_test_guard.py` covers: new test file allowed; edit of a test existing on
  base blocked with exit 2; override file allows; non-test file allowed; no git repo allows with warning

### T5. Check on stop (`Stop`)
- If `$CLAUDE_PROJECT_DIR/scripts/check.sh` exists, run `check.sh --fast` with a timeout
  (`QKIT_STOP_TIMEOUT`, default 120 s)
- On failure, exit 2 and print the last 60 lines of output to stderr
- No script, or a timeout: exit 0 with a note on stderr

**Acceptance criteria**
- `pytest tests/test_stop_check.py` with fixture repos: passing, failing, missing, timeout

## Phase 3: Agents

### T6. `agents/reviewer.md`
- Frontmatter: `tools: Read, Grep, Glob`, model inherit
- Input: a diff or file list plus the task's acceptance criteria (and spec or decision if any)
- Checks: swallowed or broad exceptions, silent defaults and fallbacks, unexplained NaN
  handling, duplicated helpers (search for existing ones), mocks of the unit under test,
  tests that assert little, needless abstraction, unrequested scope, acceptance criteria not covered
- Output: at most 10 findings, each `severity | file:line | problem | suggested fix`; no style comments

**Acceptance criteria**
- `tests/fixtures/review/` holds a small diff with 5 planted issues; a manual run finds at
  least 4 and reports no style nits (record the result in `tests/fixtures/review/RESULTS.md`)

### T7. `agents/redteam.md`
- Frontmatter: `tools: Read, Grep, Glob`
- The caller passes: the Proposed decision record, relevant file list, and one lens
  (`data-integrity`, `operations`, or `reversibility`)
- Attacks every option, not only the recommended one
- Output per option: up to 3 findings, `severity | evidence (file:line) | failure scenario`

**Acceptance criteria**
- A manual run on a sample decision returns findings for every option, in the format above

## Phase 4: Skills

### T8. `skills/write-task/SKILL.md`
- Creates a backlog.md task with `backlog task create`, using `--ac` for each criterion
- Refuses criteria that can't be run (no test name, command or check) and asks for them
- Records dependencies; if the work looks bigger than one session, proposes a split instead
- Model-invocable

### T9. `skills/design-options/SKILL.md`
Start from the draft already written, plus a red-team escalation step between drafting and
stopping:
- If a wrong choice would be expensive to reverse, record the current ranking first, then
  run three `redteam` agents in parallel (one per lens), passing the record and file list
- Append a "Red team" section: findings per option, and what changed in the ranking and why
- The agent's output is the Recommendation; the Decision line stays blank for the user

### T10. `skills/groom/SKILL.md`
Start from the draft already written, plus:
- A memory pass, enabled only if `QKIT_MEMORY_CMD` is set. That command must print JSON
  entries with `id`, `text`, `source`, `created`, `last_used`, `hits`. The report adds rows to
  promote (hits at or above `QKIT_PROMOTE_HITS`, default 3), expire (unused for 90 days) or
  re-check (older than 30 days), each with a proposed destination
- Proposes `/simplify` for modules whose complexity grew since the last report (via `xenon` or `wily` output if available)

### T11. `skills/simplify/SKILL.md`
- Manual only (`disable-model-invocation: true`); argument is a module path
- Behaviour-preserving: run the full check before and after; no public interface changes
  unless the user approves
- Report lines removed, functions merged, and anything left alone with a reason

**Acceptance criteria for T8–T11**
- `claude plugin validate .` passes
- Each skill run once on `examples/sample_repo` (a tiny repo with backlog.md initialised);
  record the transcript summary in `examples/RESULTS.md`
- groom in propose mode changes no task files (`git status` clean apart from the report)

## Phase 5: Repo templates

### T12. Templates
- `CLAUDE.md`: the ~10-line template (commands, reference modules, tracker-of-record line, legacy gotcha)
- `rules/pipelines.md` (paths for pipeline code): pandera at DataFrame boundaries, pydantic `extra="forbid"`, no silent NaN
- `rules/tests.md` (paths `tests/**`): invariants as Hypothesis properties, data from pandera strategies
- `scripts/check.sh` with `--fast` (ruff, type check, affected tests) and full (everything, including import-linter, semgrep, vulture, deptry, xenon)
- `pre-commit-config.yaml`: ruff (`BLE`, `S110`, `S112`, `TRY`, `C90`, `PLR`, `ERA`, `SIM`, `RET`), mypy `--strict`, import-linter, semgrep, vulture with whitelist, deptry
- `semgrep/qkit.yml`: silent `fillna(`, `except Exception: return None` / `pass`, `.get(key, default)` on config objects, patching the module under test. Every rule's `message` explains why
- `bitbucket-pipelines-snippet.yml`: diff-cover with branch coverage, cosmic-ray on changed modules, PR size warning (~400 lines), "dependency or import-contract change requires a decision reference" check
- `scripts/backlog_lint.py`: fail if a task is In Progress without acceptance criteria
- `backlog-config-snippet.yml`: `definition_of_done` items
- `settings.json`: `"autoMemoryEnabled": false`, plugin enablement example

**Acceptance criteria**
- `semgrep --test templates/semgrep` passes (positive and negative fixture per rule)
- `examples/sample_repo` with the templates applied: `scripts/check.sh` passes, and fails
  on a planted violation for each semgrep rule
- `pytest tests/test_backlog_lint.py` passes
- The denylist pre-commit hook passes on the whole repo

## Phase 6: superpowers fork

### T13. Vendor four skills
- Confirm the upstream licence permits this; keep its LICENSE and add a NOTICE with the upstream commit SHA
- Copy brainstorming, writing-plans, test-driven-development and executing-plans into `skills/`
- Add `disable-model-invocation: true` to each
- writing-plans: plan header must carry the backlog task ID and decision ID; last step runs the task's acceptance criteria

**Acceptance criteria**
- `claude plugin validate .` passes
- NOTICE records the upstream SHA; a test asserts each vendored skill has `disable-model-invocation: true`

## Phase 7: Release and rollout (human steps)

- Set `version: 1.0.0` in `plugin.json`; bump on every release from here on
- Run the T3 probe at work; choose the install mode that loads
- Record a baseline (tokens per finished task with `/usage`, revert rate) before enabling anything
- Enable in this order, one per week: hooks and check.sh; reviewer; write-task, design-options and groom; superpowers skills; red team; remaining checks
- After two weeks, compare against the baseline and remove what doesn't pay

## Open questions

- Which install mode works on the work machine (T3)?
- backlog.md's exact command for creating a decision (`backlog decision --help`)
- Interface of the SQLite memory store, to implement `QKIT_MEMORY_CMD`
- Thresholds: 6 weeks stale, 10 days stuck, about 6 criteria per task, about 15 plan steps, 3 hits to promote
