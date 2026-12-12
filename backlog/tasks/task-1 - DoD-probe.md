---
id: TASK-1
title: 'Inbox: questions for the user'
status: Done
assignee: []
created_date: '2026-12-12 10:33'
updated_date: '2026-12-12 18:36'
labels:
  - inbox
dependencies: []
priority: high
ordinal: 1000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Questions from unattended runs. Answer in the comments, then mark this task Done; every task waiting on it becomes ready again.
<!-- SECTION:DESCRIPTION:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Comments

<!-- COMMENTS:BEGIN -->
author: @claude
created: 2026-12-12 10:34
---
TASK-4: How should the installed plugin (and the scripts copied into other repos as templates) reach the work_flow code, given the work machine can't install packages? Options: (a) a make target copies the stdlib-only runtime modules of src/work_flow into plugins/qkit/lib/ (and into templates), checked in, with a CI check that fails on drift; hook commands run python3 ${CLAUDE_PLUGIN_ROOT}/scripts/<hook>.py, a 5-line shim that puts lib/ on sys.path. (b) hook commands run 'uvx --from git+<repo> work-flow ...', which needs uv and network on the work machine. (c) write the plugin scripts as standalone stdlib files outside the layered package. I recommend (a): the code stays layered and tested in src/ and runs anywhere with python3.
---

author: @claude
created: 2026-12-12 10:34
---
TASK-4: Which Python version must the runtime code support? The scaffold pins >=3.14 (ADR 0005); the plan says 3.11+ because the work machine may have an older python3. Options: (a) keep developing on 3.14, set requires-python >=3.11, ruff target-version py311 and mypy python_version 3.11, and add 3.11 to the CI matrix (a new ADR superseding the version part of 0005); (b) keep >=3.14 everywhere. I recommend (a) unless you know the work machine has 3.14. If it has something other than 3.11, tell me which.
---

author: @claude
created: 2026-12-12 10:34
---
TASK-15, TASK-17: The plan says design-options and groom 'start from the draft already written', but neither draft is in this repo. Options: (a) paste them, or give me their path; (b) I write both from the plan's bullets alone. I recommend (a), so the work already done isn't lost.
---

author: @claude
created: 2026-12-12 11:10
---
Commit critic (no task): twice (TASK-8 and TASK-22 commits) the critic blocked with no finding because Bash was unavailable in its hook context; both commits went through unchanged on retry. Its rules say block only on a verified finding. Options: (a) add a line to .claude/commit-critic.md: if it cannot run commands or read files, allow and say the review could not run; (b) leave it and keep retrying. I recommend (a), but it loosens a reviewer, so it is your call; I did not change it.
---

created: 2026-12-12 18:28
---
Answers (user, 2026-12-12):
1. TASK-4: option (a), vendored lib/ copy with a drift check. The target (work) machine is Windows, not Linux: same approach, but hook commands, paths and the plugin/hook install location must work on Windows.
2. TASK-4: Python floor 3.13.
3. TASK-15: design-options is the existing brainteam skill (~/.claude/skills/brainteam). TASK-17: drop the SQLite memory store / QKIT_MEMORY_CMD idea; groom instead triggers Claude Code's built-in MEMORY.md memory handling at specific times.
4. Commit critic: option (a), applied to .claude/commit-critic.md.
---

created: 2026-12-12 18:36
---
Follow-up (user, 2026-12-12): groom is renamed debrief (TASK-17). It runs after a PR, asks what is worth remembering (lessons that save 5+ min, such as gotchas) and updates existing memories or records new ones. It is written here. TASK-16's memory-report code is removed by a new cleanup task. brainteam ships in the plugin as TASK-15, and the user removes their personal copy once the plugin is installed.
---
<!-- COMMENTS:END -->
