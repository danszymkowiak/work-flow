---
name: tidyup
description: Tidy a repository at the end of a stretch of work - offer to delete or ignore stray files, remove merged branches and stale worktrees, bring the backlog up to date (check off met criteria, close finished tasks, merge overlapping ones), then run work-flow:mutants on the changes since its last run. Every removal is listed first and waits for the user's yes. Run only when the user invokes /work-flow:tidyup.
disable-model-invocation: true
---

# tidyup

## Overview
The end of a stretch of work leaves debris: scratch files nobody committed, branches already
merged, worktrees whose work is done, backlog tasks the merged work finished. This skill
finds them, lists every removal in one proposal and removes only what the user says yes to.
Then it brings the backlog up to date and ends with a mutation testing run.

Steps 1-4 only look: they run read-only commands and remove nothing. Run every command from
the root of the repository's main worktree.

## Steps
1. **Main branch.** `git symbolic-ref --short refs/remotes/origin/HEAD` prints
   `origin/<main>`; without a remote HEAD, take `main` or `master`, whichever exists
   locally. Note the current branch (`git branch --show-current`) and the current worktree
   (`git rev-parse --show-toplevel`): neither is ever proposed for removal, and neither is
   `<main>`.
2. **Stray files.** `git ls-files --others --exclude-standard` lists the untracked files
   that are not ignored. Leave out the ones that belong to open work or to another
   repository: every path at or under a worktree path from `git worktree list --porcelain`
   (a worktree nested in this one), every path at or under a folder holding its own `.git`
   (a nested repository: `find . -mindepth 2 -name .git -not -path './.git/*'`), files under
   `backlog/` (a task not yet committed), and files whose path an open task names
   (`backlog search "<path>" --type task --exclude-status Done --plain`). For each of the
   rest, note its size and age (`du -sh <path>`; `stat -c %y <path>`, or `stat -f %Sm <path>`
   on macOS) and propose one of delete, ignore or leave:
   - **leave** is the default for a file holding content only a person made
     (notes, data, a draft);
   - **ignore** suits a file the tools make again (a cache, build output, a local setting);
   - **delete** suits a one-off the tools make again, or an empty file. Deleting cannot be
     undone: the file is untracked, so git holds no copy.

   A file whose name looks secret (`.env*`, `*.pem`, `*.key`, `*credential*`, `*secret*`)
   is proposed only for ignore or leave, never for delete. A directory listed whole
   (`dir/`) is one entry of its own.
3. **Merged branches.** `git branch --merged <main>` lists the local branches whose commits
   are all in `<main>` (`*` marks the current branch, `+` one checked out in another
   worktree). Leave out `<main>`, the current branch and every branch an open task mentions
   (`backlog search "<branch>" --type task --exclude-status Done --plain`). Each one left is
   proposed for removal. A branch whose upstream is gone (`[gone]` in `git branch -vv`) but
   which is not in the merged list was probably squash-merged: list it apart, as unmerged,
   with `git log --oneline <main>..<branch>`. Never propose an unmerged branch as a plain
   removal: it is listed apart and goes only with an explicit yes for that branch.
4. **Stale worktrees.** `git worktree list --porcelain` lists each worktree with its
   `branch`, or `detached`, and `prunable` or `locked`. Leave out the main worktree and the
   current one. A worktree is stale when its folder is gone (`prunable`), or its branch is in
   the step 3 list, or its branch's upstream is gone. A detached worktree is kept, and so is
   a locked one, even when its folder is gone: `/work-flow:mutants` runs cosmic-ray in a
   detached worktree at `<tmp>/wt` under a `mktemp -d` folder, and removing it ends that
   run. Never propose a detached worktree, whatever its path. For each stale worktree,
   `git -C <path> status --porcelain --ignored` shows what removing it would lose: changes,
   untracked files and ignored files (`!!` lines). Ignored caches and build output
   (`__pycache__/`, `.venv/`, `.pytest_cache/`, `node_modules/`, `dist/`) count as clean.
   Any other ignored file (a local `.env`, notes, data) is listed as would be lost, and the
   worktree counts as one with changes. Never propose a worktree with changes as a plain
   removal: it is listed apart, with what would be lost, and goes only with an explicit yes
   for that worktree.
5. **Confirm.** Show one proposal holding every removal, in groups: stray files to delete
   (each with its size and age, under the warning that deleting cannot be undone), stray
   files to ignore, merged branches, stale worktrees, and apart from them the unmerged
   branches and the worktrees with changes, each with what would be lost. Also list what is
   kept and why (open work, left, nested repository, detached or locked worktree, named by
   an open task). Then ask the user with AskUserQuestion, each question in its own call:
   - the stray files: which to delete and which to ignore (all as proposed, some, or none);
   - the merged branches and stale worktrees: all, some (the user names which), or none;
   - each unmerged branch, one call per branch;
   - each worktree with changes, one call per worktree.

   Nothing found: say so and go to step 7.
6. **Remove.** Never remove anything the user did not say yes to. In this order, so a
   branch is no longer checked out when it is deleted:
   - worktrees: `git worktree remove <path>` with the sandbox off (the sandbox makes
     `.git/worktrees` read-only). For an approved worktree whose folder is gone, first run
     `git worktree prune --dry-run`. If it lists the approved paths and nothing else, run
     `git worktree prune` with the sandbox off. If it lists any other path (a detached or
     locked worktree is kept even when its folder is gone), run
     `git worktree remove --force <path>` with the sandbox off for each approved path only.
     Use `git worktree remove --force <path>` on a folder that is still there only for a
     worktree with changes the user gave an explicit yes for.
   - branches: `git branch -d <branch>` for a merged one. Use `git branch -D <branch>` only
     for an unmerged branch the user gave an explicit yes for. If `-d` refuses, report it and
     keep the branch: never fall back to `-D` without that branch's explicit yes.
   - stray files: `rm <path>` for the files to delete, and `rm -r <path>` only for a
     directory the user said yes to by itself. For the files to ignore, append the path to
     `.git/info/exclude` when only this clone has it, and to `.gitignore` only when it is
     tool output every clone produces.

   Check the result: `git worktree list`, `git branch` and `git status --short` no longer
   show what was removed.
7. **Backlog.** Review the open tasks only: `backlog task list --exclude-status Done
   --plain`; never pull in archived or Done tasks. For each, `backlog task view <id>
   --plain`, and compare its acceptance criteria with the merged work. For each criterion
   the merged work meets, find its evidence: a test that checks it, or the diff that does it
   (`git log -p <main> -- <file>`). A commit subject alone is not evidence. A task with
   every criterion met is proposed for closing. Two open tasks overlapping (the same change,
   or one's criteria inside the other's) are proposed for merging: the criteria the kept
   task lacks move into it (`--ac`), and the other is closed with a final summary naming the
   kept task. List the check-offs, each with its evidence, the closes and the merges, and
   wait for the user's yes before any of them. Then, for what the user said yes to:
   `backlog task edit <id> --check-ac <n> --append-notes "AC #<n>: <evidence>"`, and
   `backlog task edit <id> --final-summary "<what was done, which commits>" -s Done`.
8. **Mutants.** End with `work-flow:mutants` on the changes since its last run. It is
   manual-only, so the model cannot invoke it through the Skill tool. Instead, read its
   SKILL.md in the plugin's `skills/mutants/` folder and follow it from its step 1, in this
   session. It covers what changed since its `.mutants.json` marker and ends at once when no
   Python module changed. Its own rules hold: it checks only committed code, and it runs
   cosmic-ray in a detached worktree outside the repository, which step 4 keeps.

## Report
End with: what was removed (files, branches, worktrees), what was ignored, what was kept
and why, the tasks with criteria checked off, the tasks closed and merged, and the mutants
summary.
