---
paths:
  - "tests/**"
---

# Tests

- **State invariants as Hypothesis properties.** Where a function has a rule that holds for
  all inputs (round-trips, ordering, totals preserved, idempotence), write it as a
  `@given` property rather than a handful of examples.
- **Generate DataFrames from the pandera schemas** (`Schema.strategy()` or
  `DataFrameModel.strategy()`), so test data always matches what production validates.
- **Never mock the unit under test.** Mock only the ports at its edge (I/O, clock, network).
- **Every test asserts the behaviour it names.** No test whose only assertion is
  `is not None`, a type check or a length check.
- **Existing tests are a contract.** Add tests; do not edit or delete existing ones to make a
  change pass. If one is truly wrong, say so and ask.
