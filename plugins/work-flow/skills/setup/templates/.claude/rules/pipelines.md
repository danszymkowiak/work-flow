---
paths:
  - "src/**/pipelines/**/*.py"
  - "src/**/pipeline*.py"
---

# Pipeline code

Adjust `paths` above to where this repository keeps its pipeline code.

- Follow the `work-flow:python-standards` skill for where to validate a DataFrame and with what.
- **No silent NaN.** Never drop, fill or compare NaN without a comment saying why that is correct
  for this data, and a test that pins the behaviour. Prefer a schema that rejects it on load.
  semgrep catches `fillna` only.
