---
id: TASK-8
title: Test guard hook (PreToolUse on Edit|Write|MultiEdit)
status: Done
assignee: []
created_date: '2026-12-12 10:33'
updated_date: '2026-12-12 10:46'
labels: []
milestone: m-1
dependencies: []
priority: high
type: feature
ordinal: 8000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Applies to paths under tests/ or named test_*.py / *_test.py. Allows creating new test files and adding to them. Blocks editing or deleting content of a test file that exists on the base branch (QKIT_BASE_BRANCH, default origin/main; check with git cat-file -e <base>:<path>). Override: file .qkit/allow-test-edits in the repo root (gitignored) lets edits through; the block message says how to create it. If git or the base branch is unavailable: allow, with a warning on stderr. Hook reads JSON on stdin, exits 0 to allow, 2 with a short reason on stderr to block; verify the input format against the current hooks docs. The decision is pure (domain); git is an adapter.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Tests cover: new test file allowed; edit of a test existing on base blocked with exit 2; override file allows; non-test file allowed; no git repo allows with a warning
- [x] #2 Pure-addition edits (old content kept) to an existing test are allowed
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 make check passes
- [x] #2 claude plugin validate . passes (once the plugin manifests exist)
- [x] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Hook input checked against code.claude.com/docs/en/hooks (2026-12-12): Edit has file_path (absolute), old_string, new_string, replace_all; Write has file_path, content; exit 2 blocks with stderr as reason. MultiEdit is not documented on the hooks page any more; support kept (harmless), matcher may list it.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
work-flow hook test-guard. Pure rules in domain/test_guard.py (test path detection, pure-addition check = old lines kept in order, verdict), use case application/guard_edit.py (asks git only for test files), adapters/git.py (rev-parse toplevel, verify base commit, cat-file -e). Unreadable input, no repo or missing base allow with a warning. Integration tests on real git repos cover all criteria plus a shell run via uv. .qkit/ gitignored. Wiring into hooks.json is TASK-10.
<!-- SECTION:FINAL_SUMMARY:END -->
