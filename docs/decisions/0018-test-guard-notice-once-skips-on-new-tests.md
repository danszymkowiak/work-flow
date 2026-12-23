# 0018. The test guard shows each notice once, and skips on new tests are no findings

- **Status:** Superseded by [0019](0019-test-guard-judges-test-named-files-that-hold-tests.md)
- **Date:** 2026-12-13
- **Source:** TASK-51; personal-finances test-bed feedback and this repo's own stop checks, 2026-12-13

## Context
Under [ADR 0017](0017-test-guard-review-fixes.md) (and [ADR 0014](0014-test-guard-git-diff-at-stop-and-push.md) before it), once a finding had blocked a stop, it and the flags went to the user as a `systemMessage` at every later stop until the push, even after the user had approved the change. A skip decorator on a test function added in the same change was reported as a skip added to an existing test.

## Decision
Everything in ADR 0017 holds, with these changes:
- **The notice is shown once per set of findings and flags.** A hash of the set is kept with the reported findings in `.git/work-flow/reported`; a stop whose set was already shown says nothing, and a different set (a new flag, a smaller set) shows the notice again. Findings still block once each, so the order is: block, one notice, silence.
- **A skip on a newly added test definition is no finding.** A test definition is `def test*`, or `class Test*` whose methods are all `test*`, added whole (decorators, header and body) in one hunk. Limits:
  - never in `conftest.py`, and never in new fixtures, setup functions or other non-test definitions, since those skip existing tests;
  - a skip is still a finding when any name the new definition defines (the test, or a method in it) was removed in the same diff or earlier on the branch: a test moved, renamed into a new class or re-added with a skip is not new;
  - hunks are split at any context line, and diffs use `--inter-hunk-context=0`, so a user's `diff.interHunkContext` cannot join a skip on an existing test to a new one.

## Alternatives considered
- **No notice after a blocked stop at all:** the user would see the findings only at push; ADR 0014 promised a notice at stop.
- **A reviewed marker per commit, like the review gate's:** it ties the acknowledgement to commits, not to what is shown, so an uncommitted change would bring nothing back.
- **Exempt skips on any new definition:** a new autouse fixture or `setup_module` calling `pytest.skip` would silently skip existing tests.

## Consequences
- Notice keys never expire, like finding keys: a set shown once on a branch stays silent if it comes back. The file only grows; accepted as small.
- A legitimately new test that reuses the name of a removed one, with a skip, still costs one block.
