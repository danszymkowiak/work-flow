# 0023. The test guard ignores every reason when it cannot read the reasons file at a commit

- **Status:** Superseded by [0027](0027-stop-check-skipped-during-a-hand-off.md)
- **Date:** 2026-12-13
- **Source:** TASK-67, left standing after TASK-63's review

## Context
Under [ADR 0021](0021-test-guard-reasons-file.md), a reason counts only if its key is absent from `.work-flow/test-reasons` at the guard's base. The base and `HEAD` versions were read with `git show`, and any failure read as "no file there". At the base that failed open: every old entry then counted as new, so a reason given on an earlier branch cleared a new removal of the same line, silently.

## Decision
Everything in ADR 0021 holds, with these changes:
- **The committed versions are read by mode.** `git ls-tree --full-tree <rev> -- .work-flow/test-reasons` decides: no entry, or a submodule, is an absent file; a regular file (100644 or 100755) is read with `git show`; any other entry (a symlink, a folder) or a failing git command is a failed read.
- **A failed read fails closed.** At the base, no reason counts at stop or at push; at `HEAD`, no reason counts at push. Each shows a warning that the reasons are ignored.

## Alternatives considered
- **`git cat-file -e`:** exits 128 both for a missing path and for a real error, so the two can only be told apart by parsing translated stderr.
- **Reading the base version only when the log step succeeded:** a later `git show` can still fail on its own.

## Consequences
- A broken base read blocks justified changes until it is fixed, instead of letting old reasons through.
- A symlink or folder committed at the reasons path is now treated like one in the working tree: ignored, with a warning.
