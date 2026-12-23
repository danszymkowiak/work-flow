# 0017. The test guard judges every stop, and reads diffs the same way everywhere

- **Status:** Superseded by [0018](0018-test-guard-notice-once-skips-on-new-tests.md)
- **Date:** 2026-12-13
- **Source:** independent review of the TASK-38 guard before the first push of it

## Context
[ADR 0014](0014-test-guard-git-diff-at-stop-and-push.md) moved the test guard to git diffs at stop and push. A review found ways around it: a stop right after a blocked stop (`stop_hook_active`) never blocked, yet recorded its findings as reported, so a test weakened while fixing a failed check was never blocked; a session that had `cd`'d into a subfolder, or a user with `diff.noprefix` or `diff.relative` set, saw no changes; a deleted test file recreated as a stub cancelled its own deletion; and removing a skip added earlier on the branch was itself reported.

## Decision
Everything in ADR 0014 holds, with these changes:
- **Every stop is judged.** `stop_hook_active` is ignored: each finding blocks at most once, which already rules out a loop.
- **git output is fixed:** pathspecs are relative to the repository root (`:(top,…)`), and diffs use `--src-prefix=a/ --dst-prefix=b/ --no-relative`, whatever the user's config.
- **A deleted test file also counts its removed lines**, so recreating it as a stub still leaves findings; messages list the deletion as one line.
- **Removing a skip is never a finding**, and it clears a skip added earlier on the branch.
- A line added on the branch and removed later is still a finding, as ADR 0014 decided: it is how a test committed earlier and weakened later is caught.

## Alternatives considered
- **Honour `stop_hook_active` but record nothing then:** the weakened test would still go unblocked in the session that made it.

## Consequences
- A stop can block twice in a row: once for failing checks, once for a test weakened while fixing them.
