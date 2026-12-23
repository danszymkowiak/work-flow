---
name: import-graph
description: Use before writing, planning, splitting or starting a task that changes a Python package's modules, or when asked what depends on a module, what a change would affect or where new code belongs. Reads the real import graph with grimp, so the decision rests on the project's architecture instead of a guess from file names.
---

# import-graph

See which modules depend on which before deciding how a task is written or carried out.

Skip it when the work touches no Python package (docs, configuration, loose scripts), and say
so in a few words. Do not skip it because the change looks small: a small change to a module
that many others import is the case it exists for.

## 1. Read the graph
From the repository root, with `graph.py` from this skill's folder:

```bash
uv run --no-project --with grimp python <skill dir>/graph.py <package>              # overview
uv run --no-project --with grimp python <skill dir>/graph.py <package> <module>...  # the modules in question
```

`<package>` is the top-level package as imported, `<module>` a dotted module or subpackage.
Nothing is installed in the project and none of its code runs. If the command cannot run (no
network for the first download, no `uv`), say so and read the imports with grep; do not
present a guess as the graph.

Then read the rules the project sets for itself: the import-linter contracts
(`[tool.importlinter]` in `pyproject.toml`, or `.importlinter`) and its architecture decision.
The graph shows what is; the contracts say what is allowed.

The graph holds static imports only. Plugins loaded by name, entry points, dependency
injection and subprocess calls do not show: grep for the module's name when the project uses
them.

## 2. Use it to write a task
- **Where it belongs.** Name the module or layer the change goes in. If it needs an import the
  contracts forbid, the task has to say how that is solved (a port, moving code), or be a
  question to the user.
- **Reach.** "Affected by a change" is what can break. Criteria cover the affected behaviour,
  not only the changed module.
- **Split and order.** Parts with no path between them can be separate tasks with no
  dependency. When one part imports the other, the imported one comes first (`--dep`).
- **Record it** in one or two lines of the task's description or notes: the modules it
  touches, what depends on them, and any contract that limits it. Do not paste the output;
  it goes stale, and whoever does the task runs it again.

## 3. Use it to carry out a task
- **Before the first edit,** run it on the modules the task names. If the graph contradicts
  the task (the code moved, the reach is wider than the criteria cover), say so before
  building on it.
- **Choose the place** that adds no upward import and no cycle. Reuse a module the caller
  already imports before adding a new edge.
- **Test the reach:** run the tests of the affected modules, not only the changed one's.
- **After the change,** run it again and compare. Explain each new edge between layers or
  packages, or remove it. Run the project's import-linter check if it has one. Never loosen a
  contract to make the change pass: that is a decision for the user.
