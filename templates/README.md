# Repo templates

Files to copy into a code repository. Claude Code does not load anything from this folder;
the repository that adopts a template owns it from then on.

| Template | Copy to | Notes |
|---|---|---|
| `CLAUDE.md` | `CLAUDE.md` | Fill in every `<...>`; keep it about ten lines. |
| `rules/pipelines.md`, `rules/tests.md` | `.claude/rules/` | Adjust the `paths` frontmatter to the repository's layout. |
| `settings.json` | `.claude/settings.json` | Keeps auto memory on (the `debrief` skill records lessons there) and enables `work-flow`; set the marketplace URL. Applies once the folder is trusted. |
| `backlog-config-snippet.yml` | merge into `backlog/config.yml` | Definition of Done items for every new task. |
| `scripts/backlog_lint.py` | `scripts/backlog_lint.py` | Fails (exit 1) when a task is In Progress without acceptance criteria. Needs the work-flow package: the plain-copy install's `.claude/work-flow/lib`, or `WORK_FLOW_LIB` set to the plugin's `lib` folder. Run it in the check script or CI. |
| `scripts/decision_check.py` | `scripts/decision_check.py` | `--base <branch>`: fails (exit 1) when the branch changes dependencies (`pyproject.toml` dependency sections, `requirements*.txt`) or import-linter contracts without a changed `docs/decisions/*.md` or `ADR NNNN` in a commit message. Finds the package like `backlog_lint.py`. |
| `bitbucket-pipelines-snippet.yml` | merge into `bitbucket-pipelines.yml` | Pull request checks: diff-cover with branch coverage, a PR size warning (`PR_SIZE_WARN_LINES`, default 400) and the decision check. Add `diff-cover` to the dev dependencies. |
| `semgrep/work-flow.yml` | `semgrep/work-flow.yml` | Run with `semgrep --config semgrep/work-flow.yml`; `work-flow.py` next to it holds the fixtures (`semgrep --test semgrep`). |
