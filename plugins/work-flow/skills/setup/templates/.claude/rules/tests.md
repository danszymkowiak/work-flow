---
paths:
  - "tests/**"
---

# Tests

- Follow the `work-flow:python-standards` skill for where a test goes and how to keep it fast.
- **State invariants as Hypothesis properties.** Where a function has a rule that holds for
  all inputs (round-trips, ordering, totals preserved, idempotence), write it as a
  `@given` property rather than a handful of examples.
- **Every test asserts the behaviour it names.** No test whose only assertion is
  `is not None`, a type check or a length check.
- **Existing tests are a contract.** Do not edit or delete one to make a change pass. If one is
  truly wrong, say so and ask.
