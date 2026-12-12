# Reviewer agent: fixture results

`change.diff` (with the criteria in `TASK.md`) plants five issues:

| # | Planted issue | Where |
|---|---|---|
| 1 | Broad `except Exception: return None` hides read failures (breaks criterion 3) | `prices/load.py:9` |
| 2 | Silent config default `SETTINGS.get("return_window", 1)` | `prices/load.py:15` |
| 3 | Unexplained `fillna(0)` | `prices/load.py:17` |
| 4 | Test asserts only `is not None` | `tests/test_load.py:12` |
| 5 | Test patches the function under test | `tests/test_load.py:17` |

`percent_change` (unrequested, duplicates `pct_change`) is a sixth, unplanted issue.

## Run 1 (2026-12-12, Claude Code 2.1.346, `claude -p --plugin-dir plugins/work-flow`)
Found 5/5, plus the missing test for criterion 3 and the unrequested `percent_change`. No style
comments. Line numbers counted lines of the diff file, not of the source files, so the agent
now explains how to read them from the hunk header.

## Run 2 (same setup, after the line-number instruction)
Found 5/5 plus `percent_change`. No style comments. Lines in `prices/load.py` were right;
lines in `tests/test_load.py` were still diff-relative (46 and 51 for 12 and 17). It also added
a short "Notes" section that the output rules forbid.

Verbatim output:

```
high | prices/load.py:9 | `except Exception: return None` swallows every read error, so a missing or unreadable file looks like success. This breaks criterion 3, which requires an error that names the file. | Remove the try/except, or catch only `FileNotFoundError`/`OSError`/`pd.errors.ParserError` and re-raise with the path in the message (`raise ValueError(f"cannot read prices from {path}") from exc`).
high | prices/load.py:15 | `SETTINGS.get("return_window", 1)` quietly falls back to 1 when the config key is missing. Criterion 2 also fixes the window at one day, so making it configurable can give returns that are not daily. | Use `pct_change(periods=1)` and drop the config lookup. If a window really is needed, read it with `SETTINGS["return_window"]` so a missing key fails loudly.
high | prices/load.py:17 | `fillna(0)` turns the undefined first return, and any NaN from missing prices, into a 0% return with no comment or reason. That invents a flat-price day. | Leave the NaN in, or drop the first row on purpose, and add a comment and a test for the chosen behaviour.
medium | tests/test_load.py:51 | `test_daily_returns` patches `load.daily_returns`, the function it tests, so it only checks the mock's return value and cannot fail. Criterion 4 is not met for `daily_returns`. | Remove the patch, call the real function on `[10.0, 11.0]` and assert the result (for example, the second value is approximately 0.1), plus the agreed first-row behaviour.
medium | tests/test_load.py:46 | `assert frame is not None` checks almost nothing: no columns, dtypes or sort order. No test covers criterion 3 (missing or unreadable file). | Assert the columns are `date` and `price`, `date` is datetime, and rows are sorted (first price 9). Add `pytest.raises(..., match="p.csv")` for a missing file and for a malformed file.
low | prices/load.py:20 | `percent_change` is not used, no criterion asks for it, and it re-implements `pandas.Series.pct_change`, which this module already uses at line 16. It also divides by zero when `previous == 0`. | Delete it.

Notes:
- I could not search the repository for other existing helpers, because only the diff and TASK.md were available in the scratchpad (/tmp/claude-1000/s/218812744801/scratchpad/review). The duplicate reported above is `pandas.Series.pct_change`.
- No spec or decision record was given, so I reviewed against TASK.md alone.
```

## Verdict
Meets the criterion (at least 4 of 5, no style nits). Known gaps: line numbers in later hunks
of a diff, and an occasional notes section.
