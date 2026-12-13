---
id: TASK-43
title: Semgrep in the templates works in the sandbox
status: To Do
assignee: []
created_date: '2026-12-13 07:19'
updated_date: '2026-12-13 09:11'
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
- [ ] #1 make semgrep passes in a Claude Code sandboxed shell with no network access
- [ ] #2 Check in tests/integration/test_templates.py passes: every semgrep call in the templates sets a temp XDG_CONFIG_HOME, --metrics=off and --disable-version-check
- [ ] #3 make check passes
- [ ] #4 make semgrep sets SEMGREP_SETTINGS_FILE, SEMGREP_LOG_FILE and SEMGREP_VERSION_CACHE_PATH to a temp path; the test_templates.py check covers them
- [ ] #5 semgrep --test in the templates runs without semgrep.dev and without the multiprocessing forkserver (single job, if semgrep has such an option; else documented as needing the sandbox off in TASK-44)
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
<!-- SECTION:NOTES:END -->
