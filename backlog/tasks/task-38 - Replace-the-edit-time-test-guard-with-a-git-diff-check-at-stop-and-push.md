---
id: TASK-38
title: Replace the edit-time test guard with a git diff check at stop and push
status: Done
assignee: []
created_date: '2026-12-12 19:34'
updated_date: '2026-12-13 06:14'
labels:
  - feature
dependencies: []
priority: high
ordinal: 38000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Brainteam result (2026-12-12): the edit-time guard (PreToolUse on Edit|Write|MultiEdit simulating each edit) kept needing fixes for undocumented Edit-tool behaviour, missed Bash edits and tests committed on the branch, and its override file could be created by the agent. Replace it: judge what git says changed in test files, at stop (existing stop-check hook) and at push (new PreToolUse hook on Bash that answers permissionDecision "ask" with the findings, so the user's approval of that push is the permit). Mutation runs (TASK-31) are the backstop for deletions and skips; the guard exists mainly for a changed expected value, which mutation cannot see. Known open finding on the current guard, left for this task because the code goes away: a block caused by an old_string that is not in the file exactly tells the agent the edit 'changes or removes existing lines', which is misleading. Record the decision as an ADR at close.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Removing an existing test line (changed expected value, deleted assert or test, changed parametrize case), adding a skip/xfail, or deleting a test file is found whether made by Edit, Write or Bash, including for a test committed earlier on the branch
- [x] #2 Inserting a new test function into an existing test file produces no finding
- [x] #3 Stop blocks once per new finding and then only flags; a push with findings asks the user, listing them
- [x] #4 Config changes that deselect or skip tests (addopts, deselect, -k, fail_under, collect_ignore, scripts/check.sh) are listed but never block
- [x] #5 No git, base or upstream gives allow with a warning; works on Windows with paths from git only
- [x] #6 The Edit|Write|MultiEdit hook, edit simulation, path normalisation and override file are removed; guard code is about 150 lines
- [x] #7 Today the git adapter and _kill_tree start git and taskkill by bare name, which on Windows can run a git.exe or taskkill.exe from the checked repository (review finding, 2026-12-12). After this task they are started by full path: git via adapters/process.find_on_path, taskkill from the Windows System32 folder
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 make check passes
- [x] #2 claude plugin validate . passes (once the plugin manifests exist)
- [x] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
## How it works
- **Range (fixes 13, 14, 21).** Unpushed commits plus the working tree: `git log -p -w -U0 <range>` and `git diff -w -U0 HEAD`, limited to test pathspecs (`tests/`, `test_*.py`, `*_test.py`, `conftest.py`). The range is `@{upstream}..HEAD` when the branch has an upstream, else `<base>..HEAD` when a base branch exists, else the working tree only with a warning. Because every commit is read on its own, a test committed earlier on the branch and weakened later shows as a removed line (probed). Once pushed, commits leave the range.
- **Findings (pure domain function on diff text).** In a test file: any removed line other than blank and `import`/`from` lines (a changed expected value, a deleted assert, a deleted test, a changed parametrize case); any added `pytest.mark.skip|skipif|xfail`, `pytest.skip(`, `pytest.xfail(`, `unittest.skip`; a deleted test file. Inserting a new test function gives only added lines, so it is never a finding (probed).
- **Config flags (fix 15).** Changed lines in `pyproject.toml`, `pytest.ini`, `setup.cfg`, `tox.ini` and `scripts/check.sh` that match `addopts`, `deselect`, `-k`, `fail_under`, `collect_ignore` or `skip` are flags: reported, never blocking.
- **Stop (existing `stop-check` hook) (fix 22).** After `check.sh --fast`, findings not yet reported block the stop once, with the hunks and "restore these lines, or stop and tell the user which test you changed and why". Reported findings are recorded as hashes in `.git/work-flow/reported`. Repeats and flags go to the user as a `systemMessage`. If `stop_hook_active` is set, the stop is allowed.
- **Push (new `PreToolUse` command hook on Bash) (fixes 18, 20).** It matches every Bash call and searches the command text for `git push`. If there are findings or flags, it answers `permissionDecision: "ask"` with them as the reason. The user sees them in Claude Code's permission prompt and approves or refuses that push. This is the permit: one action, scoped to that push's findings, gone once the commits are pushed, and the agent cannot answer it. With no findings it says nothing and normal permissions apply.
- **Failures.** No git, no base and no upstream, or a git error: allow, with a warning (H3).
- **Backstop.** Mutation runs (TASK-31) catch the deletions, skips and loosened comparisons that slip past. The guard exists mainly for what mutation cannot see: an expected value changed to match the code.

## Cost
About 150 lines: diff parsing and findings (~70), the stop and push use cases (~45), git range and reported-hashes adapters (~35). Roughly 250 lines of the current guard are deleted, along with its tests. Per stop and per push it adds one `git log` and one `git diff` (milliseconds), and no edit pays anything. The known friction: a legitimate refactor that changes an existing test line costs one stop block (the agent explains it) and one approval at push.
<!-- SECTION:PLAN:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
The edit-time guard is gone (Edit|Write|MultiEdit hook, edit simulation, path normalisation, override file, guard_edit use case and their tests). New: domain/test_guard.py reviews git log -p (unpushed commits, oldest first, NUL-split) and git diff HEAD for test paths and test config: removed non-blank, non-import test lines, added skip/xfail and deleted test files are findings; a later re-add of the same line in the same file clears one (restores and moves); config lines with addopts/deselect/-k/fail_under/collect_ignore/skip are flags. application/guard_tests.py: guard_stop blocks once per new finding (hashes in .git/work-flow/reported), then sends findings and flags as a systemMessage; stop_hook_active never blocks (per the plan); guard_push returns the reason for permissionDecision ask. adapters/git.py GitHistory: range @{upstream}..HEAD, else <base>..HEAD, else working tree only with a warning; no git or no commit allows with a warning; output read as UTF-8. Hooks: stop-check runs check.sh --fast then the guard; new push-guard on PreToolUse Bash|PowerShell. git is started by full path on Windows (process.find_git, passed in by bootstrap since adapters are independent), taskkill from %SYSTEMROOT%\System32. Size: about 225 code lines without docstrings (~320 with), above the ~150 estimate, mostly for clearing restored lines and quoted paths; noted in ADR 0014. make check (100% unit coverage) and all 73 integration tests pass. ADR 0014 recorded; roadmap, ADR index and .gitignore updated.
<!-- SECTION:FINAL_SUMMARY:END -->
