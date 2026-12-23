"""Fixtures for python-standards.yml: `ruleid` lines must match, `ok` lines must not."""

import dataclasses
from dataclasses import dataclass
from typing import TYPE_CHECKING

# ruleid: python-standards-pandera-top-level, python-standards-heavy-import
import pandera

# ruleid: python-standards-pandera-top-level, python-standards-heavy-import
import pandera as pa_top

# ruleid: python-standards-heavy-import
import pandera.polars as pa

# ruleid: python-standards-heavy-import
import polars as pl

# ruleid: python-standards-pandera-top-level, python-standards-heavy-import
from pandera import Field

# ruleid: python-standards-heavy-import
from sklearn.linear_model import Ridge

# ok: python-standards-heavy-import
from pydantic import BaseModel, ConfigDict

# ok: python-standards-heavy-import
import polars_free_module

if TYPE_CHECKING:
    # ok: python-standards-heavy-import
    import duckdb


# ruleid: python-standards-pydantic-strict
class Loose(BaseModel):
    port: int


# ruleid: python-standards-pydantic-strict
class ForbidsExtraOnly(BaseModel):
    model_config = ConfigDict(extra="forbid")
    port: int


# ok: python-standards-pydantic-strict
class Strict(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    port: int


# ok: python-standards-pydantic-strict
class CoercesOnPurpose(BaseModel):
    """From environment variables, which are all strings."""

    model_config = ConfigDict(extra="forbid", strict=False)
    port: int


# ok: python-standards-pydantic-strict
class StrictByKeyword(BaseModel, strict=True):
    port: int


# ok: python-standards-pydantic-strict
class StrictByDict(BaseModel):
    model_config = {"extra": "forbid", "strict": True}
    port: int


@dataclass
# ruleid: python-standards-frozen-dataclass
class Mutable:
    x: int


@dataclass(slots=True)
# ruleid: python-standards-frozen-dataclass
class MutableWithSlots:
    x: int


@dataclasses.dataclass
# ruleid: python-standards-frozen-dataclass
class MutableQualified:
    x: int


@dataclass(frozen=True)
# ok: python-standards-frozen-dataclass
class Frozen:
    x: int


@dataclass(slots=True, frozen=True)
# ok: python-standards-frozen-dataclass
class FrozenWithSlots:
    x: int


@dataclass
# ok: python-standards-frozen-dataclass
class _Accumulator:
    x: int


# ruleid: python-standards-schema-module
class Prices(pa.DataFrameModel):
    price: float


# ruleid: python-standards-schema-module
PRICES = pa.DataFrameSchema({"price": pa.Column(float)})


def lazy_call(frame: pl.DataFrame) -> pl.LazyFrame:
    # ruleid: python-standards-pandera-lazy-values
    return Prices.validate(frame.lazy())


def lazy_variable(path: str) -> pl.LazyFrame:
    frame = pl.scan_parquet(path)
    # ruleid: python-standards-pandera-lazy-values
    return Prices.validate(frame)


def lazy_parameter(frame: pl.LazyFrame) -> pl.LazyFrame:
    # ruleid: python-standards-pandera-lazy-values
    return Prices.validate(frame)


def collected(path: str) -> pl.DataFrame:
    # ok: python-standards-pandera-lazy-values
    return Prices.validate(pl.scan_parquet(path).collect())


def eager(frame: pl.DataFrame) -> pl.DataFrame:
    # ok: python-standards-pandera-lazy-values
    return Prices.validate(frame)
