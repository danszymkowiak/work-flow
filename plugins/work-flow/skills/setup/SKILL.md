---
name: setup
description: Set up a Python repository to the work-flow standard - layered package, uv dev tools, Makefile checks, pre-commit, Backlog.md with its MCP server, ADRs, commit critic, CI on GitHub or Bitbucket, and the work-flow templates (rules, semgrep, check.sh, backlog lint, decision check). For a new repository or an existing one. Run only when the user invokes /work-flow:setup.
disable-model-invocation: true
---

# setup

## Overview
The one-time setup for a repository. `scaffold.py` copies `templates/` (and the chosen
`ci/<host>/`) and fills in names; everything else is installed with the real tools, so
versions come out current. The checks are the spec: **the setup is done only when
`make check` passes.**

`<skill dir>` below is the folder holding this SKILL.md. Run `scaffold.py` through uv, as
`uv run --python <version> --no-project <skill dir>/scaffold.py`: it needs Python 3.13 or
newer, the machine's `python3` may be older, and uv fetches the version it is given.

**In Claude Code's sandbox** `.git/hooks`, `.mcp.json` and `.claude/settings.json` (perhaps
`.claude/settings.local.json` too) are read-only, and most of `$HOME` is too. The steps below say which commands need the sandbox
off; the scaffolded `CLAUDE.md` lists them for later sessions. If a `uv` command fails with
"Read-only file system" under `~/.cache/uv`, run it with the sandbox off as well.

## What you get

| Area | Files |
|---|---|
| Tooling | `pyproject.toml` (ruff with the extra rules, mypy strict without explicit `Any`, pytest in random order, branch coverage 100% on the core, vulture, import-linter contracts), `.python-version`, `Makefile` (every check), `scripts/check.sh` (wrapper; `--fast` for the stop hook), `scripts/semgrep.sh` (semgrep with its state in a temp folder, for the sandbox), `.semgrepignore` (replaces semgrep's defaults, which skip `tests/`), `.pre-commit-config.yaml` (commit: fast checks and the affected unit tests; push: the full unit suite), `vulture_whitelist.py`, `semgrep/` |
| Code | `src/<pkg>/` layers: `domain`, `workflows`, `io`, `entrypoints`, `wiring.py`; `tests/pure`, `tests/integration`, `tests/conftest.py` (Hypothesis profiles), `tests/timing.py` (a unit test over 3 s fails) |
| CI | GitHub: `.github/workflows/ci.yml`, `.github/dependabot.yml`. Bitbucket: `bitbucket-pipelines.yml` with the pull request checks (diff-cover, size warning, decision check) |
| Claude | `CLAUDE.md`, `.claude/settings.json` (auto memory, the work-flow plugin, commit critic hook), `.claude/commit-critic.md`, `.claude/rules/`, `.mcp.json` (Backlog's MCP server), `.claude/work-flow/lib` (the work-flow runtime for `scripts/backlog_lint.py` and `scripts/decision_check.py`) |
| Governance | `README.md`, `CONTRIBUTING.md` (DCO), `LICENSE` and `LICENSE-docs` (optional), `docs/` (vision, architecture, roadmap, open-questions), ADRs 0001-0007 in `docs/decisions/` |

## Ask first
Get these from the user if they have not given them:
- the project name, a one-line description and the location (the package name defaults to
  the project name with `-` as `_`);
- **Python version:** 3.14 by default; 3.13 where the machine needs it;
- **host:** GitHub, Bitbucket, or none yet (`--ci github|bitbucket|none`);
- **license:** an open-source repository keeps Apache-2.0 and CC-BY-4.0; a work repository
  usually has none (`--no-license`);
- the git URL of the work-flow marketplace, if the plugin is not installed for the user
  already (`--marketplace URL`).

## New repository
1. **Prerequisites:** `uv`, `make`, `git` and `backlog` are on PATH. Run
   `uv python install <version>` if the Python version is missing.
2. **Git:** `git init -b main` if the directory is not a repository.
3. **Scaffold** (from the target directory):
   `uv run --python <version> --no-project <skill dir>/scaffold.py files . --project NAME --description "ONE LINE" --python <version> --ci github`
   (also `--package`, `--author`, `--email`, `--no-license`, `--marketplace`).
   A line `blocked by the sandbox: <path> (write it outside the sandbox)` names a sandbox
   placeholder (`.mcp.json`, `.claude/settings.json`). Write those outside the sandbox: with
   the sandbox off, delete each listed path if it is an empty file (the sandbox can leave one
   behind) and rerun the same command, which writes only what is missing.
   An `error: runtime not installed` line (exit 1) means the templates were written but not the
   runtime the hooks need: fix the cause it names and rerun the same command.
4. **Dev dependencies,** with uv so versions are current and `uv.lock` is written:
   `uv add --dev hypothesis import-linter mypy pre-commit pytest pytest-cov pytest-randomly pytest-testmon ruff vulture semgrep deptry xenon cosmic-ray`
   (cosmic-ray is for `/work-flow:mutants`),
   plus `diff-cover` for Bitbucket.
5. **Backlog with its MCP server:** `backlog init NAME --defaults --integration-mode mcp`
   (the MCP mode cannot be combined with `--agent-instructions`). The scaffolded `.mcp.json`
   registers the server as `backlog`. Then `backlog config set remoteOperations false`
   (otherwise every command runs a `git fetch`, which fails in the sandbox), and
   `uv run --python <version> --no-project <skill dir>/scaffold.py backlog-dod .` to add the
   Definition of Done.
6. **Hooks:** `uv run pre-commit autoupdate`, then `make setup`, both with the sandbox off:
   `make setup` runs `uv run pre-commit install`, which writes the pre-commit and pre-push
   hooks to `.git/hooks` (in a clone set up before the pre-push hook existed, run it again), and pre-commit
   keeps its hook environments in `~/.cache/pre-commit`.
7. **Verify:** stage every file but the sandbox placeholders, which git cannot add:
   `git add . ':!.mcp.json' ':!.claude/settings.json'`, and `git add .mcp.json .claude/settings.json`
   with the sandbox off. Then `uv run pre-commit run --all-files` (the first run installs the
   hook environments: sandbox off), `make check`, `make test-integration` and
   `scripts/check.sh --fast`. Fix the cause of any failure; do not loosen the config.
8. **Without a license:** before the first commit, rewrite ADR 0002 to say the code is not
   licensed for outside use (it is not accepted until that commit), and drop the licensing
   lines from `README.md`.
9. **Fill in** `docs/vision.md` with the user, and add runtime dependencies with `uv add`.
10. **First commit:** `git commit -s`. The commit critic hook is active only in Claude Code
    sessions started in this directory.
11. **The remote, with the user's go-ahead.** Creating a repository is outward-facing: ask
    first, and ask whether it is public or private.
    - **GitHub:** create it with the GitHub MCP server (`get_me`, then `create_repository`
      with `autoInit: false`, so no README commit diverges from yours), or
      `gh repo create NAME --private|--public --source .`. Then
      `git remote add origin <url> && git push -u origin main`. Have the user install the
      DCO app (<https://github.com/apps/dco>) and protect `main` with the CI and DCO checks
      once the plan allows it.
    - **Bitbucket:** the user creates the repository in Bitbucket (or with their own API
      token; never ask for it in chat), enables Pipelines, and gives you the clone URL. Then
      `git remote add origin <url> && git push -u origin main`. Ask them to require the
      Pipelines build to pass before a pull request merges.

    Push with git, never with MCP file tools: those commit on the server and skip sign-off,
    pre-commit, the commit critic and the review gate.

## Existing repository
`scaffold.py files` never overwrites a file and lists the ones it skipped. Handle its
`blocked by the sandbox` lines as in step 3 of the new repository. Then:
1. Follow `skills/setup-typing/SKILL.md` in the plugin: it merges the mypy and ruff settings and
   the semgrep hook, and reports what they find. Then merge by hand from `<skill dir>/templates/` what the
   repository still lacks: the other `[tool.*]`
   sections of `pyproject.toml` (fill `__PACKAGE__`, `__PYTHON__`), the Makefile targets,
   the other pre-commit hooks, `pytest_plugins = ["tests.timing"]` in the repository's own
   `tests/conftest.py` (without it `make test-affected`, and so every commit, fails on the
   unknown option `unit_test_limit`), the `CLAUDE.md` rules and the `.claude/settings.json` keys. Keep
   the repository's own choices where they are stricter.
2. If its package is not in the four layers, keep the import-linter contracts for the layers
   it has, and record that in an ADR rather than forcing a move.
3. In `CLAUDE.md`, name a reference module to copy patterns from, and one line on the legacy
   trap new code keeps falling into.
4. **`README.md`:** if the repository's own is a stub (a title and a line or two), take the
   template's instead and fill it in; otherwise keep it and merge in the template's sections
   it lacks (layout, development, licensing).
5. **`.gitignore`:** keep the repository's, and add the lines of `<skill dir>/templates/gitignore`
   it lacks. Put `!.claude/work-flow/lib/` after any `lib/` rule, and do not ignore `.claude/`
   or `.claude/work-flow/` as a whole: git cannot re-include a file whose folder is ignored, and
   a clone would lack the runtime.
6. Continue from step 4 of the new repository. ADRs a repository already has keep their
   numbers; the starter ADRs that do not apply are left out.

## Keeping the runtime current
`.claude/work-flow/lib` is a copy of the plugin's runtime, with `STAMP` beside it: a hash of the
copy that marks the project as one that vendors the runtime. At session start the plugin hashes
the copy and, when it differs from its own runtime (after a plugin update, or when the copy was
edited by hand), warns that the project's `.claude/work-flow/lib` differs from the installed
plugin's runtime, naming the refresh command with the plugin's path. The refresh is
`uv run --python <version> --no-project <skill dir>/scaffold.py runtime .`: it replaces
`.claude/work-flow/lib/work_flow` with the plugin's runtime and rewrites
`.claude/work-flow/lib/STAMP`, and changes nothing else. It copies into a temp folder first, so if
it fails (exit 1, with the reason) the old copy and STAMP are left as they were; if even that
fails it says where the old copy is, and running it again restores it. Commit both. A project
set up before the stamp existed has none and gets no warning until its first refresh. In a plain copy
(`work-flow sync`) the plugin runs from that same folder, so there is nothing to compare.

### Templates after a plugin update
The refresh leaves the templates alone. To take over what changed in them, run
`git status --short`, commit or set aside what it shows, and rerun the scaffold
command from step 3 of the new repository, with the options used then
(above all `--project`, `--package`, `--ci` and `--no-license`: they decide which files it writes).
It writes every template the project does not have, each on a `wrote: ` line, and that includes
files the project left out on purpose: a starter ADR that does not apply, a layer folder.
Run `git status --short` again after it. Remove only files this rerun created that the project had
left out on purpose, and ask the user where you cannot tell. Existing files are never overwritten: they
are listed as skipped, and those whose text is not the current template's end in
`differs from its template` with the template's path. Review each file on that list: diff it
against the template and merge by hand what the project lacks, such as a Makefile target
that should call a newly added script. A new script that nothing calls has no effect.
- The names, versions and dates filled in at setup are not compared, so they are never why a
  file is listed; in the diff they show as `__PROJECT__` and the like.
- Some files differ in every project, because setup or the user fills them in: `pyproject.toml`
  (dev dependencies), `.pre-commit-config.yaml` (hook versions), `README.md`, `docs/`. Look only for
  template text that is new. Never edit an accepted ADR to match.
- `not compared` means the file could not be read: check it by hand.

## Rules the setup encodes
- **Supersede ADRs, never rewrite them** once accepted. Project ADRs start at 0008.
- **Every new I/O library** goes into the import-linter `forbidden_modules` list in the same
  change that adds the dependency, with an ADR reference (the decision check enforces it on
  Bitbucket pull requests).
- **A new check** is a Makefile target plus a CI step; a pre-commit hook only if it is fast
  and per-file.
- **Tests run from git hooks:** at commit `make test-affected`, the unit tests pytest-testmon
  finds affected (the first run has no data, so it runs them all); at push `make test-unit`.
  testmon follows Python code only: a test that reads a data file is caught at push.

## Common mistakes
| Mistake | Fix |
|---|---|
| Writing dev-dependency versions into `pyproject.toml` by hand | `uv add --dev …` |
| Running `backlog init` before scaffolding | Scaffold first |
| `backlog init --integration-mode mcp --agent-instructions claude` | Not allowed together; `.mcp.json` and `CLAUDE.md` come from the scaffold |
| Using the `ruff-pre-commit` mirror | Keep the local `uv run ruff` hooks, pinned once in `uv.lock` |
| Lowering `fail_under`, raising the 3 s limit or switching a check off to pass | Fix the code or the test (`work-flow:python-standards`) |
| Putting the description or other user text in Python source | Keep it in Markdown and TOML |
