---
id: TASK-43
title: Semgrep in the templates works in the sandbox
status: Done
assignee: []
created_date: '2026-12-13 07:19'
updated_date: '2026-12-13 09:23'
labels: []
milestone: m-6
dependencies: []
ordinal: 43000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
In Claude Code's sandbox, semgrep writes to ~/.semgrep and calls semgrep.dev even with a local config. The semgrep calls in the setup templates (Makefile, .pre-commit-config.yaml) and this repo's Makefile should point XDG_CONFIG_HOME at a temp folder and turn off network calls (--disable-version-check alongside --metrics=off). Found in a test-project trial of the setup skill.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 make semgrep passes in a Claude Code sandboxed shell with no network access
- [x] #2 Check in tests/integration/test_templates.py passes: every semgrep call in the templates sets a temp XDG_CONFIG_HOME, --metrics=off and --disable-version-check
- [x] #3 make check passes
- [x] #4 make semgrep sets SEMGREP_SETTINGS_FILE, SEMGREP_LOG_FILE and SEMGREP_VERSION_CACHE_PATH to a temp path; the test_templates.py check covers them
- [x] #5 semgrep --test in the templates runs without semgrep.dev and without the multiprocessing forkserver (single job, if semgrep has such an option; else documented as needing the sandbox off in TASK-44)
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Absorbed item A4 of the personal-finances feedback (2026-12-13): semgrep writes ~/.semgrep settings and logs; --test contacts semgrep.dev and its forkserver needs a Unix socket the sandbox blocks.

Not run in a real Claude Code sandbox (session unsandboxed). #1 verified under bwrap --ro-bind / / --unshare-net with read-only HOME: new make semgrep exits 0, old one fails on ~/.semgrep. #2/#5 interpretation: 'semgrep --test' (Python, multiprocessing forkserver, no -j option) replaced by 'semgrep test' (compiled runner; strace: no sockets, no writes; still exits 1 on a failing fixture). 'semgrep test' rejects --metrics=off and --disable-version-check, so the check requires the wrapper on every call but those two flags only on scan calls. Risk: semgrep help marks 'semgrep test' EXPERIMENTAL and semgrep is unpinned above; if it changes, fall back to --test with the sandbox off (documented in TASK-44). The pre-commit semgrep hook now needs bash (scripts/semgrep.sh).
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
New template scripts/semgrep.sh runs semgrep with XDG_CONFIG_HOME, SEMGREP_SETTINGS_FILE, SEMGREP_LOG_FILE and SEMGREP_VERSION_CACHE_PATH in a temp folder removed on exit. Template Makefile, pre-commit hook and repo Makefile go through it; scans add --metrics=off --disable-version-check; fixture tests use 'semgrep test' (no forkserver, no network). Three new checks in test_templates.py.
<!-- SECTION:FINAL_SUMMARY:END -->
