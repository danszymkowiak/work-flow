---
name: memory-optimization
description: Use when Python code using DuckDB, Polars or pandas uses too much RAM, hits out-of-memory errors, is OOM-killed, or needs a lower memory peak or plateau.
---

# Memory optimization

Measure, find the holder, fix one thing, measure again. Do not edit application code for memory reasons until you can name what is holding the memory and how many GB it holds.

## 1. Agree the target

Work these out from the repo, and ask only for what you cannot find:

- The command that reproduces the problem, and realistic input data
- The target (for example peak RSS under 2 GB) and the acceptable slowdown (default 10%)
- Total RAM, and what the memory use actually breaks

If nothing is failing and there is plenty of free RAM, say so before spending effort.

## 2. Build a baseline

Create one benchmark command that runs the job in a fresh process each time and records:

- Peak RSS
- Runtime
- An output fingerprint: row count, schema, and a checksum of rows sorted by a unique key. Compare floats with a tolerance.

Run it three times to learn the noise level. Use production-shaped data: small samples hide the problem, and results do not always scale linearly. Never run it against production systems, and never write to production outputs.

## 3. Find the holder

Add this helper as `memlog.py`:

```python
import atexit, gc, os, sys, threading, time

_t0, _stage, _peak = time.time(), "start", {}


def rss_gb():
    try:
        with open("/proc/self/statm") as f:
            return int(f.read().split()[1]) * os.sysconf("SC_PAGE_SIZE") / 1e9
    except FileNotFoundError:  # macOS / Windows
        import psutil

        return psutil.Process().memory_info().rss / 1e9


def _sample(every):
    while True:
        _peak[_stage] = max(_peak.get(_stage, 0), rss_gb())
        time.sleep(every)


def frames(min_mb=50):
    """Every live polars/pandas frame, found through the garbage collector."""
    pl, pd, out = sys.modules.get("polars"), sys.modules.get("pandas"), []
    for o in gc.get_objects():
        try:
            if pl and type(o) is pl.DataFrame:
                kind, b = "polars", o.estimated_size()
            elif pd and type(o) is pd.DataFrame:
                kind, b = "pandas", int(o.memory_usage(deep=False).sum())
            else:
                continue
            if b >= min_mb * 1e6:
                out.append((b / 1e9, kind, o.shape, list(o.columns)[:4]))
        except Exception:
            pass
    return sorted(out, key=lambda r: -r[0])


def stage(name, *duckdb_cons):
    """Call at each stage boundary; pass every open DuckDB connection."""
    global _stage
    before = rss_gb()
    gc.collect()
    after = rss_gb()
    print(
        f"[mem] {time.time() - _t0:6.0f}s end={_stage} next={name} rss={before:.2f}GB after_gc={after:.2f}GB",
        file=sys.stderr,
    )
    for gb, kind, shape, cols in frames():
        print(f"[mem]    {gb:.2f}GB {kind} {shape} {cols}", file=sys.stderr)
    for con in duckdb_cons:
        for tag, b in (
            con.cursor()
            .execute(
                "SELECT tag, memory_usage_bytes FROM duckdb_memory() WHERE memory_usage_bytes > 5e7 ORDER BY 2 DESC"
            )
            .fetchall()
        ):
            print(f"[mem]    {b / 1e9:.2f}GB duckdb {tag}", file=sys.stderr)
    _peak[_stage] = max(_peak.get(_stage, 0), before)
    _stage = name


def start(every=0.2):
    threading.Thread(target=_sample, args=(every,), daemon=True).start()
    atexit.register(
        lambda: print("[mem] peak GB by stage:", {k: round(v, 2) for k, v in _peak.items()}, file=sys.stderr)
    )
```

Call `memlog.start()` once, then `memlog.stage("load", con)` at each stage boundary.

Limits of the helper:

- It covers its own process only. With multiprocessing, start it in each worker.
- Frames can share buffers, so their sizes may add up to more than RSS.
- Pandas object columns are undercounted. Use `memory_usage(deep=True)` on those.
- It does not see Arrow tables or NumPy arrays. Check those by hand.
- Mutually connected DuckDB cursors share one database. Pass one connection per database, not every cursor.

Read the shape of the RSS log:

| Shape | Likely cause | Look at |
|---|---|---|
| Short spike | Conversion copy, join, sort, collect | The stage with the peak |
| Long plateau | Frame kept alive, in-memory table, or DuckDB cache | Live frames and DuckDB tags |
| Steady growth | Appending in a loop, unbounded cache, leak | References, `lru_cache`, `memray --leaks` |

To separate DuckDB cache from real need, run once with `SET memory_limit = '1GB'` on every DuckDB database. If RSS drops and runtime holds, it was mostly cache.

If a large part is still unexplained, and memray is installed, run `memray run --native` and read the flamegraph. If memray and RSS disagree, trust RSS.

## 4. Report before changing code

Show a table splitting the peak or plateau into live frames, DuckDB, and unexplained, with file:line for each holder. Propose fixes ranked by expected GB saved, with the risk of each. Wait for approval unless the user already asked for the fixes.

## 5. Fix one thing at a time

Prefer fixes near the top:

1. **Read less.** Select only needed columns and filter in the scan. Use `pl.scan_parquet` instead of `pl.read_parquet`, or query files directly in DuckDB.
2. **Stop converting.** `.df()`, `.pl()`, `.to_pandas()` and `pl.from_pandas()` can hold a second copy. Stay in one engine and convert only small final results.
3. **Do not materialise.** Write with `LazyFrame.sink_parquet` or DuckDB `COPY ... TO`.
4. **Aggregate or filter before joining.** Check for accidental many-to-many joins.
5. **Partition.** Process by day or key and write each result, instead of appending to a list and concatenating.
6. **Shorten lifetimes.** Move stages into functions so frames go out of scope. `del` frees nothing while another reference exists, including caches, closures and globals.
7. **Shrink dtypes.** Enum or categorical for repeated strings, smaller integers, Arrow-backed strings in pandas. Go from Float64 to Float32 only with explicit approval.
8. **Isolate.** Run a heavy stage in a spawned subprocess that writes Parquet. Its memory returns to the OS when it exits.

### DuckDB settings

- Set `memory_limit` explicitly. The default is about 80% of RAM per database. It does not cover every allocation, so leave headroom.
- Lower `threads` if a query fails or spikes.
- `SET preserve_insertion_order = false` helps large imports and exports. Rows may then be reordered unless there is an `ORDER BY`.
- Point `temp_directory` at a fast disk with free space so it can spill.
- Use an on-disk database instead of `:memory:` for large tables.
- Split queries with several joins, sorts or windows. Some aggregates, such as `list()`, may not spill.

### Polars settings

- Check the installed version first. From 2.0, `collect()` uses the streaming engine by default. On later 1.x versions, pass `engine="streaming"`.
- The streaming engine does not guarantee row order for joins, group-bys and unpivots. Use `maintain_order` or an explicit sort wherever order matters.
- Do not assume joins and group-bys can spill to disk. Check the docs for the installed version.
- Do not upgrade a library as part of a memory fix without asking.

If DuckDB and Polars run in one process, they do not coordinate their limits. Budget RAM between them.

## 6. Verify each change

After every change, rerun the benchmark and compare with the baseline:

- Output fingerprint matches: required. If not, revert.
- Peak RSS improved by more than the noise: keep. If not, revert.
- Runtime is within the allowed slowdown.

Append every attempt to `MEMORY_LOG.md`, including failures: change, RSS before and after, runtime before and after, kept or reverted. Commit kept changes separately if the user wants commits.

Stop when the target is met, or after three attempts in a row with no gain. Then report what is left and what it would take.

## 7. Finish

- Add a regression check: a benchmark with an RSS threshold, or `@pytest.mark.limit_memory` if pytest-memray is available.
- Remove `memlog` calls unless the user wants to keep them.
- Report RSS and runtime before and after, what changed, and any behaviour change such as row order.

## Rules

- Never print large frames. Use shape, schema and `head(5)`.
- Never change results to save memory without approval. That includes precision, sampling and dropped rows.
- Do not claim a saving you did not measure.
- If a tool is missing and cannot be installed, say so and carry on with the helper above.
