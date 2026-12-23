---
name: python-standards
description: Use when writing or changing Python - data models, dataclasses, Pydantic or Pandera schemas, DataFrame validation, type hints, mypy or ruff errors, a type ignore, cast or Any - and when writing, organising or speeding up pytest tests. Says which tool to use where, what the checks enforce and what they cannot see.
---

# python-standards

Tools enforce most of this, so run them rather than remembering it. What is left to you is
under **Your judgement**.

Layer names below are work-flow's: `domain` (pure), `workflows`, `io` (adapters),
`entrypoints`, `wiring` (bootstrap). In a repository with other names, use its equivalents.

## What the checks enforce

| Rule | Enforced by |
|---|---|
| Strict types, no `Any`, no bare `type: ignore` | mypy `strict`, `disallow_any_explicit`, `ignore-without-code`; ruff ANN401, PGH003 |
| No `typing.cast` | ruff TID251 |
| No new ignore, `cast`, per-module override or loosened config | type guard, at stop, push and in CI |
| Type-only imports under `TYPE_CHECKING`, except where Pydantic or Pandera reads the annotation | ruff TC |
| `domain` never imports Pydantic, Pandera or a DataFrame library, even indirectly | import-linter |
| Pydantic models state `strict`; public dataclasses are frozen | semgrep |
| `pandera.polars` or `pandera.pandas`, never `pandera`; schemas in their own modules | semgrep |
| No value checks on a LazyFrame | semgrep, when it can see the frame is lazy |
| No heavy import in a package `__init__.py`, the root conftest or `tests/pure/` | semgrep |

The semgrep rules are `semgrep/python-standards.yml`. Where a repository lacks these checks,
follow the rules anyway and offer `/work-flow:setup-typing`.

## When a check fails

Fix the type. If you cannot, stop and ask the user: do not add an ignore, an override or a
looser setting to get to green. The type guard accepts an exception only with a line in
`.work-flow/type-reasons`, and you add that line only after the user has agreed.

What usually replaces the escape:
- **`Any` from parsed JSON or TOML:** give it to a Pydantic model, or type it `object` and
  narrow with `isinstance`.
- **`Any` for "some callable or object":** a `Protocol` with the one method you call.
- **`cast`:** `isinstance`, or fix the type where the value is made.
- **A library without types:** a small typed wrapper in `io`, or a stub package.

## Your judgement

**Which tool holds the data**
- Data from outside that is not a DataFrame (config, API responses, small record sets):
  Pydantic, in `io` or `wiring`. Set `strict=False` only where coercion is the point, such as
  environment variables.
- Data passed around inside: a frozen dataclass. Convert at the edge.
- DataFrames: Pandera.

**Where to validate a DataFrame:** when it is loaded, and before it is written or handed
over. Not after every transformation. If only names and dtypes matter, compare
`frame.schema` with the expected schema and skip Pandera.

**LazyFrames:** validating one checks names and dtypes only. When values matter, validate
the collected frame. The semgrep rule misses a lazy frame that comes from another function.

## Examples

```python
from pydantic import BaseModel, ConfigDict


class ApiQuote(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", frozen=True)

    symbol: str
    price: float


def parse_quote(body: bytes) -> Quote:
    raw = ApiQuote.model_validate_json(body)
    return Quote(symbol=raw.symbol, price=raw.price)  # the domain's frozen dataclass
```

```python
# prices_schema.py; depends on pandera[polars]
import pandera.polars as pa


class Prices(pa.DataFrameModel):
    symbol: str
    price: float = pa.Field(gt=0)

    class Config:
        strict = True


# io/prices.py
def load_prices(path: Path) -> pl.DataFrame:
    return Prices.validate(pl.scan_parquet(path).collect())
```

## Tests

- Group them by heavy dependency: `tests/pure/` for what needs none, then `tests/<library>/`.
- While developing, run by path (`pytest tests/pure`). `-k` and `-m` still import every test file.
- No xdist unless a benchmark of this suite shows it is faster.

Before speeding up tests, or writing property tests: [testing.md](testing.md).
