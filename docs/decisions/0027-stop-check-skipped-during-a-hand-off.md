# 0027. The stop check and its guards skip a stop while a subagent has the work

- **Status:** Accepted
- **Date:** 2026-12-23
- **Source:** personal-finances test-bed feedback (its TASK-21), and the review of the change (TASK-86)
- **Supersedes:** [0023](0023-test-guard-reasons-fail-closed.md)

## Context
[ADR 0017](0017-test-guard-review-fixes.md), kept by every test guard ADR up to [0023](0023-test-guard-reasons-fail-closed.md), has every stop judged. In an endlesstask run the main session hands a task to a subagent in the same working tree and ends its turn to wait. Each of those stops was blocked on the subagent's half-finished edits, which the main session cannot fix without colliding with it. [ADR 0026](0026-python-tooling-checked-typing-standards.md) since added mypy and the type guard at stop, and a limit of three blocked stops in a row. The limit does not solve this: it starts again at each turn, so every wait costs up to three blocks, and a guard's finding is used up on an edit that is not finished.

## Decision
Everything in ADR 0023 holds, with one exception to "every stop is judged":
- **A fresh hand-off marker skips the stop.** While `work-flow/handoff` in the repository's git folder is less than 2 hours old, the `stop-check` hook runs none of its checks (`scripts/check.sh --fast`, mypy, the test guard, the type guard), and tells the user so in one line. A missing, unreadable, expired or future-dated marker skips nothing.
- **A skipped stop records nothing,** neither a finding as reported nor a blocked stop, so both stay open for the next judgement.
- **The endlesstask skill writes the marker just before a hand-off and removes it when the subagent returns.** It then runs the `stop-check` hook by hand before any commit: without an upstream or base branch the guards see only uncommitted changes, so a weakened test or a new `type: ignore` committed first would never be reported at a stop.
- **The guards at push ignore the marker,** the type guard's included. They stay the last gate.
- **The rest of ADR 0026 stands.** Only its checks at stop are skipped during a hand-off.

## Alternatives considered
- **Tying the marker to the session:** a marker forgotten in a long session would still switch the check off for all of it; the time limit is needed anyway and is enough alone.
- **Recording `HEAD` in the marker as the guard's base:** more state to keep and expire, and it misses a hand-off that ends and is committed without a stop in between.
- **Relying on the limit of blocked stops:** see the context.
- **Skipping the checks but not the guards:** they would block on the subagent's half-done edits, the same problem.
- **A marker in the working tree:** it could be committed. The git folder also gives each linked worktree its own.

## Consequences
- A subagent that works longer than 2 hours needs the marker written again, or stops are blocked as before.
- A forgotten marker leaves every session in that working tree unchecked at stop for up to 2 hours.
- Running the hook by hand before the commit is the skill's instruction, not enforced by a hook.
