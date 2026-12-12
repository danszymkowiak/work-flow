---
name: debrief
description: Use after a pull request is opened or merged, or when the user asks to debrief, capture lessons or remember what was learned. Finds what from the work would save 5 minutes or more next time (gotchas, non-obvious commands, environment quirks, dead ends), asks the user which to keep, and records them in Claude Code's auto memory, updating an existing memory instead of adding a duplicate.
---

# debrief

Turn what this piece of work taught into memory that saves time next session. The store is
Claude Code's own auto memory: one Markdown file per fact in the project's memory folder,
listed in its `MEMORY.md` index, which loads at the start of every session.

## 1. Check that auto memory is on
The memory folder's path is in this session's memory instructions. If there are none, or the
settings have `"autoMemoryEnabled": false`, say that debrief needs auto memory and stop.

## 2. Gather
Look back over the work behind the pull request:
- the pull request itself: title, description and the files it changed (`git log` and
  `git diff --stat` against its base branch);
- this session: commands that failed or had to be retried, wrong assumptions, workarounds,
  approaches abandoned and why, corrections the user made.

## 3. Pick the lessons
Keep a lesson only if knowing it up front would have saved **5 minutes or more**. Typical ones:
- **Gotchas:** a tool, API or test that behaves differently from what anyone would expect.
- **Non-obvious commands:** the flag, order or environment variable that made something work.
- **Environment quirks:** the machine, CI, network or permissions differ from the default.
- **Dead ends:** an approach that looks right and fails, with the reason.
- **User preferences:** a correction or a confirmed way of working, with the reason given.

Leave out:
- what the repository already records: code, git history, `CLAUDE.md`, ADRs, README, task notes;
- details that only mattered to this pull request;
- secrets of any kind. Record where a secret is kept, never its value.

List the candidates for the user, numbered, one line each with the time it would have saved, and
ask in one message which to keep and whether anything is missing. Wait for the answer. When
nobody is there to answer (an unattended run), keep only the lessons that clearly clear the
bar, and say in the report that the user did not choose them.

## 4. Check what memory already holds
For each lesson, read `MEMORY.md` and search the memory folder for files on the same subject
(their names, descriptions and bodies). Then decide, one of:
- **Update:** a memory covers the subject. Edit that file so it holds the new information as
  well, and adjust its line in `MEMORY.md` if the summary changed.
- **Correct:** a memory says something this work proved wrong. Fix it, or delete it if
  nothing in it still holds, and fix every other memory that repeats the old fact.
- **Add:** nothing covers it. Only then write a new file.

## 5. Write
A new memory is one file in the memory folder, named after its slug, in the format auto memory
uses:

```markdown
---
name: <short-kebab-case-slug>
description: <one line, used to decide whether the memory is relevant>
metadata:
  type: feedback | project | reference | user
---

<the fact>

**Why:** <what happened that makes it true>
**How to apply:** <what to do differently next time>
```

Add one line for it to `MEMORY.md`: `- [Title](file.md) — hook`. Link related memories in the
body with `[[their-name]]`. Write dates as absolute dates, not "today" or "last week".

Debrief writes only in the memory folder. The repository's `git status` stays as it was.

## Report
One line per lesson: updated, corrected, added or left out, and the file it went to.
