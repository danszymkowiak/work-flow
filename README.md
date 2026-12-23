# work-flow
Claude Code plugin with shared hooks, agents, skills and repo templates for agentic coding quality.

Start with the [vision](docs/vision.md). Work is tracked in [`backlog/`](backlog/) with [Backlog.md](https://github.com/MrLesk/Backlog.md).

## Repository layout

```
README.md              overview, install modes, probe, licensing
CONTRIBUTING.md        contribution and sign-off rules
Makefile               every check; `make check` runs them all
docs/
  vision.md            problem, users, non-goals
  architecture.md      how the code is organized
  roadmap.md           phases (Backlog milestones)
  open-questions.md    unresolved questions
  decisions/           Architecture Decision Records (index: docs/decisions/README.md)
backlog/               tasks and milestones, managed with the backlog CLI
.claude-plugin/        marketplace manifest (marketplace `work-flow`)
plugins/work-flow/          the plugin: skills, agents, hooks
plugins/work-flow-probe/    one skill and one logging hook, for the probe
examples/              sample repository for trying skills and templates
templates/             files code repositories copy and then own (see templates/README.md)
src/work_flow/       the Python package, in layers (ADR 0016):
  domain/              pure core, no I/O
  workflows/           use cases and the ports they need
  io/                  port implementations: files, processes, git
  entrypoints/         CLI
  wiring.py            composition root
tests/                 unit/ (default) and integration/ (marked)
```

## Install

The plugin is `work-flow`; this repository is also its marketplace. Use the first mode that works
on your machine (see [Probe](#probe)).

1. **Marketplace:**
   ```bash
   claude plugin marketplace add <path or URL of this repository>
   claude plugin install work-flow@work-flow
   ```
   Skills run as `/work-flow:<skill>`.
2. **Plugin folder:** copy `plugins/work-flow/` to `~/.claude/skills/work-flow/` (every project) or to
   `<repo>/.claude/skills/work-flow/` (one repository; it loads only once you trust the folder).
   Skills run as `/work-flow:<skill>`. For one session only: `claude --plugin-dir plugins/work-flow`.
3. **Plain copy:** `python plugins/work-flow/scripts/work-flow.py sync --target <repo>` (Python 3.13 or
   newer, nothing to install; `py -3` instead of `python` on Windows) copies the skills and agents into
   `<repo>/.claude/`, the scripts into `<repo>/.claude/work-flow/`, and merges the hooks into
   `<repo>/.claude/settings.json`. Add `--dry-run` to see the changes first. Skills run as
   `/<skill>`. Running it is safe twice; it never changes files it did not create.

## Python typing, validation and tests

The `python-standards` skill holds the standards; it loads when Claude works on Python data models,
validation, types or tests. Most of them are checks, not advice:

| When | What runs | On a finding |
|---|---|---|
| After each edit of a Python file | `ruff check` on that file, unused imports left out, nothing rewritten | Claude sees it |
| Before Claude finishes | `scripts/check.sh --fast`, or the project's mypy where there is no script | Errors in changed files block, at most 3 times in a row; others are shown to you once |
| Before Claude finishes, and at push | the type guard: new `type: ignore`, `cast`, or loosened mypy and ruff settings | Blocks once at stop; asks you at push |
| In CI | `make type-guard`, with the lint, types and semgrep targets | Fails |

The hooks use the project's own ruff and mypy, and do nothing where there is no Python, no such tool or
no configuration for it. An exception to the type guard needs a line with your reason in
`.work-flow/type-reasons`.

- New repository: `/work-flow:setup` includes the checks.
- Existing repository: `/work-flow:setup-typing` shows the diff, merges the settings after your yes,
  and reports existing violations without fixing them.

## Probe

A five-minute check to run on the work machine before installing anything else. It uses the
`work-flow-probe` plugin (in this marketplace): one skill and one `SessionStart` hook that appends a
line to `~/.work-flow-probe.log`. Before anything is pulled onto the work machine, get an explicit
OK from infosec or compliance.

1. **Settings sources.** In a Claude Code session, run `/status`. Note which setting sources
   are listed and whether managed (organization) settings are present: managed settings can
   block plugins, marketplaces and skills-directory plugins.
2. **Marketplace mode.**
   ```bash
   claude plugin marketplace add <path or URL of this repository>
   claude plugin install work-flow-probe@work-flow
   ```
   Expected: `Successfully added marketplace: work-flow` and
   `Successfully installed plugin: work-flow-probe@work-flow`. Start a new session and run
   `/work-flow-probe:probe`. Expected reply: `work-flow-probe skill is loaded.` Then
   `tail -1 ~/.work-flow-probe.log` shows `<time> work-flow-probe hook ran in <dir>`.
   Remove it afterwards with `claude plugin uninstall work-flow-probe@work-flow`.
3. **Plugin folder mode.** `cp -r plugins/work-flow-probe ~/.claude/skills/work-flow-probe`, start a new
   session, and run `/work-flow-probe:probe`. Expected: the same reply and a new log line. Remove
   the folder afterwards. (Also try `claude --plugin-dir plugins/work-flow-probe` for a single
   session.)
4. **Plain copy mode.** In a scratch git repository:
   `python plugins/work-flow/scripts/work-flow.py sync --plugin plugins/work-flow-probe --target <scratch repo>`. Expected:
   `create: .claude/skills/probe/SKILL.md`, `create: .claude/settings.json` and
   `create: .claude/work-flow/manifest.json`. Start a session in the scratch repository and run
   `/probe`. Expected: the same reply and a new log line.

Record which modes loaded the skill and which ran the hook. If none did, stop: the kit needs
admin approval before it can be used on that machine.

## Development
Needs uv, make and the Claude Code CLI (`claude`, for `make plugin`). Run `make setup` once,
then `make check`. See [CONTRIBUTING.md](CONTRIBUTING.md).

## License
Code is licensed under [Apache-2.0](LICENSE). Documentation is licensed under
[CC-BY-4.0](LICENSE-docs).
