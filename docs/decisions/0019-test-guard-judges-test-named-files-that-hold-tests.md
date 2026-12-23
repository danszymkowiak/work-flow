# 0019. The test guard judges a test-named file only when it holds tests, and flags `collect_ignore` only in test config

- **Status:** Superseded by [0020](0020-test-guard-exempts-comments-docstrings-and-caller-keeping-signatures.md)
- **Date:** 2026-12-13
- **Source:** TASK-60; this repo's own stop checks while doing TASK-51, 2026-12-13

## Context
Under [ADR 0018](0018-test-guard-notice-once-skips-on-new-tests.md) (and [ADR 0014](0014-test-guard-git-diff-at-stop-and-push.md) before it), a test file is any path in `tests/`, any `test_*.py` or `*_test.py`, and `conftest.py`, and a line containing `collect_ignore` is a flag in any file. The guard's own source, `src/work_flow/domain/test_guard.py`, and its vendored copy match `test_*.py`, so every edit to them was reported as removed test lines, and the word `collect_ignore` in that source raised a flag.

## Decision
Everything in ADR 0018 holds, with these changes:
- **A test-named file outside `tests/` is judged only when it holds tests.** A `test_*.py` or `*_test.py` file outside a `tests/` folder is not a test file when its working-tree copy holds no test definition and no diff on the branch or in the working tree adds or removes one. A test definition is a `def test*` (or `async def test*`), a `class Test*`, or an assigned `Test*` name (for example a Hypothesis state machine's `TestCase`). The working tree is searched with `git grep -L`; when that fails for any reason, every test-named file is judged, as before.
- **Emptying or renaming tests is still judged.** Removing or renaming a file's tests shows `-def test…` lines in the diff, so the file stays a test file.
- **`collect_ignore` is a flag only in `conftest.py`** and, as before, in the test configuration files (`pyproject.toml`, `pytest.ini`, `setup.cfg`, `tox.ini`).
- Files in `tests/` and `conftest.py` are always test files.

## Alternatives considered
- **A path rule (no `test_*.py` under `src/` counts):** loses real colocated tests in `src/`, and does not cover the vendored copy under `lib/`.
- **An allow-list naming the guard's own files:** fixes this repo only.

## Consequences
- Tests collected through custom `python_functions` or `python_classes` names, or bound by other means (`globals()`), are not detected in a test-named file outside `tests/` that has no conventional test definition; edits to such a file are not judged.
- Two copies of the test-definition pattern exist (POSIX ERE for `git grep`, Python for diffs); a shared table of lines tests both.
