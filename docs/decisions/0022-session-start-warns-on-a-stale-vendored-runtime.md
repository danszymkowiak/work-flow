# 0022. A SessionStart hook warns when a project's vendored runtime differs from the plugin's

- **Status:** Accepted
- **Date:** 2026-12-13
- **Source:** TASK-65; feedback from an endlesstask trial in another project, 2026-12-13

## Context
The setup skill copies the plugin's runtime into a project's `.claude/work-flow/lib` ([ADR 0012](0012-runtime-packaging-and-hook-launcher.md), [ADR 0015](0015-setup-skill-single-template-source.md)), for the scripts the project runs itself. After a plugin update the copy fell behind, and nothing said so until someone checked by hand.

## Decision
- **A stamp marks a vendored runtime.** `scaffold.py` writes `.claude/work-flow/lib/STAMP`, the content hash of the `work_flow` it copied, whenever it copies the runtime. The hash is defined once, in `work_flow.domain.runtime_stamp` (sorted POSIX paths, `__pycache__` and `.pyc` left out, CRLF read as LF); `scaffold.py` imports it from the plugin's own runtime.
- **A SessionStart hook compares.** `work-flow hook session-start` runs at every session start, clear and compact. When the project has a STAMP, it hashes the project's copy and the plugin's runtime and, when they differ, tells the user (`systemMessage`) and the session (`additionalContext`) to run `scaffold.py runtime <project>`, with the full command. It hashes the copy rather than trusting STAMP, so a copy edited by hand or half refreshed is caught too.
- **Silent** when the hashes match, when the project has no STAMP (this repository, or a project set up before the stamp), and in a plain-copy install (`work-flow sync`), where the plugin's runtime is the project's copy. It always exits 0; a check that cannot run says so in a `systemMessage`.
- **`scaffold.py runtime DEST`** replaces only `lib/work_flow` and rewrites STAMP, nothing else from the templates.

## Alternatives considered
- **A plugin version number in the stamp:** the plugin manifest has none, and a version would miss a copy edited by hand.
- **Comparing STAMP alone with the plugin's hash:** cheaper, but misses an edited or half-refreshed copy.
- **Refreshing automatically at session start:** writes into the user's tree without asking, and the change still needs a commit.

## Consequences
- Every session start in a project with a STAMP reads two small trees; projects without one pay nothing.
- `scaffold.py runtime` deletes the old copy before copying the new one; making that swap safe is TASK-68.
