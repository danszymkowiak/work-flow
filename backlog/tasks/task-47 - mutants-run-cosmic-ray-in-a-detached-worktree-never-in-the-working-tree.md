---
id: TASK-47
title: 'mutants: run cosmic-ray in a detached worktree, never in the working tree'
status: To Do
assignee: []
created_date: '2026-12-13 09:11'
labels: []
milestone: m-6
dependencies: []
ordinal: 52000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Step 3 runs cosmic-ray in the repository, so for the whole run real source files hold mutants: the stop-check hook failed on a live mutant, nothing could be edited, an interrupted run left a mutant in a domain module, and a commit made mid-run (pre-commit stashes the tree) can capture or clobber a mutant (seen in this repo, 2026-12-13). Run init/exec/dump from git worktree add --detach <tmp>/wt HEAD (copy uncommitted pyproject.toml/uv.lock in, uv sync), then git worktree remove. Note: the sandbox makes .git/worktrees read-only, so worktree add/remove run unsandboxed. Document resuming: re-run exec on the same session.sqlite in a fresh worktree. Source: personal-finances test-bed feedback, 2026-12-13.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 Check in tests/integration/test_skills.py passes: mutants SKILL.md step 3 creates a detached worktree outside the repository, runs init/exec/dump from it and removes it
- [ ] #2 Same check: SKILL.md says how to resume an interrupted run and that worktree add/remove need the sandbox off
- [ ] #3 Trial: a /work-flow:mutants run on this repo leaves git status --porcelain identical before and after, and git worktree list shows no leftover
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->
