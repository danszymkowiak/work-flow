---
id: TASK-58
title: 'Inbox: questions for the user'
status: Done
assignee: []
created_date: '2026-12-13 09:48'
updated_date: '2026-12-13 21:45'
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

created: 2026-12-13 09:59
---
TASK-46.3 (done, FYI plus a question): the scaffold's core-is-pure contract now forbids pathlib as listed, which also blocks the pure PurePath/PurePosixPath, even in type hints. This repo's own domain uses PurePosixPath (test_guard.py, decision_check.py) and its pyproject keeps the old 5-module list. Options: (a) keep pathlib forbidden in the template and leave this repo's contract as is, (b) keep it forbidden and give this repo the same list, moving its PurePosixPath use to plain str, (c) allow pathlib for pure paths in both. I recommend (a) for now, because a scaffolded project starts with no core code and the rule is easy to loosen later, while (b) changes working code for no reported problem. Answer with a letter; (b) or (c) becomes a new task.
---

created: 2026-12-13 12:02
---
TASK-56: criterion #3 asks for a trial of /work-flow:endlesstask on examples/sample_repo with two ready tasks (one subagent per task, each diff reviewed from the main session, one commit per task). Options: (a) count the run of 2026-12-13 on this repo, which did exactly that over 20+ tasks (commits b3b21f8 to bdc8b5d), (b) run a separate sample_repo trial. I recommend (a) because it exercised every part #3 checks on real tasks, at greater length than two sample tasks; the written-up procedure in SKILL.md came from it.
---

created: 2026-12-13 12:13
---
TASK-50: criterion #4 is a trial of /work-flow:inbox with AskUserQuestion (two separate questions, answers recorded, inbox Done), which needs you. Options: (a) run /work-flow:inbox on this inbox (TASK-58) as the trial, (b) a sample_repo copy with two planted questions. I recommend (a) because these questions need answers anyway; it then answers this very question last (say the trial counts if it worked).
---

created: 2026-12-13 21:44
---
Answer to TASK-44: (a), the user runs the trial in a sandboxed session; later, waits on TASK-73.
---

created: 2026-12-13 21:44
---
Answer to TASK-46.3: (a), keep pathlib forbidden in the template and leave this repo's contract as is.
---

created: 2026-12-13 21:44
---
Answer to TASK-56: (a), count the 2026-12-13 runs on this repo (b3b21f8 to bdc8b5d, and TASK-61 to TASK-72) as the trial for #3.
---

created: 2026-12-13 21:45
---
Answer to TASK-50: (a), the /work-flow:inbox session of 2026-12-13 on this inbox (4 questions, one AskUserQuestion call each, answers recorded, inbox Done) counts as the trial for #4.
---
<!-- COMMENTS:END -->
