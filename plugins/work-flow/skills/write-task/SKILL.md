---
name: write-task
description: Use when creating a Backlog.md task for a piece of work, or when the user asks to write, add or file a task. Turns the request into a task whose every acceptance criterion can be run, with its dependencies, or proposes a split when the work is bigger than one session.
---

# write-task

Create one Backlog.md task whose acceptance criteria can be checked by running something.

## 1. Gather
From the request and the code, work out:
- **Outcome:** what is true when the task is done, in one or two sentences. This is the
  description; it says what and why, not how.
- **Acceptance criteria:** each one names the check that proves it: a test (by name or file),
  a command with its expected result, or a check such as `make check` or a lint rule.
- **Architecture:** when the work changes a Python package, follow `work-flow:import-graph`:
  which modules it touches, what depends on them and which import contracts limit it. Add
  that to the description in one or two lines, after the outcome.
- **Dependencies:** open tasks this one needs first. List them with
  `backlog task list --plain --exclude-status Done` and read the likely ones with
  `backlog task view <id> --plain`.

## 2. Refuse criteria that cannot be run
A criterion that names no test, command or check ("works well", "is clean", "handles errors")
cannot be verified. Do not create the task with it. Ask the user for the check, and offer a
concrete rewrite, for example:

- "handles a missing file" → "`test_load_missing_file_raises` passes: a missing path raises
  `FileNotFoundError` naming the path"
- "is fast" → "`pytest tests/perf/test_import.py` passes: import takes under 200 ms"

When a criterion keeps a committed test unchanged ("`test_x` passes unchanged"), read that
test and compare its assertions with the other criteria before creating the task. There is
no implementation yet, so this check is mostly reading: look for an assertion that the change
another criterion asks for would break. Work the test's inputs through the new rule by hand,
or, where it is cheap, make the change in a scratch clone of the repository and run the test
there. Never try it in the working tree, which may hold uncommitted work. A criterion that
contradicts the kept test (for example "mask every number" against a test that expects a
number in the output) cannot be met as written. Do not create the task with it.

Ask once for all the unclear criteria together, and for any contradiction, naming the
conflicting assertion, then wait for the answer.

## 3. Check the size
If the work looks bigger than one session, propose a split instead of one task. Signs:
more than about 6 criteria, more than one subsystem or layer changed in unrelated ways, or a
step that must land and be checked before the rest can start. Split along the import graph:
parts with no path between them are independent tasks, and an imported part comes before the
part that imports it. Propose 2 to 4 tasks, each with
its own criteria and the dependencies between them, and create them only after the user agrees.

## 4. Check for overlap
Before creating, look at the open tasks in the same area. If one already covers the work, or
should absorb it as an extra criterion, say so and update that task instead of creating a new
one.

## 5. Create
```bash
backlog task create "<short imperative title>" \
  -d "<outcome> <architecture lines, if any>" \
  --ac "<criterion 1 with its check>" \
  --ac "<criterion 2 with its check>" \
  --dep task-<n>          # one --dep per dependency, if any
```
Add `-l <label>`, `--priority` or `-m <milestone>` when the project uses them.

Then show the user the task id, its title and its criteria in one short list.
