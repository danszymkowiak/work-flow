---
name: mutants
description: Batch mutation testing with cosmic-ray on the Python modules changed since the last run, then triage of every surviving mutant into a new test, a backlog task or an accepted survivor with a reason. Run by hand or on a schedule, not on every pull request.
disable-model-invocation: true
---

# mutants

Mutation testing changes the code in small ways (a `+` becomes a `-`, a `<` becomes `<=`)
and runs the tests. A mutant the tests still pass on is a **survivor**: either the tests miss
a behaviour, or the change makes no difference. Running it on every pull request is slow, so
this skill runs it in batches: on the modules changed since the last run, which covers
every pull request merged in between.

`<skill dir>` below is the folder holding this SKILL.md. Run `survivors.py` with the
project's Python 3.13 or newer (`python`, `py -3` on Windows, or `uv run python`).

## The state file

`.mutants.json` in the repository root, committed with the code:

```json
{
  "last_checked": "<commit the last run covered>",
  "accepted": {
    "<key>": {
      "module": "src/pkg/domain/prices.py",
      "operator": "core/ReplaceComparisonOperator_Lt_LtE",
      "change": "- if qty < limit:\n+ if qty <= limit:",
      "reason": "equivalent: qty is never equal to limit here (validated upstream)"
    }
  }
}
```

- `last_checked`: the commit the last run reached. The next run covers what changed after it.
- `accepted`: survivors judged equivalent or not worth a test, each with a one-line reason.
  The key comes from the module, the operator and the changed lines (not the line number),
  so moving code around does not bring an accepted survivor back. Accepted survivors are
  never reported again.

Edit it only through `survivors.py`, so the keys stay right.

## Steps

1. **Start point.** `python <skill dir>/survivors.py last` prints `last_checked`. If it
   prints nothing (no state file yet), start from the merge base with the main branch:
   `git merge-base HEAD origin/main` (or `origin/master`). If there is no main branch either,
   ask the user for a starting commit.
2. **Changed modules.** List the Python modules changed since then, leaving out tests:
   `git diff --name-only --diff-filter=d <start>..HEAD -- '*.py'`, then drop paths under
   `tests/` and files named `test_*.py`, `*_test.py` or `conftest.py`. If none are left, go
   to step 6.
3. **Run cosmic-ray.** Setup installs it as a dev dependency; only if `uv run cosmic-ray --version`
   fails (a project not set up by work-flow), add it: `uv add --dev cosmic-ray`.
   Never run cosmic-ray in the working tree: for the whole run real source files hold
   mutants, so hooks fail, edits clash, and a commit made mid-run can capture one. Run it at
   `HEAD` in a detached worktree outside the repository, so commit source and test changes
   first: uncommitted edits are not checked. Shell variables and the working directory do not
   carry over between commands, so write the literal folder `mktemp -d` printed wherever
   `<tmp>` appears below, and start every command meant for the worktree with `cd <tmp>/wt && `.

   - From the repository root: `mktemp -d` (this prints `<tmp>`),
     `git rev-parse HEAD > <tmp>/commit` (step 6 marks this commit),
     `git status --porcelain > <tmp>/status-before`, then
     `git worktree add --detach <tmp>/wt HEAD` with the sandbox off (the sandbox makes
     `.git/worktrees` read-only).
   - The worktree holds only committed files. If `pyproject.toml` or `uv.lock` have
     uncommitted changes (cosmic-ray just added), copy them in:
     `cp pyproject.toml uv.lock <tmp>/wt/`. Then `cd <tmp>/wt && uv sync`.
   - Each mutant runs only the tests pytest-testmon finds affected by it, integration tests
     included: the `io`, `entrypoints` and wiring modules are tested by the integration tests,
     so a unit-only run leaves nearly all their mutants alive. testmon can miss a test that
     depends on code run at import time or only in a child process (a CLI tested through
     `subprocess`), so some reported survivors are false; step 5 catches them. If the tests
     reach most of the step 2 modules only through child processes, use the full-suite
     `test-command` below instead. Decide now whether one of these applies.
     **Without testmon:** if `cd <tmp>/wt && uv run python -c "import testmon"` fails, use
     `test-command = "uv run pytest -x -q"` below, and leave `-n 0 --testmon` out of the
     baseline command. Every mutant then runs the whole suite, several times slower.
     **Unit tests only:** if the integration tests are too slow to run for the mutants they
     cover, add `-m 'not integration' --testmon-forceselect` to the baseline command and to
     `test-command` (without `--testmon-forceselect`, `-m` turns testmon's selection off;
     without testmon, add only the `-m` part) and limit
     `module-path` to the step 2 modules under `domain` and `workflows`, the layers the unit
     tests cover. The other step 2 modules are then not checked, yet step 6 moves the marker
     past them, so list each of them in the step 7 summary as not checked (unit-only).
   - Build the baseline: `cd <tmp>/wt && uv run pytest -n 0 --testmon` runs every test once and
     records which code each one uses. If any test fails,
     stop: cosmic-ray runs no baseline, so failing tests would count every mutant as killed.
     One exception: testmon's tracing slows the tests, so if one fails only on the project's
     `unit_test_limit`, delete `<tmp>/wt/.testmondata` and run the baseline again with
     `-o unit_test_limit=60` added, and add the same option to `test-command`: otherwise that
     test can fail on time alone and count mutants as killed. Leave out `-n 0`, here and in `test-command`, if the
     project has no pytest-xdist.
     Note the time pytest reports on its last line: cosmic-ray also counts a mutant whose
     tests time out as killed, so a timeout too short for the suite kills every mutant. Set `timeout` below to three times that time, never below 30 seconds. If that
     makes the run too long for the number of mutants, take the unit-only option: delete
     `<tmp>/wt/.testmondata`, build the baseline again with its options and take the
     time from that run.
   - Write `<tmp>/cosmic-ray.toml` (next to the worktree, not in it):

     ```toml
     [cosmic-ray]
     module-path = ["src/pkg/a.py", "src/pkg/b.py"]  # the modules from step 2
     timeout = 30.0  # three times the tests' run time, at least 30
     excluded-modules = []
     test-command = "uv run pytest -x -q -n 0 --testmon-nocollect"

     [cosmic-ray.distributor]
     name = "local"
     ```

     `--testmon-nocollect` selects tests without changing the baseline; never `--testmon`
     alone, which would record each mutant as the new baseline.
   - Run, each as one command:
     `cd <tmp>/wt && uv run cosmic-ray init <tmp>/cosmic-ray.toml <tmp>/session.sqlite`,
     `cd <tmp>/wt && uv run cosmic-ray exec <tmp>/cosmic-ray.toml <tmp>/session.sqlite`,
     `cd <tmp>/wt && uv run cosmic-ray dump <tmp>/session.sqlite > <tmp>/dump.jsonl`.
   - From the repository root, `git worktree remove --force <tmp>/wt` with the sandbox off
     (`--force` because the worktree may hold a copied file or a mutant). Keep the rest of
     `<tmp>`: the next steps read it. Check that `git status --porcelain | diff <tmp>/status-before -`
     prints nothing and that `git worktree list` no longer shows `<tmp>/wt`.

   **Resuming:** if the run stops part-way, throw the old worktree away (it may hold a
   mutant): `git worktree remove --force <tmp>/wt`, or `git worktree prune` if its folder is
   already gone, either with the sandbox off. Then make a fresh worktree at the stored commit,
   `git worktree add --detach <tmp>/wt $(cat <tmp>/commit)` with the sandbox off, copy, sync
   and build the baseline as above, and re-run
   `cd <tmp>/wt && uv run cosmic-ray exec <tmp>/cosmic-ray.toml <tmp>/session.sqlite` on the
   same `<tmp>/session.sqlite`: it runs only the mutants without a result yet. Resuming at
   any other commit is invalid; if `<tmp>/commit` or `<tmp>/session.sqlite` is gone, start
   this step over. Then dump and remove the worktree as above.
4. **Report.** `python <skill dir>/survivors.py report <tmp>/dump.jsonl` lists each survivor
   not yet accepted, with its key, place, operator and change. With many survivors, hand
   groups of them (by module) to subagents, each with these triage rules and its own git
   worktree: they apply mutants to the code, and one agent's mutant would fail another's tests.
5. **Triage every survivor.** Decide which of these it is:
   - **A false survivor** (only if the run used testmon or the unit-only option; otherwise the
     whole suite has already passed on it): before you write a test or a task for a survivor,
     check that the whole suite, `uv run pytest -x -q`, passes on the unchanged code, once for
     all survivors. Then apply the survivor's change by hand, run the suite again and revert
     the change. If a test now fails because of the change, not by chance or on time, the
     mutant is already killed by a test the run did not select: only count it in the summary.
     Do not accept it.
   - **A real gap:** some input would behave differently and no test notices. Write the test
     that kills it, test first as in the `work-flow:test-driven-development` skill: apply the
     survivor's change to the code by hand, write the test, watch it fail, revert the
     change, watch it pass. Name the survivor's key in the test's commit message.
   - **A real gap too big for now:** create a backlog task naming the module, the change and
     the missing behaviour (`backlog task create`, after reviewing the open tasks).
   - **Equivalent or irrelevant:** the change cannot alter behaviour (for example `<` and
     `<=` where equality cannot happen), or it is in code where a test would only pin an
     implementation detail. Record it:
     `python <skill dir>/survivors.py accept <key> --reason "<one line>" --dump <tmp>/dump.jsonl`.
   Never accept a survivor just to empty the list. When unsure, it is a gap.
6. **Move the marker.** `python <skill dir>/survivors.py mark <commit>` with the commit from
   which step 2 listed modules (`git rev-parse HEAD` before your new tests;
   step 3 stores it in `<tmp>/commit`). Commit `.mutants.json` together with the new tests,
   in the same change.
7. **Summary.** End with: the modules checked, with the unit-only option each step 2
   module left out as not checked (unit-only), the number of mutants, survivors and false
   survivors, then each other survivor by key and what became of it (the new test, the
   backlog task, or accepted with its reason).

## On a schedule

The run itself needs no one, but triage needs judgement, so schedule the whole skill (for
example a weekly scheduled task that runs `/work-flow:mutants`) rather than cosmic-ray
alone. It works the same on GitHub and Bitbucket repositories: only git and uv are used.
