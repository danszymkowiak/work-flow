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
From the directory that holds the package or its `src/` (usually the repository root), with `graph.py` from this skill's folder:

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

### Which question, which call
Start with `graph.py`. Call grimp directly only for a question it does not answer:

| Question | Call |
|---|---|
| How is the package laid out? | `graph.py <package>` |
| What does this module use, who uses it, what can a change break? | `graph.py <package> <module>` |
| Why does A depend on B? (a surprising entry under "affected") | `graph.find_shortest_chains(importer=A, imported=B, as_packages=True)` |
| Are two parts independent, so they can be separate tasks? | `graph.chain_exists(importer=A, imported=B, as_packages=True)`, both ways round |
| Which line makes this import? | `graph.get_import_details(importer=A, imported=B)`, for a direct import |
| Would a planned import break the layers? | `graph.add_import(importer=A, imported=B)`, which changes only the graph in memory, then `graph.find_illegal_dependencies_for_layers(layers=(...))`, highest layer first, as in the contract |
| Which imports to cut to break cycles between a package's children? | `graph.nominate_cycle_breakers(package)` |

To check the code as it is against the contracts, run the project's `lint-imports` instead.
`as_packages=True` includes submodules, `False` asks about exactly that module; always pass it,
because the defaults differ between calls. With `True`, neither module may contain the other.

For a planned import, an empty result proves nothing until the names are right: grimp adds a
misspelled module and skips an unknown layer without a word. First check that A, B (or, for a
new module, its parent) and every layer are in `graph.modules`. Contract siblings such as
`"a | b"` become `grimp.Layer("a", "b", independent=True)`, `"a : b"` the same with `False`, and
a contract with `containers` needs them passed as `containers={...}`; its layer names are
relative to each container, so check `<container>.<layer>`.

`build` finds the package the way `graph.py` does, and `-P` keeps a
`graph.py` of the project's own from being run instead:

```bash
PYTHONPATH=<skill dir> uv run --no-project --with grimp python -P -B -c '
from graph import build
graph = build("<package>")
print(graph.find_shortest_chains(importer="<A>", imported="<B>", as_packages=True))
'
```

### What the graph does not show
"none" means none that the graph can see. It does not show:
- importers outside the package: tests, scripts and other packages in the repository. Always
  grep for these;
- modules in a subfolder that has no `__init__.py`, and everything below it;
- links that are not static imports. Plugins loaded by name, entry points, dependency
  injection and subprocess calls need a grep for the module's name.

## 2. Use it to write a task
- **Where it belongs.** Name the module or layer the change goes in. If it needs an import the
  contracts forbid, the task has to say how that is solved (a port, moving code), or be a
  question to the user.
- **Reach.** "Affected by a change" is what can break. Criteria cover the affected behaviour,
  not only the changed module.
- **Split and order.** Parts with no path between them can be separate tasks with no
  dependency. When one part imports the other, the imported one comes first (`--dep`).
- **Record it** in one or two lines of the task's description: the modules it
  touches, what depends on them, and any contract that limits it. Do not paste the output;
  it goes stale, and whoever does the task runs it again.

## 3. Use it to carry out a task
- **Before the first edit,** run the overview and the modules the task names, and keep both
  outputs in a scratch file to compare with later. If the graph contradicts
  the task (the code moved, the reach is wider than the criteria cover), say so before
  building on it.
- **Choose the place** that adds no upward import and no cycle. Reuse a module the caller
  already imports before adding a new edge.
- **Test the reach:** run the tests of the affected modules, not only the changed one's. To
  find them, use the project's affected-tests command if it has one; otherwise grep the test
  folder for imports of each affected module.
- **After the change,** run both again and compare. Explain each new edge between layers or
  packages, or remove it. Run the project's import-linter check if it has one. Never loosen a
  contract to make the change pass: that is a decision for the user.
