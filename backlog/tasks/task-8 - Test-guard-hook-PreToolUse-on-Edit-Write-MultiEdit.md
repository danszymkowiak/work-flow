---
id: TASK-8
title: Test guard hook (PreToolUse on Edit|Write|MultiEdit)
status: To Do
assignee: []
created_date: '2026-12-12 10:33'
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
- [ ] #1 Tests cover: new test file allowed; edit of a test existing on base blocked with exit 2; override file allows; non-test file allowed; no git repo allows with a warning
- [ ] #2 Pure-addition edits (old content kept) to an existing test are allowed
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->
