---
id: TASK-42
title: 'scaffold.py: report sandbox placeholders as blocked, not skipped'
status: Done
assignee: []
created_date: '2026-12-13 07:19'
updated_date: '2026-12-13 09:16'
labels: []
milestone: m-6
dependencies: []
ordinal: 42000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Inside Claude Code's sandbox, placeholders stand in for .mcp.json and .claude/settings.json, so scaffold.py lists them as 'skipped (exists)' and the files are silently never written. It should report a placeholder as blocked by the sandbox so the setup can write it outside the sandbox. Confirm the placeholder's real form in the sandbox first (expected: an empty character device bound over the path). Found in a test-project trial of the setup skill.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Unit test in plugins/work-flow/skills/setup/test_scaffold.py passes: a placeholder target is listed as blocked by the sandbox, not as skipped
- [x] #2 Unit test passes: a target with real content is still listed as skipped (exists)
- [x] #3 make check passes
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [x] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Placeholder form NOT confirmed in a real sandbox (the run was not sandboxed); detection uses S_ISCHR, the expected /dev/null bind. Confirm with stat -c %F in TASK-44's sandbox trial. Exit code stays 0 when files are blocked: the setup skill reads the 'blocked by the sandbox' lines (TASK-44 #3). New test carries skipUnless(posix) (needs /dev/null); the test guard flags it as a weakened test, a known false positive tracked in TASK-51.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
scaffold.py lists a target that is a character device (the sandbox's /dev/null placeholder) as 'blocked by the sandbox', not 'skipped (exists)'; output moved to _report(). Two new unit tests in test_scaffold.py. Placeholder form still to be confirmed in TASK-44's sandbox trial.
<!-- SECTION:FINAL_SUMMARY:END -->
