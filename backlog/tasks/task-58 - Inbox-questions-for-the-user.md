---
id: TASK-58
title: 'Inbox: questions for the user'
status: To Do
assignee: []
created_date: '2026-12-13 09:48'
updated_date: '2026-12-13 09:48'
labels:
  - inbox
dependencies: []
ordinal: 63000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Questions from an unattended endlesstask run. Answer in the comments, then mark this task Done; every task that waits on it becomes ready again.
<!-- SECTION:DESCRIPTION:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Comments

<!-- COMMENTS:BEGIN -->
created: 2026-12-13 09:48
---
TASK-44: criterion #5 needs /work-flow:setup run on a fresh folder inside a sandboxed Claude Code session until make check passes; this run was not sandboxed. Please also run, right after step 3: stat -c %F .mcp.json .claude/settings.json; find . -type c; and check whether ~/.cache/uv is writable. Options: (a) you run the trial in a sandboxed session and comment the output, (b) accept the bwrap stand-in and move #5 to the manual checks of TASK-27. I recommend (a) because only the real sandbox shows the placeholder's form (TASK-42 depends on it), whether settings.local.json is covered too, and whether uv can write its cache.
---
<!-- COMMENTS:END -->
