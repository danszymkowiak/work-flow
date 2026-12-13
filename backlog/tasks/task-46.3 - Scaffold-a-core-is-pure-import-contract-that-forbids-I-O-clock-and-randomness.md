---
id: TASK-46.3
title: 'Scaffold a core-is-pure import contract that forbids I/O, clock and randomness'
status: Done
assignee: []
created_date: '2026-12-13 09:11'
updated_date: '2026-12-13 09:59'
labels: []
milestone: m-6
dependencies: []
parent_task_id: TASK-46
ordinal: 49000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
The generated forbidden_modules for domain/workflows lists only http, socket, subprocess, sqlite3, shutil, though the generated ADR promises no I/O, no clock, no randomness. Use: asyncio, ftplib, http, io, os, pathlib, random, secrets, shutil, smtplib, socket, sqlite3, ssl, subprocess, tempfile, time, urllib, uuid (datetime stays allowed: reading the clock goes through a port). Check the generated ADR's wording matches. Source: personal-finances test-bed feedback, 2026-12-13.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 pyproject.toml.tmpl forbidden_modules holds the list above; test_templates.py checks it
- [x] #2 Integration test passes: in a scaffolded project, a domain module importing os, and one importing random, each make lint-imports fail
- [x] #3 make check passes
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
The forbidden contract also rejects pathlib/io imported only for type hints (exclude_type_checking_imports is not set), so a scaffolded core cannot use Path or PurePath; the ADR template's Consequences now says so. This repo's own core uses pathlib.PurePosixPath (domain/test_guard.py, domain/decision_check.py) and its pyproject keeps the old short list; whether to align it is an inbox question (TASK-58).
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Template pyproject forbids asyncio, ftplib, http, io, os, pathlib, random, secrets, shutil, smtplib, socket, sqlite3, ssl, subprocess, tempfile, time, urllib, uuid in domain and workflows (datetime allowed). Generated ADR 0004 wording matches. Integration tests: the list, a scaffolded domain importing os or random fails make arch, a fresh scaffold passes.
<!-- SECTION:FINAL_SUMMARY:END -->
