---
id: TASK-4
title: 'Runtime packaging: plugin and templates reach the work_flow code'
status: Done
assignee: []
created_date: '2026-12-12 10:33'
updated_date: '2026-12-12 18:48'
labels: []
milestone: m-0
dependencies:
  - TASK-1
priority: high
type: feature
ordinal: 4000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
The hook scripts, `sync` and the template scripts must run on a locked-down machine where the package cannot be installed, using the standard library only. Decide how the plugin folder (and copied templates) get the `work_flow` code, and which Python versions the runtime must support (scaffold: >=3.14, plan: 3.11+). Waits on the inbox.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Chosen mechanism implemented, with a make target and a check (make check and CI) that fails when the shipped copy drifts from src/
- [x] #2 Runtime code runs on the agreed minimum Python version, checked in CI
- [x] #3 tools/sync.py (or its replacement) runs from a fresh clone without installing anything
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 make check passes
- [x] #2 claude plugin validate . passes (once the plugin manifests exist)
- [x] #3 No firm-specific content (boundary rules in docs/vision.md)
<!-- DOD:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Waits on inbox TASK-1: packaging mechanism and Python floor. Leaning: vendored lib/ copy plus drift check; requires-python >=3.11.

Inbox answered 2026-12-12: option (a) vendored lib/ + drift check; Python floor 3.13 (new ADR superseding the version part of 0008/0005 when closing). Target machine is Windows: hook commands cannot assume python3 or POSIX paths (python3 is usually absent on Windows; consider py -3 / python), and the install location differs.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
make vendor copies src/work_flow to plugins/qkit/lib/work_flow (checked in, un-ignored in .gitignore, excluded from ruff); make vendor-check is in make check and CI. plugins/qkit/scripts/qkit.py puts ../lib on sys.path and runs the CLI; bootstrap finds the plugin root from either layout, and the version is work_flow.__version__ (test keeps it equal to pyproject). plugins/qkit/scripts/qkit is a bash launcher for hooks (py -3, python3, python; first that runs 3.13+; exit 1 if none). requires-python >=3.13, mypy python_version 3.13. New CI job runtime: tests on 3.13 on ubuntu and windows. ADRs 0009 (vendored copy), 0010 (supersedes 0008: 3.13 floor), 0011 (supersedes 0006: runtime job). README plain-copy mode now runs from a clone. Verified: make check, integration tests, full suite on a fresh 3.13 venv, shellcheck. The Windows criterion moved to TASK-33 (needs a push). Hook command form for TASK-10: bash "${CLAUDE_PLUGIN_ROOT}/scripts/qkit" hook <name>, with shell: bash.
<!-- SECTION:FINAL_SUMMARY:END -->
