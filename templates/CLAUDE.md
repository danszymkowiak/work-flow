# <project>

- **Commands:** `scripts/check.sh --fast` while working, `scripts/check.sh` before a commit. <add the run and test commands>
- **Reference modules:** follow `<path/to/good_example.py>` for structure and `<tests/test_good_example.py>` for tests; copy their patterns, not the legacy ones.
- **Tracker of record:** work is tracked only in Backlog.md (`backlog/`). Every change belongs to a task with runnable acceptance criteria.
- **Decisions:** significant choices go in `<docs/decisions/>`; read the relevant one before changing what it covers.
- **Rules:** `.claude/rules/` holds rules for pipeline code and tests; they load when you touch matching files.
- **Never:** swallow exceptions, fill or drop NaN without a stated reason, or edit an existing test to make it pass.
- **Legacy gotcha:** <one line on the trap new code keeps falling into, e.g. "`old_pkg/` is frozen: call it, never extend it">.
