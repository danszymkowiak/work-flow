# Open questions

Questions that are not yet decisions. When one is settled, record the outcome (as an ADR in [`decisions/`](decisions/README.md) if it is a decision) and remove it here.

- **Which install mode works on the work machine?** Settled by the probe (Phase 1) run at work.
- **How does the installed plugin reach the `work_flow` code?** The hook scripts and `sync`
  must run on a machine where the package cannot be installed.
- **Which Python versions must the runtime code support?** The project targets 3.14; the work
  machine may have an older interpreter.
- **Interface of the SQLite memory store**, to implement `QKIT_MEMORY_CMD` for `groom`.
- **Thresholds:** 6 weeks stale, 10 days stuck, about 6 criteria per task, about 15 plan steps,
  3 hits to promote. Starting values, to be tuned in use.
