---
name: simplify
description: Simplify one module without changing its behaviour - remove dead and duplicated code, merge near-identical functions, flatten needless abstraction - with the full check run before and after. Run only when the user invokes /simplify <module path>.
disable-model-invocation: true
argument-hint: <module path>
---

# simplify

Simplify the module given as the argument (`$ARGUMENTS`). Behaviour stays the same.

## Rules
- **Behaviour-preserving.** Every test that passed before passes after, unchanged. Do not edit
  tests to make them pass; if a test pins an implementation detail you want to remove, leave
  that code alone and report it.
- **No public interface changes** (names, signatures, return types, exceptions raised, anything
  imported from outside the module) unless the user approves each one. Ask before changing; if
  there is no answer, leave it.
- **One module.** Do not change other modules except to update a call to something you merged
  inside this module, and only if the interface rule allows it.

## Steps
1. If no module path was given, ask for one and stop.
2. Run the project's full check (`scripts/check.sh`, or `make check`, or what CLAUDE.md names).
   If it fails before you start, stop and report the failures: there is no baseline.
3. Read the module and its tests. Note the lines of code (`wc -l`).
4. Find candidates: unused functions and branches (confirm with Grep across the repo),
   duplicated logic, functions that differ only in a constant, wrappers that only forward a
   call, classes with one method and no state, parameters always passed the same value,
   needless intermediate variables and nesting.
5. Make the changes in small steps. After each step, run the tests for this module; undo the
   step if they fail.
6. Run the full check again. It must pass.

## Report
- Lines before and after, and lines removed.
- Functions merged or removed, one line each.
- Anything left alone, each with the reason (public interface, pinned by a test, unsure it
  is unused, needs the user's approval).
