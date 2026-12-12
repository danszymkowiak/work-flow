---
paths:
  - "src/**/pipelines/**/*.py"
  - "src/**/pipeline*.py"
---

# Pipeline code

Adjust `paths` above to where this repository keeps its pipeline code.

- **Validate DataFrames at every boundary with pandera.** Each function that reads, returns or
  writes a DataFrame across a module boundary declares a `pandera` schema (`DataFrameModel`)
  and validates against it (`@pa.check_types` or `Schema.validate`). Columns, dtypes,
  nullability and value ranges live in the schema, not in comments.
- **Configuration and records are pydantic models with `extra="forbid"`.** A misspelt key must
  fail loudly, not be ignored. Do not read configuration with `.get(key, default)`: a missing
  key is an error unless the model declares the default.
- **No silent NaN.** Never `fillna`, `dropna` or compare against NaN without a comment saying
  why that is correct for this data, and a test that pins the behaviour. Prefer making the
  schema reject the NaN at the boundary.
- **No broad exceptions.** Catch the specific exception you can handle; let the rest
  propagate. Never `except Exception: return None` or `pass`.
