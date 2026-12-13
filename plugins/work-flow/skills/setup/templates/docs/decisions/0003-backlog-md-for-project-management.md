# 0003. Backlog.md for project management

- **Status:** Accepted
- **Date:** __DATE__
- **Source:** project setup

## Context
The roadmap and open questions describe what to do, but not in a form that can be sequenced, assigned and tracked. Much of the work is done by agents, so the task list must be readable and editable by agents as well as people.

## Decision
Use [Backlog.md](https://github.com/MrLesk/Backlog.md) to manage the project. Tasks, milestones and drafts live as Markdown files in `backlog/` and are changed only through Backlog's MCP server (registered in `.mcp.json`) or its CLI. Roadmap phases are milestones; work within a phase is tasks with explicit dependencies.

Architecture decisions stay in `docs/decisions/` ([0001](0001-record-decisions-as-adrs.md)), not in Backlog.md's own decisions folder, so that there is one decision record.

## Alternatives considered
- **GitHub Issues and Projects:** not in the repository, so harder for agents to read offline and not versioned with the docs.
- **Checklists in `roadmap.md`:** no status, dependencies or ownership.

## Consequences
- Plans are versioned in git alongside the docs they implement.
- `CLAUDE.md` tells agents to use Backlog's MCP tools or CLI rather than editing task files directly.
