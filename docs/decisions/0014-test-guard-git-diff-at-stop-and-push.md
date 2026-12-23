# 0014. The test guard reads git diffs at stop and push, not edits

- **Status:** Superseded by [0017](0017-test-guard-review-fixes.md)
- **Date:** 2026-12-13
- **Source:** TASK-38 (brainteam result, 2026-12-12)

## Context
The first test guard (TASK-8) was a `PreToolUse` hook on `Edit|Write|MultiEdit` that simulated each edit and blocked any change to a test file on the base branch unless an override file existed. It kept needing fixes for undocumented Edit-tool behaviour (quote matching), missed edits made through Bash and tests committed earlier on the branch, gave a misleading message when `old_string` did not match, and its override file could be created by the agent itself.

## Decision
- **Judge what git says changed, not tool calls.** The guard reads `git log -p -w -U0` of the unpushed commits (range `@{upstream}..HEAD`, else `<base>..HEAD` with `WORK_FLOW_BASE_BRANCH`, default `origin/main`) one commit at a time, then `git diff -w -U0 HEAD`, limited to test files (`tests/`, `test_*.py`, `*_test.py`, `conftest.py`) and test configuration.
- **Findings:** a removed test line other than blank and import lines, an added skip or xfail, a deleted test file. A later change that adds the same line back to the same file clears the finding. Adding tests is never a finding.
- **Flags:** changed lines in `pyproject.toml`, `pytest.ini`, `setup.cfg`, `tox.ini`, `scripts/check.sh` and `collect_ignore` lines that can deselect or skip tests. They are shown, never blocking.
- **At stop** (the existing `stop-check` hook, after `check.sh --fast` passes) a finding not yet reported blocks once, asking the agent to restore the lines or tell the user why. Reported findings are kept as hashes in `.git/work-flow/reported`; after that they, and the flags, go to the user as a `systemMessage`. A stop right after a blocked stop (`stop_hook_active`) is not blocked.
- **At push** a `PreToolUse` hook on `Bash|PowerShell` looks for `git push` in the command and, if there are findings or flags, answers `permissionDecision: "ask"` with them. The user's approval of that push is the permit; there is no override file.
- **Failures allow, with a warning:** no git, no commit, or no upstream and no base (then only the working tree is checked).
- **git and taskkill are started by full path** on Windows (git from a PATH walk that skips relative entries, taskkill from System32), never by bare name from the checked repository.
- **Mutation testing (TASK-31) is the backstop** for weakening the diff cannot see; the guard exists mainly for an expected value changed to match the code, which mutation cannot catch.

## Alternatives considered
- **Keep the edit-time guard and patch it:** every fix chased undocumented tool behaviour, and Bash edits and committed tests stayed invisible.
- **Block the push outright:** the agent cannot be given a permit it could also grant itself; asking the user scopes the permit to one push.
- **Compare only base and final file contents:** a test committed on the branch and weakened later would look like a new test.

## Consequences
- No edit pays any cost; each stop and push adds one `git log` and one `git diff`.
- A legitimate refactor of an existing test line costs one stop block and one approval at push.
- Reordering lines within a commit is not a finding; moving a test to another file is.
- The `.work-flow/allow-test-edits` override named in [ADR 0013](0013-work-flow-name-everywhere.md) no longer exists.
- The guard code is about 225 lines without docstrings, above the planned 150, mostly for clearing restored lines and reading quoted paths.
