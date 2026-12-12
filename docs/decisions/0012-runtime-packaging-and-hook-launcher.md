# 0012. The plugin runs a vendored copy of the package, launched from hooks

- **Status:** Accepted
- **Date:** 2026-12-12
- **Source:** TASK-10
- **Supersedes:** [0009](0009-runtime-packaging-vendored-copy.md)

## Context
The hooks, `sync` and the template scripts run on a locked-down Windows machine where packages cannot be installed. The code they need lives in the layered `work_flow` package ([0004](0004-layered-architecture.md)), which needs only the standard library at run time. [0009](0009-runtime-packaging-vendored-copy.md) settled this, but its launcher found no interpreter on a machine whose only Python 3.13+ was installed by uv. This ADR restates 0009 with a longer search and the hook wiring.

## Decision
- **`make vendor` copies `src/work_flow` to `plugins/qkit/lib/work_flow`, and the copy is checked in.** `make vendor-check`, part of `make check` and CI, fails when the copy differs from `src/`. The copy is never edited by hand.
- **`plugins/qkit/scripts/qkit.py` is the entry point:** it puts `../lib` on `sys.path` and runs the CLI. `python qkit.py sync --target <repo>` works from a plain clone. The package version is a constant in `work_flow/__init__.py`, kept equal to `pyproject.toml` by a test, because the copy has no package metadata.
- **`plugins/qkit/scripts/qkit` is a bash launcher for hooks.** On Windows, hooks run through Git Bash, and `python3` is often missing or a Microsoft Store stub. The launcher tries `py -3`, `python3.14`, `python3.13`, `python3` and `python` in that order and uses the first one that actually runs Python 3.13 or newer. Failing those, it asks `uv python find '>=3.13'`, which looks only at installed interpreters and never downloads one. If it finds none, it exits 1, a non-blocking error, so a missing interpreter does not block every tool call.
- **`plugins/qkit/hooks/hooks.json` calls the launcher** as `bash "${CLAUDE_PLUGIN_ROOT}/scripts/qkit" hook <name>` with `"shell": "bash"`, so the hook runs in Git Bash on Windows rather than PowerShell.
- **Runtime floor: Python 3.13** ([0010](0010-python-tooling-runtime-floor.md)).

## Alternatives considered
- **`uvx --from git+<repo>` in hook commands:** needs uv and network access on the work machine.
- **Standalone stdlib scripts outside the package:** the code would leave the layered, tested core.
- **Calling `python` or `python3` directly in hook commands:** neither name works on every machine.
- **`uv run` as the fallback:** may download an interpreter, which a locked-down machine forbids and which would stall a hook.

## Consequences
- Every change to `src/work_flow` needs a `make vendor` in the same commit, or `make check` fails.
- Repo templates that need the package ship with the same copy. How they are installed is left to the setup skill.
- Hooks need Git Bash on Windows; Claude Code falls back to PowerShell without it, where the launcher cannot run.
