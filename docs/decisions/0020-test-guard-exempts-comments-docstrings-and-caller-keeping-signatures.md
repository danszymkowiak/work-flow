# 0020. The test guard reads one line of context and exempts comments, docstrings and caller-keeping signatures

- **Status:** Superseded by [0021](0021-test-guard-reasons-file.md)
- **Date:** 2026-12-13
- **Source:** TASK-62; feedback from an endlesstask trial in another project, 2026-12-13

## Context
Under [ADR 0019](0019-test-guard-judges-test-named-files-that-hold-tests.md) (and [ADR 0014](0014-test-guard-git-diff-at-stop-and-push.md) before it), every removed line in a test file other than blank and import lines is a finding, read from diffs with `-w -U0`. In the trial, the guard blocked stops on the first line of a docstring in a fake and on a fake's `__init__` that only gained an optional argument. Neither can weaken a test. Without context, a docstring cannot be told from an expected string inside an assertion.

## Decision
Everything in ADR 0019 holds, with these changes:
- **Diffs are read with `-U1`** (still `-w` and `--inter-hunk-context=0`). Context lines are never judged and still split hunks as boundaries, as ADR 0018 requires; they only show what a changed line sits after.
- **Comment lines are no findings:** a line whose text starts with `#`. A line with code and a trailing comment is still judged.
- **Docstring lines are no findings:** a string that comes right after a `def` or `class` header on the same side of the hunk (changed or context line), and the lines inside it while its opening is in the hunk. A string anywhere else, such as an expected value, is judged; so is a docstring holding a doctest (`>>>`) or code after its closing quotes.
- **A `def` line whose new signature keeps every caller working is no finding:** same name, async-ness, return annotation and type parameters; the old parameters an unchanged prefix of the new ones (name, kind, annotation, default); every added parameter has a literal default; `*args` and `**kwargs` neither added nor changed. A removed and an added `def` pair once each, within one file's diff. The old name still counts as removed, so a skip added to that test later is a finding.
- **None of these when the line holds a skip.**
- When unsure, the line is judged.

## Alternatives considered
- **Keep `-U0` and accept a docstring opening anywhere:** let changed expected strings in assertions through, the case the guard exists to catch.
- **Parse whole files with `ast` instead of diffs:** needs both versions of every file at every stop, a larger change than the trial called for.
- **Only a reason file (TASK-63):** still blocks every stop on harmless edits until someone writes a reason; it complements this rule for the justified changes that remain.

## Consequences
- Inside a triple-quoted string whose opening the hunk does not show, lines that look like comments or docstrings read as such and are no findings. A docstring body line more than one line from its opening, in a hunk of its own, is still a finding.
- Multi-line signatures are not recognised; changing an old parameter's line in one is still a finding.
- The guard's domain module grows by about 150 lines and imports `ast`.
