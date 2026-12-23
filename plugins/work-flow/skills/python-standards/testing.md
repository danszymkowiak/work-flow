# Python tests: speed and data

**Order.** pytest-randomly shuffles every run. A test that fails only in some orders depends on
another: repeat the order with `--randomly-seed=N` (pytest prints N) and fix the shared state.
Do not pass `-p no:randomly`.

**Workers.** xdist starts a process per worker and imports everything again in each, so it slows
small suites and helps ones that wait on child processes or run long. Time the suite both ways,
twice, before adding it, and set it only on the target that gains. A test that fails only in
parallel shares state: fix that.

**The 3 second limit.** Where `tests/timing.py` is installed, a unit test over 3 seconds fails
locally. Rewrite it; do not raise the limit or mark it `integration`.

## Speeding up a slow test

Measure first: `pytest --durations=10` lists the slowest setups and calls, and
`python -X importtime -c "import <module>"` shows which import costs the time. Then:

| Cause | Fix |
|-------|-----|
| A heavy import the code under test does not need | Move the logic into a module that does not import the library |
| A heavy library imported inside a test | Import it once in a session fixture (below) |
| An expensive object rebuilt for every test | A `scope="session"` fixture, if no test mutates it; otherwise share the source data and copy it per test |
| `time.sleep`, retries, timeouts, polling | Pass in the clock or the delay, and use zero or a fake |
| A subprocess to test a command line | Call its `main()` in process; keep one `integration` test for the real command |
| Real files, network or database | A fake behind the port; `tmp_path` where a file is the point |
| More data than the rule needs | The smallest input that shows the behaviour |
| Free text in a property test (`st.text()` can take seconds) | `st.sampled_from(...)` over a fixed pool that lists the tricky cases: empty, spaces, non-ASCII |

```python
@pytest.fixture(scope="session")
def pl() -> ModuleType:
    return importlib.import_module("polars")
```

This helps only when the import would run inside a test. One at the top of a test file runs at
collection, for every run that collects the file.

## DataFrames in tests

Where a Pandera schema exists, build test frames that pass it (`Schema.validate(frame)` in the
fixture), so tests use the data production accepts. For pandas, `Schema.strategy()` can generate
them (needs `pandera[strategies]`).
