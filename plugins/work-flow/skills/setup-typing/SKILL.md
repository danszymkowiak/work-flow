---
name: setup-typing
description: Add the python-standards checks to an existing Python repository - merges mypy, ruff and pre-commit settings into its own files after showing the diff, adds the semgrep rules and the type guard with its CI step, then reports existing violations without fixing them. Run only when the user invokes /work-flow:setup-typing.
disable-model-invocation: true
argument-hint: "[repository, default .]"
---

# setup-typing

Adds the checks behind `work-flow:python-standards` to the repository in `$ARGUMENTS` (default:
the current one). For a new repository use `/work-flow:setup`, which includes them.

`<skill dir>` is the folder holding this file.

## Steps
1. **Start clean.** `git status --short`. If `pyproject.toml` or `.pre-commit-config.yaml` has
   uncommitted changes, tell the user before going on.
2. **Show the diff.** It writes nothing:
   `uv run --no-project --with tomlkit --with ruamel.yaml python <skill dir>/merge_config.py .`
   Show the user its whole output, conflicts included. A conflict is a setting they already have
   with another value, or a file the script cannot extend safely: ask what they want for each,
   and never change it yourself.
3. **Wait for the user's yes,** then run the same command with `--apply`.
4. **Tools.** `uv add --dev` those missing of `mypy`, `ruff`, `semgrep`.
5. **Type guard in CI.** `scripts/type_guard.py` needs the work-flow runtime in the repository:
   if `.claude/work-flow/lib` is missing, `mkdir -p .claude/work-flow/lib`, then
   `uv run --python 3.13 --no-project <skill dir>/../setup/scaffold.py runtime .` (use a newer
   version if the repository does). Check with `git check-ignore .claude/work-flow/lib` that it is not
   ignored. Add a step in the style of the repository's own CI for
   `uv run python scripts/type_guard.py --base origin/<main>`, mypy, ruff and semgrep, whichever it
   lacks; the checkout needs full history. If it has a Makefile with check targets, add `type-guard` there
   and call that. The plugin's `skills/setup/ci/` and `skills/setup/templates/Makefile` show the
   form. Show this diff too.
6. **Layers.** If the repository uses import-linter, propose the "Domain is light" contract from
   `skills/setup/templates/pyproject.toml.tmpl`, with its own domain package.
7. **Report the existing violations; fix none.** Run at the same time:
   - `uv run mypy` (add the source folders if the config names none)
   - `uv run ruff check --select ANN401,PGH003,TID251,TC002,TC004,TC005 --statistics`
   - `uv run semgrep --quiet --metrics=off --disable-version-check --config semgrep/python-standards.yml .`

   Give the count per rule, the files with the most, and any that look like real bugs. Do not
   suppress, baseline or mass-fix them. Ask the user how to go on; their pre-commit and CI
   fail on these until they are dealt with.
