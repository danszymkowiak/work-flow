---
id: TASK-73
title: 'Run the /work-flow:setup trial in a sandboxed Claude Code session (TASK-44 #5)'
status: To Do
assignee: []
created_date: '2026-12-13 21:44'
updated_date: '2026-12-23 10:48'
labels:
  - owner
milestone: m-6
dependencies:
  - TASK-84
ordinal: 78000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
In a sandboxed Claude Code session, on a fresh empty folder:
1. Run /work-flow:setup until make check passes (note any step that needed the sandbox off).
2. Right after scaffold step 3, run: stat -c %F .mcp.json .claude/settings.json; find . -type c
3. Check whether ~/.cache/uv is writable: test -w ~/.cache/uv && echo writable
4. Note whether all of .claude/ or only the settings files are read-only.
Paste the outputs as a comment on TASK-44 (backlog task edit 44 --comment "..."), then mark this task Done.
<!-- SECTION:DESCRIPTION:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->
