# Open questions

Questions that are not yet decisions. When one is settled, record the outcome (as an ADR in [`decisions/`](decisions/README.md) if it is a decision) and remove it here.

- **Which install mode works on the work machine?** Settled by the probe (Phase 1) run at work.
- **Interface of the SQLite memory store**, to implement `WORK_FLOW_MEMORY_CMD` for `groom`.
- **Thresholds:** 6 weeks stale, 10 days stuck, about 6 criteria per task, about 15 plan steps,
  3 hits to promote. Starting values, to be tuned in use.
