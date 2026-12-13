---
id: TASK-46.3
title: 'Scaffold a core-is-pure import contract that forbids I/O, clock and randomness'
status: To Do
assignee: []
created_date: '2026-12-13 09:11'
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
- [ ] #1 pyproject.toml.tmpl forbidden_modules holds the list above; test_templates.py checks it
- [ ] #2 Integration test passes: in a scaffolded project, a domain module importing os, and one importing random, each make lint-imports fail
- [ ] #3 make check passes
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 make check passes
- [ ] #2 claude plugin validate . passes (once the plugin manifests exist)
- [ ] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->
