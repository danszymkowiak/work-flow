# work-flow
Claude Code plugin with shared hooks, agents, skills and repo templates for agentic coding quality.

Start with the [vision](docs/vision.md). Work is tracked in [`backlog/`](backlog/) with [Backlog.md](https://github.com/MrLesk/Backlog.md).

## Repository layout

```
README.md              overview, layout and licensing
CONTRIBUTING.md        contribution and sign-off rules
Makefile               every check; `make check` runs them all
docs/
  vision.md            problem, users, non-goals
  architecture.md      how the code is organized
  roadmap.md           phases (Backlog milestones)
  open-questions.md    unresolved questions
  decisions/           Architecture Decision Records (index: docs/decisions/README.md)
backlog/               tasks and milestones, managed with the backlog CLI
src/work_flow/       the Python package, in layers (ADR 0004):
  domain/              pure core, no I/O
  application/         use cases and the ports they need
  adapters/            port implementations: files, network, databases
  entrypoints/         CLI
  bootstrap.py         composition root
tests/                 unit/ (default) and integration/ (marked)
```

## Development
Needs uv, make and the Claude Code CLI (`claude`, for `make plugin`). Run `make setup` once,
then `make check`. See [CONTRIBUTING.md](CONTRIBUTING.md).

## License
Code is licensed under [Apache-2.0](LICENSE). Documentation is licensed under
[CC-BY-4.0](LICENSE-docs).
