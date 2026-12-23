# 0021. A reason in `.work-flow/test-reasons` lets a justified test change pass the stop check

- **Status:** Superseded by [0023](0023-test-guard-reasons-fail-closed.md)
- **Date:** 2026-12-13
- **Source:** TASK-63; feedback from an endlesstask trial in another project, 2026-12-13, and this repo's own run the same day

## Context
Under [ADR 0020](0020-test-guard-exempts-comments-docstrings-and-caller-keeping-signatures.md), every finding blocks the first stop after it appears, and the only ways forward are to restore the lines or to tell the user. A change a task requires (a test its criteria say to rewrite, or a skip marker inside test data for the guard's own tests) blocked the stop in the same way as a real weakening, with nowhere to say why it was right.

## Decision
Everything in ADR 0020 holds, with these changes:
- **Reasons file:** one committed file at `.work-flow/test-reasons` in the repository root. Each line is `<finding key> <reason>`; the key is the finding's sha256 of path, kind and text. A line whose first word is not a 64-hex key (including `#` comments), or with an empty reason, gives none. The block message prints the exact line to add for each finding.
- **Only new entries count:** a reason counts only if its key is absent from the file at the guard's base (the upstream or base branch the unpushed log starts from; HEAD when neither exists). A reason given on an earlier branch never clears a later change.
- **Stop:** a finding with a reason does not block and is not recorded as reported; the user's notice lists the reason under the finding, and adding or changing a reason shows one new notice. The working-tree file is read; a symlinked file or folder, a directory or an unreadable file counts as no reasons, with a warning.
- **Push:** still asks the user. Only reasons in the committed file (`HEAD`) count there, and each is shown under its finding.
- **Shared keys:** identical removed lines in one file share one key, so one reason covers them all; a reason on a deleted file covers that file's removed lines.

## Alternatives considered
- **A commit trailer:** the stop check judges the uncommitted working tree, which has no commit to carry it.
- **A file in the git directory:** local and invisible; the user could not review the reasons at push or in a pull request.
- **Human-readable entries (`path: text`):** longer, and ambiguous for repeated lines; the push prompt already pairs each key's reason with its finding.

## Consequences
- An agent can clear its own stop with a reason; the user stays the gate at push, where every reason is shown, and in the pull request, where the file's diff is reviewed.
- The reasons file grows over time; old entries are inert, and pruning it is safe.
- A failed read of the file at the base currently counts as "absent there", which would let old entries count as new (TASK-67).
