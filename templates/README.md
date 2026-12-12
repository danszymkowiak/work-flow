# Repo templates

Files to copy into a code repository. Claude Code does not load anything from this folder;
the repository that adopts a template owns it from then on.

| Template | Copy to | Notes |
|---|---|---|
| `CLAUDE.md` | `CLAUDE.md` | Fill in every `<...>`; keep it about ten lines. |
| `rules/pipelines.md`, `rules/tests.md` | `.claude/rules/` | Adjust the `paths` frontmatter to the repository's layout. |
| `settings.json` | `.claude/settings.json` | Keeps auto memory on (the `debrief` skill records lessons there) and enables `work-flow`; set the marketplace URL. Applies once the folder is trusted. |
| `backlog-config-snippet.yml` | merge into `backlog/config.yml` | Definition of Done items for every new task. |
| `semgrep/work-flow.yml` | `semgrep/work-flow.yml` | Run with `semgrep --config semgrep/work-flow.yml`; `work-flow.py` next to it holds the fixtures (`semgrep --test semgrep`). |
