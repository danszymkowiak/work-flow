# Task: load daily prices and compute returns

Acceptance criteria:
1. `load_prices(path)` reads a CSV with columns `date` and `price` and returns a DataFrame.
2. `daily_returns(prices)` returns the percentage change of `price` from one day to the next.
3. A missing or unreadable file raises an error that names the file.
4. Tests cover both functions.
